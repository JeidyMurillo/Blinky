"""Alertas de escritorio: qué se notifica y en qué fase está la pausa."""

import sys
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fatiga_visual.core.models import Recommendation
from fatiga_visual.ui.widgets.desktop_alerts import (
    BREAK_STEPS,
    PHASE_ACTIVE,
    PHASE_DONE,
    PHASE_PENDING,
    break_phase,
    new_recommendations,
)


def rec(rec_id):
    return Recommendation(id=rec_id, title=rec_id, message="", severity="medium")


def state(continuous, active_break=None, limit=1200):
    return SimpleNamespace(
        continuous_seconds=continuous,
        break_after_seconds=limit,
        active_break=active_break,
        break_active=active_break is not None,
    )


class NewRecommendationsTests(unittest.TestCase):
    def test_only_ids_not_seen_before_are_notified(self):
        current = [rec("light-low"), rec("break-20")]
        self.assertEqual(
            [item.id for item in new_recommendations({"light-low"}, current)], ["break-20"]
        )

    def test_updated_recommendation_with_same_id_is_not_new(self):
        self.assertEqual(new_recommendations({"break-20"}, [rec("break-20")]), [])


class BreakPhaseTests(unittest.TestCase):
    def test_pending_while_continuous_time_reaches_limit(self):
        self.assertEqual(break_phase(state(1200)), PHASE_PENDING)
        self.assertEqual(break_phase(state(1500)), PHASE_PENDING)

    def test_active_while_break_is_in_progress(self):
        started = SimpleNamespace(started_at=datetime(2026, 1, 1, 8, 0))
        self.assertEqual(break_phase(state(0, active_break=started)), PHASE_ACTIVE)

    def test_done_after_counter_resets(self):
        self.assertEqual(break_phase(state(3)), PHASE_DONE)

    def test_instructions_explain_how_to_resume(self):
        text = " ".join(" ".join(step) for step in BREAK_STEPS)
        self.assertIn("6 metros", text)
        self.assertIn("20 segundos", text)
        self.assertIn("continuar", text)


if __name__ == "__main__":
    unittest.main()
