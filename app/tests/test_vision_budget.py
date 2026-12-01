import sys
import threading
import time
import types
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fatiga_visual.vision import camera as camera_module
from fatiga_visual.vision.budget import VisionBudget
from fatiga_visual.vision.camera import CameraStream


class VisionBudgetTests(unittest.TestCase):
    def test_starts_at_requested_fps(self):
        budget = VisionBudget(interval=0.066, max_interval=0.1)
        self.assertAlmostEqual(budget.interval, 0.066)
        self.assertAlmostEqual(budget.processing_fps, 1 / 0.066, places=1)
        self.assertFalse(budget.degraded)

    def test_expensive_frames_degrade_up_to_the_floor(self):
        budget = VisionBudget(interval=0.066, max_interval=0.1, duty_target=0.25)
        for index in range(8):
            budget.observe(0.05, now=index * 1.1)
        self.assertAlmostEqual(budget.interval, 0.1)
        self.assertTrue(budget.degraded)
        self.assertAlmostEqual(budget.processing_fps, 10.0)

    def test_cheap_frames_recover_the_base_interval(self):
        budget = VisionBudget(interval=0.066, max_interval=0.1, duty_target=0.25)
        for index in range(6):
            budget.observe(0.05, now=index * 1.1)
        self.assertTrue(budget.degraded)
        for index in range(6, 14):
            budget.observe(0.005, now=index * 1.1)
        self.assertAlmostEqual(budget.interval, 0.066)
        self.assertFalse(budget.degraded)

    def test_a_single_spike_does_not_degrade(self):
        budget = VisionBudget(interval=0.066, max_interval=0.1)
        for index in range(6):
            cost = 0.09 if index == 2 else 0.004
            budget.observe(cost, now=index * 1.1)
        self.assertFalse(budget.degraded)

    def test_disabled_budget_never_changes_the_interval(self):
        budget = VisionBudget(interval=0.066, max_interval=0.1, enabled=False)
        for index in range(8):
            budget.observe(0.09, now=index * 1.1)
        self.assertAlmostEqual(budget.interval, 0.066)
        self.assertFalse(budget.degraded)


class CameraPacingTests(unittest.TestCase):
    def test_read_loop_does_not_exceed_target_fps(self):
        timestamps = []

        class FakeCap:
            def read(self):
                timestamps.append(time.perf_counter())
                return True, np.zeros((8, 8, 3), dtype=np.uint8)

        fake_cv2 = types.SimpleNamespace(
            cvtColor=lambda frame, _code: frame,
            flip=lambda frame, _code: frame,
            COLOR_BGR2RGB=4,
        )
        stream = CameraStream(index=0, width=640, height=480, fps=10)
        with mock.patch.object(camera_module, "cv2", fake_cv2):
            stopper = threading.Timer(0.25, stream._stop_event.set)
            stopper.start()
            stream._read_loop(FakeCap())
            stopper.join()

        self.assertGreaterEqual(len(timestamps), 2)
        # 10 fps => al menos ~0.1 s entre lecturas; sin este freno OpenCV
        # entregaría decenas de cuadros en el mismo intervalo.
        self.assertLessEqual(len(timestamps), 4)
        gaps = [b - a for a, b in zip(timestamps, timestamps[1:])]
        self.assertTrue(all(gap >= 0.08 for gap in gaps), gaps)


if __name__ == "__main__":
    unittest.main()
