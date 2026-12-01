"""Mide CPU/RAM y coste por fotograma del pipeline de visión de Blinky.

Ejemplos (desde la raíz del repo, con el .venv activado):

    python tools/perf_vision.py --profile baseline --seconds 20 --camera
    python tools/perf_vision.py --profile tuned --seconds 20 --camera --json results.json

`--camera` usa la webcam real (no guarda ni transmite imágenes). Sin esa opción
se usa una fuente sintética en memoria: útil para comparar resoluciones sin
cámara, pero MediaPipe no encuentra rostro, así que el coste es una cota baja.

Los perfiles son:
  baseline  configuración anterior: 1280x720@30, análisis a 25 fps fijos.
  tuned     valores de app/config/settings.yaml (con adaptación activa).
"""

import argparse
import json
import sys
import threading
import time
from pathlib import Path

import numpy as np

from perf_common import (
    ResourceSampler,
    deep_update,
    load_values,
    percentile,
    rss_bytes,
    write_json,
)

from fatiga_visual.core.config import Settings
from fatiga_visual.core.events import EventBus
from fatiga_visual.runtime import pipeline as pipeline_module
from fatiga_visual.runtime.pipeline import RuntimePipeline

BASELINE = {
    "camera": {"width": 1280, "height": 720, "fps": 30},
    "vision": {"processing_width": 640, "overlay_publish_seconds": 0.05},
    "runtime": {
        "frame_interval_ms": 40,
        "adaptive_vision": False,
        "auto_start_camera": False,
    },
}


class SyntheticCamera:
    """Fuente determinista: entrega el mismo buffer, sin coste de captura."""

    def __init__(self, width, height, fps, frame=None):
        self.width = width
        self.height = height
        self.target_fps = max(1, int(fps))
        self._period = 1.0 / self.target_fps
        self._next = 0.0
        self._seq = 0
        if frame is not None:
            self._frame = np.ascontiguousarray(frame)
            self.height, self.width = self._frame.shape[:2]
        else:
            y = np.linspace(20, 90, height, dtype=np.uint8)[:, None]
            x = np.linspace(30, 120, width, dtype=np.uint8)[None, :]
            self._frame = np.zeros((height, width, 3), dtype=np.uint8)
            self._frame[:, :, 0] = x
            self._frame[:, :, 1] = y
            self._frame[:, :, 2] = (x + y) // 2

    def state(self):
        return "running"

    def read_frame(self):
        now = time.perf_counter()
        wait = self._next - now
        if wait > 0:
            time.sleep(wait)
        else:
            self._next = now
        self._next += self._period
        self._seq += 1
        return self._seq, self._frame, float(self.target_fps)

    def start(self):
        return None

    def stop(self):
        return None


class CountingDetector:
    """Decora el detector real para contar llamadas y tiempos."""

    def __init__(self, inner, extra_cost_ms=0.0):
        self._inner = inner
        self.extra_cost_ms = max(0.0, float(extra_cost_ms))
        self.costs_ms = []
        self.timestamps = []

    def process(self, frame, timestamp=None):
        started = time.perf_counter()
        result = self._inner.process(frame, timestamp)
        if self.extra_cost_ms:
            time.sleep(self.extra_cost_ms / 1000.0)
        self.costs_ms.append((time.perf_counter() - started) * 1000.0)
        self.timestamps.append(time.monotonic())
        return result

    @property
    def available(self):
        return self._inner.available

    @property
    def backend(self):
        return self._inner.backend

    @property
    def error(self):
        return self._inner.error

    def close(self):
        self._inner.close()


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("baseline", "tuned"), default="tuned")
    parser.add_argument("--seconds", type=float, default=20.0)
    parser.add_argument("--camera", action="store_true", help="capturar de la webcam real")
    parser.add_argument(
        "--replay",
        action="store_true",
        help="capturar un cuadro real y repetirlo a la tasa objetivo (sin cuello de cámara)",
    )
    parser.add_argument("--json", dest="json_path", default="")
    parser.add_argument("--warmup", type=float, default=2.0)
    parser.add_argument(
        "--extra-cost-ms",
        type=float,
        default=0.0,
        help="simula un detector más caro para verificar el modo ahorro",
    )
    return parser.parse_args()


def build_settings(profile):
    values = load_values()
    if profile == "baseline":
        deep_update(values, BASELINE)
    values["runtime"]["source"] = "real"
    values["runtime"]["auto_start_camera"] = False
    values["vision"]["allow_model_download"] = False
    values["vision"]["auto_calibrate"] = False
    values["vision"]["calibration_path"] = ""
    values["storage"]["enabled"] = False
    return Settings(values), values


def main():
    args = parse_args()
    settings, values = build_settings(args.profile)
    camera_values = values.get("camera", {})
    from fatiga_visual.vision.camera import CameraStream

    camera = None
    if args.camera:
        camera = CameraStream(
            index=int(camera_values.get("index", 0)),
            width=int(camera_values.get("width", 640)),
            height=int(camera_values.get("height", 480)),
            fps=int(camera_values.get("fps", 15)),
        )
        camera.start()
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            if camera.state() in (CameraStream.RUNNING, CameraStream.ERROR):
                break
            time.sleep(0.05)
        if camera.state() != CameraStream.RUNNING:
            message = camera.message()
            camera.stop()
            print(f"No se pudo abrir la cámara: {message}", file=sys.stderr)
            return 2
    elif args.replay:
        source = CameraStream(
            index=int(camera_values.get("index", 0)),
            width=int(camera_values.get("width", 640)),
            height=int(camera_values.get("height", 480)),
            fps=int(camera_values.get("fps", 15)),
        )
        source.start()
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and source.state() not in (
            CameraStream.RUNNING,
            CameraStream.ERROR,
        ):
            time.sleep(0.05)
        _, frame, _ = source.read_frame()
        source.stop()
        if frame is None:
            print(f"No se pudo capturar el cuadro: {source.message()}", file=sys.stderr)
            return 2
        camera = SyntheticCamera(
            int(camera_values.get("width", 640)),
            int(camera_values.get("height", 480)),
            int(camera_values.get("fps", 15)),
            frame=frame,
        )
    else:
        camera = SyntheticCamera(
            int(camera_values.get("width", 640)),
            int(camera_values.get("height", 480)),
            int(camera_values.get("fps", 15)),
        )

    created = []
    original_detector = pipeline_module.FaceLandmarkDetector

    def detector_factory(*_args, **_kwargs):
        # Se llama al original guardado: pipeline_module ya está parcheado.
        real = original_detector(
            allow_download=False,
            model_path=str(settings.get("vision.model_path", "") or "") or None,
            use_blendshapes=bool(settings.get("vision.use_blendshapes", True)),
        )
        wrapper = CountingDetector(real, extra_cost_ms=args.extra_cost_ms)
        created.append(wrapper)
        return wrapper

    pipeline_module.FaceLandmarkDetector = detector_factory
    try:
        pipeline = RuntimePipeline(settings, EventBus(), camera=camera)
        if not pipeline.available:
            print(
                "MediaPipe o el modelo no están disponibles; "
                f"no se puede medir: {pipeline.detector.error}",
                file=sys.stderr,
            )
            return 3
        pipeline.start()
        sampler = ResourceSampler().start()
        start = time.monotonic()
        time.sleep(args.warmup)
        costs_started = len(pipeline.detector.costs_ms)
        time.sleep(max(0.0, args.seconds - args.warmup))
        wall = time.monotonic() - start
        sampler.stop()
        pipeline.stop()
    finally:
        pipeline_module.FaceLandmarkDetector = original_detector
        if camera is not None and args.camera:
            camera.stop()

    detector = created[0]
    costs = detector.costs_ms[costs_started:]
    stamps = detector.timestamps[costs_started:]
    rss = rss_bytes()
    result = {
        "profile": args.profile,
        "source": "camera" if args.camera else "replay" if args.replay else "synthetic",
        "hardware": {
            "cpu_count": __import__("os").cpu_count(),
            "platform": sys.platform,
        },
        "configuration": {
            "capture": f"{camera_values.get('width')}x{camera_values.get('height')}@{camera_values.get('fps')}fps",
            "processing_width": settings.get("vision.processing_width"),
            "base_interval_ms": float(settings.get("runtime.frame_interval_ms")),
            "max_interval_ms": float(settings.get("runtime.max_frame_interval_ms")),
            "adaptive": bool(settings.get("runtime.adaptive_vision")),
        },
        **sampler.summary(wall),
        "rss_end_mb": round(rss / (1024 * 1024), 1),
        "frames_analyzed": len(costs),
        "measured_analysis_fps": round(
            len(costs) / max(1e-6, (stamps[-1] - stamps[0]) if len(stamps) > 1 else wall), 2
        ),
        "frame_cost_avg_ms": round(sum(costs) / max(1, len(costs)), 2),
        "frame_cost_p95_ms": round(percentile(costs, 0.95), 2),
        "final_interval_ms": round(pipeline.budget.interval * 1000.0, 1),
        "degraded": pipeline.budget.degraded,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.json_path:
        write_json(args.json_path, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
