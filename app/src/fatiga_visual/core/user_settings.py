"""Ajustes que el usuario cambia desde la pestaña Ajustes.

Qué va aquí:
- La lista de ajustes editables (clave de settings.yaml, rango y texto).
- Leerlos y guardarlos en blinky_prefs.json, bajo "user_settings".
- Aplicarlos sobre Settings al arrancar y cada vez que se guardan.

settings.yaml sigue siendo la configuración base del proyecto y no se
reescribe: lo que elige el usuario se guarda aparte y tiene prioridad.
"""

from dataclasses import dataclass

from fatiga_visual.core.preferences import load_preferences, save_preference

PREFERENCE_KEY = "user_settings"
CHANGED_TOPIC = "settings.changed"


@dataclass(frozen=True)
class UserSetting:
    key: str
    title: str
    help: str
    kind: str = "int"  # "int" o "bool"
    minimum: float = 0
    maximum: float = 0
    step: float = 1
    unit: str = ""


USER_SETTINGS = (
    UserSetting(
        "thresholds.continuous_minutes",
        "Pausa cada",
        "Minutos seguidos frente a la pantalla antes de pedir la pausa 20-20-20.",
        minimum=5,
        maximum=60,
        step=5,
        unit="min",
    ),
    UserSetting(
        "exposure.break_min_seconds",
        "Duración mínima de la pausa",
        "Segundos lejos de la cámara para que la pausa cuente.",
        minimum=10,
        maximum=120,
        step=5,
        unit="s",
    ),
    UserSetting(
        "thresholds.blink_rate_low",
        "Parpadeo bajo",
        "Por debajo de estos parpadeos por minuto, Blinky avisa.",
        minimum=8,
        maximum=20,
        step=1,
        unit="/min",
    ),
    UserSetting(
        "thresholds.lux_min",
        "Luz mínima",
        "Por debajo de estos lux, Blinky sugiere encender más luz.",
        minimum=100,
        maximum=600,
        step=50,
        unit="lux",
    ),
    UserSetting(
        "alerts.snooze_minutes",
        "Posponer alertas",
        "Minutos que se oculta una alerta al pulsar «Posponer».",
        minimum=5,
        maximum=60,
        step=5,
        unit="min",
    ),
    UserSetting(
        "alerts.remind_minutes",
        "Recordar la pausa",
        "Minutos tras «Recordármelo luego» para volver a mostrar la pausa.",
        minimum=1,
        maximum=30,
        step=1,
        unit="min",
    ),
    UserSetting(
        "alerts.sound",
        "Sonido de las alertas",
        "Reproduce un tono con cada notificación y con la pausa.",
        kind="bool",
    ),
)

BY_KEY = {item.key: item for item in USER_SETTINGS}


def clean_value(setting, value):
    """Convierte y limita un valor al rango del ajuste. None si no es válido."""
    if setting.kind == "bool":
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "si", "sí", "on")
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    number = max(setting.minimum, min(setting.maximum, number))
    if setting.step:
        steps = round((number - setting.minimum) / setting.step)
        number = setting.minimum + steps * setting.step
    number = max(setting.minimum, min(setting.maximum, number))
    return int(round(number))


def load_user_settings(settings):
    """Ajustes guardados, ya validados. Ignora claves desconocidas."""
    saved = load_preferences(settings).get(PREFERENCE_KEY)
    if not isinstance(saved, dict):
        return {}
    values = {}
    for key, value in saved.items():
        setting = BY_KEY.get(key)
        if setting is None:
            continue
        cleaned = clean_value(setting, value)
        if cleaned is not None:
            values[key] = cleaned
    return values


def apply_user_settings(settings):
    """Aplica los ajustes guardados sobre Settings. Devuelve lo aplicado.

    Antes guarda en `settings.user_defaults` los valores de settings.yaml,
    para que «Restablecer» pueda volver a ellos sin reiniciar.
    """
    settings.user_defaults = current_values(settings)
    values = load_user_settings(settings)
    if values:
        settings.apply_overrides(values)
    return values


def current_values(settings):
    """Valor vigente de cada ajuste (guardado, YAML o valor por defecto)."""
    values = {}
    for setting in USER_SETTINGS:
        cleaned = clean_value(setting, settings.get(setting.key))
        values[setting.key] = cleaned if cleaned is not None else (
            False if setting.kind == "bool" else int(setting.minimum)
        )
    return values


def save_user_settings(settings, values, bus=None):
    """Valida, guarda y aplica en vivo. Devuelve (ok, valores aplicados)."""
    cleaned = {}
    for key, value in (values or {}).items():
        setting = BY_KEY.get(key)
        if setting is None:
            continue
        result = clean_value(setting, value)
        if result is not None:
            cleaned[key] = result
    stored = load_user_settings(settings)
    stored.update(cleaned)
    ok = save_preference(settings, PREFERENCE_KEY, stored)
    settings.apply_overrides(cleaned)
    if bus is not None:
        bus.publish(CHANGED_TOPIC, dict(cleaned))
    return ok, cleaned


def default_values(settings):
    """Valores de settings.yaml, sin lo que eligió el usuario."""
    defaults = getattr(settings, "user_defaults", None)
    return dict(defaults) if isinstance(defaults, dict) else current_values(settings)


def reset_user_settings(settings, bus=None):
    """Vuelve a los valores de settings.yaml (o por defecto)."""
    defaults = default_values(settings)
    ok = save_preference(settings, PREFERENCE_KEY, {})
    settings.apply_overrides(defaults)
    if bus is not None:
        bus.publish(CHANGED_TOPIC, dict(defaults))
    return ok, defaults
