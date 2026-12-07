"""SCRUM-61: elegir la cámara entre las disponibles sin reiniciar la app.

Criterios de aceptación cubiertos:
- El selector lista todas las cámaras conectadas.
- Al cambiar de cámara, el video y la detección de parpadeos siguen funcionando.
- Si la cámara elegida no abre, se muestra un aviso y se mantiene la anterior.
- La última cámara elegida se recuerda para el siguiente arranque.

No se abre hardware: la captura y el sondeo se sustituyen por dobles.
"""

import json
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import customtkinter as ctk
import numpy as np

from fatiga_visual.core.config import Settings
from fatiga_visual.core.events import EventBus
from fatiga_visual.core.models import VisionFrame
from fatiga_visual.core.preferences import camera_index, load_preferences, save_camera_index
from fatiga_visual.runtime import pipeline as pipeline_module
from fatiga_visual.ui.widgets import camera_selector as camera_selector_module
from fatiga_visual.ui.widgets.camera_selector import (
    NONE_LABEL,
    SEARCH_LABEL,
    CameraSelector,
    camera_label,
    parse_camera_label,
)
from fatiga_visual.vision.camera import (
    LIVE_MOTION_THRESHOLD,
    CameraStream,
    frame_motion,
    list_cameras,
    pick_live_camera,
    probe_camera,
)


_ROOT = None


def shared_root():
    """Una sola ventana Tk para todo el módulo: los iconos de theme se cachean
    con la primera ventana y no sirven en otra (TclError pyimage)."""
    global _ROOT
    if _ROOT is None:
        ctk.set_appearance_mode("light")
        _ROOT = ctk.CTk()
        _ROOT.withdraw()
    return _ROOT


def tearDownModule():
    global _ROOT
    if _ROOT is not None:
        _ROOT.destroy()
        _ROOT = None


def wait_for(condition, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return condition()


class FakeCapture:
    """VideoCapture de mentira.

    frames: "live" (ruido de sensor), "static" (cámara virtual apagada que
    repite el mismo cuadro) o None (abre pero no entrega imagen).
    """

    def __init__(self, opened=True, frames="live"):
        self.opened = opened
        self.frames = frames
        self.released = False
        self._rng = np.random.default_rng(0)
        self._static = np.full((48, 64, 3), 120, dtype=np.uint8)

    def isOpened(self):
        return self.opened

    def read(self):
        if self.frames is None:
            return False, None
        if self.frames == "static":
            return True, self._static.copy()
        # Imagen casi negra con ruido, como la webcam mientras ajusta exposición.
        return True, self._rng.integers(0, 3, size=(48, 64, 3), dtype=np.uint8)

    def release(self):
        self.released = True


class FakeStream(CameraStream):
    """CameraStream real salvo el hilo de captura: no toca cv2 ni hardware.

    `working` son los índices que entregan imagen en vivo; `static` los que
    abren pero repiten el mismo cuadro (cámara virtual apagada); el resto pasa
    a ERROR como lo haría el hilo real cuando VideoCapture no abre.
    """

    def __init__(self, index=0, working=(0, 1), static=()):
        super().__init__(index=index, width=320, height=240, fps=30)
        self.working = set(working)
        self.static = set(static)
        # Índices que "se desconectan" en caliente: siguen abiertos pero
        # repiten el último cuadro, como DroidCam al quitar el celular.
        self.frozen = set()
        self.opened = []

    def _worker(self):
        index = self.index
        self.opened.append(index)
        if index not in self.working and index not in self.static:
            self._set_state(self.ERROR, f"No se pudo abrir la cámara {index}")
            return
        frame = np.full((24, 32, 3), index, dtype=np.uint8)
        with self._lock:
            self._running_since = time.monotonic()
        while not self._stop_event.is_set():
            live = index in self.working and index not in self.frozen
            with self._lock:
                self._latest_rgb = frame
                self._seq += 1
                self._state = self.RUNNING
                if live:
                    self._last_motion_at = time.monotonic()
            self._stop_event.wait(0.01)


class ProbeTests(unittest.TestCase):
    def test_probe_accepts_camera_with_live_image(self):
        capture = FakeCapture()
        self.assertTrue(probe_camera(0, opener=lambda _i: capture))
        self.assertTrue(capture.released)

    def test_probe_rejects_closed_or_silent_camera(self):
        self.assertFalse(probe_camera(0, opener=lambda _i: FakeCapture(opened=False)))
        silent = FakeCapture(frames=None)
        self.assertFalse(probe_camera(0, opener=lambda _i: silent, window=0.1, interval=0.01, first_frame_timeout=0.1))
        self.assertTrue(silent.released)

    def test_probe_rejects_virtual_camera_that_is_off(self):
        # DroidCam sin celular u OBS sin emitir: abre y entrega un cuadro fijo.
        frozen = FakeCapture(frames="static")
        self.assertFalse(probe_camera(0, opener=lambda _i: frozen, window=0.15, interval=0.01))
        self.assertTrue(frozen.released)

    def test_frame_motion_tells_sensor_noise_from_frozen_frame(self):
        capture = FakeCapture()
        a, b = capture.read()[1], capture.read()[1]
        self.assertGreater(frame_motion(a, b), LIVE_MOTION_THRESHOLD)
        frozen = FakeCapture(frames="static")
        self.assertEqual(frame_motion(frozen.read()[1], frozen.read()[1]), 0.0)

    def test_probe_survives_driver_exception(self):
        def broken(_index):
            raise RuntimeError("driver")

        self.assertFalse(probe_camera(0, opener=broken))

    def test_list_cameras_returns_only_live_cameras(self):
        live = {0, 2}
        self.assertEqual(list_cameras(max_index=5, probe=lambda i: i in live), [0, 2])

    def test_list_cameras_returns_nothing_when_no_camera_is_live(self):
        self.assertEqual(list_cameras(max_index=5, probe=lambda _i: False), [])

    def test_camera_in_use_is_judged_by_its_frames_not_reopened(self):
        probed = []

        def probe(index):
            probed.append(index)
            return index == 1

        self.assertEqual(
            list_cameras(max_index=3, in_use=[0], probe=probe, is_live=lambda _i: True), [0, 1]
        )
        self.assertNotIn(0, probed)
        # Abierta pero con el cuadro congelado: no se lista.
        self.assertEqual(
            list_cameras(max_index=3, in_use=[0], probe=probe, is_live=lambda _i: False), [1]
        )
        # Sin datos todavía (None): se da por buena.
        self.assertEqual(
            list_cameras(max_index=3, in_use=[0], probe=probe, is_live=lambda _i: None), [0, 1]
        )


class StartupCameraTests(unittest.TestCase):
    def test_keeps_last_choice_when_it_is_live(self):
        self.assertEqual(pick_live_camera(2, probe=lambda i: i in {0, 2}), 2)

    def test_last_choice_off_falls_back_to_first_live_camera(self):
        # Última elegida: DroidCam (2), pero el celular no está conectado.
        self.assertEqual(pick_live_camera(2, probe=lambda i: i == 0), 0)

    def test_no_live_camera_keeps_last_choice(self):
        self.assertEqual(pick_live_camera(2, probe=lambda _i: False), 2)


class StreamLivenessTests(unittest.TestCase):
    def test_stream_reports_live_and_frozen_cameras(self):
        live = FakeStream(index=0, working=(0,))
        frozen = FakeStream(index=2, working=(), static=(2,))
        for stream in (live, frozen):
            stream.start()
            self.addCleanup(stream.stop)
        self.assertTrue(live.wait_live(timeout=1.0, window=0.2))
        self.assertFalse(frozen.wait_live(timeout=1.0, window=0.2))

    def test_liveness_unknown_while_not_running(self):
        stream = FakeStream(index=0)
        self.assertIsNone(stream.is_live())


class SwitchTests(unittest.TestCase):
    def setUp(self):
        self.stream = FakeStream(index=0, working=(0, 1))
        self.stream.start()
        self.assertTrue(wait_for(lambda: self.stream.state() == CameraStream.RUNNING))

    def tearDown(self):
        self.stream.stop()

    def test_switch_to_working_camera_keeps_video_flowing(self):
        ok, message = self.stream.switch_to(1, probe=lambda _i: True)

        self.assertTrue(ok, message)
        self.assertEqual(self.stream.index, 1)
        self.assertEqual(self.stream.state(), CameraStream.RUNNING)
        self.assertTrue(
            wait_for(lambda: (self.stream.read_frame()[1] is not None)
                     and int(self.stream.read_frame()[1][0, 0, 0]) == 1)
        )

    def test_camera_that_does_not_open_keeps_previous_one_untouched(self):
        ok, message = self.stream.switch_to(2, probe=lambda _i: False)

        self.assertFalse(ok)
        self.assertIn("2", message)
        self.assertEqual(self.stream.index, 0)
        self.assertEqual(self.stream.state(), CameraStream.RUNNING)
        # Ni siquiera se soltó la cámara que funcionaba.
        self.assertEqual(self.stream.opened, [0])

    def test_camera_that_fails_after_probe_rolls_back_to_previous(self):
        ok, message = self.stream.switch_to(5, probe=lambda _i: True)

        self.assertFalse(ok)
        self.assertTrue(message)
        self.assertEqual(self.stream.index, 0)
        self.assertEqual(self.stream.state(), CameraStream.RUNNING)
        self.assertEqual(self.stream.opened, [0, 5, 0])

    def test_switch_never_reports_error_while_in_progress(self):
        seen = []
        stop = threading.Event()

        def watch():
            while not stop.is_set():
                seen.append(self.stream.state())
                time.sleep(0.001)

        watcher = threading.Thread(target=watch)
        watcher.start()
        try:
            self.stream.switch_to(5, probe=lambda _i: True)
        finally:
            stop.set()
            watcher.join()
        self.assertNotIn(CameraStream.ERROR, seen)
        self.assertNotIn(CameraStream.IDLE, seen)

    def test_selecting_current_camera_is_a_no_op(self):
        self.assertEqual(self.stream.switch_to(0, probe=lambda _i: False), (True, ""))
        self.assertEqual(self.stream.opened, [0])

    def test_switch_while_off_only_remembers_index(self):
        self.stream.stop()
        ok, _ = self.stream.switch_to(1, probe=lambda _i: True)
        self.assertTrue(ok)
        self.assertEqual(self.stream.index, 1)
        self.assertEqual(self.stream.state(), CameraStream.IDLE)


class PreferencesTests(unittest.TestCase):
    def test_last_choice_wins_over_settings_and_survives_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prefs.json"
            settings = Settings({"camera": {"index": 0}, "preferences": {"path": str(path)}})
            self.assertEqual(camera_index(settings), 0)

            self.assertTrue(save_camera_index(settings, 2))

            restarted = Settings({"camera": {"index": 0}, "preferences": {"path": str(path)}})
            self.assertEqual(camera_index(restarted), 2)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"camera_index": 2})

    def test_corrupt_or_invalid_preferences_fall_back_to_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prefs.json"
            settings = Settings({"camera": {"index": 1}, "preferences": {"path": str(path)}})
            path.write_text("{no es json", encoding="utf-8")
            self.assertEqual(load_preferences(settings), {})
            self.assertEqual(camera_index(settings), 1)
            path.write_text(json.dumps({"camera_index": -3}), encoding="utf-8")
            self.assertEqual(camera_index(settings), 1)


class FakeDetector:
    available = True
    backend = "fake"
    error = ""

    def process(self, frame, timestamp=None):
        # Sin rostro: basta para que el pipeline siga leyendo fotogramas.
        return VisionFrame(
            timestamp=datetime.now(), image=frame, landmarks=None, blink_score=None, confidence=0.0
        )

    def close(self):
        pass


class PipelineRecalibrationTests(unittest.TestCase):
    def test_pipeline_recalibrates_when_camera_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Settings(
                {
                    "vision": {"calibration_path": str(Path(directory) / "cal.json")},
                    "runtime": {"auto_start_camera": False, "publish_seconds": 0.05},
                }
            )
            stream = FakeStream(index=0, working=(0, 1))
            with mock.patch.object(pipeline_module, "FaceLandmarkDetector", return_value=FakeDetector()):
                pipeline = pipeline_module.RuntimePipeline(settings, EventBus(), camera=stream)
            changes = []
            original = pipeline._camera_changed
            pipeline._camera_changed = lambda: (changes.append(stream.index), original())
            stream.start()
            pipeline.start()
            try:
                self.assertTrue(wait_for(lambda: stream.state() == CameraStream.RUNNING))
                ok, _ = stream.switch_to(1, probe=lambda _i: True)
                self.assertTrue(ok)
                self.assertTrue(wait_for(lambda: changes == [1]))
                self.assertFalse(pipeline._calibration_started)
            finally:
                pipeline.stop()
                stream.stop()


class FrozenCameraWatchTests(unittest.TestCase):
    """La cámara en uso deja de enviar imagen (DroidCam sin celular)."""

    @classmethod
    def setUpClass(cls):
        try:
            cls.root = shared_root()
        except Exception as exc:
            raise unittest.SkipTest(f"Tk no disponible: {exc}")


    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.settings = Settings({"preferences": {"path": str(Path(self.directory.name) / "p.json")}})
        self.stream = FakeStream(index=2, working=(0, 2))
        self.stream.start()
        self.addCleanup(self.stream.stop)
        self.assertTrue(wait_for(lambda: self.stream.state() == CameraStream.RUNNING))
        self.live = [0, 2]
        self.events = []
        patcher = mock.patch.object(
            self.stream,
            "switch_to",
            wraps=lambda i: CameraStream.switch_to(self.stream, i, probe=lambda _i: True),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def lister(self, in_use=(), is_live=None):
        # Igual que list_cameras: la cámara abierta se juzga por su imagen.
        found = []
        for index in self.live:
            if index in in_use and is_live is not None and is_live(index) is False:
                continue
            found.append(index)
        return found

    def make_selector(self, **overrides):
        options = dict(
            settings=self.settings,
            on_switched=lambda i: self.events.append(("switched", i)),
            on_error=lambda m: self.events.append(("error", m)),
            on_frozen=lambda m: self.events.append(("frozen", m)),
            on_recovered=lambda: self.events.append(("recovered",)),
            lister=self.lister,
            watch_interval_ms=50,
            frozen_window=0.2,
            frozen_retry=0.5,
        )
        options.update(overrides)
        selector = CameraSelector(self.root, self.stream, **options)
        self.addCleanup(selector.destroy)
        self.assertTrue(self.pump_until(lambda: not selector.busy))
        return selector

    def pump_until(self, condition, timeout=4.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.root.update()
            if condition():
                return True
            time.sleep(0.01)
        return condition()

    def kinds(self):
        return [event[0] for event in self.events]

    def test_frozen_camera_switches_alone_to_live_one(self):
        selector = self.make_selector()
        self.assertEqual(selector.get(), camera_label(2))

        self.stream.frozen.add(2)
        self.live = [0]

        self.assertTrue(self.pump_until(lambda: ("switched", 0) in self.events))
        self.assertEqual(self.kinds()[:2], ["frozen", "switched"])
        self.assertIn("camara 2", self.events[0][1])
        self.assertEqual(self.stream.index, 0)
        self.assertTrue(self.pump_until(lambda: not selector.busy))
        self.assertEqual(selector.get(), camera_label(0))
        self.assertFalse(selector.frozen)
        self.assertEqual(camera_index(self.settings), 0)

    def test_frozen_without_other_camera_warns_and_keeps_trying(self):
        lister_calls = []

        def lister(in_use=(), is_live=None):
            lister_calls.append(1)
            return self.lister(in_use, is_live)

        selector = self.make_selector(lister=lister)
        self.stream.frozen.add(2)
        self.live = [2]  # no hay otra cámara

        self.assertTrue(
            self.pump_until(lambda: any("no hay otra" in e[1] for e in self.events if e[0] == "frozen"))
        )
        self.assertEqual(self.stream.index, 2)
        self.assertNotIn("switched", self.kinds())
        calls = len(lister_calls)
        # Reintenta cada `frozen_retry` por si se conecta otra cámara.
        self.assertTrue(self.pump_until(lambda: len(lister_calls) > calls))

        # Se conecta la webcam: el siguiente reintento cambia a ella.
        self.live = [0, 2]
        self.assertTrue(self.pump_until(lambda: ("switched", 0) in self.events, timeout=5.0))

    def test_same_camera_coming_back_clears_warning(self):
        selector = self.make_selector(frozen_retry=60.0)
        self.stream.frozen.add(2)
        self.live = [2]
        self.assertTrue(self.pump_until(lambda: selector.frozen and not selector.busy))

        self.stream.frozen.discard(2)  # se reconecta el celular
        self.assertTrue(self.pump_until(lambda: "recovered" in self.kinds()))
        self.assertFalse(selector.frozen)
        self.assertTrue(self.pump_until(lambda: not selector.busy))
        self.assertEqual(selector.get(), camera_label(2))

    def test_camera_turned_off_by_user_is_not_watched(self):
        selector = self.make_selector()
        self.stream.stop()
        for _ in range(30):
            self.root.update()
            time.sleep(0.01)
        self.assertNotIn("frozen", self.kinds())
        self.assertFalse(selector.frozen)


class CameraSelectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.root = shared_root()
        except Exception as exc:  # sin pantalla (CI)
            raise unittest.SkipTest(f"Tk no disponible: {exc}")


    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.settings = Settings({"preferences": {"path": str(Path(self.directory.name) / "p.json")}})
        self.stream = FakeStream(index=0, working=(0, 1))
        self.stream.start()
        self.assertTrue(wait_for(lambda: self.stream.state() == CameraStream.RUNNING))
        self.errors = []
        self.switched = []

    def tearDown(self):
        self.stream.stop()
        self.directory.cleanup()

    def pump_until(self, condition, timeout=3.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.root.update()
            if condition():
                return True
            time.sleep(0.01)
        return condition()

    def pump_for(self, seconds):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)

    def make_selector(self, cameras):
        selector = CameraSelector(
            self.root,
            self.stream,
            settings=self.settings,
            on_switched=self.switched.append,
            on_error=self.errors.append,
            lister=lambda in_use=(), is_live=None: cameras,
        )
        self.addCleanup(selector.destroy)
        self.assertTrue(self.pump_until(lambda: not selector.busy))
        return selector

    def test_search_moves_to_live_camera_when_current_is_off(self):
        # La cámara abierta (0) quedó congelada: la búsqueda no la lista y
        # debe pasar sola a la que sí está en vivo (1).
        with mock.patch.object(
            self.stream, "switch_to", wraps=lambda i: CameraStream.switch_to(self.stream, i, probe=lambda _i: True)
        ):
            selector = CameraSelector(
                self.root,
                self.stream,
                settings=self.settings,
                on_switched=self.switched.append,
                on_error=self.errors.append,
                lister=lambda in_use=(), is_live=None: [1],
            )
            self.addCleanup(selector.destroy)
            self.assertTrue(self.pump_until(lambda: self.switched == [1] and not selector.busy))
        self.assertEqual(self.stream.index, 1)
        self.assertEqual(selector.get(), camera_label(1))
        self.assertEqual(selector.values, [camera_label(1), SEARCH_LABEL])
        self.assertEqual(camera_index(self.settings), 1)

    def test_search_without_live_cameras_lists_none(self):
        selector = self.make_selector([])
        self.assertEqual(selector.get(), NONE_LABEL)
        self.assertEqual(selector.values, [SEARCH_LABEL])
        self.assertEqual(self.stream.index, 0)
        self.assertEqual(self.switched, [])

    def test_search_passes_stream_liveness_for_open_camera(self):
        seen = {}

        def lister(in_use=(), is_live=None):
            seen["in_use"] = list(in_use)
            seen["live"] = is_live(in_use[0]) if in_use else None
            return [0]

        selector = CameraSelector(self.root, self.stream, settings=self.settings, lister=lister)
        self.addCleanup(selector.destroy)
        self.assertTrue(self.pump_until(lambda: not selector.busy))
        self.assertEqual(seen, {"in_use": [0], "live": True})

    def test_lists_connected_cameras_and_marks_current(self):
        selector = self.make_selector([0, 1, 3])
        self.assertEqual(
            selector.values,
            [camera_label(0), camera_label(1), camera_label(3), SEARCH_LABEL],
        )
        self.assertEqual(selector.get(), camera_label(0))

    def test_choosing_camera_switches_and_remembers_it(self):
        selector = self.make_selector([0, 1])
        with mock.patch.object(
            self.stream, "switch_to", wraps=lambda i: CameraStream.switch_to(self.stream, i, probe=lambda _i: True)
        ):
            selector._on_choice(camera_label(1))
            self.assertTrue(self.pump_until(lambda: self.switched == [1]))
        self.assertEqual(selector.get(), camera_label(1))
        self.assertEqual(camera_index(self.settings), 1)
        self.assertEqual(self.errors, [])

    def test_failed_camera_shows_notice_and_keeps_previous(self):
        selector = self.make_selector([0, 1])
        with mock.patch.object(
            self.stream, "switch_to", wraps=lambda i: CameraStream.switch_to(self.stream, i, probe=lambda _i: False)
        ):
            selector._on_choice(camera_label(1))
            self.assertTrue(self.pump_until(lambda: len(self.errors) == 1))
        self.assertEqual(selector.get(), camera_label(0))
        self.assertEqual(self.stream.index, 0)
        self.assertEqual(self.stream.state(), CameraStream.RUNNING)
        self.assertEqual(self.switched, [])
        self.assertFalse(Path(self.settings.get("preferences.path")).exists())

    def test_dropdown_opens_closes_and_keeps_other_root_bindings(self):
        own = self.root.bind("<Button-1>", lambda _e: None, add="+")
        self.addCleanup(lambda: self.root.unbind("<Button-1>"))
        selector = self.make_selector([0, 1])

        selector.open_popup()
        self.root.update()
        self.assertTrue(selector.popup_open)
        self.assertEqual(self.root.bind("<Button-1>").count("if {\"["), 2)
        selector.close_popup()
        self.assertFalse(selector.popup_open)
        # Cerrar la lista no debe borrar otros handlers de la ventana.
        self.assertIn(own, self.root.bind("<Button-1>"))
        self.assertEqual(self.root.bind("<Button-1>").count("if {\"["), 1)

    def test_dropdown_closes_when_another_app_becomes_active(self):
        selector = self.make_selector([0, 1])
        own = int(self.root.wm_frame(), 16)
        with mock.patch.object(camera_selector_module, "_foreground_window", return_value=own):
            selector.open_popup()
            # Mientras Blinky sea la app activa, la lista sigue abierta.
            self.pump_for(0.4)
            self.assertTrue(selector.popup_open)
        with mock.patch.object(camera_selector_module, "_foreground_window", return_value=own + 1):
            # El usuario pasa a otra app: la lista se cierra sola.
            self.assertTrue(self.pump_until(lambda: not selector.popup_open, timeout=1.0))

    def test_dropdown_is_not_always_on_top(self):
        selector = self.make_selector([0, 1])
        own = int(self.root.wm_frame(), 16)
        with mock.patch.object(camera_selector_module, "_foreground_window", return_value=own):
            selector.open_popup()
            popup = selector._popup
            self.assertFalse(bool(int(popup.attributes("-topmost"))))
            self.assertEqual(str(popup.transient()), str(self.root))
            selector.close_popup()

    def test_dropdown_disabled_while_switching(self):
        selector = self.make_selector([0, 1])
        selector._show("Cambiando...", enabled=False)
        selector._on_trigger_click()
        self.assertFalse(selector.popup_open)

    def test_label_round_trip(self):
        self.assertEqual(parse_camera_label(camera_label(4)), 4)
        self.assertIsNone(parse_camera_label(SEARCH_LABEL))


if __name__ == "__main__":
    unittest.main()
