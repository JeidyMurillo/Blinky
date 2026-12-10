"""Motor que evalúa reglas y emite recomendaciones.

Qué va aquí:
- Ejecutar todas las reglas en orden de prioridad.
- Confirmar la tasa de parpadeo baja durante una ventana entre evaluaciones.
- Evitar repetir la misma alerta antes del cooldown configurado.
- Emitir la regla 20-20-20 una sola vez hasta que haya una pausa válida.
- Publicar "decision.recommendation" en el EventBus.
- Publicar "decision.recommendation.resolved" al desaparecer la condición.

Uso:
    engine = DecisionEngine(settings, bus)
    engine.evaluate(blink_metrics, exposure_metrics, ambient_reading)

Los umbrales (incluido `cooldown_seconds`) se leen de settings.yaml, sección
`thresholds:`. El argumento `cooldown_seconds` solo sirve para inyectar un
valor en pruebas; si se omite, se toma de la configuración.
"""

from datetime import datetime, timedelta

from fatiga_visual.core.config import DEFAULTS
from fatiga_visual.core.models import RecommendationResolved
from fatiga_visual.decision import recommendations, rules


_RESOLUTION_MISSES = 2


def _thresholds(settings):
    return (
        settings.section("thresholds")
        if settings is not None
        else dict(DEFAULTS["thresholds"])
    )


class DecisionEngine:
    def __init__(self, settings, bus=None, cooldown_seconds=None):
        self.settings = settings
        self.bus = bus
        seconds = (
            _thresholds(settings)["cooldown_seconds"]
            if cooldown_seconds is None
            else cooldown_seconds
        )
        self.cooldown = timedelta(seconds=float(seconds))
        self._last_emitted = {}
        self._active = {}
        self._misses = {}
        self._low_blink_rate = rules.SustainedLowBlinkRate()
        self._twenty_twenty = rules.TwentyTwentyTwenty()
        self._hydration = rules.PeriodicReminder("hydration_minutes", recommendations.eye_hydration)
        self._long_session = rules.PeriodicReminder("long_break_minutes", recommendations.long_session_break)

    def _rules(self):
        return (
            rules.combined_blink_light,
            self._low_blink_rate,
            rules.prolonged_eye_closure,
            self._twenty_twenty,
            self._long_session,
            self._hydration,
            rules.ambient_light,
            rules.ambient_temperature,
            rules.ambient_humidity,
        )

    def evaluate(self, blink=None, exposure=None, ambient=None, now=None):
        thresholds = _thresholds(self.settings)
        now = now or datetime.now()
        results = []
        fired = set()
        for rule in self._rules():
            if rule is self._low_blink_rate:
                recommendation = rule(blink, exposure, ambient, thresholds, now=now)
            else:
                recommendation = rule(blink, exposure, ambient, thresholds)
            if recommendation is None:
                continue
            fired.add(recommendation.id)
            self._misses[recommendation.id] = 0
            previous = self._last_emitted.get(recommendation.id)
            if previous is not None and now - previous < self.cooldown:
                continue
            self._last_emitted[recommendation.id] = now
            self._active[recommendation.id] = recommendation
            results.append(recommendation)
            if self.bus is not None:
                self.bus.publish("decision.recommendation", recommendation)
        if self._twenty_twenty.pending:
            # La regla 20-20-20 avisa una sola vez, pero la pausa sigue
            # pendiente: la alerta no se resuelve hasta una pausa válida.
            pending_id = self._twenty_twenty.RECOMMENDATION_ID
            fired.add(pending_id)
            self._misses[pending_id] = 0
        for recommendation_id in list(self._active):
            if recommendation_id in fired:
                continue
            misses = self._misses.get(recommendation_id, 0) + 1
            self._misses[recommendation_id] = misses
            if misses < _RESOLUTION_MISSES:
                continue
            self._active.pop(recommendation_id, None)
            self._misses.pop(recommendation_id, None)
            self._last_emitted.pop(recommendation_id, None)
            if self.bus is not None:
                self.bus.publish(
                    "decision.recommendation.resolved",
                    RecommendationResolved(id=recommendation_id, resolved_at=now),
                )
        return results
