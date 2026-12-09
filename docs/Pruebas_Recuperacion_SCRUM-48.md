# Pruebas de recuperación ante fallos (SCRUM-48)

## Objetivo

Probar caída de Wi-Fi, caída del broker, falla del BH1750/SHT31, pérdida de
cámara y reinicio del sistema.

**Criterio de aceptación (Jira SCRUM-48):** el sistema se recupera sin
reiniciar manualmente, la UI indica el fallo y no se pierde la información ya
almacenada.

## Metodología

Las pruebas se hicieron el 2026-12-08 con el sistema real: nodo ESP32-S3 con
BH1750 + SHT31 en protoboard, Mosquitto como servicio de Windows y la app en
modo real (`python -m fatiga_visual.main`) guardando en `app/blinky.db`.

`tools/monitor_fallos.py` registró con hora cada mensaje MQTT del nodo y el
número de filas de `ambient_samples`, `blink_samples` y `sessions`. El
registro completo está en `docs/evidencias/scrum48/monitor_fallos.txt`; los
marcadores `=====` indican cuándo empezó cada escenario.

Además, `app/tests/test_resilience_cases.py` cubre los cinco escenarios de
forma automatizada (290 pruebas en verde en la suite completa).

## Resultados

| # | Escenario | Cómo se provocó | UI indica el fallo | Recuperación sin reinicio manual | Datos guardados | Resultado |
|---|---|---|---|---|---|---|
| 1 | Caída del enlace Wi-Fi del nodo | ESP32 en reset sostenido 60 s (09:40:46) | "Sin señal" cuando el broker publica `offline` por LWT, a los 45 s (09:41:31). Con la corrección 4 aparece a los 15 s | El nodo vuelve solo: `online` 09:41:52 y lecturas desde 09:41:53 | 454 → 468 lecturas, sin pérdidas | ✅ |
| 2 | Caída del broker | `net stop mosquitto` / `net start mosquitto` (09:43:10 → 09:43:51) | "Sin señal" (`offline`) | ESP32 y app reconectan solos: la app deja de guardar a las 09:43:09 (497) y retoma a las 09:43:51 (498) | Sin pérdidas | ✅ |
| 3 | Falla de sensor | SDA (GPIO 8) desconectado 20 s (10:06:16 → 10:06:36) | "Sin señal" a los 15 s sin lecturas, aunque el nodo siga `online` | Lecturas reales al reconectar (10:06:36), sin reiniciar | 760 → 775 lecturas, sin pérdidas | ✅ (tras correcciones) |
| 4 | Pérdida de cámara | No se pudo provocar en hardware: la cámara de pruebas está fallando | La cámara pasa a ERROR tras 30 lecturas fallidas y la vista muestra el error (prueba automatizada) | Botón "Activar cámara"; no requiere reiniciar la app | Sin pérdidas (prueba automatizada) | ⚠️ Solo automatizada |
| 5 | Reinicio del sistema | Cierre de la app (09:46:45) y reapertura (09:53:35) | — | Sesión nueva (19) sin intervención en la base | 563 lecturas ambientales y 64 560 de parpadeo intactas | ✅ |

## Fallos encontrados y corregidos

1. **Lux al azar tras reconectar el SDA.** El BH1750 devolvía el segundo byte
   repetido (`0xE1E1`, `0x7474`…), es decir, 0 a 54 000 lux con 15 lux reales.
   Causa: bus I2C marginal en la protoboard (flancos lentos de SDA); a 100 kHz
   la lectura se corrompe. Corrección en `firmware/esp32/src/main.cpp`: bus a
   10 kHz y descarte de tramas con `hi == lo`.
2. **El firmware publicaba datos inventados.** Si el BH1750 fallaba se
   publicaba `"lux": 0` como válido, y la basura del punto 1 también. Ahora
   solo se publica si los dos sensores leen bien; el contrato exige los tres
   campos, así que un sensor fallido deja de publicar y la app lo marca
   "Sin señal".
3. **Un sensor ausente al arrancar no se reintentaba.** `bhOk`/`shtOk` solo se
   calculaban en `setup()`. Ahora cada ciclo vuelve a intentar ambos sensores.
4. **La UI quedaba congelada si fallaba solo un sensor.** El nodo sigue
   `online` y deja de publicar, así que no llegaba ningún `offline` y la app
   mostraba el último valor sin aviso. `AppState.tick()` marca ahora la lectura
   como desconectada cuando supera `ambient.stale_after_seconds` (15 s).
   Prueba: `test_3b_sensor_stops_publishing_while_node_online_ui_marks_stale`.
5. **`AmbientState` nunca vencía con `stale_after_seconds=0`.** En Windows el
   reloj avanza de a ~15 ms y la comparación `<=` daba 0 s como vigente. Se
   cambió a `<`.
6. **`test_resilience_cases.py` fallaba en la suite completa** (`TclError:
   image "pyimage6" doesn't exist`): los iconos cacheados apuntaban a la
   ventana Tk de otra clase de pruebas. La clase limpia `ICON_CACHE` al empezar.

## Limitaciones

- La pérdida de cámara solo está cubierta por la prueba automatizada; falta
  repetirla con una cámara que funcione (desconectar la webcam USB y pulsar
  "Activar cámara").
- La caída de Wi-Fi se simuló dejando el ESP32 sin conexión (reset sostenido),
  no apagando el router; para la app el efecto es el mismo (el nodo desaparece
  sin desconexión limpia).
- El descarte `hi == lo` también rechaza lecturas reales exactamente en 0,
  214, 428… lux; con la mínima variación de luz la siguiente lectura es
  válida. Se puede quitar cuando el cableado sea definitivo (soldado).
