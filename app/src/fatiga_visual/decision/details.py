"""Detalle de cada recomendación: qué significa, qué hacer y rangos sanos.

Qué va aquí:
- `recommendation_detail(id, settings)`: texto ampliado que la UI muestra al
  hacer clic en una recomendación (pestaña Recomendaciones).
- `EYE_TIPS`: consejos fijos de cuidado visual que no dependen de una alerta.

Los rangos se leen de settings.yaml (sección `thresholds:` y `exposure:`), así
el detalle siempre coincide con lo que evalúa el motor.
"""

from fatiga_visual.core.config import DEFAULTS


def _thresholds(settings):
    if settings is None:
        return dict(DEFAULTS["thresholds"])
    return settings.section("thresholds")


def _break_seconds(settings):
    if settings is None:
        return int(DEFAULTS["exposure"]["break_min_seconds"])
    return int(float(settings.get("exposure.break_min_seconds", 20)))


def _num(value):
    value = float(value)
    return f"{value:.0f}" if value == int(value) else f"{value:g}"


# Consejos generales (id, título, resumen corto para la tarjeta).
EYE_TIPS = (
    ("tip-distance", "Distancia y altura de la pantalla", "50-70 cm y el borde superior a la altura de los ojos."),
    ("tip-brightness", "Brillo y tamaño del texto", "Iguala el brillo al del entorno y agranda la letra."),
    ("tip-blink", "Parpadeo consciente", "Parpadea completo y despacio varias veces seguidas."),
    ("tip-exercises", "Ejercicios de enfoque", "Alterna la vista entre un punto cercano y uno lejano."),
)


# Acción corta (una línea) para las filas de la pestaña Recomendaciones.
SHORT_ACTIONS = {
    "light-low": "Enciende una lámpara o abre una cortina.",
    "light-high": "Cierra una cortina o baja el brillo de la pantalla.",
    "temperature-low": "Cierra ventanas o abrígate.",
    "temperature-high": "Ventila la habitación o baja la calefacción.",
    "humidity-low": "Toma agua y aleja el flujo del aire acondicionado.",
    "humidity-high": "Ventila el espacio.",
    "eye-hydration": "Toma agua y parpadea despacio 10 veces.",
    "long-break": "Levántate y camina 10 a 15 minutos.",
    "break-20": "Mira a 6 metros durante 20 segundos.",
    "blink-low": "Parpadea despacio 10 veces y mira a lo lejos.",
    "eye-closure": "Detén la tarea y descansa la vista.",
    "blink-light": "Corrige la luz y mira a lo lejos 20 segundos.",
}


def short_action(rec_id):
    return SHORT_ACTIONS.get(rec_id or "", "")


def ambient_ranges(settings=None):
    """Rangos sanos por métrica para mostrar cuando no hay alerta."""
    t = _thresholds(settings)
    return {
        "light": f"{_num(t['lux_min'])}-{_num(t['lux_max'])} lux",
        "temperature": f"{_num(t['temperature_min'])}-{_num(t['temperature_max'])} °C",
        "humidity": f"{_num(t['humidity_min'])}-{_num(t['humidity_max'])} %",
    }


def recommendation_detail(rec_id, settings=None):
    """Devuelve dict(title, about, steps, ranges) para un id de recomendación."""
    t = _thresholds(settings)
    break_seconds = _break_seconds(settings)
    rec_id = rec_id or ""

    if rec_id == "break-20":
        return {
            "title": "Regla 20-20-20",
            "about": (
                f"Cada {_num(t['continuous_minutes'])} minutos frente a la pantalla los músculos "
                "que enfocan de cerca se cansan. Una pausa corta mirando lejos los relaja y "
                "reduce la fatiga visual digital."
            ),
            "steps": [
                "Aparta la vista de la pantalla o aléjate de la cámara.",
                "Mira un objeto a unos 6 metros (20 pies) de distancia.",
                f"Mantente así al menos {break_seconds} segundos: Blinky cuenta el tiempo sin rostro.",
                "Parpadea despacio varias veces antes de volver.",
            ],
            "ranges": [
                ("Pausa cada", f"{_num(t['continuous_minutes'])} min de uso continuo"),
                ("Duración mínima", f"{break_seconds} s sin rostro frente a la cámara"),
                ("Si vuelves antes", "la pausa no cuenta y Blinky te lo avisa"),
            ],
        }
    if rec_id in ("blink-low", "blink-light"):
        steps = [
            "Parpadea de forma completa y lenta 10 veces seguidas.",
            "Cierra los ojos 2-3 segundos y respira profundo.",
            "Mira a lo lejos 20 segundos para relajar el enfoque.",
        ]
        if rec_id == "blink-light":
            steps.insert(0, "Corrige la iluminación: enciende una lámpara o cierra una cortina según el caso.")
        return {
            "title": "Frecuencia de parpadeo baja",
            "about": (
                "Frente a la pantalla parpadeamos hasta un 60 % menos. Con menos parpadeos la "
                "lágrima se evapora y aparecen ardor, ojo seco y visión borrosa."
            ),
            "steps": steps,
            "ranges": [
                ("Normal frente a pantalla", f"{_num(t['blink_rate_low'])} o más parpadeos por minuto"),
                ("Alerta", f"menos de {_num(t['blink_rate_low'])}/min durante {_num(t['blink_low_window_seconds'])} s"),
                ("Iluminación adecuada", f"{_num(t['lux_min'])} a {_num(t['lux_max'])} lux"),
            ],
        }
    if rec_id == "eye-closure":
        return {
            "title": "Cierres oculares prolongados",
            "about": (
                "Cerrar los ojos mucho tiempo o muchas veces seguidas (PERCLOS alto) es una señal "
                "de cansancio o somnolencia. Conviene parar antes de seguir trabajando."
            ),
            "steps": [
                "Detén la tarea y levántate un momento.",
                "Mira un punto lejano 20 segundos y parpadea de forma consciente.",
                "Si persiste, toma un descanso largo o duerme lo necesario.",
            ],
            "ranges": [
                ("PERCLOS normal", f"menos del {_num(float(t['perclos_high']) * 100)} % del tiempo con ojos cerrados"),
                ("Cierres largos", f"menos de {_num(t['long_closures_per_minute'])} por minuto (más de 1,5 s cada uno)"),
            ],
        }
    if rec_id.startswith("light"):
        return {
            "title": "Iluminación del espacio",
            "about": (
                "Con poca luz el ojo se esfuerza para enfocar; con demasiada aparecen reflejos y "
                "deslumbramiento sobre la pantalla."
            ),
            "steps": [
                "Si hay poca luz: enciende una lámpara de escritorio o abre la cortina.",
                "Si hay demasiada: cierra la cortina, evita la luz directa sobre la pantalla.",
                "Ajusta el brillo de la pantalla al de la habitación.",
            ],
            "ranges": [
                ("Adecuada", f"{_num(t['lux_min'])} a {_num(t['lux_max'])} lux"),
                ("Baja", f"menos de {_num(t['lux_min'])} lux"),
                ("Alta", f"más de {_num(t['lux_max'])} lux"),
            ],
        }
    if rec_id.startswith("temperature"):
        return {
            "title": "Temperatura del espacio",
            "about": (
                "Un ambiente caliente reseca el aire y los ojos; uno frío genera tensión e "
                "incomodidad al trabajar."
            ),
            "steps": [
                "Si hace calor: ventila o baja la calefacción.",
                "Si hace frío: cierra ventanas o abrígate.",
                "Evita que el aire del ventilador o del aire acondicionado te dé en la cara.",
            ],
            "ranges": [
                ("Confort", f"{_num(t['temperature_min'])} a {_num(t['temperature_max'])} °C"),
                ("Baja", f"menos de {_num(t['temperature_min'])} °C"),
                ("Alta", f"más de {_num(t['temperature_max'])} °C"),
            ],
        }
    if rec_id.startswith("humidity"):
        return {
            "title": "Humedad del aire",
            "about": (
                "El aire seco evapora la lágrima y empeora el ojo seco; el aire muy húmedo "
                "resulta pesado y favorece el moho."
            ),
            "steps": [
                "Si está seco: toma agua, ventila y aleja el flujo del aire acondicionado.",
                "Si está húmedo: ventila la habitación.",
            ],
            "ranges": [
                ("Adecuada", f"{_num(t['humidity_min'])} a {_num(t['humidity_max'])} %"),
                ("Seca", f"menos de {_num(t['humidity_min'])} %"),
                ("Húmeda", f"más de {_num(t['humidity_max'])} %"),
            ],
        }
    if rec_id == "eye-hydration":
        return {
            "title": "Hidratación y lubricación ocular",
            "about": (
                "Beber agua y parpadear de forma consciente mantiene la película lagrimal y "
                "previene el ojo seco en sesiones largas."
            ),
            "steps": [
                "Toma un vaso de agua.",
                "Parpadea despacio 10 veces, apretando suave al cerrar.",
                "Si usas lágrimas artificiales recomendadas por tu médico, aplícalas ahora.",
            ],
            "ranges": [("Recordatorio", f"cada {_num(t['hydration_minutes'])} min de sesión")],
        }
    if rec_id == "long-break":
        return {
            "title": "Descanso largo",
            "about": (
                "Las pausas cortas no bastan en jornadas largas: cada cierto tiempo conviene "
                "alejarse de la pantalla varios minutos."
            ),
            "steps": [
                "Levántate y camina 10 a 15 minutos.",
                "Mira por la ventana o a espacios abiertos.",
                "Estira cuello y hombros antes de volver.",
            ],
            "ranges": [("Recordatorio", f"cada {_num(t['long_break_minutes'])} min de sesión")],
        }
    if rec_id == "tip-distance":
        return {
            "title": "Distancia y altura de la pantalla",
            "about": "Una pantalla muy cerca o muy alta obliga a enfocar y a abrir más los ojos.",
            "steps": [
                "Coloca la pantalla a un brazo de distancia (50-70 cm).",
                "El borde superior debe quedar a la altura de los ojos o un poco por debajo.",
                "Inclina la pantalla 10-20° hacia atrás y evita reflejos de ventanas.",
            ],
            "ranges": [("Distancia", "50 a 70 cm"), ("Altura", "centro 10-15 cm bajo los ojos")],
        }
    if rec_id == "tip-brightness":
        return {
            "title": "Brillo y tamaño del texto",
            "about": "El contraste fuerte entre pantalla y habitación cansa la vista.",
            "steps": [
                "Ajusta el brillo de la pantalla al de la habitación.",
                "Activa el filtro de luz nocturna al final del día.",
                "Aumenta el tamaño de letra si tienes que acercarte para leer.",
            ],
            "ranges": [("Luz ambiente", f"{_num(t['lux_min'])} a {_num(t['lux_max'])} lux")],
        }
    if rec_id == "tip-blink":
        return {
            "title": "Parpadeo consciente",
            "about": "Concentrados en la pantalla hacemos parpadeos incompletos que no lubrican bien el ojo.",
            "steps": [
                "Cierra los ojos por completo, aprieta suave 2 segundos y ábrelos.",
                "Repite 10 veces, varias veces al día.",
            ],
            "ranges": [("Parpadeo sano", f"{_num(t['blink_rate_low'])} o más por minuto")],
        }
    if rec_id == "tip-exercises":
        return {
            "title": "Ejercicios de enfoque",
            "about": "Cambiar el enfoque de cerca a lejos relaja el músculo ciliar.",
            "steps": [
                "Mira la punta de tu dedo a 30 cm durante 10 segundos.",
                "Mira un objeto lejano durante 10 segundos.",
                "Repite 10 veces. Termina con 20 segundos de ojos cerrados (palmeo).",
            ],
            "ranges": [("Frecuencia", "2 o 3 veces al día")],
        }
    return None
