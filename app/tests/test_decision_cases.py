import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fatiga_visual.core.config import Settings
from fatiga_visual.core.events import EventBus
from fatiga_visual.core.models import (
    AmbientReading,
    BlinkMetrics,
    ExposureMetrics,
    RecommendationResolved,
)
from fatiga_visual.decision.engine import DecisionEngine
from fatiga_visual.decision import rules


THRESHOLDS = dict(Settings({}).section("thresholds"))
T0 = datetime(2026, 1, 1, 8, 0, 0)


def blink(rate=18, confidence=1.0, elapsed=60, perclos=0.0, long_closures=0, blinks=10):
    return BlinkMetrics(
        timestamp=T0,
        blinks=blinks,
        blink_rate=rate,
        elapsed_seconds=elapsed,
        confidence=confidence,
        perclos=perclos,
        long_closures=long_closures,
    )


def exposure(minutes, breaks=0):
    return ExposureMetrics(
        timestamp=T0,
        session_seconds=int(minutes * 60),
        continuous_seconds=int(minutes * 60),
        breaks_taken=breaks,
    )


def ambient(lux=420, temperature=23.4, humidity=48, connected=True):
    return AmbientReading(
        timestamp=T0,
        lux=lux,
        temperature_c=temperature,
        humidity=humidity,
        connected=connected,
    )


def ids(results):
    return [r.id for r in results]


class DecisionEngineCases(unittest.TestCase):
    """20 casos de motor de decisión (C1-C20) con salida esperada."""

    def setUp(self):
        self.settings = Settings({"thresholds": dict(THRESHOLDS)})
        self.bus = EventBus()

    # --- Parpadeo bajo sostenido (C1-C6) ---
    def test_c1_low_blink_sustained_triggers_after_window(self):
        # C1: tasa baja sostenida con muestras suficientes => dispara blink-low
        rule = rules.SustainedLowBlinkRate()
        r1 = rule(blink(rate=9), exposure(5), ambient(), THRESHOLDS, now=T0)
        r2 = rule(blink(rate=9), exposure(5), ambient(), THRESHOLDS, now=T0 + timedelta(seconds=30))
        r3 = rule(blink(rate=9), exposure(5), ambient(), THRESHOLDS, now=T0 + timedelta(seconds=60))
        self.assertIsNone(r1)
        self.assertIsNone(r2)
        self.assertIsNotNone(r3)
        self.assertEqual(r3.id, "blink-low")

    def test_c2_normal_blink_rate_no_alert(self):
        # C2: tasa normal => no dispara
        rule = rules.SustainedLowBlinkRate()
        for sec in (0, 30, 60, 90):
            self.assertIsNone(rule(blink(rate=18), exposure(5), ambient(), THRESHOLDS, now=T0 + timedelta(seconds=sec)))

    def test_c3_low_blink_during_warmup_ignored(self):
        # C3: warmup insuficiente (<30s) => no dispara aunque tasa baja
        rule = rules.SustainedLowBlinkRate()
        for sec in (0, 30, 60):
            self.assertIsNone(rule(blink(rate=9, elapsed=10), exposure(5), ambient(), THRESHOLDS, now=T0 + timedelta(seconds=sec)))

    def test_c4_low_blink_low_confidence_ignored(self):
        # C4: confianza baja => no dispara
        rule = rules.SustainedLowBlinkRate()
        for sec in (0, 30, 60):
            self.assertIsNone(rule(blink(rate=9, confidence=0.1), exposure(5), ambient(), THRESHOLDS, now=T0 + timedelta(seconds=sec)))

    def test_c5_low_blink_recovers_resets_window(self):
        # C5: recupera a normal => resetea, no dispara
        rule = rules.SustainedLowBlinkRate()
        self.assertIsNone(rule(blink(rate=9), exposure(5), ambient(), THRESHOLDS, now=T0))
        self.assertIsNone(rule(blink(rate=18), exposure(5), ambient(), THRESHOLDS, now=T0 + timedelta(seconds=30)))
        self.assertEqual(rule.window.samples, 0)
        self.assertIsNone(rule(blink(rate=9), exposure(5), ambient(), THRESHOLDS, now=T0 + timedelta(seconds=60)))

    def test_c6_low_blink_large_gap_resets_window(self):
        # C6: gap > 45s reinicia ventana => no dispara en el tercer muestreo
        rule = rules.SustainedLowBlinkRate()
        self.assertIsNone(rule(blink(rate=9), exposure(5), ambient(), THRESHOLDS, now=T0))
        self.assertIsNone(rule(blink(rate=9), exposure(5), ambient(), THRESHOLDS, now=T0 + timedelta(seconds=30)))
        # gap de 90s (>45) reinicia
        self.assertIsNone(rule(blink(rate=9), exposure(5), ambient(), THRESHOLDS, now=T0 + timedelta(seconds=120)))
        self.assertEqual(rule.window.samples, 1)

    # --- Regla 20-20-20 (C7-C9) ---
    def test_c7_break_rule_triggers_at_20_minutes(self):
        # C7: 20 min continuos => dispara break-20 con instrucciones
        rule = rules.TwentyTwentyTwenty()
        self.assertIsNone(rule(None, exposure(19), None, THRESHOLDS))
        rec = rule(None, exposure(20), None, THRESHOLDS)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.id, "break-20")
        self.assertIn("20", rec.message)

    def test_c8_break_rule_does_not_repeat_without_break(self):
        # C8: sin pausa válida no repite
        rule = rules.TwentyTwentyTwenty()
        self.assertIsNotNone(rule(None, exposure(20), None, THRESHOLDS))
        self.assertIsNone(rule(None, exposure(25), None, THRESHOLDS))
        self.assertIsNone(rule(None, exposure(40), None, THRESHOLDS))

    def test_c9_break_rule_rearms_after_valid_break(self):
        # C9: tras pausa válida (breaks_taken sube) se rearma
        rule = rules.TwentyTwentyTwenty()
        self.assertIsNotNone(rule(None, exposure(20, breaks=0), None, THRESHOLDS))
        self.assertIsNone(rule(None, exposure(25, breaks=0), None, THRESHOLDS))
        # pausa válida: breaks_taken incrementa y continuo reinicia
        after = ExposureMetrics(timestamp=T0, session_seconds=1500, continuous_seconds=0, breaks_taken=1)
        self.assertIsNone(rule(None, after, None, THRESHOLDS))
        again = rule(None, exposure(20, breaks=1), None, THRESHOLDS)
        self.assertIsNotNone(again)
        self.assertEqual(again.id, "break-20")

    # --- Ambiente (C10-C15) ---
    def test_c10_low_light_triggers(self):
        # C10: lux bajo (<300) => light-low
        rec = rules.ambient_light(blink(18), exposure(5), ambient(lux=120), THRESHOLDS)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.id, "light-low")

    def test_c11_high_light_triggers(self):
        # C11: lux alto (>1000) => light-high
        rec = rules.ambient_light(blink(18), exposure(5), ambient(lux=1400), THRESHOLDS)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.id, "light-high")

    def test_c12_high_temperature_triggers(self):
        # C12: temperatura alta (>26) => temperature-high
        rec = rules.ambient_temperature(blink(18), exposure(5), ambient(temperature=29), THRESHOLDS)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.id, "temperature-high")

    def test_c13_low_humidity_triggers(self):
        # C13: humedad baja (<30) => humidity-low
        rec = rules.ambient_humidity(blink(18), exposure(5), ambient(humidity=20), THRESHOLDS)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.id, "humidity-low")

    def test_c14_ambient_disconnected_ignored(self):
        # C14: nodo desconectado => ninguna regla ambiental dispara
        stale = ambient(lux=120, temperature=29, humidity=20, connected=False)
        self.assertIsNone(rules.ambient_light(blink(8), exposure(5), stale, THRESHOLDS))
        self.assertIsNone(rules.ambient_temperature(blink(8), exposure(5), stale, THRESHOLDS))
        self.assertIsNone(rules.ambient_humidity(blink(8), exposure(5), stale, THRESHOLDS))
        self.assertIsNone(rules.combined_blink_light(blink(8), exposure(5), stale, THRESHOLDS))

    def test_c15_ambient_none_ignored(self):
        # C15: sin lectura ambiental => ninguna regla ambiental dispara
        self.assertIsNone(rules.ambient_light(blink(8), exposure(5), None, THRESHOLDS))
        self.assertIsNone(rules.ambient_temperature(blink(8), exposure(5), None, THRESHOLDS))
        self.assertIsNone(rules.ambient_humidity(blink(8), exposure(5), None, THRESHOLDS))
        self.assertIsNone(rules.combined_blink_light(blink(8), exposure(5), None, THRESHOLDS))

    # --- Combinada blink+luz (C16-C17) ---
    def test_c16_combined_blink_low_and_low_light(self):
        # C16: parpadeo bajo + luz baja => blink-light
        rec = rules.combined_blink_light(blink(rate=8), exposure(5), ambient(lux=120), THRESHOLDS)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.id, "blink-light")
        self.assertEqual(rec.severity, "high")

    def test_c17_combined_not_triggered_when_one_condition_missing(self):
        # C17: falta una condición => no dispara
        self.assertIsNone(rules.combined_blink_light(blink(rate=18), exposure(5), ambient(lux=120), THRESHOLDS))
        self.assertIsNone(rules.combined_blink_light(blink(rate=8), exposure(5), ambient(lux=500), THRESHOLDS))

    # --- PERCLOS / cierre prolongado (C18-C19) ---
    def test_c18_prolonged_eye_closure_perclos_high_enough_observation(self):
        # C18: PERCLOS alto con observación suficiente => dispara eye-closure
        # (espec: el ID real es 'eye-closure')
        rec = rules.prolonged_eye_closure(
            blink(rate=18, perclos=0.2, long_closures=0, elapsed=60),
            exposure(5), ambient(), THRESHOLDS,
        )
        self.assertIsNotNone(rec)
        self.assertEqual(rec.id, "eye-closure")

    def test_c19_perclos_high_but_insufficient_observation_ignored(self):
        # C19: PERCLOS alto pero ventana de observación insuficiente => no dispara
        rec = rules.prolonged_eye_closure(
            blink(rate=18, perclos=0.2, long_closures=0, elapsed=30),
            exposure(5), ambient(), THRESHOLDS,
        )
        self.assertIsNone(rec)

    # --- Integración motor (C20) ---
    def test_c20_engine_emits_and_resolves_in_insertion_order(self):
        # C20: integración - emite recomendaciones, respeta cooldown 0, y resuelve
        # tras 2 evaluaciones sin condición. La resolución sigue orden de inserción
        # en _active (espec: ['blink-light','light-low','blink-low']).
        settings = Settings({"thresholds": {**THRESHOLDS, "cooldown_seconds": 0}})
        bus = EventBus()
        emitted = []
        resolved = []
        bus.subscribe("decision.recommendation", emitted.append)
        bus.subscribe("decision.recommendation.resolved", resolved.append)
        engine = DecisionEngine(settings, bus, cooldown_seconds=0)

        # Condición combinada: blink bajo sostenido + luz baja + exposición larga
        # Precalentamos blink-low con la ventana sostenida via engine
        low_blink = blink(rate=8, elapsed=120)
        bad_light = ambient(lux=120)
        long_exp = exposure(25)

        # Alimentar suficientes muestras para que blink-low sostenido dispare
        t = T0
        for i in range(5):
            engine.evaluate(low_blink, long_exp, bad_light, now=t + timedelta(seconds=i * 30))
        emitted_ids = ids(emitted)
        # Deben haberse emitido blink-light, blink-low, break-20, light-low (según reglas/orden)
        self.assertIn("blink-light", emitted_ids)
        self.assertIn("light-low", emitted_ids)
        self.assertIn("break-20", emitted_ids)

        # Ahora condiciones normales: resolver tras 2 misses
        normal_blink = blink(rate=18, elapsed=300)
        good_ambient = ambient(lux=500)
        short_exp = exposure(5)
        t2 = t + timedelta(seconds=300)
        engine.evaluate(normal_blink, short_exp, good_ambient, now=t2)
        engine.evaluate(normal_blink, short_exp, good_ambient, now=t2 + timedelta(seconds=1))

        resolved_ids = [r.id for r in resolved]
        # Deben resolverse las que estaban activas
        self.assertIn("blink-light", resolved_ids)
        self.assertIn("light-low", resolved_ids)
        self.assertIn("break-20", resolved_ids)
        # Orden de resolución por inserción en _active (espec D2): blink-light antes que light-low
        self.assertLess(resolved_ids.index("blink-light"), resolved_ids.index("light-low"))


if __name__ == "__main__":
    unittest.main()
