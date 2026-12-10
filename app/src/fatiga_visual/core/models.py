"""Modelos de datos compartidos por todo el sistema.

Qué va aquí:
- Contratos que cruzan módulos: visión -> decisión -> UI.
- Dataclasses inmutables para evitar acoplamientos y facilitar pruebas.

Flujo:
    Camera -> vision.blink_metrics -> BlinkMetrics -> decision.engine
    ESP32 -> MQTT -> ambient.mqtt_client -> AmbientReading -> decision.engine
    decision.engine -> Recommendation -> ui.state -> las 3 interfaces
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class BlinkMetrics:
    """Resultado del análisis de parpadeo de una ventana de tiempo.

    `blinks` es el acumulado de la sesión; el resto describe la ventana móvil.
    Los campos nuevos tienen valores por defecto para no romper a los
    consumidores que solo conocen los cuatro originales.
    """

    timestamp: datetime
    blinks: int
    blink_rate: float
    eyes_closed: bool = False
    ear: float = 0.0
    confidence: float = 1.0
    mean_blink_duration_ms: float = 0.0
    last_blink_duration_ms: float = 0.0
    inter_blink_seconds: float = 0.0
    perclos: float = 0.0
    long_closures: int = 0
    elapsed_seconds: float = 0.0
    calibration_progress: float = 1.0
    source: str = ""


@dataclass(frozen=True)
class ExposureMetrics:
    """Tiempo frente a la pantalla y pausas recomendadas."""

    timestamp: datetime
    session_seconds: int
    continuous_seconds: int
    breaks_taken: int
    break_due: bool = False
    user_present: bool = False


@dataclass(frozen=True)
class BreakEvent:
    """Pausa validada frente a la pantalla.

    `kind` es "started" cuando la ausencia supera el mínimo configurable,
    "finished" cuando el usuario vuelve a ser detectado e "incomplete" cuando
    volvió antes de cumplir el mínimo (la pausa no cuenta).
    """

    timestamp: datetime
    started_at: datetime
    kind: str = "finished"
    duration_seconds: float = 0.0
    continuous_before_seconds: float = 0.0


@dataclass(frozen=True)
class PresenceEvent:
    """Cambio de estado de presencia frente a la pantalla."""

    timestamp: datetime
    present: bool
    confidence: float = 1.0


@dataclass(frozen=True)
class AmbientReading:
    """Lectura validada del ESP32 recibida por MQTT."""

    timestamp: datetime
    lux: float
    temperature_c: float
    humidity: float
    connected: bool = True


@dataclass(frozen=True)
class Recommendation:
    """Alerta o recomendación generada por el motor de reglas."""

    id: str
    title: str
    message: str
    severity: str
    action: str = "Ver recomendaciones"
    created_at: datetime = field(default_factory=datetime.now)
    active: bool = True


@dataclass(frozen=True)
class RecommendationResolved:
    """Alerta retirada por el motor cuando la condición desaparece."""

    id: str
    resolved_at: datetime = field(default_factory=datetime.now)


@dataclass(frozen=True)
class VisionFrame:
    """Fotograma + landmarks listos para el detector de parpadeo.

    `blink_score` viene de las blendshapes de MediaPipe (eyeBlinkLeft/Right)
    y se usa como señal auxiliar del EAR. Puede ser None si el backend no las
    produce.
    """

    timestamp: datetime
    image: Any
    landmarks: Any = None
    blink_score: float | None = None
    confidence: float = 1.0


@dataclass(frozen=True)
class FaceOverlay:
    """Puntos faciales normalizados (0..1) para dibujar sobre el video.

    Corresponden al fotograma que `CameraStream` ya entrega a la UI (volteado
    horizontalmente). La UI solo los escala al tamaño del widget, así que no
    necesita MediaPipe ni el modelo. Una instancia vacía significa "sin rostro".
    """

    timestamp: datetime
    oval: tuple[tuple[float, float], ...] = ()
    left_eye: tuple[tuple[float, float], ...] = ()
    right_eye: tuple[tuple[float, float], ...] = ()
    irises: tuple[tuple[float, float], ...] = ()

    @property
    def visible(self):
        return bool(self.oval or self.left_eye or self.right_eye)

    @classmethod
    def empty(cls):
        return cls(timestamp=datetime.now())


@dataclass(frozen=True)
class BlinkEvent:
    """Evento puntual de parpadeo o cierre prolongado."""

    timestamp: datetime
    kind: str
    ear: float
    duration_ms: float = 0.0
    confidence: float = 1.0


@dataclass(frozen=True)
class VisionStatus:
    """Estado del detector de visión para mostrarlo en la UI."""

    timestamp: datetime
    backend: str
    available: bool
    face_found: bool
    calibrating: bool = False
    calibration_progress: float = 1.0
    threshold: float = 0.21
    message: str = ""
    processing_fps: float = 0.0  # frecuencia real de análisis de visión
    degraded: bool = False       # True cuando el presupuesto bajó a modo ahorro
