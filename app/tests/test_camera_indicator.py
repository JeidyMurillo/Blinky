"""Miniatura de cámara activa: cuándo aparece y qué dice."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fatiga_visual.ui.widgets.camera_indicator import indicator_detail, indicator_visible


class IndicatorVisibleTests(unittest.TestCase):
    def test_visible_only_with_camera_on_and_app_in_background(self):
        self.assertTrue(indicator_visible(True, True))
        self.assertFalse(indicator_visible(True, False))
        self.assertFalse(indicator_visible(False, True))
        self.assertFalse(indicator_visible(False, False))


class IndicatorDetailTests(unittest.TestCase):
    def test_face_detected(self):
        state = SimpleNamespace(break_active=False, user_present=True)
        self.assertIn("rostro detectado", indicator_detail(state))

    def test_no_face(self):
        state = SimpleNamespace(break_active=False, user_present=False)
        self.assertIn("no se detecta rostro", indicator_detail(state))

    def test_break_in_progress(self):
        state = SimpleNamespace(break_active=True, user_present=False)
        self.assertIn("Pausa en curso", indicator_detail(state))


if __name__ == "__main__":
    unittest.main()


from fatiga_visual.ui.widgets.camera_indicator import clamp_position, is_drag, resize_anchored

WORK_AREA = (0, 0, 1920, 1040)


class PositionTests(unittest.TestCase):
    def test_clamp_keeps_whole_thumbnail_on_screen(self):
        self.assertEqual(clamp_position(1900, 1030, 370, 60, WORK_AREA), (1550, 980))
        self.assertEqual(clamp_position(-50, -20, 56, 56, WORK_AREA), (0, 0))
        self.assertEqual(clamp_position(400, 300, 56, 56, WORK_AREA), (400, 300))

    def test_right_half_keeps_right_edge_when_resizing(self):
        # Retraída a la derecha: al expandir crece hacia la izquierda.
        x, y = resize_anchored(1846, 18, 56, 370, 60, WORK_AREA)
        self.assertEqual((x + 370, y), (1846 + 56, 18))

    def test_left_half_keeps_left_edge_when_resizing(self):
        self.assertEqual(resize_anchored(20, 500, 370, 56, 56, WORK_AREA), (20, 500))

    def test_expanding_near_left_edge_stays_on_screen(self):
        x, _ = resize_anchored(5, 10, 56, 370, 60, (0, 0, 300, 1040))
        self.assertGreaterEqual(x, 0)

    def test_small_movement_is_a_click(self):
        self.assertFalse(is_drag(2, -3))
        self.assertTrue(is_drag(10, 0))
