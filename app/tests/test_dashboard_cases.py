import sys
import time
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import customtkinter as ctk

from fatiga_visual.core.config import Settings
from fatiga_visual.core.events import EventBus
from fatiga_visual.core.models import (
    AmbientReading,
    BlinkMetrics,
    BreakEvent,
    ExposureMetrics,
    PresenceEvent,
    Recommendation,
    RecommendationResolved,
    VisionStatus,
)
from fatiga_visual.ui.panels.alerts_panel import AlertsPanel
from fatiga_visual.ui.panels.ambient_panel import AmbientPanel, AmbientStrip
from fatiga_visual.ui.panels.blink_panel import BlinkPanel
from fatiga_visual.ui.state import AppState


def norm(text):
    return (
        str(text)
        .replace("Ó", "O")
        .replace("ó", "o")
        .replace("í", "i")
        .replace("ñ", "n")
        .replace("á", "a")
        .replace("é", "e")
        .replace("ú", "u")
        .replace("Ñ", "N")
    )


def walk_texts(widget):
    out = []
    try:
        children = widget.winfo_children()
    except Exception:
        return out
    for child in children:
        if hasattr(child, "cget"):
            try:
                value = child.cget("text")
            except Exception:
                value = None
            if isinstance(value, str) and value:
                out.append(value)
        out.extend(walk_texts(child))
    return out


def has_text(widget, needle):
    needle_n = norm(needle)
    return any(needle_n in norm(t) for t in walk_texts(widget))


class DashboardCases(unittest.TestCase):
    """20 casos de dashboard/UI: paneles, alertas, sin datos e historial (<1s)."""

    @classmethod
    def setUpClass(cls):
        cls.settings = Settings(
            {
                "storage": {"enabled": False},
                "runtime": {"source": "simulated"},
                "thresholds": {
                    "continuous_minutes": 20,
                    "blink_rate_low": 15,
                    "min_confidence": 0.35,
                    "perclos_min_observation_seconds": 60,
                    "temperature_min": 18,
                    "temperature_max": 26,
                    "humidity_min": 30,
                    "humidity_max": 60,
                    "lux_min": 300,
                    "lux_max": 1000,
                },
            }
        )
        ctk.set_appearance_mode("light")
        try:
            cls.root = ctk.CTk()
            cls.root.withdraw()
        except Exception as exc:
            raise unittest.SkipTest(f"Tk no disponible: {exc}")
        cls.bus = EventBus()
        cls.state = AppState(cls.settings, cls.bus, simulate=False, seed_demo=False)
        cls.ambient_panel = AmbientPanel(cls.root)
        cls.ambient_strip = AmbientStrip(cls.root, settings=cls.settings)
        cls.blink_panel = BlinkPanel(cls.root, on_stats=lambda: None)
        cls.alerts_panel = AlertsPanel(cls.root, cls.state)
        cls.root.update()

    @classmethod
    def tearDownClass(cls):
        try:
            cls.root.destroy()
        except Exception:
            pass

    def measure(self, action):
        start = time.perf_counter()
        action()
        self.root.update()
        return (time.perf_counter() - start) * 1000.0

    def publish(self, topic, payload):
        self.bus.publish(topic, payload)
        self.state.drain_events()

    # D1-D3: panel ambiente
    def test_d1_ambient_panel_connected_values(self):
        # D1: lectura conectada muestra temp/lux/humedad y estado Conectado
        reading = AmbientReading(timestamp=datetime.now(), lux=420.0, temperature_c=23.4, humidity=48.0, connected=True)
        ms = self.measure(lambda: self.ambient_panel.refresh(reading))
        self.assertLess(ms, 1000)
        self.assertEqual(self.ambient_panel.temperature.cget("text"), "23.4")
        self.assertEqual(self.ambient_panel.lux.cget("text"), "420")
        self.assertEqual(self.ambient_panel.humidity.cget("text"), "48")
        self.assertIn("Conect", self.ambient_panel.status.cget("text"))

    def test_d2_ambient_panel_no_data_placeholders(self):
        # D2: sin datos (None) muestra placeholders
        ms = self.measure(lambda: self.ambient_panel.refresh(None))
        self.assertLess(ms, 1000)
        self.assertEqual(self.ambient_panel.temperature.cget("text"), "--")
        self.assertEqual(self.ambient_panel.lux.cget("text"), "--")
        self.assertEqual(self.ambient_panel.humidity.cget("text"), "--")
        self.assertIn("Sin datos", norm(self.ambient_panel.status.cget("text")))

    def test_d3_ambient_panel_disconnected_shows_no_data(self):
        # D3: lectura desconectada muestra placeholders/estado sin datos
        reading = AmbientReading(timestamp=datetime.now(), lux=420.0, temperature_c=23.4, humidity=48.0, connected=False)
        ms = self.measure(lambda: self.ambient_panel.refresh(reading))
        self.assertLess(ms, 1000)
        self.assertEqual(self.ambient_panel.temperature.cget("text"), "--")
        self.assertEqual(self.ambient_panel.status.cget("text"), "Sin datos")

    # D4-D6: franja ambiente
    def test_d4_ambient_strip_optimal_values(self):
        # D4: valores en rango => notas óptimas
        reading = AmbientReading(timestamp=datetime.now(), lux=420.0, temperature_c=23.4, humidity=48.0, connected=True)
        ms = self.measure(lambda: self.ambient_strip.refresh(reading))
        self.assertLess(ms, 1000)
        self.assertEqual(self.ambient_strip.temperature.cget("text"), "23.4")
        self.assertEqual(self.ambient_strip.humidity.cget("text"), "48")
        self.assertEqual(self.ambient_strip.lux.cget("text"), "420")
        self.assertIn("ptima", norm(self.ambient_strip.temperature_note.cget("text")))

    def test_d5_ambient_strip_out_of_range(self):
        # D5: valores fuera de rango => la nota indica si está alto o bajo (SCRUM-62)
        reading = AmbientReading(timestamp=datetime.now(), lux=60.0, temperature_c=31.0, humidity=75.0, connected=True)
        ms = self.measure(lambda: self.ambient_strip.refresh(reading))
        self.assertLess(ms, 1000)
        self.assertEqual(self.ambient_strip.temperature_note.cget("text"), "Alta: ventila o enfría")
        self.assertEqual(self.ambient_strip.humidity_note.cget("text"), "Alta: ventila el espacio")
        self.assertEqual(self.ambient_strip.lux_note.cget("text"), "Baja: aumenta la luz")

    def test_d6_ambient_strip_offline_keeps_last_values(self):
        # D6: offline conserva último valor pero marca Sin señal
        reading = AmbientReading(timestamp=datetime.now(), lux=420.0, temperature_c=23.4, humidity=48.0, connected=False)
        ms = self.measure(lambda: self.ambient_strip.refresh(reading))
        self.assertLess(ms, 1000)
        self.assertEqual(self.ambient_strip.temperature.cget("text"), "23.4")
        self.assertEqual(self.ambient_strip.humidity.cget("text"), "48")
        self.assertEqual(self.ambient_strip.lux.cget("text"), "420")
        self.assertIn("Sin se", norm(self.ambient_strip.temperature_note.cget("text")))

    # D7-D9: estado vía bus (AppState)
    def test_d7_state_updates_on_ambient_reading_event(self):
        # D7: evento ambient.reading actualiza estado
        reading = AmbientReading(timestamp=datetime.now(), lux=555.0, temperature_c=22.0, humidity=40.0, connected=True)
        ms = self.measure(lambda: self.publish("ambient.reading", reading))
        self.assertLess(ms, 1000)
        self.assertEqual(self.state.ambient.lux, 555.0)
        self.assertEqual(self.state.ambient.humidity, 40.0)

    def test_d8_state_offline_status_preserves_last_ambient(self):
        # D8: ambient.status offline conserva última lectura pero marca desconectado
        self.state.update_ambient(AmbientReading(timestamp=datetime.now(), lux=300.0, temperature_c=21.0, humidity=44.0, connected=True))
        ms = self.measure(lambda: self.publish("ambient.status", "offline"))
        self.assertLess(ms, 1000)
        self.assertFalse(self.state.ambient.connected)
        self.assertEqual(self.state.ambient.lux, 300.0)

    def test_d9_state_updates_blink_metrics(self):
        # D9: blink.metrics actualiza estado de parpadeo
        metric = BlinkMetrics(timestamp=datetime.now(), blinks=12, blink_rate=14.0, ear=0.24, confidence=0.98, perclos=0.05, elapsed_seconds=120)
        ms = self.measure(lambda: self.publish("blink.metrics", metric))
        self.assertLess(ms, 1000)
        self.assertEqual(self.state.blinks, 12)
        self.assertAlmostEqual(self.state.blink_rate, 14.0)
        self.assertAlmostEqual(self.state.perclos, 0.05)

    # D10-D12: panel parpadeo
    def test_d10_blink_panel_shows_metrics(self):
        # D10: panel parpadeo refleja métricas del estado
        self.state.blinks = 34
        self.state.blink_rate = 16.0
        self.state.blink_duration_ms = 180.0
        self.state.long_closures = 1
        self.state.perclos = 0.02
        self.state.eyes_closed = False
        self.state.camera_on = True
        self.state.vision_status = VisionStatus(timestamp=datetime.now(), backend="mediapipe", available=True, face_found=True)
        ms = self.measure(lambda: self.blink_panel.refresh(self.state))
        self.assertLess(ms, 1000)
        self.assertEqual(self.blink_panel.blink_value.cget("text"), "34")
        self.assertIn("16", self.blink_panel.blink_subtitle.cget("text"))

    def test_d11_state_vision_status_no_face(self):
        # D11: estado de visión sin rostro se refleja en state
        status = VisionStatus(timestamp=datetime.now(), backend="mediapipe", available=True, face_found=False, message="Sin rostro")
        ms = self.measure(lambda: self.publish("vision.status", status))
        self.assertLess(ms, 1000)
        self.assertIsNotNone(self.state.vision_status)
        self.assertFalse(self.state.vision_status.face_found)

    def test_d12_blink_panel_shows_no_face_state(self):
        # D12: panel parpadeo indica Sin rostro cuando no hay rostro
        self.state.camera_on = True
        self.state.vision_status = VisionStatus(timestamp=datetime.now(), backend="mediapipe", available=True, face_found=False)
        ms = self.measure(lambda: self.blink_panel.refresh(self.state))
        self.assertLess(ms, 1000)
        self.assertTrue(has_text(self.blink_panel, "Sin rostro"))

    # D13-D16: alertas
    def test_d13_state_receives_recommendation(self):
        # D13: recomendación llega al estado
        rec = Recommendation(id="t13", title="Pausa visual", message="Descansa", severity="medium", action="Ver", created_at=datetime.now())
        ms = self.measure(lambda: self.publish("decision.recommendation", rec))
        self.assertLess(ms, 1000)
        self.assertTrue(any(r.id == "t13" for r in self.state.recommendations))

    def test_d14_alerts_panel_shows_active_recommendation(self):
        # D14: panel alertas muestra recomendación activa
        self.state.recommendations = [
            Recommendation(id="t14", title="Pausa visual", message="Mira lejos 20s", severity="high", action="Ver", created_at=datetime.now())
        ]
        self.state.dismissed_ids = set()
        self.alerts_panel._signature = None
        ms = self.measure(lambda: self.alerts_panel.refresh())
        self.assertLess(ms, 1000)
        self.assertTrue(has_text(self.alerts_panel, "Pausa visual"))

    def test_d15_state_resolves_recommendation(self):
        # D15: resolución elimina recomendación activa del estado
        self.state.recommendations = [
            Recommendation(id="t15", title="Luz baja", message="Enciende luz", severity="medium", action="Ver", created_at=datetime.now())
        ]
        ms = self.measure(lambda: self.publish("decision.recommendation.resolved", RecommendationResolved(id="t15")))
        self.assertLess(ms, 1000)
        self.assertFalse(any(r.id == "t15" for r in self.state.recommendations))

    def test_d16_alerts_panel_empty_state(self):
        # D16: sin recomendaciones activas muestra estado vacío
        self.state.recommendations = []
        self.state.dismissed_ids = set()
        self.alerts_panel._signature = None
        ms = self.measure(lambda: self.alerts_panel.refresh())
        self.assertLess(ms, 1000)
        self.assertTrue(has_text(self.alerts_panel, "No hay alertas activas"))

    # D17-D19: presencia/historial
    def test_d17_presence_event_updates_state(self):
        # D17: evento presencia actualiza estado
        ms = self.measure(lambda: self.publish("exposure.presence", PresenceEvent(timestamp=datetime.now(), present=False, confidence=0.9)))
        self.assertLess(ms, 1000)
        self.assertFalse(self.state.user_present)

    def test_d18_break_event_recorded_in_history(self):
        # D18: evento de pausa queda en historial/última pausa
        ev = BreakEvent(timestamp=datetime.now(), started_at=datetime.now(), kind="break", duration_seconds=25.0, continuous_before_seconds=1200.0)
        before = len(self.state.break_history)
        ms = self.measure(lambda: self.publish("exposure.break", ev))
        self.assertLess(ms, 1000)
        self.assertEqual(len(self.state.break_history), before + 1)
        self.assertIsNotNone(self.state.last_break)
        self.assertEqual(self.state.last_break.kind, "break")

    def test_d19_exposure_metrics_updates_state(self):
        # D19: métricas de exposición actualizan tiempo de sesión
        metrics = ExposureMetrics(timestamp=datetime.now(), session_seconds=321, continuous_seconds=120, breaks_taken=2)
        ms = self.measure(lambda: self.publish("exposure.metrics", metrics))
        self.assertLess(ms, 1000)
        self.assertEqual(self.state.session_seconds, 321)
        self.assertEqual(self.state.continuous_seconds, 120)

    # D20: ciclo completo
    def test_d20_full_cycle_updates_all_panels_under_one_second(self):
        # D20: ciclo completo ambient+blink+alerta actualiza 4 paneles < 1s
        rec = Recommendation(id="t20", title="Ciclo completo", message="Verificar", severity="medium", action="Ver", created_at=datetime.now())
        reading = AmbientReading(timestamp=datetime.now(), lux=500.0, temperature_c=22.5, humidity=45.0, connected=True)
        metric = BlinkMetrics(timestamp=datetime.now(), blinks=20, blink_rate=13.0, ear=0.22, confidence=0.99, perclos=0.03, elapsed_seconds=200)
        self.state.camera_on = True
        self.state.vision_status = VisionStatus(timestamp=datetime.now(), backend="mediapipe", available=True, face_found=True)
        def action():
            self.publish("ambient.reading", reading)
            self.publish("blink.metrics", metric)
            self.publish("decision.recommendation", rec)
            self.ambient_panel.refresh(self.state.ambient)
            self.ambient_strip.refresh(self.state.ambient)
            self.blink_panel.refresh(self.state)
            self.alerts_panel._signature = None
            self.alerts_panel.refresh()
        ms = self.measure(action)
        self.assertLess(ms, 1000)
        self.assertEqual(self.ambient_panel.lux.cget("text"), "500")
        self.assertEqual(self.blink_panel.blink_value.cget("text"), "20")
        self.assertTrue(has_text(self.alerts_panel, "Ciclo completo"))


if __name__ == "__main__":
    unittest.main()

