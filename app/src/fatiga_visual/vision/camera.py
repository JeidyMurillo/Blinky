"""Captura de la webcam en segundo plano.

Qué va aquí:
- Abrir/cerrar la cámara física y liberar el dispositivo al apagar.
- Exponer el último fotograma RGB sin bloquear la interfaz.

- Detectar qué cámaras están conectadas y en vivo, y cambiar de una a otra
  en caliente (SCRUM-61) sin perder la que funciona si la nueva no abre.

La UI (ui/widgets/camera_widget.py) solo consulta state(), read_frame() y fps.
"""

import os
import threading
import time

import numpy as np

try:
    import cv2
except Exception:
    cv2 = None


# OpenCV no lista dispositivos: se prueban índices. Los portátiles rara vez
# tienen más de 2-3 cámaras, así que 5 cubre el caso real sin hacer esperar.
MAX_CAMERA_PROBE = 5

# Una cámara real siempre tiene ruido de sensor (incluso con la imagen negra
# del arranque se mide ~0.2 de diferencia media entre fotogramas). Las cámaras
# virtuales apagadas (DroidCam sin celular, OBS sin emitir) repiten el mismo
# cuadro exacto: diferencia 0.0. Por eso basta un umbral muy bajo.
LIVE_MOTION_THRESHOLD = 0.02
# Cuánto mirar, desde el primer fotograma, antes de decidir. La webcam tarda
# ~0.5 s en dar el primer cuadro; la ventana se cuenta desde ahí.
LIVE_WINDOW_SECONDS = 1.0
# Si en este tiempo no llega ningún fotograma, la cámara no sirve.
FIRST_FRAME_TIMEOUT = 3.0


def _backend():
    return cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY


def frame_motion(previous, current):
    """Diferencia media absoluta entre dos fotogramas (submuestreados)."""
    if previous is None or current is None or previous.shape != current.shape:
        return None
    a = np.asarray(previous[::4, ::4], dtype=np.int16)
    b = np.asarray(current[::4, ::4], dtype=np.int16)
    return float(np.abs(a - b).mean())


def probe_camera(
    index,
    opener=None,
    window=LIVE_WINDOW_SECONDS,
    interval=0.04,
    first_frame_timeout=FIRST_FRAME_TIMEOUT,
):
    """True si la cámara `index` abre y entrega imagen en vivo.

    No basta con que entregue un fotograma: una cámara virtual apagada también
    lo hace, pero siempre el mismo. Se exige que la imagen cambie.
    """
    if opener is None:
        if cv2 is None:
            return False
        opener = lambda i: cv2.VideoCapture(i, _backend())
    cap = None
    try:
        cap = opener(index)
        if cap is None or not cap.isOpened():
            return False
        previous = None
        deadline = time.monotonic() + first_frame_timeout
        live_deadline = None
        while True:
            ok, frame = cap.read()
            if ok and frame is not None:
                if live_deadline is None:
                    live_deadline = time.monotonic() + max(window, interval * 3)
                    deadline = live_deadline
                motion = frame_motion(previous, frame)
                if motion is not None and motion > LIVE_MOTION_THRESHOLD:
                    return True
                previous = frame
            if time.monotonic() >= deadline:
                return False
            time.sleep(interval)
    except Exception:
        return False
    finally:
        if cap is not None:
            try:
                cap.release()
            except Exception:
                pass


def list_cameras(max_index=MAX_CAMERA_PROBE, in_use=(), probe=None, is_live=None):
    """Índices de las cámaras con imagen en vivo, en orden.

    Las de `in_use` ya están abiertas por la app: no se vuelven a abrir (en
    Windows un segundo open sobre el mismo dispositivo suele fallar); se usa
    `is_live(index)`, que mira los fotogramas que ya llegan. Si no se puede
    saber (None), se da por buena.
    """
    probe = probe or probe_camera
    in_use = {int(i) for i in in_use if i is not None}
    found = []
    for index in range(max(0, int(max_index))):
        if index in in_use:
            live = is_live(index) if is_live is not None else None
            if live is not False:
                found.append(index)
        elif probe(index):
            found.append(index)
    return found


def pick_live_camera(preferred, probe=None, max_index=MAX_CAMERA_PROBE):
    """Cámara con la que arrancar: la preferida si está en vivo; si no, la
    primera que sí lo esté; si no hay ninguna, la preferida igualmente (la UI
    mostrará que no entrega imagen)."""
    probe = probe or probe_camera
    preferred = int(preferred)
    if probe(preferred):
        return preferred
    for index in range(max(0, int(max_index))):
        if index != preferred and probe(index):
            return index
    return preferred


class CameraStream:
    IDLE = "idle"
    STARTING = "starting"
    RUNNING = "running"
    ERROR = "error"

    def __init__(self, index=0, width=1280, height=720, fps=30):
        self.index = index
        self.width = width
        self.height = height
        self.target_fps = max(1, int(fps))
        # La API de DirectShow no siempre respeta CAP_PROP_FPS: el hilo de
        # captura espacia además las lecturas para no decodificar más cuadros
        # de los necesarios.
        self._period = 1.0 / self.target_fps
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread = None
        self._state = self.IDLE
        self._message = ""
        self._latest_rgb = None
        self._seq = 0
        self._measured_fps = 0.0
        self._switching = False
        self._switch_lock = threading.Lock()
        self._running_since = None
        self._last_motion_at = None

    def state(self):
        with self._lock:
            # Durante un cambio de cámara el apagado/encendido intermedio no
            # es una pérdida: la UI y el pipeline lo ven como "conectando".
            if self._switching and self._state in (self.IDLE, self.ERROR):
                return self.STARTING
            return self._state

    def is_live(self, window=1.5):
        """¿La cámara abierta entrega imagen en vivo?

        None mientras no haya datos suficientes; False si lleva `window`
        segundos repitiendo exactamente el mismo cuadro (cámara virtual
        apagada); True si la imagen cambió en ese intervalo.
        """
        with self._lock:
            if self._state != self.RUNNING or self._running_since is None:
                return None
            now = time.monotonic()
            if self._last_motion_at is not None and now - self._last_motion_at <= window:
                return True
            if now - self._running_since < window:
                return None
            return False

    def wait_live(self, timeout=2.0, window=1.5):
        """Espera hasta saber si la cámara está en vivo (o hasta timeout)."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            live = self.is_live(window)
            if live is not None:
                return live
            time.sleep(0.05)
        return self.is_live(window)

    @property
    def switching(self):
        with self._lock:
            return self._switching

    def message(self):
        with self._lock:
            return self._message

    def read_frame(self):
        with self._lock:
            return self._seq, self._latest_rgb, self._measured_fps

    def start(self):
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._state = self.STARTING
            self._message = ""
            self._latest_rgb = None
            self._seq = 0
            self._measured_fps = 0.0
            self._running_since = None
            self._last_motion_at = None
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._worker, daemon=True)
            self._thread.start()

    def stop(self):
        self._stop_event.set()
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=1.5)
        with self._lock:
            self._state = self.IDLE
            self._message = ""
            self._latest_rgb = None
            self._seq = 0
            self._measured_fps = 0.0

    def wait_until_settled(self, timeout=5.0):
        """Espera a que termine el arranque; devuelve el estado final real."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self._lock:
                state = self._state
            if state != self.STARTING:
                return state
            time.sleep(0.03)
        with self._lock:
            return self._state

    def switch_to(self, index, probe=None, timeout=5.0):
        """Cambia a la cámara `index` sin reiniciar la app.

        Devuelve (ok, mensaje). Si la nueva cámara no abre, se queda con la
        anterior: primero se prueba la nueva y solo después se suelta la
        actual; si aun así falla al arrancar, se vuelve a abrir la anterior.
        Es bloqueante: la UI debe llamarlo fuera del hilo de Tk.
        """
        index = int(index)
        if not self._switch_lock.acquire(blocking=False):
            return False, "Ya se está cambiando de cámara"
        try:
            previous = self.index
            with self._lock:
                was_active = self._state in (self.STARTING, self.RUNNING)
            if index == previous and was_active:
                return True, ""
            if not was_active:
                # Apagada: solo se recuerda para el próximo encendido.
                if not (probe or probe_camera)(index):
                    return False, f"No se pudo abrir la cámara {index}"
                self.index = index
                return True, ""

            # La cámara actual sigue abierta mientras se prueba otra distinta.
            if not (probe or probe_camera)(index):
                return False, f"No se pudo abrir la cámara {index}"

            with self._lock:
                self._switching = True
            try:
                self.stop()
                self.index = index
                self.start()
                if self.wait_until_settled(timeout) == self.RUNNING:
                    return True, ""
                message = self.message() or f"No se pudo abrir la cámara {index}"
                self.stop()
                self.index = previous
                self.start()
                self.wait_until_settled(timeout)
                return False, message
            finally:
                with self._lock:
                    self._switching = False
        finally:
            self._switch_lock.release()

    def _set_state(self, state, message=""):
        with self._lock:
            self._state = state
            self._message = message

    def _worker(self):
        cap = None
        try:
            if cv2 is None:
                raise RuntimeError("OpenCV no está instalado")
            cap = cv2.VideoCapture(self.index, _backend())
            if not cap.isOpened():
                raise RuntimeError("No se pudo abrir la cámara")
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_FPS, self.target_fps)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            if self._stop_event.is_set():
                return
            frame = None
            for _ in range(10):
                ok, candidate = cap.read()
                if ok:
                    frame = candidate
                    break
                time.sleep(0.03)
            if frame is None:
                raise RuntimeError("La cámara no entregó imagen")
            with self._lock:
                self._latest_rgb = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
                self._seq += 1
                self._state = self.RUNNING
                self._message = ""
                self._running_since = time.monotonic()
                self._last_motion_at = None
            self._read_loop(cap, frame)
        except Exception as exc:
            if not self._stop_event.is_set():
                self._set_state(self.ERROR, str(exc))
        finally:
            if cap is not None:
                cap.release()

    def _read_loop(self, cap, previous=None):
        last = time.perf_counter()
        count = 0
        failures = 0
        next_read = time.perf_counter()
        while not self._stop_event.is_set():
            wait = next_read - time.perf_counter()
            if wait > 0:
                # Event.wait despierta enseguida al apagar la cámara.
                self._stop_event.wait(wait)
                continue
            ok, frame = cap.read()
            # Si la lectura tardó más del periodo, no acumulamos retraso.
            next_read = time.perf_counter() + self._period
            if not ok:
                failures += 1
                if failures >= 30:
                    self._set_state(self.ERROR, "Se perdió la conexión con la cámara")
                    return
                time.sleep(0.03)
                continue
            failures = 0
            motion = frame_motion(previous, frame)
            previous = frame
            rgb = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
            with self._lock:
                self._latest_rgb = rgb
                self._seq += 1
                if motion is not None and motion > LIVE_MOTION_THRESHOLD:
                    self._last_motion_at = time.monotonic()
            count += 1
            now = time.perf_counter()
            if now - last >= 0.5:
                with self._lock:
                    self._measured_fps = count / (now - last)
                last = now
                count = 0
