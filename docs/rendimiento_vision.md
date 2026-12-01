# Rendimiento de visión: resolución, FPS y consumo

Informe del riesgo *"consumo de CPU/RAM que congele la UI"* del
[Acta de Constitución](Acta_de_Constitución_de_Proyecto.md) (mitigación: reducir
FPS/resolución) y del criterio E6 de
[Historias de Usuario](Historias_de_Usuario.md) ("si sube el uso de recursos,
reducir la frecuencia de análisis e indicarlo").

## Objetivo y umbral de aceptación

El sistema debe analizar la mirada sin degradar el trabajo del usuario. Se fijó
como objetivo, **medido en el proceso de Blinky**:

| Métrica | Objetivo | Resultado |
| --- | --- | --- |
| CPU media del proceso | < 30 % de **un** núcleo | 7,2 % (pipeline) / 20,3 % (app completa) |
| Memoria residente pico (RSS) | < 300 MB | 198 MB (pipeline) / 245 MB (app completa) |
| Análisis de visión | 10–15 fps sostenidos | 14,2 fps |
| Interfaz | sin bloqueos; cámara y overlay siguen activos | verificado en ejecución de 16,5 s |

## Equipo donde se midió

| Dato | Valor |
| --- | --- |
| Procesador | Intel Core i5-12450H (8 núcleos / 12 hilos) |
| Memoria | 15,7 GB |
| Sistema | Windows 11 Home 10.0.26300 |
| Python | 3.12.10 (`.venv`), MediaPipe 1.2.3, OpenCV headless 4.x |
| Fecha | 2026-11-30 |

## Cambios aplicados

| Parámetro | Antes | Ahora | Efecto |
| --- | --- | --- | --- |
| `camera.width x height` | 1280x720 | **640x480** | 4x menos píxeles decodificados, convertidos y copiados por cuadro (~2,7 MB → ~0,9 MB por buffer RGB). |
| `camera.fps` | 30 | **15** | El hilo de captura espacia las lecturas; DirectShow suele ignorar `CAP_PROP_FPS`, así que el freno está en `CameraStream._read_loop`. |
| `runtime.frame_interval_ms` | 40 (25 fps) | **50** (sondeo 20 fps) | Con cámara a 15 fps da ~14 fps efectivos de análisis (el sondeo a 10 ms redondea hacia abajo). |
| `runtime.max_frame_interval_ms` | – | **100** | Suelo de 10 fps; 24 muestras de calibración caben en 4 s. |
| `runtime.cpu_duty_target` | – | **0,25** | Si un fotograma cuesta más de 25 % del intervalo, se baja la frecuencia. |
| `runtime.adaptive_vision` | – | **true** | `VisionBudget` ajusta el intervalo con media móvil, histéresis y enfriamiento de 1 s. |
| `vision.processing_width` | 640 (con resize) | 640 (sin resize) | La cámara ya entrega 640 de ancho: se elimina la copia `cv2.resize`. |
| `vision.overlay_publish_seconds` | 0,05 | **0,10** | Mitad de eventos `vision.landmarks`; el feed sigue dibujándose en cada cuadro nuevo. |

La precisión no cambia porque el EAR es una razón de distancias normalizadas y
los landmarks se publican en coordenadas 0..1. El coste es resolución temporal:
con 10 fps dos cuadros cerrados son ~200 ms, así que se conserva 15 fps como
funcionamiento normal y 10 fps solo como modo ahorro. El overlay de la UI
sigue mostrando la resolución y los FPS reales; si se activa el modo ahorro,
el panel ocular añade `· ahorro N fps`.

## Cómo se midió

Scripts de `tools/` (sin dependencias nuevas; usan `time.process_time()` y
contadores nativos de memoria):

```powershell
# Comparación controlada: captura un cuadro real y lo repite a la tasa objetivo.
python tools\perf_vision.py --profile baseline --seconds 20 --warmup 3 --replay
python tools\perf_vision.py --profile tuned   --seconds 20 --warmup 3 --replay

# Verificación del modo ahorro: simula un detector 30 ms más caro.
python tools\perf_vision.py --profile tuned --seconds 12 --warmup 2 --replay --extra-cost-ms 30

# Aplicación completa (Tk + cámara + MediaPipe), cierra sola a los 15 s.
python tools\perf_app.py --seconds 15

# Cámara real en vivo (no guarda imágenes).
python tools\perf_vision.py --profile tuned --seconds 20 --camera
```

`--extra-cost-ms` simula **latencia**, no CPU: sirve para comprobar que el
presupuesto reacciona, no para medir consumo.

## Resultados

### Pipeline de visión, cuadro real repetido (20 s)

| Perfil | Captura | CPU (% de un núcleo) | RSS pico | Análisis | Coste/fotograma medio (p95) |
| --- | --- | --- | --- | --- | --- |
| Anterior | 1280x720@30, 25 fps fijos | **19,2 %** | 201 MB | 18,8 fps | 6,94 ms (10,85 ms) |
| Ajustado | 640x480@15, 50 ms + adaptación | **7,2 %** | 198 MB | 14,2 fps | 4,46 ms (6,49 ms) |

Reducción: **-62 % de CPU** y **-36 % de coste por fotograma**, manteniendo
una tasa de análisis suficiente para detectar parpadeos. La RSS está dominada
por el modelo `face_landmarker.task` y el runtime de TFLite, no por los buffers
de imagen, por eso apenas cambia.

### Modo ahorro forzado (12 s, +30 ms por fotograma)

| Intervalo final | Análisis | `degraded` |
| --- | --- | --- |
| 100 ms (10 fps) | 7,7 fps | `true` |

El presupuesto detectó el encarecimiento, pasó del intervalo base de 50 ms al
techo de 100 ms y lo indicó en `vision.status.degraded`; al volver a costes
normales regresa a 50 ms (cubierto por `tests/test_vision_budget.py`).

### Aplicación completa (16,5 s, cámara real)

| CPU (% de un núcleo) | CPU (% de 12 hilos) | RSS pico | Resultado |
| --- | --- | --- | --- |
| 20,3 % | ~1,7 % | 245 MB | Ventana, cámara, overlay y métricas sin bloqueos; cierre limpio. |

### Observación sobre la cámara de este equipo

La webcam disponible entrega ~0,9 fps incluso a 640x480, tanto antes como
después del cambio (medido con `CameraStream`, 5 s de ventana). Es una
limitación del dispositivo, no del pipeline: con `--camera` se analizan ~16
cuadros en 20 s y la CPU baja al 4,5 %, mientras que con `--replay` se sostiene
la tasa objetivo. Por eso la comparación de CPU se hace con `--replay` y la
prueba de sistema completo con la cámara real.

## Reproducción en el equipo objetivo

1. Activar `.venv` y ejecutar los cuatro comandos anteriores.
2. Comparar contra la tabla de objetivos. Si CPU > 30 % de un núcleo o RSS >
   300 MB, bajar `runtime.cpu_duty_target` a 0,20 y `camera.fps` a 10; el
   sistema avisará en el panel ocular cuando entre en modo ahorro.
3. Adjuntar los JSON generados por `--json` al informe de pruebas de
   rendimiento (EDT 1.9.6.1).

## Estado

Criterio de aceptación cumplido en el equipo medido: consumo documentado y
por debajo del objetivo, con el sistema completo corriendo sin degradar la UI.
La calibración, el EAR, los parpadeos y las 177 pruebas automáticas siguen
funcionando con la nueva configuración.
