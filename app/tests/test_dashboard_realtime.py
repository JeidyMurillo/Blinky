import sys
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fatiga_visual.core.config import Settings
from fatiga_visual.core.events import EventBus
from fatiga_visual.core.models import AmbientReading, BlinkMetrics, ExposureMetrics, Recommendation
from fatiga_visual.ui.state import AppState


class FakeView:
    def __init__(self):
        self.topics = []
        self.last_refresh_at = None

    def refresh(self, topic=None):
        self.topics.append(topic)
        self.last_refresh_at = time.perf_counter()


class DashboardWakeupStub:
    """Stub minimal del pipeline MainWindow: wakeup -> flush -> refresh vista."""

    DASHBOARD_POLL_MS = 250

    def __init__(self, state, view):
        self.state = state
        self.view = view
        self.flush_latencies = []
        self._lock = threading.Lock()
        self._wake_event = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self.state.wakeup = self._wake_event.set
        self._thread.start()

    def _run(self):
        while not self._stop.is_set():
            self._wake_event.wait(timeout=self.DASHBOARD_POLL_MS / 1000.0)
            self._wake_event.clear()
            if self._stop.is_set():
                break
            self.flush()

    def flush(self):
        start = time.perf_counter()
        seen = set()
        for topic in self.state.drain_events():
            if topic in seen:
                continue
            seen.add(topic)
            self.view.refresh(topic)
        with self._lock:
            self.flush_latencies.append(time.perf_counter() - start)

    def stop(self):
        self._stop.set()
        self._wake_event.set()
        self._thread.join(timeout=2)


class DashboardRealtimeTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings({})
        self.bus = EventBus()
        self.state = AppState(self.settings, self.bus, simulate=False, seed_demo=False)
        self.view = FakeView()
        self.dashboard = DashboardWakeupStub(self.state, self.view)

    def tearDown(self):
        self.dashboard.stop()

    def wait_for(self, predicate, timeout=1.0):
        deadline = time.perf_counter() + timeout
        while time.perf_counter() < deadline:
            if predicate():
                return True
            time.sleep(0.01)
        return bool(predicate())

    def test_bus_event_reaches_dashboard_under_one_second(self):
        published_at = {}

        def on_metric(metric):
            published_at["value"] = time.perf_counter()

        self.bus.subscribe("blink.metrics", on_metric)
        metric = BlinkMetrics(
            timestamp=datetime.now(),
            blinks=12,
            blink_rate=14.0,
            ear=0.24,
            confidence=0.98,
        )

        thread = threading.Thread(target=self.bus.publish, args=("blink.metrics", metric))
        thread.start()
        thread.join(timeout=1)

        reached = self.wait_for(lambda: self.view.last_refresh_at is not None, timeout=1.0)
        self.assertTrue(reached, "el dashboard no recibió el evento en menos de 1 s")
        self.assertIn("tick", self.view.topics)
        self.assertLess(self.view.last_refresh_at - published_at["value"], 1.0)

    def test_recommendation_event_reaches_dashboard_under_one_second(self):
        recommendation = Recommendation(
            id="break-20",
            title="Pausa",
            message="Haz una pausa visual",
            severity="medium",
            action="Ver recomendaciones",
            created_at=datetime.now(),
        )
        published_at = time.perf_counter()
        self.bus.publish("decision.recommendation", recommendation)

        reached = self.wait_for(lambda: "recommendations" in self.view.topics, timeout=1.0)
        self.assertTrue(reached)
        self.assertLess(self.view.last_refresh_at - published_at, 1.0)
        self.assertEqual(self.state.primary_recommendation().id, "break-20")

    def test_multiple_topics_are_coalesced_without_losing_updates(self):
        self.bus.publish(
            "ambient.reading",
            AmbientReading(
                timestamp=datetime.now(), lux=350.0, temperature_c=24.0, humidity=45.0, connected=True
            ),
        )
        self.bus.publish(
            "exposure.metrics",
            ExposureMetrics(
                timestamp=datetime.now(), session_seconds=30, continuous_seconds=30, breaks_taken=0
            ),
        )
        self.bus.publish(
            "decision.recommendation",
            Recommendation(
                id="light-low",
                title="Luz baja",
                message="Enciende una lámpara",
                severity="medium",
                action="Ver recomendaciones",
                created_at=datetime.now(),
            ),
        )

        reached = self.wait_for(
            lambda: {"ambient", "tick", "recommendations"}.issubset(set(self.view.topics)),
            timeout=1.0,
        )
        self.assertTrue(reached, f"temas recibidos: {self.view.topics}")
        self.assertEqual(self.state.ambient.lux, 350.0)
        self.assertEqual(self.state.session_seconds, 30)
        self.assertIsNotNone(self.state.primary_recommendation())


if __name__ == "__main__":
    unittest.main()
