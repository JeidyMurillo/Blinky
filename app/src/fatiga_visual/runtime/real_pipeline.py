"""Pipeline real de ejecución: ESP32 + cámara + storage + UI sobre el bus.

Es el grafo completo cuando `runtime.source: real`. Tiene un único punto de
arranque y no necesita que el usuario toque ningún control:

    ESP32 --MQTT--> MqttAmbientClient --ambient.reading--+
                                                        |
    cámara --> RuntimePipeline (visión + exposición + motor)
                    |                                   |
                    +-- blink.metrics / exposure.metrics --+--> EventBus
                                                           |
                                          +----------------+----------------+
                                          v                v                v
                                    AppState (UI)     DecisionEngine   storage (SQLite)

`RuntimePipeline` ya contiene visión, exposición y motor de decisión. Este
módulo añade los dos extremos que faltaban: el nodo IoT y el productor/consumidor
de storage y UI, todos conectados al mismo `EventBus`.

Responsabilidades del arranque (`start()`):
1. Suscribir AmbientState y storage ANTES de que llegue el primer mensaje MQTT.
2. Conectar el cliente MQTT del ESP32.
3. Abrir la cámara automáticamente (la hace RuntimePipeline) y marcarla como
   activa en AppState.
4. Arrancar el hilo de visión/exposición/decisión.

Si MediaPipe no está disponible se mantiene el comportamiento histórico de
caer a la fuente simulada, pero se avisa por consola y no se abre la cámara.
"""

from fatiga_visual.ambient.ambient_state import AmbientState
from fatiga_visual.core.events import EventBus
from fatiga_visual.core.preferences import camera_index
from fatiga_visual.runtime.iot import start_mqtt
from fatiga_visual.runtime.pipeline import RuntimePipeline
from fatiga_visual.runtime.simulated import SimulatedPipeline
from fatiga_visual.runtime.storage_wiring import start_storage
from fatiga_visual.ui.state import AppState
from fatiga_visual.vision.camera import CameraStream, pick_live_camera


class RealPipeline:
    """Construye, conecta y arranca todos los nodos del pipeline real."""

    def __init__(
        self,
        settings,
        bus=None,
        camera=None,
        ambient_state=None,
        mqtt_client=None,
        repository=None,
        state=None,
    ):
        self.settings = settings
        self.bus = bus if bus is not None else EventBus()
        self.source = "real"

        self.camera = camera if camera is not None else CameraStream(
            # La última cámara elegida solo si está en vivo: una virtual
            # apagada (DroidCam sin celular, OBS) entrega un cuadro fijo.
            index=pick_live_camera(camera_index(settings)),
            width=int(settings.get("camera.width", 1280)),
            height=int(settings.get("camera.height", 720)),
            fps=int(settings.get("camera.fps", 30)),
        )

        # La UI solo consume eventos: se crea antes de conectar cualquier fuente
        # para que no se pierda la primera lectura del ESP32 ni el primer frame.
        self.state = state if state is not None else AppState(
            settings,
            self.bus,
            simulate=False,
            seed_demo=False,
            camera_stream=self.camera,
        )

        self.ambient_state = ambient_state if ambient_state is not None else AmbientState(
            stale_after_seconds=int(settings.get("ambient.stale_after_seconds", 15))
        )
        self.bus.subscribe("ambient.reading", self.ambient_state.update)

        if repository is None:
            self.repository, self.session_id = start_storage(settings, self.bus)
        else:
            self.repository = repository
            self.session_id = getattr(repository, "session_id", None)

        self.mqtt_client = (
            mqtt_client if mqtt_client is not None else start_mqtt(settings, self.bus)
        )

        self.vision = RuntimePipeline(
            settings,
            self.bus,
            camera=self.camera,
            ambient_state=self.ambient_state,
            is_running=lambda: self.state.running,
        )
        self.real_vision = bool(self.vision.available)
        if not self.real_vision:
            detail = getattr(self.vision.detector, "error", "")
            print(
                "Aviso: el detector de visión no está disponible; "
                f"se usa la fuente simulada. {detail}"
            )
            self.vision.stop()
            self.vision = SimulatedPipeline(
                settings,
                self.bus,
                ambient_state=self.ambient_state,
                is_running=lambda: self.state.running,
                simulate_ambient=self.mqtt_client is None,
            )

        self.auto_start_camera = bool(settings.get("runtime.auto_start_camera", True))
        self._started = False

    @property
    def running(self):
        return self._started

    def start(self):
        if self._started:
            return
        self._started = True

        # El orden importa: primero los consumidores del bus y después las
        # fuentes, para que ningún evento inicial quede sin procesar.
        if self.mqtt_client is not None:
            self.mqtt_client.start()
        if self.auto_start_camera and self.real_vision:
            # RuntimePipeline abre el dispositivo y es su dueño; aquí solo se
            # refleja el cambio en la UI para que nadie tenga que pulsar nada.
            self.state.set_camera(True)
        self.vision.start()

    def stop(self):
        if not self._started:
            return
        self._started = False
        self.vision.stop()
        if self.mqtt_client is not None:
            self.mqtt_client.stop()
        # La cámara la cierra RuntimePipeline cuando la abrió ella; si la abrió
        # la UI, MainWindow la libera al destruir la vista.
        self.state.set_camera(False)
        if self.repository is not None and hasattr(self.repository, "stop"):
            self.repository.stop()
