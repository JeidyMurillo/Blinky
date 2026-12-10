# Seguimiento semanal y retrospectivas por sprint 

> **Proyecto:** Sistema inteligente para la prevención de fatiga visual (Blinky).
> **Tarea de Jira:** [SCRUM-13](https://correounivalle-team-yvm970zw.atlassian.net/browse/SCRUM-13): Registrar seguimiento semanal y retrospectivas por sprint.
> **Fecha de corte:** 09-dic-2026 (Sprint 4 cerrado el 07-dic; Sprint 5 en curso; demo en vivo el **10-dic-2026**). Las secciones 6.1 a 6.3 conservan el corte parcial del 06-dic; el cierre del Sprint 4 está en la sección 6.4.
> **Fuentes:** tablero SCRUM de Jira (62 issues), canal `#general` de Slack (dailies del equipo), [seguimiento EVM](EVM_Blinky_seguimiento.md), [gestión de riesgos](Gestión_Riesgos.md) e historial de `git`.
> **Equipo:** Karol Burbano (gerente del proyecto), Sebastián Castro, Verónica Mujica, Sofía Quenorán y Jeidy Murillo.

**Criterio de aceptación:** al cierre de cada sprint existe un registro de avance y retrospectiva, y la matriz de riesgos queda revisada.

## Contenido

1. [Cómo se lleva el seguimiento](#1-cómo-se-lleva-el-seguimiento)
2. [Resumen por sprint](#2-resumen-por-sprint)
3. [Sprint 1: Contratos, nodo IoT y broker](#3-sprint-1-contratos-nodo-iot-y-broker-10-17-nov)
4. [Sprint 2: Módulos de entrada y motor de reglas](#4-sprint-2-módulos-de-entrada-y-motor-de-reglas-18-23-nov)
5. [Sprint 3: Runtime, storage y UI](#5-sprint-3-runtime-storage-y-ui-24-30-nov)
6. [Sprint 4: Integración y pruebas](#6-sprint-4-integración-y-pruebas-01-07-dic)
7. [Sprint 5: Despliegue y cierre](#7-sprint-5-despliegue-y-cierre-08-10-dic-en-curso)
8. [Revisión de la matriz de riesgos](#8-revisión-de-la-matriz-de-riesgos)
9. [Acciones de mejora acumuladas](#9-acciones-de-mejora-acumuladas)
10. [Anexo: registro completo de Slack](#anexo-registro-completo-de-slack)

---

## 1. Cómo se lleva el seguimiento

| Mecanismo | Dónde | Frecuencia | Responsable |
|---|---|---|---|
| Daily (Ayer / Hoy / Bloqueos) | Slack, canal `#general` | Diaria, con plantilla que publica Jeidy | Cada integrante |
| Estado de tareas | Jira, tablero SCRUM | Continua | Cada integrante |
| Seguimiento de valor ganado (SPI, CPI) | [EVM_Blinky_seguimiento.md](EVM_Blinky_seguimiento.md) | Al cierre de cada sprint | Jeidy Murillo / Karol Burbano |
| Revisión de riesgos | [Gestión_Riesgos.md](Gestión_Riesgos.md) | Al cierre de cada sprint | Karol Burbano |
| Retrospectiva | Este documento | Al cierre de cada sprint | Jeidy Murillo |
| Reuniones virtuales del equipo | Google Meet | Según la necesidad del sprint | Todo el equipo |
| Reuniones presenciales | Universidad | Cuando un bloqueo o conflicto reportado en Slack lo requiere | Todo el equipo |

Formato de la retrospectiva: **¿Qué salió bien? / ¿Qué no salió bien? / ¿Qué haremos distinto?**, con acciones concretas y su responsable.

### 1.1 Reuniones del equipo

Slack se usó para el registro escrito de las dailies, pero no para las reuniones de voz: las llamadas (*huddles*) del plan gratuito de Slack solo permiten **2 participantes**, y el equipo es de 5 personas. Por eso las reuniones se hicieron por otros medios:

- **Reuniones virtuales por Google Meet:** para reunir a los 5 integrantes a la vez, revisar el avance del sprint y coordinar el trabajo.
- **Reuniones presenciales:** para dar solución a los bloqueos y conflictos reportados en las dailies de Slack. Por ejemplo, las dudas sobre la conexión del ESP32 y los sensores, la cámara que no funcionaba, la falta de un sensor propio para probar y los conflictos de merge en GitHub.

Así, Slack deja el registro de **qué** bloqueaba a cada integrante, y la **solución** se acordaba en Meet o en persona. Por eso varios bloqueos reportados en Slack no tienen una respuesta escrita en el canal.



---

## 2. Resumen por sprint

| Sprint | Fechas | SP planeados | SP cerrados al corte | SP cerrados tarde | SPI | CPI | Dailies en Slack | Estado |
|:---:|---|---:|---:|---:|:---:|:---:|:---:|---|
| 1 | 10–17 nov | 43 | 29 | 14 (18-nov) | 0,74 🔴 | 1,00 🟢 | 0 | Cerrado |
| 2 | 18–23 nov | 41 | 41 (+14 del S1) | 0 | 1,00 🟢 | 1,00 🟢 | 5 | Cerrado |
| 3 | 24–30 nov | 52 | 29 | 23 (01-dic) | 0,84 🔴 | 0,84 🔴 | 11 | Cerrado |
| 4 | 01–07 dic | 24 | 18 | 6 (08 y 09-dic) | 0,97 🟢 | 0,97 🟢 | 4 | Cerrado |
| 5 | 08–10 dic | 24 | — | — | — | — | — | En curso |
| | | **184** | | | | | | |

SPI y CPI al cierre de cada sprint, según el [EVM](EVM_Blinky_seguimiento.md).

```mermaid
xychart-beta
    title "Story points por sprint"
    x-axis ["Sprint 1", "Sprint 2", "Sprint 3", "Sprint 4", "Sprint 5"]
    y-axis "SP" 0 --> 60
    bar [43, 41, 52, 24, 24]
    line [29, 55, 29, 18, 0]
```

Barras: SP planeados. Línea: SP cerrados dentro del sprint (el Sprint 2 incluye los 14 SP de gestión que venían del Sprint 1).

---

## 3. Sprint 1: Contratos, nodo IoT y broker (10–17 nov)

**Objetivo:** contratos MQTT/JSON, nodo ESP32, broker y nodo simulado publicando.

### 3.1 Registro de avance

| Clave | Tarea | Responsable | SP | Estado | Resuelta |
|---|---|---|---:|---|---|
| SCRUM-10 | Redactar historias de usuario y ordenar el backlog | Karol Burbano | 3 | ✅ Finalizada | 16-nov |
| SCRUM-11 | Actualizar la matriz de riesgos del Acta | Karol Burbano | 2 | ✅ Finalizada | 16-nov |
| SCRUM-12 | Alinear Acta, cronograma y EDT | Karol Burbano | 3 | ✅ Finalizada | 16-nov |
| SCRUM-14 | Definir contracts/: schema JSON y tópicos MQTT | Karol Burbano | 3 | ✅ Finalizada | 17-nov |
| SCRUM-15 | Firmware ESP32: lectura de BH1750 y SHT31 | Sebastián Castro | 5 | ✅ Finalizada | 17-nov |
| SCRUM-16 | Firmware ESP32: Wi-Fi, reconexión y publicación MQTT | Sebastián Castro | 5 | ✅ Finalizada | 17-nov |
| SCRUM-17 | Configurar el broker MQTT | Sebastián Castro | 3 | ✅ Finalizada | 17-nov |
| SCRUM-18 | Implementar tools/nodo_simulado.py | Karol Burbano | 3 | ✅ Finalizada | 17-nov |
| SCRUM-19 | Corregir mqtt_latency_test | Karol Burbano | 2 | ✅ Finalizada | 17-nov |
| SCRUM-55 | Reporte de seguimiento | Jeidy Murillo | 3 | ⚠️ Finalizada tarde | 18-nov |
| SCRUM-56 | Cálculo de SPI y CPI | Jeidy Murillo | 3 | ⚠️ Finalizada tarde | 18-nov |
| SCRUM-57 | Cálculo de los avances (0/100) | Verónica Mujica | 2 | ⚠️ Finalizada tarde | 18-nov |
| SCRUM-58 | Curva S: PV, EV y AC | Verónica Mujica | 2 | ⚠️ Finalizada tarde | 18-nov |
| SCRUM-59 | Plan de calidad | Sofía Quenorán | 2 | ⚠️ Finalizada tarde | 18-nov |
| SCRUM-60 | Matriz de acciones correctivas | Sofía Quenorán | 2 | ⚠️ Finalizada tarde | 18-nov |

- **Completado:** todo el trabajo técnico (29 SP) y la compra de componentes ($268.927).
- **Bloqueos reportados:** ninguno en Slack (no hubo dailies escritas en este sprint). La coordinación del sprint se hizo en reuniones por Google Meet y presenciales (ver [1.1](#11-reuniones-del-equipo)).
- **Riesgos materializados:** ninguno de la matriz. El atraso (SPI 0,74) se debe a que las 6 tareas de gestión se crearon y cerraron el 18-nov, un día después del corte.

### 3.2 Chats de Slack del sprint

No hay dailies en Slack entre el 10 y el 17-nov; el seguimiento se hizo en las reuniones por Meet y presenciales. El único registro cercano es la integración del bot el 18-nov (primer día del Sprint 2):

> **Jeidy Murillo** · 18-nov 18:33: Ya se conecto con eduxcape
> *(EduXcape Team Insights se une al canal · 18-nov 18:32 y 18:35)*

### 3.3 Retrospectiva

| ¿Qué salió bien? | ¿Qué no salió bien? | ¿Qué haremos distinto? |
|---|---|---|
| El nodo IoT, el broker y el nodo simulado quedaron listos a tiempo. | Las tareas de gestión (EVM y calidad) se crearon al cerrar el sprint, no al planificarlo. | Crear las tareas de gestión al planificar cada sprint (responsable: Karol). |
| Los componentes se compraron al precio del Acta (CPI = 1,00). | No hubo dailies escritas: no queda evidencia de bloqueos. | Publicar la plantilla de daily en Slack cada día del sprint (responsable: Jeidy). |
| La documentación base (HU, Acta, EDT) se alineó antes de programar. | Todo el firmware quedó en una sola persona (origen de R05). | Documentar cómo reconfigurar y cargar el firmware (responsable: Sebastián). |

---

## 4. Sprint 2: Módulos de entrada y motor de reglas (18–23 nov)

**Objetivo:** visión, exposición y ambiente en el bus; motor de reglas con umbrales.

### 4.1 Registro de avance

| Clave | Tarea | Responsable | SP | Estado | Resuelta |
|---|---|---|---:|---|---|
| SCRUM-13 | Registrar seguimiento semanal y retrospectivas | Jeidy Murillo | 2 | ✅ Finalizada | 23-nov |
| SCRUM-20 | Captura de cámara y landmarks faciales | Verónica Mujica | 5 | ✅ Finalizada | 21-nov |
| SCRUM-21 | Cálculo de EAR y detección de parpadeo | Sofía Quenorán | 5 | ✅ Finalizada | 23-nov |
| SCRUM-22 | Métricas de parpadeo y publicación al bus | Karol Burbano | 3 | ✅ Finalizada | 22-nov |
| SCRUM-23 | Calibración del umbral EAR por usuario | Karol Burbano | 3 | ✅ Finalizada | 22-nov |
| SCRUM-25 | Detección de presencia frente a la pantalla | Jeidy Murillo | 5 | ✅ Finalizada | 23-nov |
| SCRUM-26 | Cronómetro de tiempo continuo | Verónica Mujica | 3 | ✅ Finalizada | 21-nov |
| SCRUM-27 | Detección de pausas y reinicio del conteo | Verónica Mujica | 3 | ✅ Finalizada | 21-nov |
| SCRUM-28 | Publicar eventos de exposición al bus | Sebastián Castro | 2 | ✅ Finalizada | 23-nov |
| SCRUM-29 | Reglas de parpadeo bajo y umbrales | Sebastián Castro | 3 | ✅ Finalizada | 23-nov |
| SCRUM-30 | Regla 20-20-20 de descanso visual | Sofía Quenorán | 2 | ✅ Finalizada | 23-nov |
| SCRUM-31 | Recomendaciones ambientales | Verónica Mujica | 3 | ✅ Finalizada | 21-nov |
| SCRUM-32 | Umbrales configurables y documentados | Karol Burbano | 2 | ✅ Finalizada | 22-nov |

- **Completado:** 100 % del sprint (41 SP) más los 14 SP de gestión pendientes del Sprint 1. SPI = 1,00.
- **Bloqueos reportados en Slack (23-nov):**
  - Sofía: la cámara de su equipo falla y retrasó sus avances.
  - Verónica: no tiene un sensor propio y depende de sus compañeros para probar.
  - Karol: dudas sobre la conexión del ESP32 y los sensores; no se pudieron hacer pruebas con ellos.
- **Cómo se resolvieron:** estos bloqueos no tienen respuesta escrita en Slack; se trataron en reuniones presenciales y por Google Meet, donde el equipo acordó cómo probar con el ESP32 y los sensores y cómo resolver los conflictos de merge antes de integrar a `main`.
- **Riesgos materializados:** R01 (cámara con problemas, en el equipo de Sofía), R12/R05 (un solo juego de sensores y conocimiento del ESP32 concentrado).

### 4.2 Chats de Slack del sprint

> **Jeidy Murillo** · 23-nov 11:39
> ¡Buenos días! ☀️ ¿Cómo vamos hoy con el Sprint?
> ✅ *Ayer:* ¿Qué lograste avanzar ayer?
> 🎯 *Hoy:* ¿En qué te vas a enfocar hoy?
> 🚧 *Bloqueos:* ¿Tienes algún impedimento que te bloquee y necesitas ayuda?

> **Karol Burbano** · 23-nov 18:56
> *Ayer:* Logré hacer pruebas de la detección de parpadeos en distintos contexto y los resultados en su mayoría fueron satisfactorios.
> *Hoy:* Arreglar errores y conflictos de los8 archivos antes de merguear al main
> *Bloqueos:* Tenemos dudas sobre la conexion del ESP32 y los sensores lo que nos impide hacer pruebas con ellos y avanzar en el proyecto.

> **Sebastián Castro** · 23-nov 18:58
> Ayer: Me asigné SCRUM-29 y SCRUM-28, implementé la regla de parpadeo sostenido y la publicación validada de eventos de exposición; dejé el PR #4 con 118 tests OK y ambas historias en «En revisión».
> Hoy: Revisar comentarios del PR, ajustar si hace falta, mergear y cerrar las historias; luego seguir con lo que quede del Sprint.
> Bloqueos: Ninguno por ahora; solo esperando el review del PR.

> **Verónica Mujica** · 23-nov 19:03
> ✅ *Ayer:* Logré avanzar con la captación exitosa de las pausas una vez el sistema no detectaba el rostro de la persona junto con el reinicio de el contador
> 🎯 *Hoy:* En arreglar errores, hacer pruebas y pasar a la siguiente tarea del sprint
> 🚧 *Bloqueos:* No cuento con un sensor individual por lo que dependo de mis compañeros para las pruebas e implementación de algunas funcionalidades

> **Jeidy Murillo** · 23-nov 20:33
> ✅ *Ayer:* realize la detectencion presencia y publicar cambios presente/ausent
> 🎯 *Hoy:* Arreglar algunos errores y conflitos en github para subir lo realizado
> 🚧 *Bloqueos:* Por el momento ninguno

> **Sofía Quenorán** · 23-nov 23:08
> ✅ Ayer: Arreglé algunos errores que se generaban al ejecutar el proyecto
> 🎯 Hoy: Realicé el cálculo de EAR, detección de parpadeo e implementé la regla del 20-20-20 de descanso visual
> 🚧 Bloqueos: Mi cámara tiene un error y no logré hacerla funcionar por lo que retrasó mis avances en el proyecto.

### 4.3 Retrospectiva

| ¿Qué salió bien? | ¿Qué no salió bien? | ¿Qué haremos distinto? |
|---|---|---|
| Se cerró el 100 % del sprint y se recuperó el atraso del Sprint 1 (SPI 0,74 → 1,00). | Las dailies se concentraron en el último día del sprint (23-nov). | Responder la daily todos los días, no solo al cierre (todo el equipo). |
| Todo el equipo respondió la daily del 23-nov y declaró sus bloqueos, que luego se resolvieron en reuniones presenciales y por Meet. | Hubo conflictos de merge en GitHub al integrar al final. | Integrar a `main` en PR pequeños a lo largo del sprint. |
| Los PR llegaron con pruebas automáticas (118 tests OK). | La cámara de Sofía y la falta de sensores frenaron pruebas reales. | Medir los fps de las cámaras del equipo (R01) y turnar el nodo ESP32 entre integrantes. |

---

## 5. Sprint 3: Runtime, storage y UI (24–30 nov)

**Objetivo:** runtime real y simulado, SQLite y vistas de la UI de extremo a extremo.

### 5.1 Registro de avance

| Clave | Tarea | Responsable | SP | Estado | Resuelta |
|---|---|---|---:|---|---|
| SCRUM-33 | Publicar recomendaciones y alertas al bus | Sebastián Castro | 2 | ✅ Finalizada | 30-nov |
| SCRUM-34 | Panel de parpadeo en el dashboard | Karol Burbano | 3 | ✅ Finalizada | 27-nov |
| SCRUM-35 | Panel ambiental en el dashboard | Karol Burbano | 3 | ✅ Finalizada | 27-nov |
| SCRUM-36 | Panel de alertas y recomendaciones | Jeidy Murillo | 3 | ✅ Finalizada | 30-nov |
| SCRUM-38 | Vista de historial y estadísticas | Jeidy Murillo | 5 | ✅ Finalizada | 30-nov |
| SCRUM-41 | Almacenamiento SQLite en storage/ | Sebastián Castro | 5 | ✅ Finalizada | 30-nov |
| SCRUM-42 | main.py: arranque, configuración y modos | Karol Burbano | 5 | ✅ Finalizada | 26-nov |
| SCRUM-43 | Privacidad: procesar video solo en memoria | Karol Burbano | 3 | ✅ Finalizada | 27-nov |
| SCRUM-24 | Optimizar CPU y memoria de visión | Sofía Quenorán | 5 | ⚠️ Finalizada tarde | 01-dic |
| SCRUM-37 | Actualización en tiempo real del dashboard (< 1 s) | Sofía Quenorán | 5 | ⚠️ Finalizada tarde | 01-dic |
| SCRUM-39 | Pipeline real en runtime/ | Verónica Mujica | 8 | ⚠️ Finalizada tarde | 01-dic |
| SCRUM-40 | Pipeline simulado en runtime/ | Jeidy Murillo | 5 | ⚠️ Finalizada tarde | 01-dic |

- **Completado:** 29 de 52 SP al corte. Las 4 tareas más grandes (23 SP, $525.000) se cerraron el 01-dic, un día tarde. SPI = 0,84; CPI = 0,84.
- **Bloqueos reportados en Slack:** ninguno. Sebastián avisó que no estaría disponible el 28-nov. Los conflictos de merge del PR #13 y la coordinación del cierre del sprint se trataron en reuniones por Meet y presenciales.
- **Riesgos materializados:** R04 (disponibilidad parcial del equipo; dailies del 25-nov y del 28/29-nov sin respuesta), precursor de R06 (cierre tardío del sprint).
- **Hechos relevantes:** PR #13 (SQLite) y #14 (alertas al bus) integrados con 173 tests en verde; desde el 30-nov el equipo empezó a probar la app para registrar fallas en el siguiente sprint.

### 5.2 Chats de Slack del sprint

> **Jeidy Murillo** · 24-nov 08:45
> ¡Buenos días! ☀️ ¿Cómo vamos hoy con el Sprint? *(plantilla Ayer / Hoy / Bloqueos)*

> **Karol Burbano** · 24-nov 09:07
> ✅ Ayer: Estuve probando la aplicación y detectando errores o posibles mejoras futuras.
> 🎯 Hoy: Voy a planear como desarrollar mis actividades pendientes para este Sprint. Y resolver dudas sobre los sensores y el ESP32.
> 🚧 Bloqueos: Por ahora ninguno, seguiré informando.

> **Jeidy Murillo** · 26-nov 18:44
> ¡Buenas noches! ¿Cómo vamos hoy con el Sprint? *(plantilla Ayer / Hoy / Bloqueos)*

> **Karol Burbano** · 27-nov 16:24
> Buenos días, lo siento ayer no pude responder. Pero aquí dejo mi reporte correspondiente a ayer:
> ✅ Ayer: Terminé de realizar mis tareas 42 y 43 y las puse en revisión.
> 🎯 Hoy: Mi objetivo es terminar las tareas 34 y 35.
> 🚧 Bloqueos: Por ahora ninguno

> **Jeidy Murillo** · 27-nov 16:54
> No hay problema, dejo mi avance del dia de ayer
> ✅ Ayer: Me asigne el SCRUM 36 y SCRUM 38
> 🎯 Hoy: Me enfocare el dia de hoy en iniciar el SCRUM 36
> 🚧 Bloqueos: Por el momento no tengo

> **Jeidy Murillo** · 27-nov 17:04
> ¡Buenas tardes! ¿Cómo vamos hoy con el Sprint? *(plantilla Ayer / Hoy / Bloqueos)*

> **Jeidy Murillo** · 27-nov 17:04
> ✅ Ayer: Comenze a realizar el SCRUM 36
> 🎯 Hoy: Me enfocare el día de hot en terminar el SCRUM 36 y SCRUM 38
> 🚧 Bloqueos: Por el momento ninguno

> **Karol Burbano** · 27-nov 17:08
> ✅ Ayer: Terminé de realizar las tareas 34 y 35 y las pase a revisión.
> 🎯 Hoy: Pase a terminadas mis tareas, terminando mi tareas asignadas a este sprint.
> 🚧 Bloqueos: Por el momento ninguno, terminé mis tareas de manera satisfactoria

> **Sebastián Castro** · 27-nov 20:05
> ✅ *Ayer:* Me asigné SCRUM-41 (storage SQLite) y SCRUM-33 (alertas al bus). Implementé la escritura no bloqueante a SQLite y la consulta por rango de tiempo; abrí los PR #13 y #14 con 155 tests OK y pasé ambas a «En revisión».
> 🎯 *Hoy:* Esperar review de #13 y #14. El domingo hago SCRUM-45 (validar latencia MQTT con el ESP32 real).
> 🚧 *Bloqueos:* Ninguno. Mañana no voy a estar disponible.

> **Verónica Mujica** · 27-nov 20:39
> ✅ Ayer: Me puse al día con el estado del proyecto, revisé mi asignación a realizar en el sprint
> 🎯 Hoy: Me voy a enfocar en la tarea 39 y pasarla a revisión
> 🚧 Bloqueos: Por el momento ninguno

> **Sofía Quenorán** · 27-nov 22:28
> ✅ Ayer: Revisar la tareas asignadas en el jira y actualizar con todos los cambios realizados
> 🎯 Hoy: Puse en curso mis tarea SCRUM-24, espero para mañana tenerla terminada
> 🚧 Bloqueos: Por el momento ninguno

> **Jeidy Murillo** · 30-nov 08:37
> ¡Buenos días! ☀️ ¿Cómo vamos hoy con el Sprint? *(plantilla Ayer / Hoy / Bloqueos)*

> **Karol Burbano** · 30-nov 18:44
> ✅ Ayer: Cómo ya terminé mis tareas, le recordé a mis compañeros que el sprint terminaba hoy
> 🎯 Hoy: Analizar y hacer pruebas con la aplicación para encontrar fallas y añadirlas al siguiente sprint
> 🚧 Bloqueos: Por ahora ninguno

> **Verónica Mujica** · 30-nov 22:46
> ✅ Ayer: Actualicé estados de mis tareas en el jira
> 🎯 Hoy: Terminé mi tarea del sprint
> 🚧 Bloqueos: Por ahora ninguno

> **Sebastián Castro** · 30-nov 23:39
> ✅ Ayer: Resolví el conflicto de merge del PR #13 (SCRUM-41) con main, verifiqué que pasaran los 173 tests e hice merge de #13 y #14 (SCRUM-33).
> 🎯 Hoy: Mover SCRUM-41 y SCRUM-33 a «Hecho» y apoyar con las pruebas de la app para encontrar fallas para el siguiente sprint.
> 🚧 Bloqueos: Ninguno.

### 5.3 Retrospectiva

| ¿Qué salió bien? | ¿Qué no salió bien? | ¿Qué haremos distinto? |
|---|---|---|
| La app quedó integrada de extremo a extremo (runtime, SQLite y dashboard). | El sprint más cargado (52 SP) cerró con 4 tareas grandes un día tarde (SPI 0,84). | Partir las tareas de más de 5 SP en subtareas de ≤ 3 SP (responsable: Karol). |
| Los PR mantuvieron las pruebas en verde (155 → 173 tests). | Hubo días sin respuesta a la daily (25, 28 y 29-nov) y respuestas con un día de retraso. | Revisar la aceptación en Jira cada día, no solo al cierre (todo el equipo). |
| El equipo empezó a probar la app por su cuenta y a registrar fallas para el siguiente sprint. | Las tareas se movían a *Finalizada* en Jira después de terminarlas (el 30-nov y 01-dic). | Mover la tarea a *Finalizada* el mismo día del merge. |
| Sebastián avisó con anticipación su ausencia. | El trabajo en revisión esperaba review hasta el último día (PR #13 y #14). | Asignar un revisor al abrir cada PR. |

---

## 6. Sprint 4: Integración y pruebas (01–07 dic)

**Objetivo:** validar los criterios de éxito del Acta.

### 6.1 Registro de avance (al 06-dic)

| Clave | Tarea | Responsable | SP | Estado en Jira |
|---|---|---|---:|---|
| SCRUM-44 | Validar exactitud de detección de parpadeo (≥ 85 %) | Karol Burbano | 5 | 🔄 En curso |
| SCRUM-45 | Validar latencia MQTT P95 < 2 s | Sebastián Castro | 3 | 🔄 En curso |
| SCRUM-46 | 20 casos de prueba del motor de decisión | Verónica Mujica | 5 | 👀 En revisión |
| SCRUM-47 | 20 casos de prueba del dashboard (< 1 s) | Verónica Mujica | 5 | 👀 En revisión |
| SCRUM-48 | Pruebas de recuperación ante fallos | Sofía Quenorán | 3 | 🔄 En curso |
| SCRUM-49 | Pruebas de privacidad, CPU y memoria | Jeidy Murillo | 3 | 🔄 En curso  |

**Fuera de la línea base:** SCRUM-61 (selector de cámara) y SCRUM-62 (dirección del ajuste ambiental), creadas el 03-dic sin estimar ni sprint, a partir de las pruebas de la app.

- **Completado al corte:** 0 de 24 SP en *Finalizada*; 10 SP en revisión. En `main` ya están integrados el PR #20 (validación SCRUM-44 y documentos de seguimiento) y el PR #21 (casos de motor, dashboard y resiliencia).
- **Bloqueos reportados en Slack:** ninguno. La coordinación de las pruebas se hace en reuniones por Meet y presenciales.
- **Riesgos a vigilar:** R02 y R14 (las sesiones con usuarios de SCRUM-44 siguen pendientes), R04 (no se publicó en Slack la tabla de disponibilidad del 04-dic prevista en el plan de respuesta), R07 (las horas en Jira siguen sin registrarse), R08 (SCRUM-61 y 62).

### 6.2 Chats de Slack del sprint

> **Jeidy Murillo** · 01-dic 11:48
> ¡Buenos días! ☀️ ¿Cómo vamos hoy con el Sprint? *(plantilla Ayer / Hoy / Bloqueos)*

> **Sebastián Castro** · 02-dic 14:05
> ✅ Ayer: Moví SCRUM-41 y SCRUM-33 a «Hecho» y estuve probando la app para encontrar fallas para el siguiente sprint.
> 🎯 Hoy: Seguir con las pruebas de la app y registrar en Jira las fallas que encuentre para el siguiente sprint.
> 🚧 Bloqueos: Ninguno.

> **Jeidy Murillo** · 02-dic 18:45
> ¡Buenas tardes! ¿Cómo vamos hoy con el Sprint? *(plantilla Ayer / Hoy / Bloqueos)*

> **Jeidy Murillo** · 02-dic 18:49
> ✅ Ayer: Se paso la tarea asignada a terminado
> 🎯 Hoy: En asignar una nueva tarea a realizar
> 🚧 Bloqueos: Por el momento ninguno

> **Verónica Mujica** · 04-dic 22:25
> ✅ Ayer: Avancé con la investigación y preparación para realizar mis tareas del sprint
> 🎯 Hoy: En cerrar mis tareas y ponerlas a revisión del equipo :D
> 🚧 Bloqueos: Por el momento ninguno

> **Karol Burbano** · 05-dic 00:27
> ✅ Ayer: Avancé con la preparación para hacer mi tarea del sprint e hice la gestión de riesgos y corregí el presupuesto
> 🎯 Hoy: Hice el archivo con los requisitos para hacer mi tarea del sprint.
> 🚧 Bloqueos: Por el momento ninguno

### 6.3 Retrospectiva parcial (se completa al cierre, 07-dic)

| ¿Qué va bien? | ¿Qué preocupa? | ¿Qué haremos antes del 07-dic? |
|---|---|---|
| Se recuperó el atraso del Sprint 3 (SPI 1,00 al 03-dic). | A un día del cierre no hay tareas en *Finalizada*. | Revisar y aprobar SCRUM-46 y 47 (en revisión) hoy mismo. |
| Las pruebas automáticas de motor, dashboard y resiliencia ya están en `main` (PR #21). | Las sesiones con usuarios de SCRUM-44 no aparecen en Slack ni en Jira. | Confirmar por escrito las 3 sesiones con usuarios (R14, responsable: Jeidy). |
| Las fallas encontradas al probar la app se registraron en Jira (SCRUM-61, 62). | Las dailies bajaron a 4 respuestas en 6 días. | Publicar la tabla de disponibilidad 06–10 dic en Slack (R04, responsable: Karol). |
| La matriz de riesgos y el EVM se actualizaron el 03-dic. | SCRUM-61 y 62 pueden quitar tiempo a las pruebas. | Decidir por escrito si entran como cambio de alcance o pasan a trabajo futuro (R08). |

### 6.4 Cierre del sprint (07-dic)

| Clave | Tarea | Responsable | SP | Estado | Resuelta | Evidencia |
|---|---|---|---:|---|---|---|
| SCRUM-44 | Validar exactitud de detección de parpadeo (≥ 85 %) | Karol Burbano | 5 | ✅ Finalizada | 07-dic | [Validación SCRUM-44](Validacion_Exactitud_Parpadeo_SCRUM-44.md): 85,1 % con 3 usuarios y 6 sesiones (PR #24; CSV en PR #29) |
| SCRUM-45 | Validar latencia MQTT P95 < 2 s | Sebastián Castro | 3 | ⚠️ Finalizada tarde | 08-dic | P95 = 159,6 ms con el ESP32 real, 300 pings, 0 perdidos (PR #26). Prueba continua de 10 min (09-dic): 600/600, P95 = 84,75 ms ([evidencia](evidencias/scrum45_mqtt_10min.txt)) |
| SCRUM-46 | 20 casos de prueba del motor de decisión | Verónica Mujica | 5 | ✅ Finalizada | 07-dic | [Casos del motor SCRUM-46](Casos_Motor_Decision_SCRUM-46.md): 20/20 casos (PR #21) |
| SCRUM-47 | 20 casos de prueba del dashboard (< 1 s) | Verónica Mujica | 5 | ✅ Finalizada | 07-dic | [Casos del dashboard SCRUM-47](Casos_Dashboard_SCRUM-47.md): 100/100 mediciones bajo 1 s en Windows, P95 = 13,37 ms (PR #21) |
| SCRUM-48 | Pruebas de recuperación ante fallos | Sofía Quenorán | 3 | ⚠️ Finalizada tarde | 09-dic | [Pruebas de recuperación](Pruebas_Recuperacion_SCRUM-48.md) con el nodo real (PR #28) |
| SCRUM-49 | Pruebas de privacidad, CPU y memoria | Jeidy Murillo | 3 | ✅ Finalizada | 06-dic | [Privacidad y rendimiento](Pruebas_Privacidad_Rendimiento.md): 60 min, 0 imágenes guardadas (PR #22) |

Las fechas de SCRUM-44, 46, 47 y 49 son las de resolución en Jira; las de SCRUM-45 y 48 son las de su integración a `main`.

**Fuera de la línea base:** SCRUM-61 (selector de cámara, PR #23, 07-dic) y SCRUM-62 (mensajes ambientales con dirección, PR #27, 08-dic) se implementaron sin un cambio formal de alcance.

- **Completado al corte:** 18 de 24 SP (SPI 0,97 🟢; CPI 0,97 🟢). Los 6 SP restantes (SCRUM-45 y 48) se cerraron el 08 y el 09-dic.
- **Criterios de éxito del Acta:** exactitud ≥ 85 % (cumplido, 85,1 %); coherencia del motor ≥ 95 % (20/20); alertas < 1 s (100 % de 100 mediciones en el PC de la demo, P95 = 13,37 ms); latencia P95 < 2 s (84,75 ms en la prueba continua de 10 minutos, 600/600 mensajes, realizada el 09-dic). Los cuatro criterios técnicos se cumplen.

**Retrospectiva de cierre** (a partir de la evidencia del repositorio y del EVM):

| ¿Qué salió bien? | ¿Qué no salió bien? | ¿Qué haremos distinto? |
|---|---|---|
| Se cumplió el criterio de exactitud con 3 usuarios y los datos quedaron versionados. | La exactitud quedó al límite (85,1 %) y dos sesiones quedaron en 75 % o menos. | Ajustar `calibration_ratio` y `calibration_floor` para usuarios con EAR bajo (trabajo futuro). |
| Las pruebas con el nodo real encontraron y corrigieron 6 fallos (lectura I2C, datos inventados, UI congelada). | SCRUM-45 y 48 dependían del nodo real y cerraron 1 y 2 días tarde, después de corregir el I2C. | Probar con el hardware real desde el primer sprint de integración, no solo con el nodo simulado. |
| SCRUM-61 y 62 mejoraron la app a partir de las pruebas de los usuarios. | Se implementaron sin cambio formal de alcance (R08). | Registrar el cambio de alcance antes de abrir el PR. |
| La suite automática creció a 290 pruebas y se integró por PR. | La tabla de disponibilidad (R04) y las horas en Jira (R07) siguen sin hacerse. | Registrar horas reales en el Sprint 5 para el AC final del EVM. |

---

## 7. Sprint 5: Despliegue y cierre (08–10 dic, en curso)

**Objetivo:** despliegue, documentación y demo en vivo el 10-dic.

| Clave | Tarea | Responsable | SP | Estado en Jira |
|---|---|---|---:|---|
| SCRUM-50 | Despliegue del sistema en el equipo objetivo | Sin asignar | 5 | Por hacer |
| SCRUM-51 | Manual de instalación y de usuario | Verónica Mujica | 5 | 🔄 En curso (adelantada) |
| SCRUM-52 | Informe final del proyecto | Sofía Quenorán | 8 | Por hacer |
| SCRUM-53 | Preparar y ensayar la demostración (10 dic) | Sin asignar | 3 | Por hacer |
| SCRUM-54 | Acta de cierre y lecciones aprendidas | Sin asignar | 3 | Por hacer |

**Alerta de planificación:** 3 de las 5 tareas (11 SP) siguen sin responsable a 2 días de iniciar un sprint de solo 3 días. Recomendación: asignarlas en la planificación del 07-dic y dividir SCRUM-52 (8 SP) en subtareas de ≤ 3 SP, como pide el plan de respuesta de R06.

*Registro de avance, chats y retrospectiva: se completan al cierre del Sprint 5 (10-dic-2026).*

---

## 8. Revisión de la matriz de riesgos

Revisión al cierre de cada sprint, con base en la [matriz de riesgos](Gestión_Riesgos.md) (17 riesgos). La matriz con P × I formal se creó el 03-dic; para los Sprints 1–3 se identifican a posteriori los eventos que corresponden a cada riesgo.

### 8.1 Riesgos materializados por sprint

| Sprint | Riesgo | Evidencia | Efecto | Respuesta |
|:---:|---|---|---|---|
| 1 | R06 (precursor) Cierre fuera de plazo | 14 SP de gestión cerrados el 18-nov | SPI 0,74 | Crear las tareas de gestión al planificar el sprint |
| 2 | R01 Cámara con fallas o pocos fps | Daily de Sofía, 23-nov: "Mi cámara tiene un error" | Retraso en EAR y regla 20-20-20 | Medir fps en los 5 portátiles el 04-dic y elegir el equipo de la demo |
| 2 | R12 Un solo juego de sensores | Daily de Verónica, 23-nov: "No cuento con un sensor individual" | Pruebas ambientales dependen de un integrante | Turnar el nodo; usar `tools/nodo_simulado.py` para desarrollo |
| 2 | R05 | Daily de Karol, 23-nov: dudas sobre la conexión del ESP32 | Pruebas con sensores reales bloqueadas | Turnar el nodo; usar `tools/nodo_simulado.py` para desarrollo |
| 3 | R04 Baja disponibilidad del equipo | Días sin daily (25, 28, 29-nov); ausencia anunciada de Sebastián el 28-nov | 23 SP cerrados un día tarde | Verificar disponibilidad y reasignación en Jira |
| 3 | R06 Cierre fuera de plazo | SCRUM-24, 37, 39 y 40 cerradas el 01-dic | SPI y CPI 0,84 | Partir tareas > 5 SP y revisar la aceptación cada día |
| 4 | R12 Falla de un sensor | Lecturas de lux al azar por un bus I2C marginal (SCRUM-48) | SCRUM-45 y 48 cerraron tarde | Bus I2C a 10 kHz y descarte de tramas inválidas (PR #25), sin comprar repuesto |
| 4 | R08 Cambio de alcance sin aprobar | SCRUM-61 y 62 integradas (PR #23 y #27) | Trabajo fuera de la línea base | Registrar el cambio de alcance |
| 4 | R02 Exactitud al límite | Global 85,1 % (< 88 % del disparador) y 3 sesiones < 85 % | Criterio cumplido sin margen | Documentado; ajuste de calibración como trabajo futuro |


### 8.2 Estado de los riesgos al 06-dic

| ID | Riesgo | Severidad (03-dic) | Estado al 06-dic | ¿Disparador activo? |
|---|---|:---:|---|:---:|
| R01 | Cámara de la demo con pocos fps | 20 🔴 | Abierto. La medición en los 5 portátiles (04-dic) no se reporta en Slack. | ⚠️ Verificar |
| R02 | Exactitud con usuarios < 85 % | 15 🔴 | Abierto. SCRUM-44 en curso, sin resultados publicados. | ⚠️ Verificar |
| R03 | ESP32 sin conexión en la red de la demo | 16 🔴 | Abierto. Ensayo previsto para el 09-dic. | No |
| R04 | Baja disponibilidad en cierre de semestre | 16 🔴 | **Activo.** Pocas dailies en el Sprint 4 y sin tabla de disponibilidad publicada. | **Sí** |
| R05 | Firmware en una sola persona | 8 🟡 | Abierto. Plazo de la guía: 08-dic. | No |
| R06 | Sprint 5 no cierra antes del 10-dic | 12 🟡 | Abierto. 3 tareas del Sprint 5 sin responsable. | ⚠️ Riesgo alto |
| R07 | Costo real subestimado | 8 🟡 | **Activo.** Sin worklog en Jira. | **Sí** |
| R08 | SCRUM-61/62 sin cambio formal | 9 🟡 | Abierto. Sin commits que las referencien. | No |
| R09 | Alertas consideradas poco útiles | 9 🟡 | Abierto. Depende de las sesiones con usuarios. | No |
| R10 | Coherencia del motor < 95 % | 10 🟡 | Mejorando. SCRUM-46 en revisión con casos en `main`. | No |
| R11 | Alerta > 1 s en el equipo de la demo | 10 🟡 | Mejorando. SCRUM-47 en revisión. | No |
| R12 | Daño de un sensor sin repuesto | 8 🟡 | Abierto. | No |
| R13 | Dependencias incompatibles | 4 🟢 | Abierto. | No |
| R14 | No se consiguen usuarios de prueba | 12 🟡 | Abierto. Sesiones no confirmadas en Slack ni Jira. | ⚠️ Verificar |
| R15 | Lecturas ambientales no representativas | 2 🟢 | Abierto. | No |
| R16 | Regresión al integrar en `main` | 4 🟢 | Controlado. Los PR se integran con las pruebas en verde. | No |
| R17 | Una herramienta guarda imágenes | 5 🟢 | Controlado. Verificación de privacidad de SCRUM-49 sin archivos de imagen. | No |

**Riesgos nuevos identificados en esta revisión:** ninguno fuera del registro.

### 8.3 Estado de los riesgos al cierre del Sprint 4

La revisión completa al 09-dic está en la [sección 10 de Gestión de Riesgos](Gestión_Riesgos.md#10-revisión-al-cierre-del-sprint-4-09-dic). Resumen: se cierran R02, R10, R14 y R17; se materializaron R08 y R12; siguen activos R04 y R07, y R01 y R03 requieren el ensayo del 09-dic.

---

## 9. Acciones de mejora acumuladas

| # | Acción | Origen | Responsable | Estado |
|:---:|---|---|---|---|
| 1 | Crear las tareas de gestión al planificar el sprint | Retro S1 | Karol Burbano | ✅ Aplicada desde el S2 |
| 2 | Publicar la plantilla de daily en Slack cada día | Retro S1 | Jeidy Murillo | 🟡 Parcial (plantilla publicada 7 días, desde el 23-nov) |
| 3 | Documentar la reconfiguración del firmware | Retro S1 / R05 | Sebastián Castro | ⏳ Plazo 08-dic |
| 4 | Responder la daily todos los días | Retro S2 | Todo el equipo | 🔴 No se cumple |
| 5 | Integrar en PR pequeños durante el sprint | Retro S2 | Todo el equipo | ✅ Aplicada (PR #13 a #21) |
| 6 | Medir los fps de las cámaras del equipo | Retro S2 / R01 | Sofía Quenorán | ⚠️ Sin evidencia en Slack |
| 7 | Partir tareas de más de 5 SP | Retro S3 / R06 | Karol Burbano | ⏳ Pendiente para SCRUM-52 |
| 8 | Mover a *Finalizada* el mismo día del merge | Retro S3 | Todo el equipo | 🟡 Parcial |
| 9 | Asignar revisor al abrir cada PR | Retro S3 | Todo el equipo | 🟡 Parcial |
| 10 | Registrar horas reales en Jira | EVM S4 / R07 | Jeidy Murillo | 🔴 No iniciada |
| 11 | Publicar tabla de disponibilidad 06–10 dic | Retro S4 / R04 | Karol Burbano | 🔴 No iniciada |
| 12 | Asignar SCRUM-50, 53 y 54 | Retro S4 / R06 | Karol Burbano | 🔴 No iniciada |
| 13 | Registrar el cambio de alcance de SCRUM-61 y 62 | Cierre S4 / R08 | Karol Burbano | 🔴 No iniciada |
| 14 | Repetir la prueba de latencia MQTT durante 10 minutos continuos | Cierre S4 | Sebastián Castro | ✅ Realizada el 09-dic (P95 = 84,75 ms, 600/600) |

---

## Anexo: registro completo de Slack



| Canal | Mensajes | Uso |
|---|:---:|---|
| `#general` | 39 | Planificación inicial (07-oct), integración del bot (18-nov) y dailies de los Sprints 2 a 4 |


