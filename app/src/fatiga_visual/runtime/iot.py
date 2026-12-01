"""Cableado del nodo IoT (ESP32) al EventBus.

El cliente MQTT publica `ambient.reading` y `ambient.status` en el mismo bus
que consume la UI, el motor de decisión y el storage. El arranque es
automático: si el broker no está disponible el sistema sigue corriendo y el
panel muestra «Sin datos», nunca valores inventados.
"""

from fatiga_visual.ambient.mqtt_client import MqttAmbientClient


def start_mqtt(settings, bus):
    """Crea el cliente MQTT configurado; devuelve None si no aplica/falla.

    No conecta: el orquestador decide cuándo llamar a `client.start()` para que
    todos los consumidores del bus ya estén suscritos antes del primer mensaje.
    """
    if not settings.get("mqtt.enabled", False):
        return None
    try:
        client = MqttAmbientClient(
            bus,
            host=settings.get("mqtt.host", "127.0.0.1"),
            port=int(settings.get("mqtt.port", 1883)),
            topic=settings.get("mqtt.topics.ambient", "fatiga/ambient"),
            status_topic=settings.get("mqtt.topics.status", "fatiga/ambient/status"),
            keepalive=int(settings.get("mqtt.keepalive", 30)),
            qos=int(settings.get("mqtt.qos", 0)),
        )
        return client
    except Exception as exc:
        print(f"Aviso: MQTT no disponible: {exc}")
        return None
