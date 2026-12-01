"""Prueba del pipeline real completo sobre el bus.

No hay cámara ni ESP32 en CI: se inyecta un detector y un cliente MQTT falsos,
pero el grafo que se ejecuta es exactamente el de hardware real. Comprueba que
los datos llegan solos desde las fuentes hasta AppState (dashboard) y SQLite.
"""

import json
import sys
import tempfile
import time
import types
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "app" / "src"))

from fatiga_visual.ambient import mqtt_client as mqtt_client_module
from fatiga_visual.ambient.mqtt_client import MqttAmbientClient
from fatiga_visual.core.config import Settings, load_settings
from fatiga_visual.core.events import EventBus
from fatiga_visual.core.models import AmbientReading, VisionFrame
from fatiga_visual.runtime import pipeline as pipeline_module
from fatiga_visual.runtime.real_pipeline import RealPipeline
from fatiga_visual.storage.repository import Repository

LEFT_EYE = (362, 385, 387, 263, 373, 380)
RIGHT_EYE = (33, 160, 158, 133, 153, 144)


def wait_for(condition, timeout=3.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if condition():
            return True
        time.sleep(0.02)
    return False


def make_landmarks(open_height=1.2):
    """478 landmarks con EAR ~0.30 (abierto) o ~0.075 (cerrado)."""
    landmarks = [
        types.SimpleNamespace(x=0.5, y=0.5, z=0.0, visibility=1.0) for _ in range(478)
    ]
    for indices, center_x in ((LEFT_EYE, 34.0), (RIGHT_EYE, 66.0)):
        points = [
            (center_x - 4.0, 50.0),
            (center_x - 2.0, 50.0 - open_height),
            (center_x + 2.0, 50.0 - open_height),
            (center_x + 4.0, 50.0),
            (center_x + 2.0, 50.0 + open_height),
            (center_x - 2.0, 50.0 + open_height),
        ]
        for index, (x, y) in zip(indices, points):
            landmarks[index] = types.SimpleNamespace(
                x=x / 100.0, y=y / 100.0, z=0.0, visibility=1.0
            )
    return landmarks


class FakeCamera:
    IDLE = "idle"
    STARTING = "starting"
    RUNNING = "running"
    ERROR = "error"

    def __init__(self):
        self._state = self.IDLE
        self.starts = 0
        self.stops = 0
        self._seq = 0

    def start(self):
        self.starts += 1
        self._state = self.RUNNING

    def stop(self):
        self.stops += 1
        self._state = self.IDLE

    def state(self):
        return self._state

    def message(self):
        return ""

    def read_frame(self):
        self._seq += 1
        return self._seq, np.zeros((100, 100, 3), dtype=np.uint8), 30.0


class FakeDetector:
    backend = "fake"
    available = True
    error = ""

    def __init__(self, heights):
        self.heights = list(heights)
        self.index = 0
        self.closed = False

    def process(self, frame, timestamp=None):
        height = self.heights[self.index % len(self.heights)]
        self.index += 1
        return VisionFrame(
            timestamp=datetime.now(),
            image=frame,
            landmarks=make_landmarks(height),
            blink_score=None,
            confidence=1.0,
        )

    def close(self):
        self.closed = True


class FakeMqtt:
    """Simula al ESP32: publica una lectura en cuanto se conecta."""

    def __init__(self, bus, reading):
        self.bus = bus
        self.reading = reading
        self.starts = 0
        self.stops = 0

    def start(self):
        self.starts += 1
        self.bus.publish("ambient.reading", self.reading)

    def stop(self):
        self.stops += 1


class FakePahoClient:
    """Sustituye a paho para disparar los callbacks reales del cliente MQTT."""

    def __init__(self, client_id=None):
        self.client_id = client_id
        self.subscriptions = []
        self.published = []
        self.on_connect = None
        self.on_disconnect = None
        self.on_message = None
        self.connected = False

    def connect_async(self, host, port, keepalive):
        self.connected = True

    def loop_start(self):
        pass

    def loop_stop(self):
        pass

    def subscribe(self, subscriptions):
        self.subscriptions.extend(subscriptions)

    def publish(self, topic, payload, qos=0, retain=False):
        self.published.append((topic, payload, qos, retain))

    def disconnect(self):
        self.connected = False


def settings_for(directory):
    return Settings(
        {
            "camera": {"index": 0, "width": 320, "height": 240, "fps": 30},
            "vision": {
                "auto_calibrate": False,
                "use_blendshapes": False,
                "smoothing_alpha": 1.0,
                "ear_threshold": 0.21,
                "min_closed_frames": 2,
                "processing_width": 0,
                "overlay_publish_seconds": 0.0,
                "calibration_path": str(directory / "calibration.json"),
            },
            "runtime": {
                "source": "real",
                "publish_seconds": 0.05,
                "frame_interval_ms": 10,
                "auto_start_camera": True,
            },
            "thresholds": {
                "min_confidence": 0.35,
                "continuous_minutes": 20,
                "lux_min": 300,
                "lux_max": 1000,
                "temperature_min": 18,
                "temperature_max": 26,
                "humidity_min": 30,
                "humidity_max": 60,
            },
            "mqtt": {"enabled": True},
            "ambient": {"stale_after_seconds": 15},
            "storage": {"enabled": True, "path": str(directory / "blinky.db")},
        }
    )


class RealPipelineEndToEndTests(unittest.TestCase):
    def test_iot_and_camera_reach_dashboard_and_sqlite_without_manual_steps(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            settings = settings_for(directory)
            bus = EventBus()
            camera = FakeCamera()
            reading = AmbientReading(
                timestamp=datetime.now(),
                lux=120.0,
                temperature_c=29.0,
                humidity=20.0,
            )
            mqtt = FakeMqtt(bus, reading)
            detector = FakeDetector([1.2] * 5 + [0.3] * 3)

            with mock.patch.object(
                pipeline_module, "FaceLandmarkDetector", return_value=detector
            ):
                pipeline = RealPipeline(
                    settings, bus=bus, camera=camera, mqtt_client=mqtt
                )
                pipeline.start()
                try:
                    # Nadie pulsa "Activar camara" ni publica el dato a mano:
                    # start() ya dejó ambos extremos conectados al bus.
                    self.assertEqual(camera.starts, 1)
                    self.assertEqual(mqtt.starts, 1)
                    self.assertTrue(pipeline.state.camera_on)
                    self.assertTrue(pipeline.real_vision)

                    self.assertTrue(wait_for(lambda: pipeline.state.blinks >= 1))
                    self.assertEqual(pipeline.state.ambient.lux, 120.0)
                    self.assertTrue(
                        wait_for(
                            lambda: "light-low"
                            in {item.id for item in pipeline.state.recommendations}
                        )
                    )
                    self.assertTrue(wait_for(lambda: pipeline.state.session_seconds > 0))

                    store = Repository(path=settings.get("storage.path"))
                    try:
                        self.assertTrue(wait_for(lambda: len(store.blink_series()) > 0))
                        self.assertTrue(wait_for(lambda: len(store.ambient_series()) > 0))
                        self.assertTrue(wait_for(lambda: len(store.exposure_series()) > 0))
                        self.assertTrue(
                            wait_for(
                                lambda: any(
                                    row["id"] == "light-low"
                                    for row in store.latest_recommendations()
                                )
                            )
                        )
                    finally:
                        store.close()

                    topics = set(pipeline.state.drain_events())
                    self.assertTrue(
                        {"tick", "ambient", "recommendations"}.issubset(topics)
                    )
                finally:
                    pipeline.stop()

            self.assertEqual(camera.stops, 1)
            self.assertEqual(mqtt.stops, 1)
            self.assertTrue(detector.closed)
            self.assertFalse(pipeline.running)

    def test_firmware_payload_reaches_dashboard_and_sqlite(self):
        """El JSON que publica el ESP32 entra por el cliente MQTT real."""
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            settings = settings_for(directory)
            bus = EventBus()
            camera = FakeCamera()
            detector = FakeDetector([1.2] * 3)
            fake_module = types.SimpleNamespace(Client=FakePahoClient)

            with (
                mock.patch.object(
                    pipeline_module, "FaceLandmarkDetector", return_value=detector
                ),
                mock.patch.object(mqtt_client_module, "mqtt", fake_module),
                mock.patch.object(mqtt_client_module, "CallbackAPIVersion", None),
            ):
                client = MqttAmbientClient(
                    bus,
                    topic="fatiga/ambient",
                    status_topic="fatiga/ambient/status",
                )
                pipeline = RealPipeline(
                    settings, bus=bus, camera=camera, mqtt_client=client
                )
                pipeline.start()
                try:
                    paho = client._client
                    # Al conectar, el cliente se suscribe a ambos tópicos.
                    paho.on_connect(paho, None, None, 0, None)
                    self.assertIn(("fatiga/ambient", 0), paho.subscriptions)
                    self.assertIn(("fatiga/ambient/status", 1), paho.subscriptions)

                    # El firmware publica estado retenido y luego la lectura.
                    paho.on_message(
                        paho,
                        None,
                        types.SimpleNamespace(
                            topic="fatiga/ambient/status",
                            payload=b"online",
                            retain=False,
                        ),
                    )
                    payload = {
                        "lux": 120.0,
                        "temperature": 29.0,
                        "humidity": 20.0,
                        "seq": 7,
                    }
                    paho.on_message(
                        paho,
                        None,
                        types.SimpleNamespace(
                            topic="fatiga/ambient",
                            payload=json.dumps(payload).encode("utf-8"),
                            retain=False,
                        ),
                    )

                    self.assertTrue(wait_for(lambda: pipeline.state.ambient.lux == 120.0))
                    self.assertTrue(
                        wait_for(
                            lambda: "light-low"
                            in {item.id for item in pipeline.state.recommendations}
                        )
                    )
                    store = Repository(path=settings.get("storage.path"))
                    try:
                        self.assertTrue(
                            wait_for(
                                lambda: any(
                                    row["lux"] == 120.0 for row in store.ambient_series()
                                )
                            )
                        )
                    finally:
                        store.close()
                finally:
                    pipeline.stop()

    def test_iot_client_is_started_exactly_once(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = settings_for(Path(directory))
            reading = AmbientReading(
                timestamp=datetime.now(), lux=500.0, temperature_c=22.0, humidity=45.0
            )
            mqtt = FakeMqtt(EventBus(), reading)
            detector = FakeDetector([1.2] * 2)
            with (
                mock.patch.object(
                    pipeline_module, "FaceLandmarkDetector", return_value=detector
                ),
                mock.patch(
                    "fatiga_visual.runtime.real_pipeline.start_mqtt", return_value=mqtt
                ),
            ):
                pipeline = RealPipeline(settings, camera=FakeCamera())
                pipeline.start()
                pipeline.stop()
            self.assertEqual(mqtt.starts, 1)
            self.assertEqual(mqtt.stops, 1)

    def test_stop_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = settings_for(Path(directory))
            camera = FakeCamera()
            detector = FakeDetector([1.2] * 2)
            with mock.patch.object(
                pipeline_module, "FaceLandmarkDetector", return_value=detector
            ):
                pipeline = RealPipeline(settings, camera=camera, mqtt_client=None)
                pipeline.start()
                pipeline.stop()
                pipeline.stop()
            self.assertEqual(camera.stops, 1)


class CameraAutoAttachTests(unittest.TestCase):
    def test_dashboard_attaches_to_camera_already_started_by_runtime(self):
        from fatiga_visual.ui.views.main_view import MainView

        stream = FakeCamera()
        stream.start()
        view = types.SimpleNamespace(
            camera_on=False,
            _camera_busy=False,
            state=types.SimpleNamespace(camera_stream=stream),
            camera_button=types.SimpleNamespace(configure=mock.Mock()),
            feed=types.SimpleNamespace(
                set_state=mock.Mock(), auto_start=mock.Mock(return_value=True)
            ),
            _on_camera_ready=mock.Mock(),
        )

        MainView._sync_camera(view)

        view.feed.set_state.assert_called_once_with("connecting")
        view.feed.auto_start.assert_called_once_with(view._on_camera_ready)
        self.assertTrue(view._camera_busy)

    def test_dashboard_does_not_attach_to_an_idle_camera(self):
        from fatiga_visual.ui.views.main_view import MainView

        view = types.SimpleNamespace(
            camera_on=False,
            _camera_busy=False,
            state=types.SimpleNamespace(camera_stream=FakeCamera()),
            camera_button=types.SimpleNamespace(configure=mock.Mock()),
            feed=types.SimpleNamespace(
                set_state=mock.Mock(), auto_start=mock.Mock(return_value=True)
            ),
            _on_camera_ready=mock.Mock(),
        )

        MainView._sync_camera(view)

        view.feed.auto_start.assert_not_called()
        self.assertFalse(view._camera_busy)


class RealPipelineDefaultsTests(unittest.TestCase):
    def test_real_source_starts_camera_and_iot_by_default(self):
        settings = load_settings()
        self.assertEqual(settings.get("runtime.source"), "real")
        self.assertTrue(settings.get("runtime.auto_start_camera"))
        self.assertTrue(settings.get("mqtt.enabled"))
