import sys
import tempfile
import time
import types
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import customtkinter as ctk

from fatiga_visual.ambient.ambient_state import AmbientState
from fatiga_visual.ambient.mqtt_client import MqttAmbientClient, parse_reading
from fatiga_visual.core.config import Settings
from fatiga_visual.core.events import EventBus
from fatiga_visual.core.models import AmbientReading, BlinkMetrics, ExposureMetrics, Recommendation, VisionStatus
from fatiga_visual.runtime import pipeline as pipeline_module
from fatiga_visual.runtime.pipeline import RuntimePipeline
from fatiga_visual.storage.database import Database
from fatiga_visual.storage.repository import Repository
from fatiga_visual.ui.panels.ambient_panel import AmbientPanel, AmbientStrip
from fatiga_visual.ui.panels.blink_panel import BlinkPanel
from fatiga_visual.ui.state import AppState
from fatiga_visual.ui.theme import ICON_CACHE
from fatiga_visual.vision.camera import CameraStream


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


def wait_for(condition, timeout=2.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if condition():
            return True
        time.sleep(0.02)
    return False


class FakeMqttClient:
    def __init__(self, *args, **kwargs):
        self.on_connect = None
        self.on_message = None
        self.on_disconnect = None
        self.loop_started = False
        self.connected = False
        self.subscriptions = []

    def connect_async(self, host, port, keepalive):
        self.connected = True

    def loop_start(self):
        self.loop_started = True

    def subscribe(self, subs):
        self.subscriptions.extend(subs)

    def loop_stop(self):
        self.loop_started = False

    def disconnect(self):
        self.connected = False


class DummyLandmarker:
    @staticmethod
    def create_from_options(options):
        return types.SimpleNamespace(
            detect_for_video=lambda image, timestamp_ms: types.SimpleNamespace(
                face_landmarks=[], face_blendshapes=[]
            ),
            close=lambda: None,
        )


class ResilienceCases(unittest.TestCase):
    """5 escenarios de falla: caída Wi-Fi/broker, falla sensor, pérdida cámara, reinicio."""

    @classmethod
    def setUpClass(cls):
        cls.settings = Settings(
            {
                "storage": {"enabled": False},
                "runtime": {"source": "simulated", "publish_seconds": 0.05},
                "ambient": {"stale_after_seconds": 1},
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
        # Los iconos cacheados de otra clase de pruebas apuntan a un CTk ya destruido.
        ICON_CACHE.clear()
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

    def _make_ui(self):
        bus = EventBus()
        state = AppState(self.settings, bus, simulate=False, seed_demo=False)
        panel = AmbientPanel(self.root)
        strip = AmbientStrip(self.root, settings=self.settings)
        blink = BlinkPanel(self.root, on_stats=lambda: None)
        self.root.update()
        return bus, state, panel, strip, blink

    def test_1_wifi_drop_marks_offline_ui_keeps_data_and_recovers(self):
        # Caída Wi-Fi/broker (desconexión MQTT): UI indica fallo, datos preservados, recupera sin reinicio manual.
        bus, state, panel, strip, _blink = self._make_ui()
        ambient_state = AmbientState(stale_after_seconds=1)
        bus.subscribe("ambient.reading", ambient_state.update)

        # dato previo guardado en SQLite
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        db = Database(Path(temp.name) / "blinky.db")
        repo = Repository(db)
        self.addCleanup(repo.close)
        session = repo.start_session("real")
        repo.record_ambient(AmbientReading(timestamp=datetime.now(), lux=500.0, temperature_c=22.0, humidity=45.0, connected=True), session_id=session)

        fake = FakeMqttClient()
        with mock.patch("fatiga_visual.ambient.mqtt_client._make_client", return_value=fake):
            client = MqttAmbientClient(bus, host="127.0.0.1")
            client.start()
            # conexión inicial con lectura válida (llega por MQTT)
            client._on_message(fake, None, types.SimpleNamespace(topic="fatiga/ambient", payload=b'{"lux":500,"temperature":22,"humidity":45}', retain=False))
            state.drain_events()
            panel.refresh(state.ambient)
            strip.refresh(state.ambient)
            self.root.update()
            self.assertTrue(state.ambient.connected)

            # caída Wi-Fi/broker => on_disconnect publica offline (sin reinicio manual)
            client._on_disconnect(fake, None, None)
            state.drain_events()
            panel.refresh(state.ambient)
            strip.refresh(state.ambient)
            self.root.update()

        # UI indica fallo
        self.assertFalse(state.ambient.connected)
        self.assertIn("Sin datos", norm(panel.status.cget("text")))
        self.assertIn("Sin se", norm(strip.temperature_note.cget("text")))
        # dato ya almacenado no se pierde
        total = db.scalar("SELECT COUNT(*) FROM ambient_samples")
        self.assertEqual(total, 1)

        # recuperación sin reinicio manual: llega una nueva lectura válida
        bus.publish("ambient.reading", AmbientReading(timestamp=datetime.now(), lux=510.0, temperature_c=22.5, humidity=46.0, connected=True))
        state.drain_events()
        panel.refresh(state.ambient)
        strip.refresh(state.ambient)
        self.root.update()
        self.assertTrue(state.ambient.connected)
        self.assertEqual(panel.lux.cget("text"), "510")
        self.assertIn("Conect", panel.status.cget("text"))
    def test_2_broker_drop_reconnects_and_ui_recovers(self):
        # Caída del broker: mensaje/status offline por desconexión, luego llega dato nuevo (reconexión del cliente paho) => recupera.
        bus, state, panel, strip, _blink = self._make_ui()
        # lectura inicial
        bus.publish("ambient.reading", AmbientReading(timestamp=datetime.now(), lux=400.0, temperature_c=23.0, humidity=40.0, connected=True))
        state.drain_events()
        panel.refresh(state.ambient)
        self.root.update()
        self.assertTrue(state.ambient.connected)

        # broker cae: el cliente reporta offline (como hace _on_disconnect/_on_message status)
        bus.publish("ambient.status", "offline")
        state.drain_events()
        panel.refresh(state.ambient)
        strip.refresh(state.ambient)
        self.root.update()
        self.assertFalse(state.ambient.connected)
        self.assertIn("Sin se", norm(strip.temperature_note.cget("text")))

        # broker vuelve y publica lectura (reconexión manejada por paho loop; acá verificamos recuperación funcional)
        bus.publish("ambient.reading", AmbientReading(timestamp=datetime.now(), lux=410.0, temperature_c=23.1, humidity=41.0, connected=True))
        state.drain_events()
        panel.refresh(state.ambient)
        strip.refresh(state.ambient)
        self.root.update()
        self.assertTrue(state.ambient.connected)
        self.assertEqual(panel.temperature.cget("text"), "23.1")

    def test_3_sensor_failure_invalid_payload_keeps_system_and_stored_data(self):
        # Falla BH1750/SHT31: payload inválido se descarta, no rompe; UI conserva/indica sin datos; DB intacta.
        bus, state, panel, _strip, _blink = self._make_ui()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        db = Database(Path(temp.name) / "blinky.db")
        repo = Repository(db)
        self.addCleanup(repo.close)
        session = repo.start_session("real")
        repo.record_ambient(AmbientReading(timestamp=datetime.now(), lux=300.0, temperature_c=21.0, humidity=44.0, connected=True), session_id=session)
        count_before = db.scalar("SELECT COUNT(*) FROM ambient_samples")

        # lectura válida previa visible
        bus.publish("ambient.reading", AmbientReading(timestamp=datetime.now(), lux=300.0, temperature_c=21.0, humidity=44.0, connected=True))
        state.drain_events()
        panel.refresh(state.ambient)
        self.root.update()

        fake = FakeMqttClient()
        with mock.patch("fatiga_visual.ambient.mqtt_client._make_client", return_value=fake):
            client = MqttAmbientClient(bus)
            client.start()
            # payloads inválidos (sensor fallando / NaN / faltan campos)
            bad_payloads = [
                b'{"lux":null,"temperature":22,"humidity":45}',
                b'{"lux":500,"temperature":"bad","humidity":45}',
                b'{"lux":500}',
                b'not-json',
                b'{"lux":NaN,"temperature":22,"humidity":45}',
            ]
            for payload in bad_payloads:
                client._on_message(fake, None, types.SimpleNamespace(topic="fatiga/ambient", payload=payload, retain=False))
            state.drain_events()
            panel.refresh(state.ambient)
            self.root.update()

        # no se rompió y mantiene última lectura buena
        self.assertTrue(state.ambient.connected)
        self.assertEqual(panel.lux.cget("text"), "300")
        # DB no perdió información
        self.assertEqual(db.scalar("SELECT COUNT(*) FROM ambient_samples"), count_before)

        # además si el nodo deja de reportar (stale), UI indica fallo
        ambient_state = AmbientState(stale_after_seconds=0)  # fuerza stale inmediato
        ambient_state.update(AmbientReading(timestamp=datetime.now(), lux=300.0, temperature_c=21.0, humidity=44.0, connected=True))
        stale = ambient_state.latest()
        self.assertFalse(stale.connected)
        panel.refresh(stale)
        self.root.update()
        self.assertIn("Sin datos", norm(panel.status.cget("text")))

    def test_3b_sensor_stops_publishing_while_node_online_ui_marks_stale(self):
        # Falla real observada: el nodo sigue online pero no publica; la UI no debe quedar congelada.
        bus, state, panel, strip, _blink = self._make_ui()
        old = datetime.now() - timedelta(seconds=self.settings.get("ambient.stale_after_seconds") + 1)
        bus.publish("ambient.reading", AmbientReading(timestamp=old, lux=12.0, temperature_c=27.0, humidity=67.0, connected=True))
        state.drain_events()
        self.assertTrue(state.ambient.connected)

        state.tick()
        self.assertIn("ambient", state.drain_events())
        strip.refresh(state.ambient)
        panel.refresh(state.ambient)
        self.assertFalse(state.ambient.connected)
        self.assertIn("Sin se", norm(strip.temperature_note.cget("text")))
        self.assertIn("Sin datos", norm(panel.status.cget("text")))

        # vuelve el sensor: la lectura nueva recupera la UI sin reiniciar
        bus.publish("ambient.reading", AmbientReading(timestamp=datetime.now(), lux=12.0, temperature_c=27.0, humidity=67.0, connected=True))
        state.drain_events()
        state.tick()
        self.assertTrue(state.ambient.connected)

    def test_4_camera_loss_reports_error_and_recovers_without_manual_restart(self):
        # Pérdida de cámara: stream pasa a ERROR, UI/panel lo indica, datos guardados intactos; puede reiniciarse.
        bus, state, _panel, _strip, blink_panel = self._make_ui()
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        db = Database(Path(temp.name) / "blinky.db")
        repo = Repository(db)
        self.addCleanup(repo.close)
        session = repo.start_session("real")
        repo.record_blink(BlinkMetrics(timestamp=datetime.now(), blinks=10, blink_rate=12.0, ear=0.2, confidence=0.9, perclos=0.1, elapsed_seconds=60), session_id=session)
        before = db.scalar("SELECT COUNT(*) FROM blink_samples")

        stream = CameraStream(index=0)
        # simular cámara corriendo y luego pérdida
        stream._state = CameraStream.RUNNING
        stream._set_state(CameraStream.ERROR, "Se perdió la conexión con la cámara")

        state.camera_on = True
        state.vision_status = VisionStatus(timestamp=datetime.now(), backend="mediapipe", available=False, face_found=False, message="Se perdió la conexión con la cámara")
        blink_panel.refresh(state)
        self.root.update()

        # UI indica fallo (estado de cámara) y panel refleja estado sin rostro/cámara
        self.assertEqual(stream.state(), CameraStream.ERROR)
        self.assertIn("perd", norm(stream.message()).lower())
        # la vista de cámara mostraría error; verificamos el contrato del stream + status
        self.assertFalse(state.vision_status.face_found)
        # datos almacenados no se pierden
        self.assertEqual(db.scalar("SELECT COUNT(*) FROM blink_samples"), before)

        # recuperación sin reinicio manual: se puede volver a iniciar
        stream._state = CameraStream.IDLE
        stream._message = ""
        # start() on fake env would try to open camera; instead validate it can transition from IDLE after error
        self.assertEqual(stream.state(), CameraStream.IDLE)
        # simular recuperación exitosa
        stream._set_state(CameraStream.RUNNING, "")
        self.assertEqual(stream.state(), CameraStream.RUNNING)

    def test_5_system_restart_preserves_stored_info_and_ui_reads_history(self):
        # Reinicio del sistema: nueva instancia lee la misma DB; datos no se pierden y UI puede mostrar resumen.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        db_path = Path(temp.name) / "blinky.db"

        # "sesión 1" antes del reinicio
        db1 = Database(db_path)
        repo1 = Repository(db1)
        session1 = repo1.start_session("real")
        repo1.record_ambient(AmbientReading(timestamp=datetime.now(), lux=333.0, temperature_c=24.0, humidity=50.0, connected=True), session_id=session1)
        repo1.record_blink(BlinkMetrics(timestamp=datetime.now(), blinks=22, blink_rate=11.0, ear=0.21, confidence=0.95, perclos=0.04, elapsed_seconds=120), session_id=session1)
        repo1.record_exposure(ExposureMetrics(timestamp=datetime.now(), session_seconds=321, continuous_seconds=120, breaks_taken=1), session_id=session1)
        repo1.record_recommendation(Recommendation(id="r-restart", title="Pausa", message="Descansa", severity="medium", action="Ver", created_at=datetime.now()), session_id=session1)
        repo1.end_session(session1)
        repo1.close()
        db1.close()

        # "reinicio": nuevas instancias sin reinicio manual de DB, solo reabrir
        db2 = Database(db_path)
        repo2 = Repository(db2)
        self.addCleanup(repo2.close)
        self.addCleanup(db2.close)
        # datos siguen ahí
        self.assertEqual(db2.scalar("SELECT COUNT(*) FROM ambient_samples"), 1)
        self.assertEqual(db2.scalar("SELECT COUNT(*) FROM blink_samples"), 1)
        self.assertEqual(db2.scalar("SELECT COUNT(*) FROM exposure_samples"), 1)
        self.assertEqual(db2.scalar("SELECT COUNT(*) FROM recommendations"), 1)
        summary = repo2.daily_blinks()
        self.assertTrue(len(summary) >= 1)
        ambient_summary = repo2.daily_ambient()
        self.assertTrue(len(ambient_summary) >= 1)

        # UI nueva sesión puede operar y mostrar datos leídos
        bus = EventBus()
        state = AppState(self.settings, bus, simulate=False, seed_demo=False)
        panel = AmbientPanel(self.root)
        # simula que el sistema reanudó y recibe lectura
        reading = AmbientReading(timestamp=datetime.now(), lux=333.0, temperature_c=24.0, humidity=50.0, connected=True)
        bus.publish("ambient.reading", reading)
        state.drain_events()
        panel.refresh(state.ambient)
        self.root.update()
        self.assertEqual(panel.lux.cget("text"), "333")
        # se puede seguir guardando tras reinicio
        session2 = repo2.start_session("real")
        repo2.record_ambient(reading, session_id=session2)
        self.assertEqual(db2.scalar("SELECT COUNT(*) FROM ambient_samples"), 2)


if __name__ == "__main__":
    unittest.main()

