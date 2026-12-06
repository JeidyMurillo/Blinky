"""Privacidad (SCRUM-49): Blinky no persiste vídeo ni fotogramas.

Tres comprobaciones complementarias:

1. Estática: ningún módulo de app/src usa APIs que escriban imágenes o vídeo.
2. Esquema: SQLite no tiene columnas BLOB; la calibración solo guarda números.
3. Ejecución: el pipeline real completo (cámara falsa con fotogramas reales en
   memoria + detector + motor + SQLite) corre con las APIs de escritura de
   imagen/vídeo instrumentadas; ninguna se llama y en disco solo aparecen la
   base y la calibración, sin bytes de fotograma.

La medición en hardware real está en tools/soak_test.py y en
docs/Pruebas_Privacidad_Rendimiento_SCRUM-49.md.
"""

import json
import re
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC = REPO_ROOT / "app" / "src"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fatiga_visual.core.events import EventBus
from fatiga_visual.runtime import pipeline as pipeline_module
from fatiga_visual.runtime.real_pipeline import RealPipeline
from fatiga_visual.storage.database import Database
from fatiga_visual.vision.calibration import EarCalibration

from test_real_pipeline import FakeDetector, FakeMqtt, settings_for, wait_for

# Patrones de APIs que escribirían imagen o vídeo en disco.
FORBIDDEN = {
    r"\bimwrite\s*\(": "cv2.imwrite",
    r"\bVideoWriter\b": "cv2.VideoWriter",
    r"\bimencode\s*\(": "cv2.imencode",
    r"\bnp\.save[z]?\w*\s*\(|\bnumpy\.save[z]?\w*\s*\(": "numpy.save/savez",
    r"\.tofile\s*\(": "ndarray.tofile",
    r"\bpickle\.dump": "pickle.dump",
    r"\bImage\.[A-Za-z_]+\([^)]*\)\.save\s*\(|\bimg\.save\s*\(|\bimage\.save\s*\(": "PIL save",
}

MEDIA_SUFFIXES = {".avi", ".mp4", ".mkv", ".mov", ".jpg", ".jpeg", ".png", ".bmp", ".npy", ".npz", ".raw"}


class FrameCamera:
    """Cámara falsa que entrega fotogramas con contenido (no ceros)."""

    IDLE, STARTING, RUNNING, ERROR = "idle", "starting", "running", "error"

    def __init__(self):
        self._state = self.IDLE
        self._seq = 0
        # Cuadrado: los landmarks falsos asumen la misma escala en x e y.
        rng = np.random.default_rng(49)
        self.frame = rng.integers(0, 255, size=(120, 120, 3), dtype=np.uint8)

    def start(self):
        self._state = self.RUNNING

    def stop(self):
        self._state = self.IDLE

    def state(self):
        return self._state

    def message(self):
        return ""

    def read_frame(self):
        self._seq += 1
        return self._seq, self.frame, 15.0


class StaticPrivacyTests(unittest.TestCase):
    def test_source_has_no_image_or_video_writers(self):
        offenders = []
        for path in sorted(SRC.rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            for pattern, label in FORBIDDEN.items():
                for match in re.finditer(pattern, text):
                    line = text.count("\n", 0, match.start()) + 1
                    offenders.append(f"{path.relative_to(REPO_ROOT)}:{line} ({label})")
        self.assertEqual(offenders, [], "APIs de persistencia de imagen/vídeo encontradas")


class SchemaPrivacyTests(unittest.TestCase):
    def test_database_schema_has_no_blob_columns(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Database(Path(directory) / "schema.db")
            try:
                tables = [
                    row["name"]
                    for row in db.query("SELECT name FROM sqlite_master WHERE type='table'")
                ]
                self.assertIn("blink_samples", tables)
                for table in tables:
                    for column in db.query(f"PRAGMA table_info('{table}')"):
                        declared = (column["type"] or "").upper()
                        self.assertNotIn("BLOB", declared, f"{table}.{column['name']}")
            finally:
                db.close()

    def test_calibration_file_only_contains_numeric_statistics(self):
        with tempfile.TemporaryDirectory() as directory:
            calibration = EarCalibration()
            calibration.start(0.0)
            for index in range(40):
                calibration.add(0.28 + 0.001 * (index % 5), index * 0.1)
            path = Path(directory) / "calibration.json"
            self.assertTrue(calibration.save(path))
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(set(data), {"threshold", "ready", "stats", "updated_at"})
            for key, value in data["stats"].items():
                self.assertIsInstance(value, (int, float), key)
            self.assertLess(path.stat().st_size, 1024)


class RuntimePrivacyTests(unittest.TestCase):
    def test_full_pipeline_never_writes_frames(self):
        import cv2
        from PIL import Image

        calls = []

        def spy(name, original):
            def wrapper(*args, **kwargs):
                calls.append(name)
                return original(*args, **kwargs)

            return wrapper

        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            settings = settings_for(directory)
            bus = EventBus()
            camera = FrameCamera()
            detector = FakeDetector([1.2] * 5 + [0.3] * 3)
            mqtt = FakeMqtt(bus, None)
            mqtt.start = lambda: None

            patches = [
                mock.patch.object(pipeline_module, "FaceLandmarkDetector", return_value=detector),
                mock.patch.object(cv2, "imwrite", spy("cv2.imwrite", cv2.imwrite)),
                mock.patch.object(cv2, "imencode", spy("cv2.imencode", cv2.imencode)),
                mock.patch.object(cv2, "VideoWriter", spy("cv2.VideoWriter", cv2.VideoWriter)),
                mock.patch.object(Image.Image, "save", spy("PIL.save", Image.Image.save)),
                mock.patch.object(np, "save", spy("np.save", np.save)),
                mock.patch.object(np, "savez", spy("np.savez", np.savez)),
            ]
            for patcher in patches:
                patcher.start()
            try:
                pipeline = RealPipeline(settings, bus=bus, camera=camera, mqtt_client=mqtt)
                pipeline.start()
                try:
                    self.assertTrue(wait_for(lambda: pipeline.state.blinks >= 1))
                    time.sleep(0.5)
                finally:
                    pipeline.stop()  # también cierra el repositorio SQLite
            finally:
                for patcher in reversed(patches):
                    patcher.stop()

            self.assertEqual(calls, [], "se llamó a una API de escritura de imagen/vídeo")

            files = [p for p in directory.rglob("*") if p.is_file()]
            names = {p.name for p in files}
            self.assertTrue(names <= {"blinky.db", "blinky.db-wal", "blinky.db-shm", "calibration.json"}, names)
            self.assertFalse([p for p in files if p.suffix.lower() in MEDIA_SUFFIXES])

            # Ningún fotograma (ni un fragmento) acabó dentro de los archivos.
            needle = camera.frame.tobytes()[:64]
            for path in files:
                self.assertNotIn(needle, path.read_bytes(), path.name)

            con = sqlite3.connect(directory / "blinky.db")
            try:
                for (table,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
                    for column in con.execute(f"PRAGMA table_info('{table}')").fetchall():
                        blobs = con.execute(
                            f"SELECT COUNT(*) FROM '{table}' WHERE typeof(\"{column[1]}\")='blob'"
                        ).fetchone()[0]
                        self.assertEqual(blobs, 0, f"{table}.{column[1]}")
            finally:
                con.close()


if __name__ == "__main__":
    unittest.main()
