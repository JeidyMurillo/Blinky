"""Pipeline simulado: misma salida que pipeline.py, sin cámara ni sensores.

Se usa para demos, pruebas de UI y para seguir trabajando cuando MediaPipe o el
ESP32 no están disponibles. Publica exactamente los mismos temas del EventBus:

- blink.metrics
- exposure.metrics
- exposure.break (pausa simulada: se inicia un rato después del aviso 20-20-20
  y termina tras `break_duration_seconds`, igual que en el pipeline real)
- ambient.reading (opcional)
- decision.recommendation

Nunca actualiza widgets directamente.
"""

import random
import threading
import time
from datetime import datetime

from fatiga_visual.core.user_settings import CHANGED_TOPIC as SETTINGS_CHANGED_TOPIC
from fatiga_visual.core.models import (
    AmbientReading,
    BlinkMetrics,
    BreakEvent,
    PresenceEvent,
    VisionStatus,
)
from fatiga_visual.decision.engine import DecisionEngine
from fatiga_visual.exposure.bus import ExposureBusPublisher
from fatiga_visual.exposure.exposure_timer import ExposureTimer

SCENARIOS = {
    "normal": {"lux": 420.0, "temperature": 23.4, "humidity": 48.0, "blink_rate": 18.0},
    "low-light": {"lux": 120.0, "temperature": 23.4, "humidity": 48.0, "blink_rate": 10.0},
    "hot": {"lux": 500.0, "temperature": 29.5, "humidity": 68.0, "blink_rate": 16.0},
    "unstable": {"lux": 380.0, "temperature": 24.0, "humidity": 52.0, "blink_rate": 14.0},
}


class SimulatedPipeline:
    def __init__(
        self,
        settings,
        bus,
        ambient_state=None,
        is_running=None,
        simulate_ambient=True,
        scenario=None,
    ):
        self.settings = settings
        self.bus = bus
        self.ambient_state = ambient_state
        self.is_running = is_running or (lambda: True)
        self.simulate_ambient = simulate_ambient
        self.interval = max(0.05, float(settings.get("runtime.publish_seconds", 1.0)))
        self.scenario = str(
            scenario or settings.get("runtime.simulated.scenario", "normal")
        ).lower()
        preset = dict(SCENARIOS.get(self.scenario, SCENARIOS["normal"]))
        # Un escenario distinto de "normal" (CLI o YAML) prioriza su perfil para
        # que las alertas y el dashboard sean coherentes sin tocar mas ajustes.
        use_preset = self.scenario != "normal" or scenario is not None
        self.blink_target = float(
            preset["blink_rate"]
            if use_preset
            else settings.get("runtime.simulated.blink_rate", preset["blink_rate"])
        )
        self.ambient_seconds = max(
            self.interval, float(settings.get("runtime.simulated.ambient_seconds", 5.0))
        )
        self._jitter = float(settings.get("runtime.simulated.jitter", 2.0))
        # Centro de las lecturas ambientales simuladas.
        self._ambient_center = (
            float(preset["lux"] if use_preset else settings.get("runtime.simulated.ambient_lux", preset["lux"])),
            float(preset["temperature"] if use_preset else settings.get("runtime.simulated.ambient_temperature", preset["temperature"])),
            float(preset["humidity"] if use_preset else settings.get("runtime.simulated.ambient_humidity", preset["humidity"])),
        )

        self.timer = ExposureTimer(
            break_after_minutes=int(settings.get("thresholds.continuous_minutes"))
        )
        self.timer.session_seconds = int(settings.get("session.initial_seconds", 0))
        self.timer.continuous_seconds = int(settings.get("session.initial_continuous_seconds", 0))
        self.timer.breaks_taken = int(settings.get("session.initial_breaks", 0))
        self.blinks = int(settings.get("session.initial_blinks", 0))
        self._blink_fraction = 0.0
        self.engine = DecisionEngine(settings, bus)
        self.exposure_bus = ExposureBusPublisher(bus, settings)
        if bus is not None:
            bus.subscribe(SETTINGS_CHANGED_TOPIC, self.apply_settings)

        self._ambient = AmbientReading(
            timestamp=datetime.now(),
            lux=self._ambient_center[0],
            temperature_c=self._ambient_center[1],
            humidity=self._ambient_center[2],
            connected=True,
        )
        self._next_ambient = 0.0
        self._presence_published = False
        # Pausa simulada: el aviso 20-20-20 se evalúa primero y el "usuario"
        # se aleja `break_delay_seconds` después; vuelve tras la duración.
        self.break_delay = max(
            0.0, float(settings.get("runtime.simulated.break_delay_seconds", 20.0))
        )
        self.break_duration = max(
            0.0, float(settings.get("runtime.simulated.break_duration_seconds", 20.0))
        )
        self._due_elapsed = None
        self._break_elapsed = None
        self._break_started_at = None
        self._break_continuous_before = 0.0
        self._thread = None
        self._stop = threading.Event()

    def apply_settings(self, _payload=None):
        """La pestaña Ajustes puede cambiar los minutos hasta la pausa."""
        try:
            minutes = float(self.settings.get("thresholds.continuous_minutes"))
            self.timer.break_after = max(1, int(minutes * 60))
        except (TypeError, ValueError):
            pass

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="runtime-simulated", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=2.0)

    def _run(self):
        last = time.monotonic()
        self._tick(0.0)
        while not self._stop.wait(self.interval):
            now = time.monotonic()
            elapsed = now - last
            last = now
            if self.is_running():
                self._tick(elapsed)

    def _tick(self, elapsed):
        in_break = self._break_elapsed is not None
        # Durante la pausa simulada el usuario no está frente a la pantalla.
        self.timer.tick(elapsed, present=not in_break)
        if not self._presence_published:
            self.exposure_bus.publish_presence(
                PresenceEvent(timestamp=datetime.now(), present=True, confidence=1.0)
            )
            self._presence_published = True
        self._advance_break(elapsed)

        self._maybe_publish_ambient()

        blink_rate = max(4.0, random.gauss(self.blink_target, self._jitter))
        self._blink_fraction += (blink_rate * max(0.0, elapsed)) / 60.0
        whole_blinks = int(self._blink_fraction)
        self._blink_fraction -= whole_blinks
        self.blinks += whole_blinks

        eyes_closed = random.random() < 0.04
        blink = BlinkMetrics(
            timestamp=datetime.now(),
            blinks=self.blinks,
            blink_rate=blink_rate,
            eyes_closed=eyes_closed,
            ear=0.12 if eyes_closed else 0.28,
            confidence=1.0,
            mean_blink_duration_ms=round(random.gauss(180.0, 25.0), 1),
            last_blink_duration_ms=round(random.gauss(180.0, 25.0), 1),
            inter_blink_seconds=round(max(1.0, 60.0 / max(1.0, blink_rate)), 2),
            perclos=round(random.uniform(0.02, 0.09), 4),
            long_closures=0,
            elapsed_seconds=round(self.timer.session_seconds, 1),
            calibration_progress=1.0,
            source="simulated",
        )
        exposure = self.timer.snapshot()
        status = VisionStatus(
            timestamp=datetime.now(),
            backend="simulated",
            available=True,
            face_found=True,
            calibrating=False,
            calibration_progress=1.0,
            threshold=0.21,
            message="Fuente simulada",
        )

        self.bus.publish("blink.metrics", blink)
        self.bus.publish("vision.status", status)
        self.exposure_bus.publish_metrics(exposure)

        ambient = self.ambient_state.latest() if self.ambient_state is not None else None
        if ambient is None and self.simulate_ambient:
            ambient = self._ambient
        self.engine.evaluate(blink, exposure, ambient)

    def _advance_break(self, elapsed):
        """Avanza la pausa simulada sin adelantarse al aviso 20-20-20.

        El primer tick con la pausa debida no hace nada: el motor de reglas
        evalúa esas métricas y emite el aviso. La pausa empieza después de
        `break_delay` y termina tras `break_duration` (eventos started y
        finished, como BreakDetector en el pipeline real).
        """
        elapsed = max(0.0, float(elapsed))
        if self._break_elapsed is not None:
            self._break_elapsed += elapsed
            if self._break_elapsed >= self.break_duration:
                self._publish_break("finished", self._break_elapsed)
                self._break_elapsed = None
                self._break_started_at = None
            return
        if not self.timer.break_due:
            self._due_elapsed = None
            return
        if self._due_elapsed is None:
            self._due_elapsed = 0.0
            return
        self._due_elapsed += elapsed
        if self._due_elapsed < self.break_delay:
            return
        self._due_elapsed = None
        self._break_continuous_before = self.timer.continuous_seconds
        self._break_started_at = datetime.now()
        self._break_elapsed = 0.0
        self.timer.take_break()
        self._publish_break("started")

    def _publish_break(self, kind, duration_seconds=0.0):
        """La fuente simulada no detecta rostro: publica la pausa simulada."""
        self.exposure_bus.publish_break(
            BreakEvent(
                timestamp=datetime.now(),
                started_at=self._break_started_at,
                kind=kind,
                duration_seconds=duration_seconds,
                continuous_before_seconds=self._break_continuous_before,
            )
        )

    def _maybe_publish_ambient(self):
        if not self.simulate_ambient:
            return
        now = time.monotonic()
        if now < self._next_ambient:
            return
        self._next_ambient = now + self.ambient_seconds
        lux, temperature, humidity = self._ambient_center
        self._ambient = AmbientReading(
            timestamp=datetime.now(),
            lux=max(0.0, random.gauss(lux, 25.0)),
            temperature_c=random.gauss(temperature, 0.3),
            humidity=min(100.0, max(0.0, random.gauss(humidity, 2.0))),
            connected=True,
        )
        self.bus.publish("ambient.reading", self._ambient)
