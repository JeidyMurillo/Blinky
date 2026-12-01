"""Punto de entrada de Blinky.

Qué va aquí:
- Cargar settings.yaml y elegir la fuente de datos.
- Construir la ventana y delegar el grafo real a runtime/real_pipeline.py.
- Mantener las fuentes sin hardware (ui y simulated) como antes.

Fuentes de datos (`runtime.source` en settings.yaml):
- `ui`: la simulación vive dentro de AppState (comportamiento anterior).
- `simulated`: runtime/simulated.py publica eventos sin hardware.
- `real`: runtime/real_pipeline.py conecta ESP32, cámara, visión, exposición,
  motor de decisión, storage y UI sobre el EventBus. Arranca solo.

Ejecutar:
    cd app/src
    python -m fatiga_visual.main
"""

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fatiga_visual.ambient.ambient_state import AmbientState
from fatiga_visual.core.config import load_settings
from fatiga_visual.core.events import EventBus
from fatiga_visual.runtime import RealPipeline, SimulatedPipeline
from fatiga_visual.runtime.iot import start_mqtt as _start_mqtt
from fatiga_visual.runtime.storage_wiring import start_storage as _start_storage
from fatiga_visual.ui.main_window import MainWindow
from fatiga_visual.ui.state import AppState
from fatiga_visual.vision.camera import CameraStream

SOURCES = ("ui", "simulated", "real")


def _source(settings):
    value = str(settings.get("runtime.source", "real")).lower()
    return value if value in SOURCES else "real"


def _start_runtime(settings, bus, state, ambient_state, camera, mqtt_client):
    """Solo para las fuentes sin hardware; el pipeline real vive en runtime/."""
    simulate_ambient = mqtt_client is None
    runtime = SimulatedPipeline(
        settings,
        bus,
        ambient_state=ambient_state,
        is_running=lambda: state.running,
        simulate_ambient=simulate_ambient,
    )
    runtime.start()
    return runtime


def _run_real(settings):
    """Grafo real completo: el runtime construye y arranca todos los nodos."""
    pipeline = RealPipeline(settings)
    try:
        pipeline.start()
        window = MainWindow(pipeline.state, repository=pipeline.repository)
        window.mainloop()
    finally:
        pipeline.stop()


def _run_without_hardware(settings, source):
    bus = EventBus()
    camera = None
    state = AppState(
        settings,
        bus,
        simulate=(source == "ui"),
        seed_demo=(source == "ui"),
        camera_stream=camera,
    )
    ambient_state = AmbientState(
        stale_after_seconds=int(settings.get("ambient.stale_after_seconds", 15))
    )
    bus.subscribe("ambient.reading", ambient_state.update)

    repository, _ = _start_storage(settings, bus)
    mqtt_client = _start_mqtt(settings, bus)
    if mqtt_client is not None:
        mqtt_client.start()
    runtime = (
        None
        if source == "ui"
        else _start_runtime(settings, bus, state, ambient_state, camera, mqtt_client)
    )

    try:
        window = MainWindow(state, repository=repository)
        window.mainloop()
    finally:
        if runtime is not None:
            runtime.stop()
        if mqtt_client is not None:
            mqtt_client.stop()
        if repository is not None:
            repository.stop()


def main():
    settings = load_settings()
    source = _source(settings)
    if source == "real":
        _run_real(settings)
    else:
        _run_without_hardware(settings, source)


if __name__ == "__main__":
    main()
