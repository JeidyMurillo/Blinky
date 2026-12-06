"""Mide CPU/RAM de la aplicación completa (Tk + cámara + MediaPipe + MQTT).

Ejemplo:

    python tools/perf_app.py --seconds 15 --json perf_app.json

Abre la ventana con la configuración real de `settings.yaml`, enciende la
cámara automáticamente y la cierra al terminar. No guarda vídeo ni modifica la
base de datos. Los valores del informe son del proceso de Blinky.
"""

import argparse
import json
import sys
import time
from unittest import mock

from perf_common import ResourceSampler, deep_update, load_values, rss_bytes, write_json

from fatiga_visual.core.config import Settings
from fatiga_visual.ui.main_window import MainWindow
from fatiga_visual import main as app_main


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=15.0)
    parser.add_argument("--json", dest="json_path", default="")
    return parser.parse_args()


def main():
    args = parse_args()
    values = load_values()
    deep_update(
        values,
        {
            "runtime": {"source": "real", "auto_start_camera": True},
            "vision": {
                "allow_model_download": False,
                "auto_calibrate": False,
                "calibration_path": "",
            },
            "storage": {"enabled": False},
            "mqtt": {"enabled": False},
        },
    )
    settings = Settings(values)

    original_mainloop = MainWindow.mainloop

    def timed_mainloop(window):
        window.after(max(1, int(args.seconds * 1000)), window.destroy)
        return original_mainloop(window)

    sampler = ResourceSampler().start()
    started = time.monotonic()
    with mock.patch.object(app_main, "load_settings", lambda: settings), mock.patch.object(
        MainWindow, "mainloop", timed_mainloop
    ):
        app_main.main([])  # sin argv: main.py ahora parsea argumentos propios
    wall = time.monotonic() - started
    sampler.stop()
    summary = sampler.summary(wall)
    summary.update(
        {
            "scenario": "full-app",
            "settings": "app/config/settings.yaml (cámara automática, sin storage/MQTT)",
            "rss_end_mb": round(rss_bytes() / (1024 * 1024), 1),
            "cpu_count": __import__("os").cpu_count(),
        }
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    if args.json_path:
        write_json(args.json_path, summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
