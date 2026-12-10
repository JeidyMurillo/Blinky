"""Estado compartido que leen las 3 interfaces.

Qué va aquí:
- Datos de sesión, cámara, sensores ambientales y recomendaciones activas.
- Suscripción por tema para que cada vista se actualice sin acoplarse.
- Adaptadores para eventos del backend: blink.metrics, exposure.metrics,
  ambient.reading, ambient.status y decision.recommendation.

Los eventos pueden llegar desde hilos de MQTT o del runtime. Por eso `emit`
los encola y MainWindow los consume con `drain_events()` en el hilo de Tk.

La UI no accede a la cámara ni a MQTT desde aquí: solo consume estado.
"""

import queue
import random
from datetime import datetime, timedelta

from fatiga_visual.core.models import AmbientReading, FaceOverlay, Recommendation
from fatiga_visual.exposure.exposure_timer import ExposureTimer


class AppState:
    def __init__(self, settings, bus=None, simulate=True, seed_demo=True, camera_stream=None):
        self.settings = settings
        self.bus = bus
        self.simulate = simulate
        self.seed_demo = seed_demo
        self.camera_stream = camera_stream
        self.session_seconds = int(settings.get("session.initial_seconds", 0)) if seed_demo else 0
        self.blinks = int(settings.get("session.initial_blinks", 0)) if seed_demo else 0
        self.blink_rate = float(settings.get("session.blink_rate", 0)) if seed_demo else 0.0
        # Historial corto para la tendencia del panel; una muestra cada 5 s.
        self.blink_rate_history = []
        self._last_rate_sample_at = None
        self.eyes_closed = False
        self._blink_visual_until = None
        self.ear = 0.0
        self.blink_duration_ms = 0.0
        self.inter_blink_seconds = 0.0
        self.perclos = 0.0
        self.blink_elapsed_seconds = 0.0
        self.long_closures = 0
        self.confidence = 1.0
        self.calibration_progress = 1.0
        self.vision_status = None
        self.face_overlay = FaceOverlay.empty()
        self.last_blink_at = None
        self.last_blink_kind = None
        self.break_history = []
        self.active_break = None
        self.last_incomplete_break = None
        self.face_away_since = None
        self.last_break_at = None
        self.presence_state = None
        self.running = True
        self.camera_on = False
        self.alert_dismissed = False
        self.dismissed_ids = set()
        # "Posponer": id -> hora a la que la alerta vuelve a mostrarse.
        self.snoozed_until = {}
        self._unsnoozed = []
        # Para el resumen al cerrar: alertas nuevas recibidas en la sesión.
        self.alerts_received = 0
        self.started_at = datetime.now()

        self.ambient = AmbientReading(
            timestamp=datetime.now(),
            lux=420.0,
            temperature_c=23.4,
            humidity=48.0,
            connected=True,
        )
        self.exposure = ExposureTimer(break_after_minutes=20)
        self.exposure.session_seconds = self.session_seconds
        self.exposure.continuous_seconds = 0
        self.exposure.breaks_taken = 0

        self.blink_history = [
            ("Lun", 0),
            ("Mar", 0),
            ("Mie", 0),
            ("Jue", 0),
            ("Vie", 0),
            ("Sab", 0),
            ("Dom", self.blinks),
        ]
        self.recommendations = [] if not seed_demo else [
            Recommendation(
                id="blink-low",
                title="Tus ojos necesitan una pausa",
                message=(
                    "Detectamos una disminucion en tu frecuencia de parpadeo. "
                    "Una rutina breve puede ayudarte a relajar la vista."
                ),
                severity="high",
                action="Ver recomendaciones",
                created_at=datetime.now() - timedelta(minutes=3),
            ),
            Recommendation(
                id="break-20",
                title="Aplica la regla 20-20-20",
                message=(
                    "Llevas 24 minutos frente a la pantalla. Mira durante 20 segundos "
                    "un objeto a 6 metros de distancia."
                ),
                severity="medium",
                action="Ver recomendaciones",
                created_at=datetime.now() - timedelta(minutes=8),
            ),
            Recommendation(
                id="hydrate",
                title="Manten una postura comoda",
                message="Relaja los hombros y alinea la pantalla a la altura de los ojos.",
                severity="low",
                action="Ver recomendaciones",
                created_at=datetime.now() - timedelta(minutes=12),
            ),
        ]

        self._listeners = []
        self._events = queue.Queue()
        self._pending_wakeup = False
        # MainWindow asigna un callback seguro para despertar el hilo de Tk.
        self.wakeup = None
        if bus is not None:
            bus.subscribe("blink.metrics", self.update_blink_metrics)
            bus.subscribe(
                settings.get("bus.topics.exposure_metrics", "exposure.metrics"),
                self.update_exposure,
            )
            bus.subscribe(
                settings.get("bus.topics.exposure_break", "exposure.break"),
                self.update_break_event,
            )
            bus.subscribe(
                settings.get("bus.topics.exposure_presence", "exposure.presence"),
                self.update_presence,
            )
            bus.subscribe("ambient.reading", self.update_ambient)
            bus.subscribe("ambient.status", self.update_ambient_status)
            bus.subscribe("blink.event", self.update_blink_event)
            bus.subscribe("vision.status", self.update_vision_status)
            bus.subscribe("vision.landmarks", self.update_face_overlay)
            bus.subscribe("decision.recommendation", self.add_recommendation)
            bus.subscribe("decision.recommendation.resolved", self.resolve_recommendation)

    @property
    def continuous_seconds(self):
        """Tiempo continuo frente a la pantalla (se reinicia tras una pausa)."""
        return int(getattr(self.exposure, "continuous_seconds", 0))

    @property
    def break_after_seconds(self):
        return max(1, int(self.settings.get("thresholds.continuous_minutes") * 60))

    @property
    def break_due(self):
        return self.continuous_seconds >= self.break_after_seconds

    def away_seconds(self, now=None):
        """Segundos seguidos sin rostro frente a la cámara (0 si está presente)."""
        since = getattr(self, "face_away_since", None)
        if since is None:
            return 0.0
        return max(0.0, ((now or datetime.now()) - since).total_seconds())

    @property
    def break_active(self):
        return self.active_break is not None

    @property
    def last_break(self):
        return self.break_history[0] if self.break_history else None

    @property
    def user_present(self):
        """Presencia para UI; usa evento de presencia cuando existe."""
        presence = getattr(self, "presence_state", None)
        if presence is not None:
            return bool(getattr(presence, "present", False))
        status = getattr(self, "vision_status", None)
        if status is None or getattr(status, "backend", "") == "simulated":
            return True
        return bool(getattr(status, "face_found", False))

    def subscribe(self, listener):
        self._listeners.append(listener)

    def emit(self, topic):
        # Los eventos pueden llegar desde MQTT o desde el runtime. Se encolan
        # para que MainWindow los consuma en el hilo de Tk.
        self._events.put(topic)
        wakeup = self.wakeup
        if wakeup is not None and not self._pending_wakeup:
            self._pending_wakeup = True
            try:
                wakeup()
            except Exception:
                self._pending_wakeup = False
        for listener in list(self._listeners):
            try:
                listener(topic)
            except Exception:
                pass

    def drain_events(self):
        self._pending_wakeup = False
        topics = []
        while True:
            try:
                topics.append(self._events.get_nowait())
            except queue.Empty:
                break
        return topics

    def tick(self):
        self.check_snoozes()
        if not self.running:
            return False
        self._refresh_ambient_stale()
        if not self.simulate:
            return False
        self.session_seconds += 1
        self.exposure.tick(1)
        blink_started = False
        if random.random() > 0.89 and not self.eyes_closed:
            self.eyes_closed = True
            blink_started = True
        self.emit("tick")
        return blink_started

    def finish_blink(self):
        if not self.eyes_closed:
            return
        self.eyes_closed = False
        self.blinks += 1
        if self.blink_history:
            self.blink_history[-1] = (self.blink_history[-1][0], self.blinks)
        self.emit("tick")

    def toggle_running(self):
        self.running = not self.running
        self.emit("monitoring")

    def set_camera(self, active):
        self.camera_on = active
        if not active:
            self.clear_face_overlay()
            # Camara apagada no es una pausa válida.
            self.active_break = None
        self.emit("camera")

    def clear_face_overlay(self):
        self.face_overlay = FaceOverlay.empty()

    def update_face_overlay(self, overlay):
        # Dato de alta frecuencia: el widget lo lee directo. No va a la cola de
        # eventos de Tk para no llenarla con decenas de topics por segundo.
        self.face_overlay = overlay if overlay is not None else FaceOverlay.empty()

    def set_alert_dismissed(self, dismissed=True):
        self.alert_dismissed = dismissed
        self.emit("recommendations")

    def ordered_recommendations(self):
        priority = {"high": 0, "medium": 1, "low": 2}
        return sorted(
            self.recommendations,
            key=lambda item: (priority.get(item.severity, 3), item.created_at),
        )

    def visible_recommendations(self):
        return [
            item
            for item in self.ordered_recommendations()
            if item.id not in self.dismissed_ids and not self.is_snoozed(item.id)
        ]

    @property
    def snooze_minutes(self):
        try:
            return max(1, int(float(self.settings.get("alerts.snooze_minutes", 10))))
        except (TypeError, ValueError):
            return 10

    def is_snoozed(self, recommendation_id, now=None):
        until = self.snoozed_until.get(recommendation_id)
        return until is not None and (now or datetime.now()) < until

    def snooze_recommendation(self, recommendation_id, minutes=None, now=None):
        """Oculta la alerta unos minutos; si sigue activa, vuelve a avisar."""
        minutes = self.snooze_minutes if minutes is None else max(1, float(minutes))
        self.snoozed_until[recommendation_id] = (now or datetime.now()) + timedelta(minutes=minutes)
        self.emit("recommendations")

    def check_snoozes(self, now=None):
        """Libera las alertas cuyo tiempo de espera terminó. Devuelve sus ids."""
        if not self.snoozed_until:
            return []
        now = now or datetime.now()
        expired = [key for key, until in self.snoozed_until.items() if until <= now]
        if not expired:
            return []
        active = {item.id for item in self.recommendations}
        for key in expired:
            self.snoozed_until.pop(key, None)
            if key in active and key not in self.dismissed_ids:
                self._unsnoozed.append(key)
        self.emit("recommendations")
        if self._unsnoozed:
            self.emit("unsnoozed")
        return expired

    def take_unsnoozed(self):
        """Alertas que vuelven tras posponerse y siguen activas."""
        ids, self._unsnoozed = self._unsnoozed, []
        return [item for item in self.recommendations if item.id in ids]

    def primary_recommendation(self):
        visible = self.visible_recommendations()
        return visible[0] if visible else None

    def blink_rate_status(self, threshold):
        """Estado de la tasa frente al umbral; sin datos no es 'Normal'."""
        if self.blink_rate <= 0 or self.blink_elapsed_seconds <= 0:
            return "Sin datos"
        return "Baja" if self.blink_rate < float(threshold) else "Normal"

    def blink_rate_trend(self):
        """1 sube, -1 baja, 0 estable; compara la última muestra con las previas."""
        history = self.blink_rate_history
        if len(history) < 2:
            return 0
        previous = sum(history[:-1]) / len(history[:-1])
        difference = history[-1] - previous
        if difference > 1.0:
            return 1
        if difference < -1.0:
            return -1
        return 0

    def _sample_blink_rate(self):
        """Guarda una muestra cada 5 s para no llenar el historial con duplicados."""
        if self.blink_rate <= 0:
            return
        now = datetime.now()
        if self._last_rate_sample_at is not None:
            elapsed = (now - self._last_rate_sample_at).total_seconds()
            if elapsed < 5.0:
                return
        self.blink_rate_history.append(float(self.blink_rate))
        self._last_rate_sample_at = now
        if len(self.blink_rate_history) > 6:
            self.blink_rate_history.pop(0)

    def complete_recommendation(self, recommendation_id):
        self.recommendations = [item for item in self.recommendations if item.id != recommendation_id]
        self.dismissed_ids.discard(recommendation_id)
        self.snoozed_until.pop(recommendation_id, None)
        self.alert_dismissed = False
        self.emit("recommendations")

    def dismiss_recommendation(self, recommendation_id):
        self.dismissed_ids.add(recommendation_id)
        self.snoozed_until.pop(recommendation_id, None)
        self.alert_dismissed = True
        self.emit("recommendations")

    def resolve_recommendation(self, resolved):
        recommendation_id = getattr(resolved, "id", resolved)
        if recommendation_id is None:
            return
        before = len(self.recommendations)
        self.recommendations = [
            item for item in self.recommendations if item.id != recommendation_id
        ]
        self.dismissed_ids.discard(recommendation_id)
        self.snoozed_until.pop(recommendation_id, None)
        if len(self.recommendations) == before:
            return
        if not self.recommendations:
            self.alert_dismissed = False
        self.emit("recommendations")

    def add_recommendation(self, recommendation):
        if recommendation is None:
            return
        existing = next(
            (item for item in self.recommendations if item.id == recommendation.id),
            None,
        )
        if existing is not None:
            if existing == recommendation:
                return
            self.recommendations[self.recommendations.index(existing)] = recommendation
        else:
            self.recommendations.append(recommendation)
            self.alerts_received += 1
        self.dismissed_ids.discard(recommendation.id)
        self.alert_dismissed = False
        self.emit("recommendations")

    def update_blink_metrics(self, metrics):
        if metrics is None:
            return
        self.blinks = metrics.blinks
        self.blink_rate = metrics.blink_rate
        self._sample_blink_rate()
        visual_hold = (
            self._blink_visual_until is not None
            and datetime.now() < self._blink_visual_until
        )
        self.eyes_closed = True if visual_hold else metrics.eyes_closed
        self.ear = getattr(metrics, "ear", 0.0)
        self.blink_duration_ms = getattr(metrics, "mean_blink_duration_ms", 0.0)
        self.inter_blink_seconds = getattr(metrics, "inter_blink_seconds", 0.0)
        self.perclos = getattr(metrics, "perclos", 0.0)
        self.blink_elapsed_seconds = getattr(metrics, "elapsed_seconds", 0.0)
        self.long_closures = getattr(metrics, "long_closures", 0)
        self.confidence = getattr(metrics, "confidence", 1.0)
        self.calibration_progress = getattr(metrics, "calibration_progress", 1.0)
        if self.blink_history:
            self.blink_history[-1] = (self.blink_history[-1][0], self.blinks)
        self.emit("tick")

    def update_blink_event(self, event):
        if event is None:
            return
        self.last_blink_at = getattr(event, "timestamp", None)
        self.last_blink_kind = getattr(event, "kind", None)
        # El evento llega en tiempo real; el snapshot de métricas va cada 0,5 s
        # y puede perderse un parpadeo. Mantenemos los iconos cerrados 180 ms.
        self._blink_visual_until = datetime.now() + timedelta(milliseconds=180)
        self.eyes_closed = True
        self.emit("blink")

    def release_blink_visual(self):
        self._blink_visual_until = None
        if not self.eyes_closed:
            return
        self.eyes_closed = False
        self.emit("blink")

    def update_vision_status(self, status):
        if status is None:
            return
        self.vision_status = status
        self.calibration_progress = getattr(status, "calibration_progress", 1.0)
        # Desde cuándo la cámara no ve el rostro: la ventana de pausa muestra
        # el avance hacia los 20 s. Sin cámara o en modo simulado no cuenta.
        real = getattr(status, "backend", "") != "simulated" and getattr(self, "camera_on", True)
        if not real or getattr(status, "face_found", True):
            self.face_away_since = None
        elif self.face_away_since is None:
            self.face_away_since = getattr(status, "timestamp", None) or datetime.now()
        self.emit("vision")

    def update_exposure(self, metrics):
        if metrics is None:
            return
        self.session_seconds = metrics.session_seconds
        self.exposure.session_seconds = metrics.session_seconds
        self.exposure.continuous_seconds = metrics.continuous_seconds
        self.exposure.breaks_taken = metrics.breaks_taken
        self.emit("tick")

    def update_break_event(self, event):
        if event is None:
            return
        kind = getattr(event, "kind", "finished")
        if kind == "incomplete":
            # Volvió antes del mínimo: no es una pausa; la UI lo avisa.
            self.last_incomplete_break = event
            self.emit("break")
            return
        self.last_incomplete_break = None
        if kind == "started":
            self.active_break = event
        else:
            self.active_break = None
            self.last_break_at = getattr(event, "timestamp", None)
            self.break_history.insert(0, event)
            del self.break_history[20:]
        self.emit("break")

    def update_presence(self, event):
        if event is None:
            return
        self.presence_state = event
        self.emit("presence")

    def update_ambient(self, reading):
        if reading is None:
            return
        # Guarda la lectura tal cual llega; el tick marca "Sin señal" si se vence.
        self.ambient = reading
        self.emit("ambient")

    def update_ambient_status(self, status):
        if status not in ("online", "offline"):
            return
        connected = status == "online"
        if getattr(self.ambient, "connected", True) == connected:
            return
        self.ambient = self.ambient.__class__(
            **{**self.ambient.__dict__, "connected": connected}
        )
        self.emit("ambient")

    def _ambient_stale_after_seconds(self):
        return float(self.settings.get("ambient.stale_after_seconds", 15))

    def _with_ambient_connection(self, reading):
        stale_after = self._ambient_stale_after_seconds()
        timestamp = getattr(reading, "timestamp", None)
        if timestamp is None:
            connected = False
        else:
            elapsed = (datetime.now() - timestamp).total_seconds()
            connected = stale_after > 0 and elapsed <= stale_after
        if getattr(reading, "connected", connected) == connected:
            return reading
        return reading.__class__(**{**reading.__dict__, "connected": connected})

    def _refresh_ambient_stale(self):
        reading = getattr(self, "ambient", None)
        if reading is None:
            return
        refreshed = self._with_ambient_connection(reading)
        if refreshed.connected == getattr(reading, "connected", None):
            return
        self.ambient = refreshed
        self.emit("ambient")
