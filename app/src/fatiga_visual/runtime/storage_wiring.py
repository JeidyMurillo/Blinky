"""Cableado de storage al EventBus del runtime.

Un único hilo escribe en SQLite: el pipeline y MQTT solo encolan eventos, así
que ningún productor se bloquea esperando a la base de datos.

Este módulo vive en runtime/ porque forma parte del grafo de ejecución real;
main.py y el pipeline real comparten exactamente el mismo cableado.
"""

import queue
import threading

from fatiga_visual.storage.repository import Repository


def start_storage(settings, bus):
    """Crea el repositorio, suscribe los temas y devuelve (repo, session_id).

    Si `storage.enabled` es falso o no se puede abrir la base, devuelve
    `(None, None)` y el sistema sigue funcionando solo en memoria.
    """
    if not settings.get("storage.enabled", True):
        return None, None
    try:
        path = settings.get("storage.path", "") or None
        repository = Repository(path=path)
        session_id = repository.start_session(source=str(settings.get("runtime.source", "real")))
    except Exception as exc:
        print(f"Aviso: no se pudo abrir la base de datos: {exc}")
        return None, None

    writes = queue.Queue()

    def drain():
        while True:
            handler, payload = writes.get()
            if handler is None:
                return
            try:
                handler(payload)
            except Exception:
                pass

    writer = threading.Thread(target=drain, name="storage-writer", daemon=True)
    writer.start()

    def stop():
        writes.put((None, None))
        writer.join(timeout=5.0)
        repository.end_session(session_id)
        repository.close()

    repository.stop = stop

    def safe(handler):
        return lambda payload: writes.put((handler, payload))

    bus.subscribe(
        "blink.metrics",
        safe(lambda reading: repository.record_blink(reading, session_id)),
    )
    bus.subscribe(
        settings.get("bus.topics.exposure_metrics", "exposure.metrics"),
        safe(lambda reading: repository.record_exposure(reading, session_id)),
    )
    bus.subscribe(
        "ambient.reading",
        safe(lambda reading: repository.record_ambient(reading, session_id)),
    )
    bus.subscribe(
        "decision.recommendation",
        safe(lambda reading: repository.record_recommendation(reading, session_id)),
    )
    return repository, session_id
