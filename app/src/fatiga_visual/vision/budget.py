"""Presupuesto de CPU para el procesamiento de visión.

La cámara entrega cuadros a una tasa fija, pero el coste de MediaPipe cambia
según la escena, la luz y el equipo. Este módulo mide cuánto tarda cada
fotograma y espacia el análisis para no superar una fracción objetivo de un
núcleo de CPU. No mira contadores del sistema (no añade dependencias): usa el
tiempo de procesamiento como señal, que es la parte que Blinky controla.

Si el análisis se encarece, aumenta el intervalo hasta `max_interval` (modo
ahorro); cuando vuelve a abaratar, regresa al intervalo base. El EAR es una
razón de distancias normalizadas, así que analizar menos cuadros no cambia el
umbral de calibración, aunque sí reduce la resolución temporal del parpadeo.
"""


class VisionBudget:
    def __init__(
        self,
        interval=0.050,
        max_interval=0.100,
        duty_target=0.25,
        enabled=True,
        min_samples=5,
        cooldown_seconds=1.0,
    ):
        self.base_interval = max(0.001, float(interval))
        self.max_interval = max(self.base_interval, float(max_interval))
        self.duty_target = min(0.9, max(0.05, float(duty_target)))
        self.enabled = bool(enabled)
        self.min_samples = max(1, int(min_samples))
        self.cooldown_seconds = max(0.0, float(cooldown_seconds))
        self.interval = self.base_interval
        self._cost = 0.0
        self._samples = 0
        self._last_change = float("-inf")

    def observe(self, cost_seconds, now):
        """Registra el coste de un fotograma y reajusta el intervalo."""
        if not self.enabled:
            return
        cost = max(0.0, float(cost_seconds))
        if self._samples == 0:
            self._cost = cost
        else:
            # EWMA: ignora picos sueltos (p. ej. el primer fotograma).
            self._cost = self._cost * 0.8 + cost * 0.2
        self._samples += 1
        if self._samples < self.min_samples:
            return
        if now - self._last_change < self.cooldown_seconds:
            return

        needed = self._cost / self.duty_target
        desired = min(self.max_interval, max(self.base_interval, needed))
        # Histéresis: subir de intervalo es urgente; bajar, gradual.
        if desired > self.interval * 1.05:
            self.interval = desired
            self._last_change = now
        elif desired < self.interval * 0.95:
            self.interval = max(desired, self.interval * 0.85)
            self._last_change = now
        if self.interval <= self.base_interval * 1.05 and desired <= self.base_interval:
            self.interval = self.base_interval

    @property
    def processing_fps(self):
        return 1.0 / self.interval

    @property
    def degraded(self):
        return self.enabled and self.interval > self.base_interval * 1.05

    def reset(self):
        self.interval = self.base_interval
        self._cost = 0.0
        self._samples = 0
        self._last_change = float("-inf")
