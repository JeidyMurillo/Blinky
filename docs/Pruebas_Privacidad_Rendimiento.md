# Pruebas de privacidad, CPU y memoria (SCRUM-49)

## Objetivo

Verificar que Blinky **no persiste vídeo ni imágenes** del usuario y medir **CPU y
memoria** con el sistema completo corriendo durante una sesión prolongada.

**Criterio de aceptación (Jira SCRUM-49):** evidencia de privacidad y mediciones de
CPU/memoria documentadas, sin fugas de memoria durante la sesión.

Relacionado con: HU-23 (*Proteger mi privacidad*), HU-24 (*Que el sistema no vuelva
lento mi computador*), riesgo R17 de [Gestión de Riesgos](Gestión_Riesgos.md),
entregables 1.8.2.1 y 1.9.6 de la [EDT](edt.md) y los objetivos de
[rendimiento_vision.md](rendimiento_vision.md).

## Resultado

| Criterio | Umbral | Resultado | Estado |
| --- | --- | --- | --- |
| Vídeo/imágenes persistidos | 0 | **0** llamadas a APIs de escritura de imagen/vídeo, **0** archivos multimedia nuevos, **0** BLOBs en SQLite | ✅ |
| CPU media del proceso (régimen estable) | < 30 % de un núcleo | **18,2 %** de un núcleo (p95 24,3 %) = **2,3 %** del equipo | ✅ |
| Memoria residente pico (RSS) | < 300 MB | **191,5 MB** | ✅ |
| Fuga de memoria | pendiente memoria privada < 10 MB/h | **+0,86 MB/h** (471,0 → 471,7 MB, primer vs último cuarto) | ✅ |
| Hilos / handles estables | sin crecimiento | 40–42 hilos, 801–810 handles (pendientes −0,9 y −0,3 por hora) | ✅ |
| Sistema funcionando toda la sesión | sin errores | 60 min, cámara `running` en las 699 muestras, 0 excepciones | ✅ |

**Conclusión:** el criterio de aceptación se cumple. Durante 60 minutos con el
sistema completo no se guardó ningún fotograma, el consumo quedó por debajo de
los objetivos y la memoria se mantuvo plana (sin fugas).

## Entorno de la prueba

| Dato | Valor |
| --- | --- |
| Fecha | 2026-12-05, 14:02:19 → 15:02:24 (60,0 min) |
| Equipo | 4 núcleos físicos / 8 lógicos, 23,8 GB RAM, Windows 11 Pro 10.0.22631 |
| Python | 3.10.0, MediaPipe 0.10.9, OpenCV 4.12.0 |
| Configuración | `app/config/settings.yaml` (640x480 @ 15 fps, visión adaptativa, calibración automática) |
| Sistema completo | cámara real + MediaPipe (`real_vision: true`) + exposición + motor de decisiones + MQTT (broker Mosquitto local + `tools/nodo_simulado.py`) + SQLite + interfaz Tk |
| Muestreo | cada 5 s con `psutil` (699 muestras); los primeros 6 min (10 %) se tratan como calentamiento |

Datos producidos por la sesión (prueba de que el sistema trabajó de verdad):
7 079 muestras de parpadeo, 7 079 de exposición, 1 795 lecturas ambientales y 19
recomendaciones guardadas en SQLite. La cámara entregó 12,8 fps de media
(12,4–13,0).

## Cómo se ejecutó

Desde la raíz del repositorio, con el broker MQTT local en marcha y **ninguna otra
instancia de Blinky abierta** (otra instancia retiene la cámara y la prueba solo
recibiría ~1 fps):

```powershell
python tools\soak_test.py --minutes 60 --interval 5 --sim-node --out docs\evidencias\scrum49
```

`tools/soak_test.py` construye el mismo grafo que `runtime.source: real`
(`RealPipeline` + `MainWindow`), cierra la ventana sola al terminar y escribe:

| Archivo | Contenido |
| --- | --- |
| [`evidencias/scrum49/summary.json`](evidencias/scrum49/summary.json) | resumen: equipo, filas en SQLite, estadísticas y pendientes |
| [`evidencias/scrum49/samples.csv`](evidencias/scrum49/samples.csv) | serie temporal: CPU, RSS, memoria privada, hilos, handles, fps, objetos Python |
| [`evidencias/scrum49/privacy.json`](evidencias/scrum49/privacy.json) | evidencia de privacidad (ver abajo) |
| [`evidencias/scrum49/soak_chart.png`](evidencias/scrum49/soak_chart.png) | gráfica de CPU y memoria |

La base de datos y la calibración de la prueba se escriben en un directorio
temporal (`%TEMP%\blinky_soak_*`), así que la prueba no altera `app/blinky.db`.
`psutil` solo lo necesita la herramienta, no la aplicación.

## Evidencia de privacidad

Se combinan cuatro comprobaciones: dos sobre la ejecución real de 60 min y dos
automatizadas que quedan como prueba de regresión.

### 1. Instrumentación en ejecución (sesión de 60 min)

Durante toda la sesión se interceptaron las APIs con las que se podría guardar
imagen o vídeo: `cv2.imwrite`, `cv2.imencode`, `cv2.VideoWriter`,
`cv2.VideoWriter_fourcc`, `PIL.Image.save`, `numpy.save`, `numpy.savez` y
`numpy.savez_compressed`.

**Resultado:** `persistence_api_calls: []` → **ninguna llamada**.

### 2. Archivos en disco tras la sesión

Se buscaron archivos creados o modificados durante la sesión en el proyecto, en
`%LOCALAPPDATA%\Blinky`, en `%TEMP%` y en las carpetas Vídeos e Imágenes del
usuario, y se registraron los archivos abiertos por el proceso en cada muestra.

| Comprobación | Resultado |
| --- | --- |
| Archivos multimedia nuevos (`.mp4 .avi .jpg .png .bmp .npy .raw`…) | **0** |
| Archivos multimedia abiertos por el proceso | **0** |
| Archivos que Blinky abrió | modelo `face_landmarker.task` (solo lectura), `soak.db` (+ `-wal`/`-shm`) y una caché de fuentes de Windows |
| Archivos que Blinky escribió | `soak.db` (1,5 MB) y `calibration.json` (258 bytes) |
| Otros cambios en `%TEMP%` | `*.tmp` con nombre GUID y `cv_debug.log` (registro JSON de extensiones del navegador): de otros procesos, ninguno abierto por Blinky ni multimedia |

Contenido completo de la calibración guardada (solo números):

```json
{"threshold": 0.1579, "ready": true,
 "stats": {"samples": 57, "elapsed_seconds": 4.02, "median": 0.2582,
           "open_ear_p75": 0.2632, "deviation": 0.0097, "threshold": 0.1579},
 "updated_at": "2026-12-05T15:02:23"}
```

### 3. Base de datos SQLite

| Comprobación | Resultado |
| --- | --- |
| Columnas declaradas `BLOB` | **0** |
| Valores de tipo `blob` almacenados | **0** |
| Texto más largo almacenado | 176 caracteres (mensajes de recomendación) |
| Tablas con datos | `blink_samples`, `exposure_samples`, `ambient_samples`, `recommendations`, `sessions` |

Lo único que se guarda son números (parpadeos, EAR, PERCLOS, tiempos, lux,
temperatura, humedad) y textos de recomendación, tal como pide HU-23.

### 4. Prueba automatizada de regresión

[`app/tests/test_privacy.py`](../app/tests/test_privacy.py) (4 casos, pasan):

| Caso | Qué verifica |
| --- | --- |
| `test_source_has_no_image_or_video_writers` | Ningún módulo de `app/src` usa `imwrite`, `VideoWriter`, `imencode`, `np.save*`, `tofile`, `pickle.dump` ni `Image.save`. |
| `test_database_schema_has_no_blob_columns` | El esquema SQLite no tiene columnas BLOB. |
| `test_calibration_file_only_contains_numeric_statistics` | La calibración solo guarda umbral, estado, estadísticas numéricas y fecha (< 1 KB). |
| `test_full_pipeline_never_writes_frames` | El pipeline real completo procesa fotogramas con contenido, con las APIs de escritura vigiladas: ninguna se llama, en disco solo aparecen la base y la calibración, y ningún fragmento del fotograma aparece dentro de esos archivos. |

```powershell
cd app
python -m pytest tests\test_privacy.py -v
```

### Transmisión a la red

El único tráfico de red de la aplicación es MQTT con el broker local
(`127.0.0.1:1883`). La app **se suscribe** a `fatiga/ambient` y a
`fatiga/ambient/status`, y solo recibe lecturas numéricas del ESP32. La app no
publica nada por MQTT (`app/src` no llama a `client.publish`) y ninguna ruta del
código codifica fotogramas: el análisis estático del punto 4 descarta las APIs
que codificarían una imagen (`imencode`). La única descarga es el modelo de
MediaPipe la primera vez (`vision.allow_model_download`), que es una lectura y
en esta prueba estaba desactivada.

## Mediciones de CPU y memoria

![CPU y memoria durante la sesión de 60 minutos](evidencias/scrum49/soak_chart.png)

Régimen estable (minutos 6–60, 630 muestras):

| Métrica | Media | p50 | p95 | Máx. | Mín. |
| --- | --- | --- | --- | --- | --- |
| CPU del proceso (% de un núcleo) | 18,2 | 17,9 | 24,3 | 39,1 | 8,2 |
| CPU del proceso (% del equipo, 8 hilos) | 2,3 | 2,2 | 3,0 | 4,9 | 1,0 |
| CPU total del equipo (%) | 4,5 | 3,6 | 10,3 | 28,9 | 1,6 |
| RSS / working set (MB) | 175,6 | 182,2 | 186,3 | 191,5 | 156,6 |
| Memoria privada (MB) | 471,4 | 471,1 | 473,1 | 477,6 | 467,0 |
| Hilos | 40,5 | 40 | 42 | 42 | 40 |
| Handles | 804,5 | 804 | 807 | 810 | 801 |
| FPS de la cámara | 12,8 | 12,8 | 12,9 | 13,0 | 12,4 |

Incluido el calentamiento, la CPU media de toda la sesión fue 18,5 % de un núcleo
y el pico de RSS fue 191,5 MB. Los picos de CPU (39–43 %) son muestras
aisladas de 5 s que vuelven enseguida a la media. No hay un aumento sostenido.

### Análisis de fugas de memoria

Se ajustó una recta (mínimos cuadrados) a cada serie después del calentamiento:

| Serie | Pendiente | Primer cuarto → último cuarto |
| --- | --- | --- |
| Memoria privada (commit) | **+0,86 MB/h** | 471,0 → 471,7 MB |
| RSS | −34,5 MB/h | 183,8 → 161,3 MB |
| Hilos | −0,86 /h | 40,7 → 40,3 |
| Handles | −0,34 /h | 804,2 → 804,5 |
| Objetos Python vivos | +370 /h | ~101 300 (variación < 0,7 %) |

- La **memoria privada** es el indicador de fugas: es la memoria reservada por el
  proceso aunque Windows la saque del working set. Su crecimiento es de 0,7 MB en
  una hora (0,15 %), dentro del ruido y muy por debajo del umbral de 10 MB/h.
- El **RSS baja** de forma escalonada en el minuto 41 (~182 → ~160 MB). Es Windows
  recortando el working set de páginas poco usadas, no memoria liberada ni
  perdida: la memoria privada no cambia en ese momento.
- **Hilos y handles** constantes: no se acumulan hilos de captura, conexiones
  MQTT ni cursores SQLite.
- Los **objetos Python** se mantienen en ~101 000: no crecen listas, colas ni
  historiales en memoria.

**Veredicto:** sin fugas de memoria durante la sesión.

### Comparación con mediciones anteriores

| Medición | Duración | CPU (% de un núcleo) | RSS pico |
| --- | --- | --- | --- |
| [rendimiento_vision.md](rendimiento_vision.md), app completa (otro equipo, sin storage ni MQTT) | 16,5 s | 20,3 % | 245 MB |
| **SCRUM-49, sistema completo con storage + MQTT** | **60 min** | **18,2 %** | **191,5 MB** |

Los valores son coherentes con la medición corta: activar storage y MQTT no
añade un coste apreciable y el consumo no se degrada en una sesión larga.

## Limitaciones

- La medición se hizo en un solo equipo. En equipos con menos núcleos la CPU,
  expresada como % de un núcleo, debería ser similar, pero pesará más sobre el
  total del equipo.
- La fuente ambiental fue `tools/nodo_simulado.py` (mismo contrato MQTT que el
  ESP32). El firmware no influye en el consumo del proceso de escritorio.
- Los FPS medidos (12,8) quedan por debajo de los 15 configurados. Es la tasa
  que entregó la webcam con su exposición automática en esas condiciones de luz,
  no el modo ahorro de `VisionBudget`.
- La prueba de 60 min se ejecutó con Python 3.10 / MediaPipe 0.10.9 del sistema;
  las mediciones de `rendimiento_vision.md` usan Python 3.12 / MediaPipe 1.2.3.
