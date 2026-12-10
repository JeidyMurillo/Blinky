"""Sonido de alertas y recordatorio de la pausa (sin abrir ventanas)."""

import sys
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fatiga_visual.core.config import Settings
from fatiga_visual.ui.widgets import alert_sound
from fatiga_visual.ui.widgets import desktop_alerts
from fatiga_visual.ui.widgets.desktop_alerts import DesktopAlerts


class AlertToneTests(unittest.TestCase):
    def test_tones_are_short_valid_wav_files(self):
        with tempfile.TemporaryDirectory() as folder:
            for kind in ("break", "notification"):
                path = Path(folder) / f"{kind}.wav"
                alert_sound.write_tone(path, kind)
                with wave.open(str(path), "rb") as handle:
                    seconds = handle.getnframes() / handle.getframerate()
                    self.assertEqual(handle.getnchannels(), 1)
                self.assertGreater(seconds, 0.2)
                self.assertLess(seconds, 1.0)

    def test_falls_back_to_tk_bell_outside_windows(self):
        widget = mock.Mock()
        with mock.patch.object(alert_sound.os, "name", "posix"):
            self.assertTrue(alert_sound.play_alert_sound("break", widget=widget))
        widget.bell.assert_called_once()


class FakeMaster:
    def __init__(self):
        self.jobs = {}

    def after(self, ms, callback):
        job = f"job{len(self.jobs)}"
        self.jobs[job] = (ms, callback)
        return job

    def after_cancel(self, job):
        self.jobs.pop(job, None)


def fake_state(continuous=1300, sound=True, remind=5):
    settings = Settings({"alerts": {"sound": sound, "remind_minutes": remind}})
    return SimpleNamespace(
        settings=settings,
        recommendations=[],
        continuous_seconds=continuous,
        break_after_seconds=1200,
        active_break=None,
        break_active=False,
    )


class DesktopAlertsSoundTests(unittest.TestCase):
    def test_break_window_plays_sound(self):
        alerts = DesktopAlerts(FakeMaster(), fake_state())
        with mock.patch.object(desktop_alerts, "BreakReminderWindow") as window, \
                mock.patch.object(desktop_alerts, "play_alert_sound") as play:
            alerts.show_break_window()
        window.assert_called_once()
        play.assert_called_once_with("break", widget=alerts.master)

    def test_sound_can_be_disabled_in_settings(self):
        alerts = DesktopAlerts(FakeMaster(), fake_state(sound=False))
        with mock.patch.object(desktop_alerts, "BreakReminderWindow"), \
                mock.patch.object(desktop_alerts, "play_alert_sound") as play:
            alerts.show_break_window()
        play.assert_not_called()

    def test_remind_later_shows_break_again_while_pending(self):
        master = FakeMaster()
        alerts = DesktopAlerts(master, fake_state(remind=5))
        alerts._remind_later()
        (ms, callback), = master.jobs.values()
        self.assertEqual(ms, 5 * 60 * 1000)
        with mock.patch.object(alerts, "show_break_window") as show:
            callback()
        show.assert_called_once()

    def test_no_reminder_after_break_was_taken(self):
        master = FakeMaster()
        alerts = DesktopAlerts(master, fake_state(continuous=10))
        alerts._remind_later()
        (_ms, callback), = master.jobs.values()
        with mock.patch.object(alerts, "show_break_window") as show:
            callback()
        show.assert_not_called()


if __name__ == "__main__":
    unittest.main()


class AlertKindsTests(unittest.TestCase):
    def test_each_alert_family_has_its_own_tone(self):
        from fatiga_visual.ui.widgets.desktop_alerts import sound_for

        def rec(rec_id):
            return SimpleNamespace(id=rec_id)

        self.assertEqual(sound_for(rec("break-20")), "break")
        for rec_id in ("blink-low", "eye-closure", "blink-light"):
            self.assertEqual(sound_for(rec(rec_id)), "fatigue")
        for rec_id in ("light-low", "temperature-high", "humidity-low"):
            self.assertEqual(sound_for(rec(rec_id)), "ambient")
        self.assertEqual(sound_for(rec("eye-hydration")), "notification")
        tones = {kind: alert_sound.TONES[kind] for kind in ("break", "fatigue", "ambient", "notification")}
        self.assertEqual(len(set(tones.values())), 4)


class IncompleteBreakTests(unittest.TestCase):
    def test_returning_too_soon_reopens_the_break_window(self):
        master = FakeMaster()
        state = fake_state()
        state.settings = Settings({"exposure": {"break_min_seconds": 20}})
        state.recommendations = [SimpleNamespace(id="break-20")]
        state.last_incomplete_break = None
        alerts = DesktopAlerts(master, state)
        state.last_incomplete_break = SimpleNamespace(duration_seconds=8.2)
        self.assertIn("8 s", desktop_alerts.incomplete_break_text(state))
        self.assertIn("20 s", desktop_alerts.incomplete_break_text(state))
        with mock.patch.object(alerts, "show_break_window") as show:
            alerts.on_state("break")
            alerts.on_state("break")  # el mismo evento no se repite
        show.assert_called_once()

    def test_no_warning_when_no_break_is_pending(self):
        state = fake_state()
        state.last_incomplete_break = None
        alerts = DesktopAlerts(FakeMaster(), state)
        state.last_incomplete_break = SimpleNamespace(duration_seconds=8)
        with mock.patch.object(alerts, "show_break_window") as show:
            alerts.on_state("break")
        show.assert_not_called()


class RecommendationDetailTests(unittest.TestCase):
    def test_every_recommendation_and_tip_has_detail_with_ranges(self):
        from fatiga_visual.decision.details import EYE_TIPS, recommendation_detail

        ids = [
            "break-20", "blink-low", "blink-light", "eye-closure", "light-low", "light-high",
            "temperature-low", "temperature-high", "humidity-low", "humidity-high",
            "eye-hydration", "long-break",
        ] + [tip[0] for tip in EYE_TIPS]
        for rec_id in ids:
            detail = recommendation_detail(rec_id)
            self.assertIsNotNone(detail, rec_id)
            self.assertTrue(detail["steps"], rec_id)
            self.assertTrue(detail["ranges"], rec_id)
        light = dict(recommendation_detail("light-low")["ranges"])
        self.assertEqual(light["Adecuada"], "300 a 1000 lux")


class PeriodicReminderTests(unittest.TestCase):
    def test_hydration_fires_once_per_hour_window(self):
        from fatiga_visual.core.config import DEFAULTS
        from fatiga_visual.decision import recommendations, rules

        rule = rules.PeriodicReminder("hydration_minutes", recommendations.eye_hydration)
        thresholds = dict(DEFAULTS["thresholds"])

        def at(seconds):
            return rule(None, SimpleNamespace(session_seconds=seconds), None, thresholds)

        self.assertIsNone(at(59 * 60))
        self.assertEqual(at(60 * 60 + 10).id, "eye-hydration")
        self.assertIsNone(at(66 * 60))
        self.assertIsNotNone(at(120 * 60 + 5))
