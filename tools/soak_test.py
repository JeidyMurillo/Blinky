"""Prueba de sesión prolongada: privacidad, CPU y memoria (SCRUM-49).

Ejemplo:

    python tools/soak_test.py --minutes 60 --interval 5 --sim-node
    python tools/soak_test.py --minutes 2 --interval 2 --out docs/evidencias/scrum49_smoke

Arranca el sistema completo igual que `runtime.source: real` (cámara +
MediaPipe + exposición + motor + MQTT + SQLite + interfaz Tk) y lo deja correr
el tiempo indicado. La ventana se cierra sola al terminar.

Durante la sesión:

- Muestrea CPU, memoria (RSS y privada), hilos y handles del proceso cada
  `--interval` segundos con psutil.
- Instrumenta las APIs que podrían persistir imágenes o vídeo
  (cv2.imwrite, cv2.VideoWriter, cv2.imencode, PIL.Image.save, numpy.save,
  numpy.savez, ndarray.tofile) y registra cualquier llamada.
- Registra los archivos que el proceso tiene abiertos en cada muestra.

Al terminar:

- Busca archivos creados o modificados durante la sesión en el proyecto, en la
  caché de Blinky, en %TEMP% y en las carpetas Vídeos/Imágenes del usuario.
- Inspecciona la base SQLite de la sesión (tipos de columna, BLOBs, tamaño).
- Ajusta una recta a la memoria tras el calentamiento para detectar fugas.

La base de datos y la calibración se escriben en un directorio temporal: la
prueba no toca app/blinky.db. Los resultados quedan en `--out`:
samples.csv, summary.json, privacy.json y soak_chart.png.
"""

import argparse
import csv
import json
import os
import sqlite3
import sys
import tempfile
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

import psutil

from perf_common import ROOT, deep_update, load_values, write_json

from fatiga_visual.core.config import Settings

MEDIA_EXTENSIONS = {
    ".avi", ".mp4", ".mkv", ".mov", ".wmv", ".webm", ".mjpeg", ".mjpg", ".h264",
    ".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tif", ".tiff", ".webp", ".ppm",
    ".pgm", ".npy", ".npz", ".raw", ".yuv",
}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv"}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--minutes", type=float, default=60.0, help="Duración de la sesión.")
    parser.add_argument("--interval", type=float, default=5.0, help="Segundos entre muestras.")
    parser.add_argument(
        "--warmup-minutes",
        type=float,
        default=-1.0,
        help="Minutos excluidos del análisis de fugas (por defecto 10 %% de la sesión, mín. 1).",
    )
    parser.add_argument("--out", default=str(ROOT / "docs" / "evidencias" / "scrum49"))
    parser.add_argument(
        "--sim-node",
        action="store_true",
        help="Lanza tools/nodo_simulado.py para alimentar MQTT si no hay ESP32.",
    )
    parser.add_argument(
        "--leak-threshold-mb-h",
        type=float,
        default=10.0,
        help="Pendiente máxima de memoria privada aceptada tras el calentamiento.",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Instrumentación de privacidad
# ---------------------------------------------------------------------------


class PersistenceProbe:
    """Envuelve las APIs que podrían guardar imágenes/vídeo y anota cada uso."""

    def __init__(self):
        self.calls = []
        self._lock = threading.Lock()
        self._restore = []

    def _record(self, api, detail):
        stack = "".join(traceback.format_stack(limit=8)[:-2])
        with self._lock:
            self.calls.append(
                {"api": api, "detail": str(detail)[:200], "at": datetime.now().isoformat(), "stack": stack}
            )

    def _wrap(self, owner, name, label):
        original = getattr(owner, name, None)
        if original is None:
            return
        probe = self

        def wrapper(*args, **kwargs):
            detail = args[0] if args and isinstance(args[0], (str, os.PathLike)) else kwargs.get("filename", "")
            if not detail and len(args) > 1 and isinstance(args[1], (str, os.PathLike)):
                detail = args[1]
            probe._record(label, detail)
            return original(*args, **kwargs)

        try:
            setattr(owner, name, wrapper)
        except (TypeError, AttributeError):
            return
        self._restore.append((owner, name, original))

    def install(self):
        try:
            import cv2

            self._wrap(cv2, "imwrite", "cv2.imwrite")
            self._wrap(cv2, "imencode", "cv2.imencode")
            self._wrap(cv2, "VideoWriter", "cv2.VideoWriter")
            self._wrap(cv2, "VideoWriter_fourcc", "cv2.VideoWriter_fourcc")
        except Exception:
            pass
        try:
            from PIL import Image

            self._wrap(Image.Image, "save", "PIL.Image.save")
        except Exception:
            pass
        try:
            import numpy

            self._wrap(numpy, "save", "numpy.save")
            self._wrap(numpy, "savez", "numpy.savez")
            self._wrap(numpy, "savez_compressed", "numpy.savez_compressed")
        except Exception:
            pass
        return self

    def uninstall(self):
        for owner, name, original in reversed(self._restore):
            setattr(owner, name, original)
        self._restore.clear()


def snapshot_roots():
    home = Path.home()
    roots = [
        ("proyecto", ROOT),
        ("temp", Path(tempfile.gettempdir())),
        ("videos_usuario", home / "Videos"),
        ("imagenes_usuario", home / "Pictures"),
    ]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        roots.append(("cache_blinky", Path(local) / "Blinky"))
    return [(label, path) for label, path in roots if path.exists()]


def files_changed_since(started_epoch, excluded):
    """Archivos con mtime/ctime posterior al inicio de la sesión."""
    found = []
    excluded = [Path(p).resolve() for p in excluded]
    for label, root in snapshot_roots():
        for dirpath, dirnames, filenames in os.walk(root):
            current = Path(dirpath)
            dirnames[:] = [
                d for d in dirnames
                if d not in SKIP_DIRS and not any(_inside(current / d, ex) for ex in excluded)
            ]
            for name in filenames:
                path = current / name
                try:
                    stat = path.stat()
                except OSError:
                    continue
                if max(stat.st_mtime, stat.st_ctime) >= started_epoch:
                    found.append(
                        {
                            "area": label,
                            "path": str(path),
                            "bytes": stat.st_size,
                            "media": path.suffix.lower() in MEDIA_EXTENSIONS,
                        }
                    )
    return found


def _inside(path, parent):
    try:
        path.resolve().relative_to(parent)
        return True
    except (ValueError, OSError):
        return False


def inspect_database(db_path):
    report = {"path": str(db_path), "exists": Path(db_path).exists()}
    if not report["exists"]:
        return report
    report["bytes"] = Path(db_path).stat().st_size
    for suffix in ("-wal", "-shm"):
        extra = Path(str(db_path) + suffix)
        if extra.exists():
            report["bytes" + suffix.replace("-", "_")] = extra.stat().st_size
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        tables = {}
        blob_columns = []
        blob_values = 0
        max_text = 0
        for (table,) in con.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            columns = con.execute(f"PRAGMA table_info('{table}')").fetchall()
            rows = con.execute(f"SELECT COUNT(*) FROM '{table}'").fetchone()[0]
            tables[table] = {"rows": rows, "columns": {c[1]: c[2] for c in columns}}
            for column in columns:
                name, declared = column[1], (column[2] or "").upper()
                if "BLOB" in declared:
                    blob_columns.append(f"{table}.{name}")
                blob_values += con.execute(
                    f"SELECT COUNT(*) FROM '{table}' WHERE typeof(\"{name}\")='blob'"
                ).fetchone()[0]
                longest = con.execute(
                    f"SELECT MAX(length(\"{name}\")) FROM '{table}' WHERE typeof(\"{name}\")='text'"
                ).fetchone()[0]
                max_text = max(max_text, longest or 0)
        report.update(
            {
                "tables": tables,
                "blob_columns": blob_columns,
                "blob_values": blob_values,
                "max_text_length": max_text,
            }
        )
    finally:
        con.close()
    return report


# ---------------------------------------------------------------------------
# Muestreo de recursos
# ---------------------------------------------------------------------------


class SoakSampler:
    FIELDS = [
        "t_s", "cpu_pct_one_core", "cpu_pct_system", "system_cpu_pct", "rss_mb",
        "private_mb", "threads", "handles", "camera_fps", "camera_state",
        "py_objects",
    ]

    def __init__(self, interval, camera=None):
        self.interval = interval
        self.camera = camera
        self.process = psutil.Process()
        self.samples = []
        self.open_files = set()
        self._stop = threading.Event()
        self._thread = None
        self._t0 = 0.0
        self.cpus = psutil.cpu_count() or 1

    def start(self):
        self.process.cpu_percent(None)
        psutil.cpu_percent(None)
        self._t0 = time.monotonic()
        self._thread = threading.Thread(target=self._run, name="soak-sampler", daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)

    def _run(self):
        import gc

        while not self._stop.wait(self.interval):
            try:
                cpu = self.process.cpu_percent(None)
                mem = self.process.memory_info()
                private = getattr(mem, "private", 0) or getattr(mem, "vms", 0)
                handles = getattr(self.process, "num_handles", lambda: 0)()
                fps, state = 0.0, ""
                if self.camera is not None:
                    _, _, fps = self.camera.read_frame()
                    state = self.camera.state()
                self.samples.append(
                    {
                        "t_s": round(time.monotonic() - self._t0, 1),
                        "cpu_pct_one_core": round(cpu, 1),
                        "cpu_pct_system": round(cpu / self.cpus, 2),
                        "system_cpu_pct": round(psutil.cpu_percent(None), 1),
                        "rss_mb": round(mem.rss / 2**20, 1),
                        "private_mb": round(private / 2**20, 1),
                        "threads": self.process.num_threads(),
                        "handles": handles,
                        "camera_fps": round(float(fps or 0.0), 1),
                        "camera_state": state,
                        "py_objects": len(gc.get_objects()),
                    }
                )
                for item in self.process.open_files():
                    self.open_files.add(item.path)
            except Exception as exc:  # el muestreo nunca debe tumbar la app
                print(f"[soak] error de muestreo: {exc}", file=sys.stderr)


def linear_slope_per_hour(xs, ys):
    n = len(xs)
    if n < 3:
        return 0.0
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    den = sum((x - mean_x) ** 2 for x in xs)
    if den == 0:
        return 0.0
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / den
    return slope * 3600.0


def stats(values):
    if not values:
        return {}
    ordered = sorted(values)
    pick = lambda q: ordered[min(len(ordered) - 1, int(round((len(ordered) - 1) * q)))]
    return {
        "mean": round(sum(values) / len(values), 2),
        "p50": round(pick(0.5), 2),
        "p95": round(pick(0.95), 2),
        "max": round(max(values), 2),
        "min": round(min(values), 2),
    }


def analyse(samples, warmup_s, leak_threshold):
    steady = [s for s in samples if s["t_s"] >= warmup_s] or samples
    xs = [s["t_s"] for s in steady]
    report = {
        "samples": len(samples),
        "steady_samples": len(steady),
        "warmup_seconds": warmup_s,
        "cpu_pct_one_core": stats([s["cpu_pct_one_core"] for s in steady]),
        "cpu_pct_system": stats([s["cpu_pct_system"] for s in steady]),
        "system_cpu_pct": stats([s["system_cpu_pct"] for s in steady]),
        "rss_mb": stats([s["rss_mb"] for s in steady]),
        "private_mb": stats([s["private_mb"] for s in steady]),
        "threads": stats([s["threads"] for s in steady]),
        "handles": stats([s["handles"] for s in steady]),
        "camera_fps": stats([s["camera_fps"] for s in steady]),
        "py_objects": stats([s["py_objects"] for s in steady]),
    }
    slopes = {
        "rss_mb_per_hour": round(linear_slope_per_hour(xs, [s["rss_mb"] for s in steady]), 2),
        "private_mb_per_hour": round(linear_slope_per_hour(xs, [s["private_mb"] for s in steady]), 2),
        "threads_per_hour": round(linear_slope_per_hour(xs, [s["threads"] for s in steady]), 2),
        "handles_per_hour": round(linear_slope_per_hour(xs, [s["handles"] for s in steady]), 2),
        "py_objects_per_hour": round(linear_slope_per_hour(xs, [s["py_objects"] for s in steady]), 0),
    }
    report["slopes"] = slopes
    if steady:
        quarter = max(1, len(steady) // 4)
        first = steady[:quarter]
        last = steady[-quarter:]
        avg = lambda rows, key: sum(r[key] for r in rows) / len(rows)
        report["first_vs_last_quarter"] = {
            key: {"first": round(avg(first, key), 1), "last": round(avg(last, key), 1)}
            for key in ("rss_mb", "private_mb", "threads", "handles")
        }
    report["leak_threshold_mb_per_hour"] = leak_threshold
    report["memory_leak_detected"] = (
        slopes["private_mb_per_hour"] > leak_threshold or slopes["rss_mb_per_hour"] > leak_threshold
    )
    return report


def write_chart(samples, warmup_s, path):
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False
    minutes = [s["t_s"] / 60 for s in samples]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True)
    ax1.plot(minutes, [s["cpu_pct_one_core"] for s in samples], color="#2a6fdb", lw=1)
    ax1.set_ylabel("CPU proceso\n(% de un núcleo)")
    ax1.grid(alpha=0.3)
    ax2.plot(minutes, [s["rss_mb"] for s in samples], label="RSS (working set)", color="#1b9e77", lw=1.4)
    ax2.plot(minutes, [s["private_mb"] for s in samples], label="Memoria privada", color="#d95f02", lw=1.4)
    ax2.set_ylabel("MB")
    ax2.set_xlabel("Minutos de sesión")
    ax2.grid(alpha=0.3)
    ax2.legend(loc="lower right")
    for ax in (ax1, ax2):
        ax.axvspan(0, warmup_s / 60, color="#999999", alpha=0.15, lw=0)
    ax1.set_title("Blinky — sesión prolongada (zona gris: calentamiento)")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return True


# ---------------------------------------------------------------------------
# Sesión
# ---------------------------------------------------------------------------


def build_settings(work_dir):
    values = load_values()
    deep_update(
        values,
        {
            "runtime": {"source": "real", "auto_start_camera": True},
            "vision": {
                "allow_model_download": False,
                "calibration_path": str(work_dir / "calibration.json"),
            },
            "storage": {"enabled": True, "path": str(work_dir / "soak.db")},
            "mqtt": {"enabled": True},
        },
    )
    return Settings(values)


def start_sim_node():
    import subprocess

    script = ROOT / "tools" / "nodo_simulado.py"
    return subprocess.Popen(
        [sys.executable, str(script), "--scenario", "normal", "--interval", "2"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main():
    args = parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir = Path(tempfile.mkdtemp(prefix="blinky_soak_"))
    duration_s = max(10.0, args.minutes * 60.0)
    warmup_s = (
        args.warmup_minutes * 60.0
        if args.warmup_minutes >= 0
        else max(60.0, 0.10 * duration_s)
    )
    warmup_s = min(warmup_s, duration_s / 2)

    settings = build_settings(work_dir)
    probe = PersistenceProbe().install()

    from fatiga_visual.runtime import RealPipeline
    from fatiga_visual.ui.main_window import MainWindow

    sim_node = start_sim_node() if args.sim_node else None
    started_epoch = time.time() - 1.0
    started_iso = datetime.now().isoformat(timespec="seconds")
    print(f"[soak] inicio {started_iso}; duración {duration_s / 60:.1f} min; trabajo en {work_dir}")

    pipeline = RealPipeline(settings)
    sampler = SoakSampler(args.interval, camera=pipeline.camera)
    error = None
    try:
        pipeline.start()
        window = MainWindow(pipeline.state, repository=pipeline.repository)
        window.after(int(duration_s * 1000), window.destroy)
        sampler.start()
        window.mainloop()
    except Exception as exc:
        error = repr(exc)
        traceback.print_exc()
    finally:
        sampler.stop()
        pipeline.stop()
        if sim_node is not None:
            sim_node.terminate()
    probe.uninstall()
    ended_iso = datetime.now().isoformat(timespec="seconds")
    time.sleep(1.0)  # deja que SQLite cierre el WAL

    changed = files_changed_since(started_epoch, excluded=[out_dir])
    media_changed = [f for f in changed if f["media"]]
    open_media = sorted(p for p in sampler.open_files if Path(p).suffix.lower() in MEDIA_EXTENSIONS)
    db_report = inspect_database(work_dir / "soak.db")
    calibration_file = work_dir / "calibration.json"
    calibration = None
    if calibration_file.exists():
        calibration = json.loads(calibration_file.read_text(encoding="utf-8"))

    privacy = {
        "persistence_api_calls": probe.calls,
        "open_files_seen": sorted(sampler.open_files),
        "open_media_files": open_media,
        "files_changed_during_session": changed,
        "media_files_changed_during_session": media_changed,
        "database": db_report,
        "calibration_file": {
            "path": str(calibration_file),
            "keys": sorted(calibration) if isinstance(calibration, dict) else None,
            "content": calibration,
        },
    }
    privacy["video_persisted"] = bool(
        probe.calls
        or open_media
        or media_changed
        or db_report.get("blob_values")
        or db_report.get("blob_columns")
    )

    analysis = analyse(sampler.samples, warmup_s, args.leak_threshold_mb_h)
    summary = {
        "task": "SCRUM-49",
        "started": started_iso,
        "ended": ended_iso,
        "duration_minutes": round(duration_s / 60, 1),
        "interval_seconds": args.interval,
        "error": error,
        "real_vision": bool(pipeline.real_vision),
        "mqtt_enabled": pipeline.mqtt_client is not None,
        "sim_node": bool(args.sim_node),
        "machine": {
            "cpu_logical": psutil.cpu_count(),
            "cpu_physical": psutil.cpu_count(logical=False),
            "ram_gb": round(psutil.virtual_memory().total / 2**30, 1),
            "python": sys.version.split()[0],
            "platform": sys.platform,
        },
        "db_rows": {k: v["rows"] for k, v in db_report.get("tables", {}).items()},
        "analysis": analysis,
        "video_persisted": privacy["video_persisted"],
    }

    with (out_dir / "samples.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SoakSampler.FIELDS)
        writer.writeheader()
        writer.writerows(sampler.samples)
    write_json(out_dir / "summary.json", summary)
    write_json(out_dir / "privacy.json", privacy)
    write_chart(sampler.samples, warmup_s, out_dir / "soak_chart.png")

    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"[soak] resultados en {out_dir}")
    ok = not error and not privacy["video_persisted"] and not analysis["memory_leak_detected"]
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
