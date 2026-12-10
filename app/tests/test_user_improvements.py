"""Pruebas de las mejoras de usuario: posponer, ajustes, calibración,
resumen al cerrar y exportación CSV."""

import csv
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fatiga_visual.core.config import Settings
from fatiga_visual.core.events import EventBus
from fatiga_visual.core.models import Recommendation, VisionStatus
from fatiga_visual.core.preferences import load_preferences
from fatiga_visual.core import user_settings as us
from fatiga_visual.runtime.simulated import SimulatedPipeline
from fatiga_visual.storage.export import format_cell, session_row, write_sessions_csv
from fatiga_visual.ui.state import AppState
from fatiga_visual.ui.views.settings_view import (
    PHASE_DONE,
    PHASE_IDLE,
    PHASE_REQUESTED,
    PHASE_RUNNING,
    calibration_text,
    format_setting,
    next_phase,
    step_value,
)
from fatiga_visual.ui.widgets.session_summary import session_summary, should_show_summary
from fatiga_visual.vision.calibration import RECALIBRATE_TOPIC


def rec(rec_id, severity="medium"):
    return Recommendation(
        id=rec_id, title=rec_id, message=rec_id, severity=severity, created_at=datetime.now()
    )


def temp_settings(values=None):
    folder = tempfile.mkdtemp()
    data = dict(values or {})
    data["preferences"] = {"path": str(Path(folder) / "prefs.json")}
    return Settings(data)


class SnoozeTests(unittest.TestCase):
    def setUp(self):
        self.state = AppState(temp_settings(), EventBus(), simulate=False, seed_demo=False)
        self.state.add_recommendation(rec("light-low"))

    def test_snooze_hides_the_alert_for_the_configured_minutes(self):
        self.assertEqual(self.state.snooze_minutes, 10)
        now = datetime.now()
        self.state.snooze_recommendation("light-low", now=now)
        self.assertEqual(self.state.visible_recommendations(), [])
        self.assertTrue(self.state.is_snoozed("light-low", now + timedelta(minutes=9)))
        self.assertFalse(self.state.is_snoozed("light-low", now + timedelta(minutes=11)))

    def test_alert_returns_and_is_notified_again_when_snooze_ends(self):
        now = datetime.now()
        self.state.snooze_recommendation("light-low", minutes=1, now=now)
        self.assertEqual(self.state.check_snoozes(now + timedelta(seconds=30)), [])
        self.assertEqual(self.state.check_snoozes(now + timedelta(minutes=2)), ["light-low"])
        self.assertEqual([item.id for item in self.state.visible_recommendations()], ["light-low"])
        self.assertEqual([item.id for item in self.state.take_unsnoozed()], ["light-low"])
        self.assertEqual(self.state.take_unsnoozed(), [])

    def test_resolved_alert_is_not_notified_after_snooze(self):
        now = datetime.now()
        self.state.snooze_recommendation("light-low", minutes=1, now=now)
        self.state.resolve_recommendation("light-low")
        self.assertEqual(self.state.snoozed_until, {})
        self.state.check_snoozes(now + timedelta(minutes=2))
        self.assertEqual(self.state.take_unsnoozed(), [])

    def test_snooze_minutes_follow_settings(self):
        self.state.settings.apply_overrides({"alerts.snooze_minutes": 25})
        self.assertEqual(self.state.snooze_minutes, 25)

    def test_counts_new_alerts_for_the_summary(self):
        self.state.add_recommendation(rec("light-low"))  # repetida: no suma
        self.state.add_recommendation(rec("humidity-high"))
        self.assertEqual(self.state.alerts_received, 2)


class UserSettingsTests(unittest.TestCase):
    def test_apply_overrides_uses_dotted_keys(self):
        settings = Settings({"thresholds": {"continuous_minutes": 20}})
        settings.apply_overrides({"thresholds.continuous_minutes": 30, "alerts.sound": False})
        self.assertEqual(settings.get("thresholds.continuous_minutes"), 30)
        self.assertFalse(settings.get("alerts.sound"))
        self.assertEqual(settings.section("thresholds")["continuous_minutes"], 30)

    def test_clean_value_limits_range_and_step(self):
        setting = us.BY_KEY["thresholds.continuous_minutes"]
        self.assertEqual(us.clean_value(setting, 200), 60)
        self.assertEqual(us.clean_value(setting, 1), 5)
        self.assertEqual(us.clean_value(setting, 23), 25)
        self.assertIsNone(us.clean_value(setting, "abc"))
        self.assertFalse(us.clean_value(us.BY_KEY["alerts.sound"], "false"))

    def test_save_applies_live_persists_and_notifies(self):
        settings = temp_settings()
        bus = EventBus()
        events = []
        bus.subscribe(us.CHANGED_TOPIC, events.append)
        us.apply_user_settings(settings)
        ok, applied = us.save_user_settings(
            settings, {"thresholds.continuous_minutes": 30, "desconocido": 1}, bus=bus
        )
        self.assertTrue(ok)
        self.assertEqual(applied, {"thresholds.continuous_minutes": 30})
        self.assertEqual(settings.get("thresholds.continuous_minutes"), 30)
        self.assertEqual(events, [{"thresholds.continuous_minutes": 30}])
        stored = load_preferences(settings)[us.PREFERENCE_KEY]
        self.assertEqual(stored, {"thresholds.continuous_minutes": 30})

        # Al reiniciar, lo guardado manda sobre el YAML.
        fresh = Settings({"preferences": {"path": settings.get("preferences.path")}})
        us.apply_user_settings(fresh)
        self.assertEqual(fresh.get("thresholds.continuous_minutes"), 30)

    def test_reset_returns_to_yaml_values(self):
        settings = temp_settings({"thresholds": {"continuous_minutes": 20}})
        us.apply_user_settings(settings)
        us.save_user_settings(settings, {"thresholds.continuous_minutes": 45})
        ok, defaults = us.reset_user_settings(settings)
        self.assertTrue(ok)
        self.assertEqual(defaults["thresholds.continuous_minutes"], 20)
        self.assertEqual(settings.get("thresholds.continuous_minutes"), 20)
        self.assertEqual(load_preferences(settings)[us.PREFERENCE_KEY], {})

    def test_simulated_pipeline_updates_break_interval_live(self):
        settings = temp_settings()
        bus = EventBus()
        pipeline = SimulatedPipeline(settings, bus, simulate_ambient=False)
        self.assertEqual(pipeline.timer.break_after, 20 * 60)
        us.save_user_settings(settings, {"thresholds.continuous_minutes": 35}, bus=bus)
        self.assertEqual(pipeline.timer.break_after, 35 * 60)

    def test_stepper_helpers(self):
        setting = us.BY_KEY["thresholds.lux_min"]
        self.assertEqual(step_value(setting, 300, 1), 350)
        self.assertEqual(step_value(setting, 100, -1), 100)
        self.assertEqual(format_setting(setting, 300), "300 lux")
        self.assertEqual(format_setting(us.BY_KEY["alerts.sound"], True), "Activado")


class CalibrationTests(unittest.TestCase):
    def status(self, **values):
        data = dict(
            timestamp=datetime.now(), backend="mediapipe", available=True, face_found=True, threshold=0.18
        )
        data.update(values)
        return VisionStatus(**data)

    def test_phase_goes_requested_running_done(self):
        state = mock.Mock(vision_status=self.status(calibrating=False), calibration_progress=0.0)
        self.assertEqual(next_phase(PHASE_REQUESTED, state), PHASE_REQUESTED)
        state.vision_status = self.status(calibrating=True)
        self.assertEqual(next_phase(PHASE_REQUESTED, state), PHASE_RUNNING)
        state.calibration_progress = 0.5
        self.assertIn("50 %", calibration_text(state, PHASE_RUNNING)[0])
        state.vision_status = self.status(calibrating=False, threshold=0.165)
        self.assertEqual(next_phase(PHASE_RUNNING, state), PHASE_DONE)
        self.assertIn("0.165", calibration_text(state, PHASE_DONE)[0])

    def test_unavailable_without_real_camera(self):
        state = mock.Mock(vision_status=self.status(backend="simulated"))
        self.assertIn("no está disponible", calibration_text(state, PHASE_IDLE)[0])

    def test_runtime_pipeline_recalibrates_on_bus_request(self):
        from fatiga_visual.runtime import pipeline as pipeline_module
        from fatiga_visual.runtime.pipeline import RuntimePipeline

        class FakeDetector:
            backend = "fake"
            available = True
            error = ""

            def close(self):
                pass

        class FakeCamera:
            index = 0

            def state(self):
                return "running"

        bus = EventBus()
        settings = Settings({"vision": {"auto_calibrate": False, "calibration_path": str(Path(tempfile.mkdtemp()) / "c.json")}})
        with mock.patch.object(pipeline_module, "FaceLandmarkDetector", return_value=FakeDetector()):
            pipeline = RuntimePipeline(settings, bus, camera=FakeCamera())
        pipeline._calibration_started = True
        bus.publish(RECALIBRATE_TOPIC)
        self.assertTrue(pipeline._recalibrate.is_set())
        pipeline._start_recalibration()
        self.assertTrue(pipeline.auto_calibrate)
        self.assertFalse(pipeline._calibration_started)
        self.assertFalse(pipeline.calibration.ready)

        us.save_user_settings(
            settings, {"thresholds.continuous_minutes": 25, "exposure.break_min_seconds": 40}, bus=bus
        )
        self.assertEqual(pipeline.timer.break_after, 25 * 60)
        self.assertEqual(pipeline.break_detector.min_break_seconds, 40)


class SessionSummaryTests(unittest.TestCase):
    def state(self, seconds, blinks, breaks, alerts=0):
        state = AppState(temp_settings(), None, simulate=False, seed_demo=False)
        state.session_seconds = seconds
        state.blinks = blinks
        state.exposure.breaks_taken = breaks
        state.alerts_received = alerts
        return state

    def test_good_session(self):
        data = session_summary(self.state(45 * 60, 45 * 17, 2, alerts=3))
        self.assertEqual(data["time"], "00:45:00")
        self.assertEqual(data["rate"], 17.0)
        self.assertEqual(data["expected_breaks"], 2)
        self.assertEqual(data["alerts"], 3)
        self.assertTrue(data["good"])

    def test_low_blink_rate_tip(self):
        data = session_summary(self.state(30 * 60, 30 * 9, 1))
        self.assertFalse(data["good"])
        self.assertIn("por debajo de 15", data["tip"])

    def test_missing_breaks_tip(self):
        data = session_summary(self.state(60 * 60, 60 * 18, 1))
        self.assertFalse(data["good"])
        self.assertIn("1 de las 3 pausas", data["tip"])

    def test_short_sessions_close_without_summary(self):
        self.assertFalse(should_show_summary(self.state(30, 5, 0)))
        self.assertTrue(should_show_summary(self.state(90, 20, 0)))


class ExportTests(unittest.TestCase):
    def test_writes_excel_friendly_csv(self):
        sessions = [
            {
                "id": 2,
                "started_at": "2026-12-09T10:00:00",
                "ended_at": "2026-12-09T11:30:00",
                "blinks": 1500,
                "avg_blink_rate": 16.66,
                "avg_blink_duration_ms": 182.0,
                "avg_perclos": 0.042,
                "long_closures": 2,
                "exposure_seconds": 5400,
                "max_continuous_seconds": 1500,
                "breaks_taken": 3,
                "alerts": 4,
            },
            {"id": 1, "started_at": "2026-12-08T09:00:00", "ended_at": None},
        ]
        path = Path(tempfile.mkdtemp()) / "sesiones.csv"
        self.assertEqual(write_sessions_csv(sessions, path), 2)
        raw = path.read_bytes()
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.reader(file, delimiter=";"))
        self.assertEqual(rows[0][0], "Inicio")
        self.assertEqual(rows[1][0], "2026-12-08 09:00")  # la más antigua primero
        self.assertEqual(rows[1][1], "")
        self.assertEqual(rows[2][2], "90,0")
        self.assertEqual(rows[2][4], "16,7")
        self.assertEqual(rows[2][6], "4,2")
        self.assertEqual(rows[2][-1], "4")

    def test_format_cell(self):
        self.assertEqual(format_cell(None, 1), "")
        self.assertEqual(format_cell(2.5, 0), "2")
        self.assertIsNone(session_row({})["duration_minutes"])


class UiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import customtkinter as ctk

        ctk.set_appearance_mode("light")
        try:
            cls.root = ctk.CTk()
            cls.root.withdraw()
        except Exception as exc:
            raise unittest.SkipTest(f"Tk no disponible: {exc}")

    @classmethod
    def tearDownClass(cls):
        try:
            cls.root.destroy()
        except Exception:
            pass

    def test_views_and_windows_build(self):
        from fatiga_visual.ui.panels.alerts_panel import AlertsPanel
        from fatiga_visual.ui.views.settings_view import SettingsView
        from fatiga_visual.ui.views.stats_view import StatsView
        from fatiga_visual.ui.widgets.desktop_alerts import DesktopAlerts
        from fatiga_visual.ui.widgets.session_summary import SessionSummaryWindow

        bus = EventBus()
        state = AppState(temp_settings(), bus, simulate=False, seed_demo=False)
        state.add_recommendation(rec("light-low"))

        panel = AlertsPanel(self.root, state)
        panel.refresh()
        texts = []

        def collect(widget):
            try:
                texts.append(widget.cget("text"))
            except Exception:
                pass
            for child in widget.winfo_children():
                collect(child)

        collect(panel)
        self.assertIn("Posponer 10 min", texts)

        settings_view = SettingsView(self.root, state)
        requested = []
        bus.subscribe(RECALIBRATE_TOPIC, requested.append)
        settings_view._recalibrate()
        self.assertEqual(len(requested), 1)
        settings_view._step(us.BY_KEY["thresholds.continuous_minutes"], 1)
        settings_view._save()
        self.assertEqual(state.settings.get("thresholds.continuous_minutes"), 25)

        stats = StatsView(self.root, state, repository=None)
        self.assertEqual(stats.export_button.cget("state"), "disabled")

        alerts = DesktopAlerts(self.root, state)
        state.settings.apply_overrides({"alerts.sound": False})
        self.assertFalse(alerts.sound_enabled)
        alerts.notify(rec("humidity-high"))
        self.assertIsNotNone(alerts.toasts[0].on_snooze)
        alerts.toasts[0]._snooze()
        self.assertTrue(state.is_snoozed("humidity-high"))

        closed = []
        summary = SessionSummaryWindow(self.root, state, on_close_app=lambda: closed.append(True))
        summary._close_app()
        self.assertEqual(closed, [True])
        alerts.close()
        for widget in (panel, settings_view, stats):
            widget.destroy()
        self.root.update()


if __name__ == "__main__":
    unittest.main()
