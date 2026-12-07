"""Preferencias que elige el usuario desde la interfaz (SCRUM-61).

Qué va aquí:
- Guardar y leer elecciones de la persona, como la última cámara usada, en un
  JSON local (por defecto app/blinky_prefs.json, ignorado por git).

settings.yaml queda como configuración del proyecto y no se reescribe desde la
app: así no se pierden sus comentarios ni aparece modificado en git cada vez
que alguien cambia de cámara.
"""

import json
from pathlib import Path


def preferences_path(settings):
    value = str(settings.get("preferences.path", "") or "").strip()
    if value:
        return Path(value).expanduser()
    return Path(__file__).resolve().parents[3] / "blinky_prefs.json"


def load_preferences(settings):
    path = preferences_path(settings)
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_preference(settings, key, value):
    """Guarda una preferencia. Devuelve False si no se pudo escribir."""
    path = preferences_path(settings)
    data = load_preferences(settings)
    data[key] = value
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
        tmp.replace(path)
    except OSError:
        return False
    return True


def camera_index(settings):
    """Cámara con la que arrancar: la última elegida o camera.index."""
    saved = load_preferences(settings).get("camera_index")
    if isinstance(saved, int) and not isinstance(saved, bool) and saved >= 0:
        return saved
    try:
        return max(0, int(settings.get("camera.index", 0)))
    except (TypeError, ValueError):
        return 0


def save_camera_index(settings, index):
    return save_preference(settings, "camera_index", int(index))
