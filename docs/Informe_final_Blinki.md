# INFORME FINAL DEL PROYECTO BLINKY
## Sistema inteligente para la prevención de fatiga visual

**Fecha de entrega:** 10 de diciembre de 2026  
**Proyecto:** Blinky – Monitor de fatiga ocular  
**Gerente del proyecto:** Karol Nasner  
**Cliente:** Oscar Eduardo Materon  
**Docente evaluador:** Álvaro Salazar Victoria  

**Equipo de desarrollo:**

- Karol Burbano – Gestión dess

# 3. Objetivos del proyecto

## 3.1. Objetivo general

Desarrollar un sistema inteligente para la prevención de la fatiga visual mediante la detección de parpadeos, el monitoreo del tiempo de exposición a pantallas y la medición de condiciones ambientales, proporcionando recomendaciones preventivas a través de una interfaz gráfica de escritorio.

## 3.2. Objetivos específicos

1. Implementar un módulo de visión artificial capaz de detectar parpadeos mediante el procesamiento de imágenes capturadas por la cámara del computador.
2. Integrar un nodo IoT basado en ESP32 y sensores ambientales para obtener mediciones de iluminación, temperatura y humedad relativa.
3. Desarrollar un motor de decisión que combine las métricas visuales, el tiempo de exposición y las condiciones ambientales para generar recomendaciones.
4. Construir un dashboard que permita visualizar métricas, estados ambientales, estadísticas y alertas en tiempo real.
5. Implementar mecanismos de almacenamiento y consulta de información, garantizando que los datos visuales del usuario no sean almacenados.
6. Validar el funcionamiento del sistema mediante pruebas de exactitud, latencia, coherencia lógica, rendimiento, privacidad y recuperación ante fallos.

# 4. Alcance del sistema

El proyecto contempla el desarrollo de un prototipo funcional que integra componentes de software y hardware.

Dentro del alcance se encuentran:

- Captura y procesamiento local de imágenes mediante la cámara del computador.
- Detección de rostro y puntos de referencia faciales.
- Cálculo del EAR y detección de parpadeos.
- Calibración del umbral de detección según las características del usuario.
- Monitoreo del tiempo de exposición continua a la pantalla.
- Identificación de pausas y aplicación de la regla 20-20-20.
- Medición de iluminación, temperatura y humedad relativa mediante sensores conectados a un ESP32.
- Transmisión de información ambiental mediante MQTT.
- Evaluación de condiciones mediante un motor de reglas.
- Visualización de recomendaciones y estadísticas.
- Almacenamiento de métricas y registros mediante SQLite.

El proyecto no contempla realizar diagnósticos médicos, identificar enfermedades oftalmológicas ni sustituir evaluaciones realizadas por profesionales de la salud. Tampoco incluye el almacenamiento de videos o imágenes del usuario.

# 5. Arquitectura del sistema

## 5.1. Descripción general

Blinky utiliza una arquitectura modular basada en la separación de responsabilidades. Los diferentes componentes se comunican mediante un mecanismo de publicación y suscripción de eventos denominado `EventBus`.

Esta estructura permite que los módulos de visión artificial, exposición, ambiente, decisión, almacenamiento e interfaz gráfica funcionen de manera desacoplada, facilitando su mantenimiento, integración y validación.

La arquitectura está organizada en los siguientes módulos:

| Módulo | Responsabilidad |
|---|---|
| `core` | Define modelos, configuraciones y el EventBus. |
| `vision` | Captura imágenes, identifica landmarks, calcula EAR y detecta parpadeos. |
| `exposure` | Controla el tiempo de exposición, presencia y pausas. |
| `ambient` | Recibe y valida los datos ambientales provenientes del ESP32 mediante MQTT. |
| `decision` | Evalúa las reglas y genera recomendaciones. |
| `runtime` | Integra los componentes y administra el flujo de ejecución. |
| `storage` | Gestiona la base de datos SQLite y las consultas históricas. |
| `ui` | Contiene las vistas, paneles y componentes de la interfaz gráfica. |
| `firmware` | Contiene el programa del ESP32 y la comunicación con los sensores. |
| `contracts` | Define los contratos de comunicación MQTT y los esquemas de validación. |

## 5.2. Flujo de información

El funcionamiento general del sistema sigue el siguiente proceso:

1. La cámara del computador captura los fotogramas del usuario.
2. El módulo de visión artificial procesa las imágenes mediante MediaPipe y OpenCV.
3. Se identifican los puntos de referencia faciales y se calcula el EAR para determinar el estado de los ojos.
4. El módulo de exposición registra el tiempo de permanencia frente a la pantalla y las pausas realizadas.
5. Paralelamente, el ESP32 obtiene las mediciones de iluminación, temperatura y humedad.
6. Los datos ambientales son enviados mediante MQTT al computador.
7. El módulo de integración recibe las diferentes métricas y las distribuye mediante el EventBus.
8. El motor de decisión analiza las condiciones y determina si es necesario generar una recomendación.
9. El dashboard recibe los eventos y actualiza los paneles correspondientes.
10. Las métricas y recomendaciones relevantes se almacenan en SQLite para su posterior consulta.

### Diagrama de arquitectura

```mermaid
flowchart TD
    A["Cámara del computador"] --> B["Visión artificial"]
    B --> C["EAR y detección de parpadeos"]
    B --> D["Módulo de exposición"]
    
    E["ESP32 + BH1750 + SHT31"] --> F["Comunicación MQTT"]
    F --> G["Módulo ambiental"]
    
    C --> H["Runtime / EventBus"]
    D --> H
    G --> H
    
    H --> I["Motor de decisión"]
    I --> J["Recomendaciones"]
    
    H --> K["Dashboard"]
    J --> K
    
    H --> L["Storage"]
    J --> L
    L --> M["Base de datos SQLite"]
    
    M --> N["Estadísticas e historial"]
    N --> K
```

## 5.3. Módulo de visión artificial

El módulo de visión artificial es responsable de analizar el comportamiento de los ojos mediante la cámara del computador.

Para ello se utilizan las siguientes tecnologías:

- **OpenCV:** permite capturar y procesar los fotogramas provenientes de la cámara.
- **MediaPipe Face Landmarker:** identifica puntos de referencia faciales y proporciona información sobre la ubicación de los ojos.
- **Eye Aspect Ratio (EAR):** permite calcular la relación entre las distancias verticales y horizontales del ojo para identificar cuándo se encuentra abierto o cerrado.
- **EMA (Exponential Moving Average):** suaviza las variaciones de la señal EAR.
- **BlinkDetector:** identifica los parpadeos mediante umbrales, histéresis y duración del cierre ocular.

El sistema utiliza una calibración individual para establecer un umbral de detección adaptado a las características del usuario y a las condiciones de iluminación.

Además, se calculan métricas como:

- Frecuencia de parpadeo por minuto.
- Duración promedio de los parpadeos.
- Intervalos entre parpadeos.
- PERCLOS, que representa la proporción de tiempo durante la cual los ojos permanecen cerrados.
- Cierres oculares prolongados.
- Nivel de confianza de las mediciones.

## 5.4. Módulo de exposición

Este módulo controla el tiempo que el usuario permanece frente a la pantalla.

Utiliza el seguimiento de presencia para determinar si existe una persona frente a la cámara y contabiliza el tiempo de exposición continua.

También incorpora la regla 20-20-20, que recomienda realizar una pausa visual después de 20 minutos de exposición continua, dirigiendo la mirada durante 20 segundos hacia un objeto situado aproximadamente a 20 pies de distancia.

El sistema identifica las pausas válidas, reinicia el contador de exposición continua y conserva un historial de las pausas realizadas.

## 5.5. Módulo IoT y comunicación MQTT

El componente IoT utiliza un ESP32 conectado a dos sensores ambientales:

| Componente | Función |
|---|---|
| ESP32 | Procesamiento y transmisión de datos ambientales. |
| BH1750 | Medición de intensidad lumínica en lux. |
| SHT31 | Medición de temperatura y humedad relativa. |

La comunicación entre el ESP32 y el computador se realiza mediante el protocolo MQTT, utilizando un broker Mosquitto.

Se definieron los siguientes tópicos:

| Tópico | Función | QoS |
|---|---|---|
| `fatiga/ambient` | Transmisión de mediciones ambientales. | 0 |
| `fatiga/ambient/status` | Estado de conexión del nodo IoT. | 1 |
| `fatiga/test` | Pruebas de comunicación. | 0 |

Los datos transmitidos incluyen los valores de iluminación, temperatura, humedad y un número de secuencia.

También se implementó el mecanismo Last Will and Testament (LWT), que permite notificar el estado de desconexión del dispositivo.

Los datos recibidos son validados mediante un esquema JSON antes de ser utilizados por el resto del sistema.

## 5.6. Motor de decisión

El motor de decisión combina las métricas obtenidas por los diferentes módulos para determinar si existen condiciones que requieran una recomendación.

Su funcionamiento está basado en reglas deterministas cuyos umbrales se encuentran configurados en `app/config/settings.yaml`.

Entre las condiciones evaluadas se encuentran:

| Regla | Condición evaluada | Recomendación |
|---|---|---|
| Parpadeo bajo | Frecuencia de parpadeo inferior al umbral durante el periodo establecido. | Recomendar una pausa visual. |
| Regla 20-20-20 | Tiempo continuo frente a la pantalla igual o superior a 20 minutos. | Realizar una pausa visual. |
| Iluminación baja | Nivel de iluminación inferior al rango establecido. | Aumentar la iluminación del espacio. |
| Iluminación alta | Nivel de iluminación superior al rango establecido. | Reducir la iluminación excesiva. |
| Temperatura elevada | Temperatura superior al rango configurado. | Mejorar la ventilación. |
| Humedad baja | Humedad relativa inferior al rango establecido. | Mejorar las condiciones ambientales. |
| Condición combinada | Frecuencia de parpadeo baja junto con iluminación inadecuada. | Generar una recomendación combinada de mayor prioridad. |
| Cierre ocular prolongado | PERCLOS o duración de cierres superiores a los umbrales. | Generar una alerta relacionada con el descanso visual. |

El motor también contempla periodos de gracia, niveles de confianza, ventanas de observación y mecanismos de enfriamiento (*cooldown*) para evitar la generación repetitiva de alertas.

Cuando una condición deja de cumplirse, el motor publica un evento de resolución para retirar la recomendación correspondiente del dashboard.

## 5.7. Dashboard e interfaz gráfica

La aplicación de escritorio fue desarrollada mediante Python, Tkinter y CustomTkinter.

Su interfaz se encuentra organizada en tres vistas principales:

1. **Monitoreo:** presenta el estado de la cámara, las métricas de parpadeo, el tiempo de exposición y las condiciones ambientales.
2. **Estadísticas:** permite consultar información histórica de las sesiones, parpadeos, pausas y alertas.
3. **Recomendaciones:** muestra las alertas generadas por el motor de decisión y permite realizar seguimiento de las recomendaciones.

La interfaz recibe los eventos mediante el estado compartido de la aplicación y los procesa en el hilo correspondiente a Tkinter, evitando que las operaciones de captura y comunicación bloqueen la visualización.

## 5.8. Almacenamiento de información

El sistema utiliza SQLite para almacenar información relacionada con las sesiones y las métricas generadas.

La base de datos contiene las siguientes tablas:

- `sessions`: información de las sesiones.
- `blink_samples`: muestras relacionadas con el parpadeo.
- `ambient_samples`: mediciones ambientales.
- `exposure_samples`: información del tiempo de exposición.
- `recommendations`: recomendaciones generadas por el motor.

También se implementaron vistas para facilitar la consulta de estadísticas diarias e históricas.

La interfaz no accede directamente a las consultas SQL, sino que utiliza el repositorio de almacenamiento como intermediario.

# 6. Tecnologías y herramientas utilizadas

| Tecnología o herramienta | Aplicación dentro del proyecto |
|---|---|
| Python | Lenguaje principal de desarrollo. |
| Tkinter / CustomTkinter | Construcción de la interfaz gráfica. |
| OpenCV | Captura y procesamiento de imágenes. |
| MediaPipe | Detección de puntos faciales. |
| NumPy | Operaciones y procesamiento numérico. |
| ESP32 | Dispositivo IoT para adquisición de datos ambientales. |
| BH1750 | Sensor de iluminación. |
| SHT31 | Sensor de temperatura y humedad. |
| MQTT / Mosquitto | Comunicación entre el ESP32 y el computador. |
| SQLite | Almacenamiento de métricas e historial. |
| PlatformIO | Desarrollo y compilación del firmware. |
| Git y GitHub | Control de versiones y trabajo colaborativo. |
| unittest / pytest | Ejecución de pruebas automatizadas. |

# 7. Resultados de las pruebas y validación

La validación del proyecto se realizó tomando como referencia los criterios de éxito definidos en el Acta de Constitución.

Se desarrollaron pruebas específicas para evaluar la exactitud del módulo de visión, la latencia de comunicación, el comportamiento del motor de decisión, la velocidad de actualización del dashboard, la recuperación ante fallos y el cumplimiento de los requisitos de privacidad y rendimiento.

## 7.1. Resumen de cumplimiento de los criterios de aceptación

| N.º | Criterio | Meta establecida | Resultado obtenido | Estado |
|---|---|---|---|---|
| 1 | Exactitud en la detección de parpadeos | ≥ 85 % | 85,1 % | Cumple |
| 2 | Latencia MQTT | P95 inferior a 2 segundos | 84,75 ms | Cumple |
| 3 | Coherencia del motor de decisión | ≥ 95 % en 20 casos | 100 % (20/20) | Cumple |
| 4 | Tiempo de despliegue de alertas | Menos de 1 segundo en ≥ 95 % de las pruebas | 100 % de las mediciones bajo 1 segundo | Cumple |
| 5 | Entrega del prototipo | Hasta el 10/12/2026 | Entregado el 10/12/2026 | Cumple |

Los cinco criterios de éxito establecidos en el Acta de Constitución fueron cumplidos según las evidencias documentadas en el Acta de Cierre.

## 7.2. Validación de exactitud en la detección de parpadeos (SCRUM-44)

**Objetivo:** comprobar que el sistema identifica correctamente los eventos de parpadeo mediante el procesamiento de imágenes y el cálculo del EAR.

**Criterio de aceptación:** alcanzar una exactitud igual o superior al 85 % en pruebas con usuarios.

### Metodología

La validación se realizó comparando los parpadeos identificados automáticamente por el sistema con un conteo manual utilizado como referencia.

Se utilizaron las herramientas:

- `tools/record_ear.py`: captura la señal EAR y permite etiquetar los cierres oculares reales.
- `tools/blink_eval.py`: compara los eventos detectados con los eventos etiquetados manualmente.

Se evaluaron tres usuarios, con dos sesiones por cada uno, para un total de seis sesiones y 84 parpadeos reales.

Para calcular la exactitud por evento se utilizaron los siguientes conceptos:

- TP: parpadeos reales detectados correctamente.
- FP: detecciones que no corresponden a un parpadeo real.
- FN: parpadeos reales que el sistema no logró detectar.

La métrica utilizada fue:

\[
Exactitud = \frac{TP}{TP+FP+FN}\times 100
\]

### Resultados obtenidos

| Métrica | Umbral calibrado | Umbral fijo 0,21 |
|---|---:|---:|
| Usuarios evaluados | 3 | 3 |
| Sesiones evaluadas | 6 | 6 |
| Parpadeos reales | 84 | 84 |
| TP | 74 | 77 |
| FP | 3 | 3 |
| FN | 10 | 7 |
| Exactitud | **85,1 %** | 88,5 % |
| Precisión | 96,1 % | 96,3 % |
| Recall | 88,1 % | 91,7 % |

### Análisis

El sistema alcanzó una exactitud global del 85,1 % utilizando el umbral calibrado, superando el mínimo establecido en el Acta de Constitución.

La precisión del 96,1 % indica que la mayoría de los eventos identificados como parpadeos correspondieron a eventos reales. Sin embargo, se presentaron diez falsos negativos, lo que evidencia que algunos parpadeos no fueron identificados correctamente.

Las sesiones con menor desempeño fueron las correspondientes a dos usuarios que presentaron umbrales EAR calibrados bajos, con resultados de 75 % y 64,3 % de exactitud.

La comparación con el umbral fijo de 0,21 mostró un resultado global de 88,5 %, superior al obtenido mediante calibración en este conjunto de sesiones. Esto demuestra que la calibración individual todavía requiere ajustes para determinados usuarios.

**Resultado:** se cumple el criterio de aceptación, aunque el resultado se encuentra cerca del límite mínimo establecido.

## 7.3. Validación de latencia de comunicación MQTT (SCRUM-45)

**Objetivo:** verificar que los datos ambientales enviados desde el ESP32 sean recibidos por el computador en un tiempo adecuado.

**Criterio de aceptación:** obtener una latencia inferior a dos segundos en el percentil 95 durante una prueba continua de diez minutos.

### Metodología

Se realizó una prueba con el ESP32 real, utilizando el broker Mosquitto y una herramienta de medición que envió mensajes de prueba y registró el tiempo de ida y vuelta.

La ejecución se realizó el 9 de diciembre de 2026, durante diez minutos continuos, enviando un mensaje por segundo.

### Resultados obtenidos

| Métrica | Resultado |
|---|---:|
| Duración | 10 minutos |
| Mensajes enviados | 600 |
| Mensajes recibidos | 600 |
| Mensajes perdidos | 0 |
| Latencia media | 30,37 ms |
| Latencia mediana | 19,83 ms |
| Latencia P95 | **84,75 ms** |
| Latencia mínima | 7,66 ms |
| Latencia máxima | 342,20 ms |

### Análisis

Los resultados evidencian que la comunicación entre el ESP32 y el computador presentó un comportamiento estable durante la prueba.

El 100 % de los mensajes enviados fue recibido, sin pérdidas registradas. Además, el percentil 95 fue de 84,75 ms, valor considerablemente inferior al límite máximo de dos segundos establecido en el Acta.

Es importante aclarar que la medición corresponde al recorrido completo de ida y vuelta entre el computador, el broker y el ESP32. Por lo tanto, representa una cota superior para estimar el tiempo de recepción de la información ambiental en el computador.

Durante la integración se identificaron problemas de comunicación en el bus I2C que ocasionaban lecturas incorrectas del sensor BH1750. Estos inconvenientes fueron corregidos mediante ajustes en la velocidad del bus y el descarte de tramas inválidas.

**Resultado:** se cumple el criterio de aceptación de latencia MQTT.

## 7.4. Validación del motor de decisión (SCRUM-46)

**Objetivo:** verificar que el motor de decisión evalúa correctamente las diferentes condiciones y genera las recomendaciones esperadas.

**Criterio de aceptación:** alcanzar al menos un 95 % de coherencia lógica en un conjunto de 20 casos de prueba.

### Metodología

Se diseñaron veinte escenarios que representan diferentes condiciones de funcionamiento del sistema.

Cada escenario define las métricas de entrada y la recomendación esperada. Posteriormente, se ejecutaron las pruebas utilizando los umbrales configurados para el funcionamiento real del sistema.

Los casos evaluaron:

- Frecuencia de parpadeo baja y normal.
- Periodos de calentamiento.
- Confianza insuficiente de las mediciones.
- Recuperación del comportamiento normal.
- Ausencia de muestras.
- Regla 20-20-20.
- Condiciones de iluminación baja y alta.
- Temperatura elevada.
- Humedad baja.
- Desconexión del nodo IoT.
- Ausencia de datos ambientales.
- Combinación de parpadeo bajo e iluminación inadecuada.
- PERCLOS elevado.
- Resolución de recomendaciones.

### Resultados obtenidos

| Indicador | Resultado |
|---|---:|
| Casos ejecutados | 20 |
| Casos coherentes | 20 |
| Casos fallidos | 0 |
| Coherencia lógica | **100 %** |
| Meta establecida | ≥ 95 % |

### Análisis

El motor de decisión obtuvo un resultado satisfactorio, ya que todos los casos evaluados generaron la salida esperada.

Se verificó que el sistema no genere alertas cuando los datos son insuficientes, que respete los periodos de gracia y que pueda resolver recomendaciones cuando desaparecen las condiciones que las originaron.

También se comprobó el funcionamiento conjunto de diferentes reglas, incluyendo la combinación de parpadeo bajo, iluminación inadecuada y tiempo prolongado frente a la pantalla.

La principal limitación de esta validación es que los veinte casos utilizan datos sintéticos. Por lo tanto, los resultados demuestran la coherencia lógica del motor, pero no representan por sí solos una validación clínica ni una evaluación exhaustiva de todas las condiciones ambientales posibles.

**Resultado:** se cumple el criterio de aceptación con un 100 % de coherencia lógica.

## 7.5. Validación del dashboard (SCRUM-47)

**Objetivo:** verificar que la interfaz gráfica presenta correctamente las métricas ambientales, visuales y las recomendaciones generadas por el motor de decisión.

**Criterio de aceptación:** mostrar las alertas en menos de un segundo en al menos el 95 % de veinte pruebas.

### Metodología

Se desarrollaron veinte casos de prueba que verifican el comportamiento de los paneles reales de la interfaz.

Cada escenario publica un evento en el EventBus y comprueba que el estado correspondiente se refleje correctamente en los componentes gráficos.

Las pruebas se ejecutaron cinco veces por caso, obteniendo cien mediciones por entorno.

Se evaluaron dos entornos:

- Computador de demostración con Windows 11.
- Contenedor Linux utilizando Xvfb.

### Resultados obtenidos

| Métrica | Windows 11 | Linux |
|---|---:|---:|
| Mediciones realizadas | 100 | 100 |
| Mediciones bajo 1 segundo | 100 | 100 |
| Porcentaje de cumplimiento | 100 % | 100 % |
| Percentil 95 | 13,37 ms | 13,93 ms |
| Tiempo máximo | 18,10 ms | 16,28 ms |

### Casos evaluados

Los escenarios contemplaron:

- Visualización de valores ambientales.
- Panel ambiental sin datos.
- Estado de desconexión del sensor.
- Condiciones ambientales dentro y fuera del rango.
- Recepción de métricas de parpadeo.
- Estado de ausencia de rostro.
- Recepción de recomendaciones.
- Visualización y resolución de alertas.
- Historial de pausas.
- Métricas de exposición.
- Ciclo completo de actualización de varios paneles.

### Análisis

Los resultados muestran que el dashboard presenta las actualizaciones de forma rápida y consistente en ambos entornos.

En Windows 11, las cien mediciones se realizaron en menos de un segundo, con un percentil 95 de 13,37 ms y un máximo de 18,10 ms.

En la aplicación real existe un mecanismo de notificación inmediata de eventos y un sondeo de respaldo cada 250 ms. Incluso considerando el tiempo de espera del sondeo y el tiempo de dibujo de la interfaz, el sistema permanece dentro del límite establecido.

**Resultado:** se cumple el criterio de aceptación con el 100 % de las mediciones por debajo de un segundo.

## 7.6. Pruebas de recuperación ante fallos (SCRUM-48)

**Objetivo:** comprobar que el sistema puede responder ante fallos de comunicación, sensores, cámara y reinicios sin requerir una intervención manual innecesaria ni perder la información previamente almacenada.

Se evaluaron cinco escenarios:

| N.º | Escenario | Comportamiento observado | Resultado |
|---|---|---|---|
| 1 | Caída de Wi-Fi del nodo | El sistema detecta la desconexión y recupera la comunicación cuando el ESP32 vuelve a conectarse. | Cumple |
| 2 | Caída del broker MQTT | La aplicación y el ESP32 restablecen la conexión al reiniciarse Mosquitto. | Cumple |
| 3 | Falla de sensor | La aplicación identifica la ausencia de nuevas lecturas y muestra el estado de desconexión. | Cumple después de las correcciones |
| 4 | Pérdida de cámara | El sistema identifica el error y permite activar nuevamente la cámara. | Validación automatizada |
| 5 | Reinicio de la aplicación | Se crea una nueva sesión y se conservan los registros anteriores en SQLite. | Cumple |

### Resultados relevantes

Durante las pruebas se identificaron y corrigieron varios problemas:

1. Lecturas incorrectas del sensor BH1750 debido a limitaciones del bus I2C.
2. Publicación de valores ambientales inválidos cuando un sensor presentaba fallos.
3. Ausencia de reintentos de inicialización de sensores.
4. Falta de actualización del estado ambiental cuando el nodo permanecía conectado, pero dejaba de enviar datos.
5. Problemas en la detección de datos ambientales vencidos.

Para corregir estos inconvenientes se modificó el firmware, se incorporaron validaciones adicionales y se ajustó el mecanismo de detección de lecturas vencidas.

En el escenario de reinicio se verificó que los registros almacenados permanecieran disponibles. Se conservaron 563 lecturas ambientales y 64.560 registros de parpadeo.

### Análisis y limitaciones

Cuatro de los cinco escenarios fueron probados con el nodo real y se recuperaron sin necesidad de reiniciar manualmente la aplicación.

El escenario de pérdida de cámara únicamente fue validado mediante pruebas automatizadas debido a que la cámara disponible para esa prueba presentaba fallos de funcionamiento.

Además, la caída de Wi-Fi se simuló manteniendo el ESP32 desconectado, en lugar de apagar físicamente el router.

**Resultado:** se verificó la recuperación del sistema en los escenarios documentados, aunque queda pendiente completar la validación física de la cámara.

## 7.7. Validación de privacidad (SCRUM-49)

**Objetivo:** verificar que el sistema procesa las imágenes localmente y que no almacena fotografías ni videos del usuario.

La privacidad constituye uno de los aspectos fundamentales del proyecto, debido a que el procesamiento de imágenes se realiza directamente en el computador.

### Metodología

Se ejecutó una prueba de funcionamiento continuo durante 60 minutos, monitoreando las operaciones relacionadas con la escritura de imágenes y videos.

Se verificaron las llamadas a funciones de almacenamiento multimedia, la aparición de archivos nuevos y el contenido de la base de datos SQLite.

### Resultados obtenidos

| Verificación | Resultado |
|---|---|
| Imágenes almacenadas | 0 |
| Videos almacenados | 0 |
| Llamadas a funciones de escritura multimedia | 0 |
| Columnas BLOB en SQLite | 0 |
| Datos almacenados en calibración | Estadísticas numéricas |
| Duración de la prueba | 60 minutos |

El archivo de calibración almacena únicamente valores numéricos relacionados con el umbral EAR y las estadísticas necesarias para el funcionamiento del detector.

La base de datos conserva métricas como parpadeos, tiempos de exposición, valores ambientales y recomendaciones, pero no contiene imágenes del usuario.

También se realizaron pruebas automatizadas para verificar que los módulos no utilicen funciones de escritura de imágenes y que la base de datos no contenga campos destinados a almacenar contenido multimedia.

### Análisis

Los resultados confirman que el procesamiento visual se realiza en memoria y que no se encontraron imágenes ni videos almacenados durante la sesión de prueba.

La información persistida corresponde a métricas y registros necesarios para generar estadísticas y consultar el historial de funcionamiento.

**Resultado:** se cumple el criterio de privacidad establecido.

## 7.8. Validación del rendimiento (SCRUM-49)

**Objetivo:** evaluar el consumo de recursos de la aplicación y comprobar que su funcionamiento continuo no provoque bloqueos ni un crecimiento significativo de memoria.

### Metodología

Se realizó una prueba de funcionamiento continuo durante 60 minutos en un equipo con Windows 11, utilizando:

- Cámara real.
- MediaPipe.
- Procesamiento de visión.
- Módulo de exposición.
- Motor de decisión.
- Comunicación MQTT mediante un nodo simulado.
- Almacenamiento SQLite.
- Interfaz gráfica.

El monitoreo se realizó cada cinco segundos mediante herramientas de medición de recursos del sistema.

### Resultados obtenidos

| Indicador | Umbral establecido | Resultado |
|---|---:|---:|
| CPU media del proceso | Menos del 30 % de un núcleo | 18,2 % |
| CPU P95 del proceso | — | 24,3 % |
| Memoria residente pico (RSS) | Menos de 300 MB | 191,5 MB |
| Crecimiento de memoria privada | Menos de 10 MB/h | 0,86 MB/h |
| Hilos activos | Sin crecimiento sostenido | 40–42 |
| Handles | Sin crecimiento sostenido | 801–810 |
| Excepciones durante la prueba | 0 | 0 |
| Duración | 60 minutos | 60 minutos |

Durante la ejecución se generaron:

- 7.079 muestras de parpadeo.
- 7.079 muestras de exposición.
- 1.795 lecturas ambientales.
- 19 recomendaciones almacenadas.
- 699 muestras de monitoreo de la sesión.

La cámara entregó una frecuencia promedio de 12,8 FPS durante esta prueba.

### Optimización del módulo de visión

También se realizaron mediciones específicas para optimizar el procesamiento de imágenes.

Se modificaron parámetros como la resolución de captura, los FPS, el intervalo de análisis y la frecuencia de publicación de landmarks.

| Indicador | Configuración anterior | Configuración optimizada |
|---|---:|---:|
| Resolución | 1280 × 720 | 640 × 480 |
| FPS configurados | 30 | 15 |
| CPU del pipeline | 19,2 % | 7,2 % |
| Memoria RSS pico | 201 MB | 198 MB |
| Frecuencia de análisis | 18,8 FPS | 14,2 FPS |
| Costo promedio por fotograma | 6,94 ms | 4,46 ms |

La optimización permitió reducir aproximadamente un 62 % el consumo de CPU del pipeline y un 36 % el costo promedio de procesamiento por fotograma.

También se implementó un mecanismo adaptativo que reduce la frecuencia de análisis cuando aumenta el costo de procesamiento, permitiendo conservar la estabilidad de la interfaz.

### Análisis

El sistema mantuvo un comportamiento estable durante la sesión de 60 minutos. El consumo promedio de CPU y la memoria residente se mantuvieron por debajo de los límites establecidos.

El crecimiento de memoria privada fue de 0,86 MB por hora, valor inferior al límite de 10 MB por hora definido para la prueba.

No se observaron bloqueos ni excepciones durante la ejecución.

**Resultado:** se cumplen los criterios de rendimiento y estabilidad establecidos para el entorno evaluado.

# 8. Pruebas automatizadas y calidad del software

Además de las pruebas específicas de validación, el proyecto incorpora una suite de pruebas automatizadas ubicada en `app/tests/`.

Estas pruebas verifican el comportamiento de los módulos individuales y su integración.

Entre los aspectos cubiertos se encuentran:

- Cálculo del EAR.
- Detección de parpadeos.
- Histéresis y duración de cierres oculares.
- Calibración.
- Cálculo de PERCLOS.
- Detección de cierres prolongados.
- Tiempo de exposición.
- Identificación y registro de pausas.
- Reglas del motor de decisión.
- Comunicación mediante EventBus.
- Validación de contratos ambientales.
- Almacenamiento SQLite.
- Pipeline real y simulado.
- Actualización de la interfaz.
- Privacidad y recuperación ante fallos.

La documentación de cierre reporta más de 340 pruebas automáticas y un proceso de integración mediante pull requests con las pruebas en verde.

Estas pruebas contribuyen a reducir errores durante la integración de los diferentes componentes y permiten detectar regresiones antes de incorporar cambios a la rama principal.

# 9. Limitaciones identificadas

Aunque el proyecto cumplió los criterios de aceptación establecidos, durante el desarrollo y las pruebas se identificaron algunas limitaciones que deben tenerse en cuenta.

## 9.1. Exactitud de la detección de parpadeos

La exactitud global alcanzó el 85,1 %, resultado que cumple el mínimo establecido, pero presenta poco margen de mejora.

Se observaron diferencias entre usuarios, especialmente en aquellos cuyo umbral EAR calibrado fue bajo.

Por esta razón, la calibración individual constituye uno de los principales aspectos que deben mejorarse en futuras versiones.

## 9.2. Dependencia de las condiciones de captura

El funcionamiento del módulo de visión depende de factores como:

- Calidad de la cámara.
- Iluminación del espacio.
- Posición del rostro.
- Orientación de la cabeza.
- Uso de gafas.
- Frecuencia de captura de imágenes.

Durante las pruebas se identificó que una de las cámaras disponibles presentaba una frecuencia de captura cercana a 0,9 FPS, lo que limitaba la validación física del comportamiento de recuperación.

## 9.3. Cobertura de los casos del motor

Aunque los veinte casos definidos alcanzaron un 100 % de coherencia, la mayoría de ellos utiliza datos sintéticos.

Además, algunas reglas complementarias, como temperatura baja, humedad alta y determinados escenarios de cierres prolongados, se encuentran cubiertas por otras pruebas unitarias, pero no cuentan con un caso individual dentro de los veinte escenarios principales.

## 9.4. Pruebas de recuperación de cámara

La pérdida de cámara se verificó mediante pruebas automatizadas, pero no fue posible completar una validación física con desconexión y reconexión de una cámara funcional.

Por lo tanto, es necesario repetir este escenario con un dispositivo de captura en buen estado.

## 9.5. Condiciones del nodo IoT

Durante las pruebas se identificaron limitaciones relacionadas con el cableado y la estabilidad del bus I2C.

Aunque los problemas fueron corregidos mediante ajustes de firmware, el uso de una protoboard puede introducir variaciones físicas y afectar la estabilidad de las lecturas.

## 9.6. Generalización de los resultados

Las pruebas de exactitud se realizaron con tres usuarios y seis sesiones. Aunque fueron suficientes para cumplir el criterio establecido, no representan una muestra amplia de personas ni de condiciones de uso.

De igual manera, las pruebas de rendimiento se realizaron en equipos y configuraciones específicos, por lo que los resultados pueden variar en computadores con características diferentes.

## 9.7. Alcance preventivo

Blinky es una herramienta de monitoreo y prevención de fatiga visual. Las métricas generadas no deben interpretarse como diagnósticos médicos ni como indicadores clínicos definitivos.

Las recomendaciones proporcionadas tienen una finalidad informativa y preventiva.

# 10. Trabajo futuro

A partir de los resultados obtenidos y las limitaciones identificadas, se proponen las siguientes líneas de mejora:

## 10.1. Mejorar la calibración del EAR

Ajustar los parámetros `vision.calibration_ratio` y `calibration_floor` para mejorar la detección en usuarios con valores EAR bajos.

También se propone ampliar las sesiones de validación con más participantes y diferentes condiciones de iluminación y captura.

## 10.2. Ampliar las pruebas con usuarios

Realizar nuevas pruebas con una muestra más amplia de personas, incluyendo diferentes características faciales, posiciones frente a la cámara y condiciones de iluminación.

Esto permitirá obtener una evaluación más representativa de la exactitud del sistema.

## 10.3. Mejorar la estabilidad del hardware IoT

Diseñar una placa de circuito impreso (PCB) para reemplazar el montaje en protoboard, reducir problemas de conexión y mejorar la estabilidad del bus I2C.

También se propone realizar pruebas prolongadas de funcionamiento con el nodo físico.

## 10.4. Completar las pruebas de recuperación

Repetir el escenario de pérdida de cámara con hardware funcional y realizar pruebas adicionales de desconexión y reconexión.

Se recomienda también ampliar las pruebas de recuperación ante fallos de red y sensores.

## 10.5. Ampliar la cobertura de pruebas del motor

Incorporar casos específicos para todas las reglas ambientales y combinaciones posibles.

También sería conveniente evaluar el comportamiento del motor con datos reales recopilados durante diferentes jornadas de trabajo.

## 10.6. Mejorar la compatibilidad y distribución

Establecer versiones controladas de las dependencias, mejorar el proceso de instalación y evaluar la distribución de la aplicación como ejecutable para facilitar su utilización en otros computadores.

## 10.7. Ampliar las estadísticas

Incorporar nuevas herramientas de visualización que permitan analizar tendencias por sesión, comparar periodos de uso y consultar la evolución de las métricas ambientales y visuales.

## 10.8. Evaluar la utilidad de las recomendaciones

Realizar pruebas de experiencia de usuario para determinar si las alertas son comprensibles, oportunas y útiles durante las jornadas de trabajo.

Esto permitiría ajustar la frecuencia, prioridad y presentación de las recomendaciones.

# 11. Conclusiones

El desarrollo de Blinky permitió integrar satisfactoriamente tecnologías de visión artificial, Internet de las Cosas, procesamiento de datos y desarrollo de aplicaciones de escritorio para construir un prototipo orientado a la prevención de la fatiga visual.

La arquitectura modular implementada facilitó la integración de los diferentes componentes y permitió separar las responsabilidades de captura, procesamiento, comunicación, almacenamiento y presentación de información.

Los resultados de las pruebas demuestran que el sistema cumplió los cinco criterios principales de aceptación establecidos en el Acta de Constitución.

En el módulo de visión artificial se obtuvo una exactitud del 85,1 %, superando el mínimo requerido del 85 %. Aunque el resultado fue satisfactorio, se identificó que la calibración individual todavía presenta oportunidades de mejora, especialmente para usuarios con valores EAR bajos.

La comunicación MQTT alcanzó un percentil 95 de 84,75 ms durante una prueba continua de diez minutos, sin pérdida de mensajes. Esto demuestra que la integración del nodo IoT con la aplicación de escritorio presentó un comportamiento estable durante las condiciones evaluadas.

Por su parte, el motor de decisión alcanzó una coherencia lógica del 100 % en los veinte casos establecidos, mientras que el dashboard presentó todas las actualizaciones en menos de un segundo, cumpliendo los requisitos de respuesta de la interfaz.

Las pruebas de recuperación permitieron identificar y corregir problemas relacionados con la comunicación MQTT, las lecturas ambientales y la detección de datos vencidos. Aunque cuatro de los cinco escenarios se validaron con el nodo real, queda pendiente completar la prueba física de recuperación de cámara.

En materia de privacidad, se verificó que el sistema procesa las imágenes localmente y no almacena fotografías ni videos del usuario. Únicamente se conservan métricas numéricas y registros necesarios para el funcionamiento de la aplicación.

Las pruebas de rendimiento también mostraron resultados favorables, con un consumo promedio de CPU del 18,2 % de un núcleo, una memoria residente máxima de 191,5 MB y un crecimiento de memoria privada de 0,86 MB por hora durante una sesión continua de 60 minutos.

Finalmente, el proyecto fue entregado el 10 de diciembre de 2026, cumpliendo la fecha establecida. Se concluye que Blinky alcanzó los objetivos funcionales y técnicos definidos para su etapa de prototipo, dejando documentadas las limitaciones encontradas y las oportunidades de mejora para futuras versiones.

