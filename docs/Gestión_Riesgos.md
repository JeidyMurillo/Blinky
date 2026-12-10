# Gestión del riesgo: Proyecto Blinky

> **Proyecto:** Sistema inteligente para la prevención de fatiga visual (Blinky).
> **Fecha de corte:** 03-dic-2026 (Sprint 4 en curso; demostración en vivo el **10-dic-2026**). Las secciones 1 a 9 son el registro del 03-dic; la revisión al cierre del Sprint 4 está en la [sección 10](#10-revisión-al-cierre-del-sprint-4-09-dic).
> **Insumos:** [EDT](edt.md), supuestos del [Acta de Constitución](Acta_de_Constitución_de_Proyecto.md), [seguimiento EVM](EVM_Blinky_seguimiento.md), informes de prueba del repositorio y tablero SCRUM de Jira.
> **Equipo:** Karol Burbano (gerente del proyecto), Sebastián Castro, Verónica Mujica, Sofía Quenorán y Jeidy Murillo.

## Contenido

1. [Método y escalas](#1-método-y-escalas)
2. [Identificación](#2-identificación)
3. [Registro de riesgos (enunciado en tres partes)](#3-registro-de-riesgos)
4. [Análisis cualitativo](#4-análisis-cualitativo)
5. [Matriz de probabilidad e impacto](#5-matriz-de-probabilidad-e-impacto)
6. [Cuantificación de los riesgos rojos](#6-cuantificación-de-los-riesgos-rojos)
7. [Reserva de contingencia](#7-reserva-de-contingencia)
8. [Plan de respuesta](#8-plan-de-respuesta)
9. [Seguimiento](#9-seguimiento)
10. [Revisión al cierre del Sprint 4 (09-dic)](#10-revisión-al-cierre-del-sprint-4-09-dic)

---

## 1. Método y escalas

### Probabilidad (P)

| Valor | Nivel | Probabilidad usada en el cálculo |
|:---:|---|:---:|
| 1 | Muy baja | 10 % |
| 2 | Baja | 30 % |
| 3 | Media | 50 % |
| 4 | Alta | 70 % |
| 5 | Muy alta | 90 % |

### Impacto (I), estimado en horas de trabajo del equipo

| Valor | Nivel | Horas de retrabajo o retraso |
|:---:|---|---|
| 1 | Muy bajo | ≤ 2 h |
| 2 | Bajo | 3 – 4 h |
| 3 | Medio | 5 – 8 h |
| 4 | Alto | 9 – 16 h |
| 5 | Muy alto | > 16 h, **o** el evento deja sin cumplir un criterio de éxito del Acta |

### Severidad y zonas

**Severidad = P × I** (de 1 a 25).

| Zona | Severidad | Qué exige |
|---|:---:|---|
| 🔴 Roja | 15 – 25 | Cuantificar con costo esperado y plan completo: estrategia, acción, responsable y disparador |
| 🟡 Ámbar | 8 – 14 | Al menos un disparador observable y un responsable |
| 🟢 Verde | 1 – 7 | Se acepta y se revisa al cierre de cada sprint |

### Costo

**Costo de una hora = $50.000 COP**, la tarifa del Acta (rubro "Horas de trabajo del equipo").
**Costo esperado = probabilidad × costo del impacto.**

---

## 2. Identificación

La identificación se hizo en dos pasadas, como pide la guía.

### Pasada 1: recorrido de la EDT, paquete por paquete

Para cada rama de la EDT preguntamos: *¿qué podría impedir que este paquete se termine bien?*

| Rama de la EDT | Pregunta guía | Riesgos |
|---|---|---|
| 1.1 Proyecto planificado y controlado | ¿El seguimiento muestra la realidad? ¿Se controla el alcance? | R07, R08 |
| 1.2 / 1.5 Nodo IoT y comunicación ambiental | ¿El nodo y el canal MQTT funcionan fuera de la red de desarrollo? | R03, R05, R12 |
| 1.3 Detección de parpadeos | ¿La cámara y el EAR alcanzan el 85 % en condiciones reales? | R01, R02 |
| 1.6 Motor de evaluación | ¿Las reglas son coherentes con datos reales? | R10 |
| 1.7 Interfaz | ¿Las alertas son útiles para el usuario? | R09 |
| 1.8 Sistema integrado | ¿Rinde en el equipo de la demo? ¿Respeta la privacidad? | R11, R17 |
| 1.9 Pruebas | ¿Hay usuarios y tiempo para las pruebas? | R14 |
| 1.10 Despliegue | ¿Se instala igual en el PC final? ¿Una integración rompe main? | R13, R16 |
| 1.11 Documentación y cierre | ¿Alcanza el tiempo y la gente para cerrar? | R04, R06 |

### Pasada 2: supuestos del Acta convertidos en riesgos

| Supuesto del Acta | Por qué puede fallar | Riesgo |
|---|---|---|
| 1. Contamos con el ESP32, el BH1750 y el SHT31 durante todo el semestre. | Solo hay **un** sensor de cada tipo (Acta, Presupuesto). | R12 |
| 2. La red Wi-Fi permite una comunicación MQTT estable entre el PC y el ESP32. | La red de la demo no es la de desarrollo, y la IP del broker está fija en el firmware. | R03 |
| 3. El PC tiene una cámara HD con rendimiento suficiente para OpenCV y MediaPipe. | Una de las webcams del equipo entrega ~0,9 fps (`rendimiento_vision.md`). | R01, R11 |
| 4. Los sensores se ubicarán cerca del puesto de trabajo. | El nodo se ubica donde haya un puerto USB libre. | R15 |
| 5. Los usuarios de prueba colaborarán de forma objetiva. | Dependemos de voluntarios en semana de cierre de semestre. | R14 |

Resultado: **17 riesgos** (dentro del rango de 12 a 20).

---

## 3. Registro de riesgos

Cada riesgo está escrito con la estructura **debido a** (causa verificable) → **podría ocurrir** (evento incierto) → **lo que provocaría** (efecto sobre el proyecto). Las ideas que no pudieron escribirse así se descartaron (ver el final de esta sección).

| ID | Categoría | Origen | Debido a… | podría ocurrir que… | lo que provocaría… |
|---|---|---|---|---|---|
| R01 | Técnico | EDT 1.3.1.1 · Supuesto 3 | que la webcam de uno de los portátiles del equipo entrega ~0,9 fps (medido el 30-nov en `rendimiento_vision.md`) y un parpadeo dura entre 100 y 400 ms | la demo se haga en un equipo cuya cámara no capture los cuadros del cierre del ojo | perder parpadeos, quedar por debajo del 85 % de exactitud e incumplir el criterio de éxito 1 en vivo. |
| R02 | Técnico | EDT 1.3.1.3 · 1.9.2 | que al 03-dic la tabla de sesiones con usuarios de SCRUM-44 sigue vacía y el EAR cambia con gafas, contraluz y distancia | la exactitud global con usuarios reales quede por debajo del 85 % | rehacer calibración y repetir sesiones (~20 h) a pocos días de la entrega, e incumplir el criterio de éxito 1. |
| R03 | Externo | EDT 1.5.4 · 1.10.3.3 · Supuesto 2 | que el SSID, la contraseña y la IP del broker (`MQTT_HOST "192.168.1.10"`) están fijos en `firmware/esp32/src/config.h`, y la red del salón de la demo es distinta a la de desarrollo | el ESP32 no se conecte al broker del PC el 10-dic | una demo sin datos ambientales en vivo y ~12 h de diagnóstico, recompilación y nuevas pruebas. |
| R04 | Personas | EDT 1.9 · 1.11 | que el Sprint 4 y el Sprint 5 (48 SP) coinciden con la semana de cierre de semestre, cuando los 5 integrantes tienen entregas y exámenes de otras materias | la disponibilidad real del equipo baje a la mitad entre el 04 y el 10-dic | dejar sin cerrar las pruebas del Sprint 4 o el informe final, y un retraso de ~16 h sobre la entrega. |
| R05 | Personas | EDT 1.2.3 · 1.5.3 | que el firmware del ESP32 y el broker los desarrolló una sola persona (SCRUM-15, 16 y 17 asignadas a Sebastián Castro en Jira) | Sebastián no esté disponible durante el despliegue o la demo | que nadie más pueda reconfigurar el nodo, y un retraso de ~10 h en el despliegue (1.10.2.2). |
| R06 | Proceso | EDT 1.1.5 · 1.11 | que en el Sprint 3 cuatro tareas (23 SP) se cerraron un día después del corte y el SPI cayó a 0,84 (seguimiento EVM) | el Sprint 5, que solo dura 3 días, tampoco cierre antes del 10-dic | llegar a la demo sin el manual de usuario o el acta de cierre, y ~10 h de trabajo fuera de plazo. |
| R07 | Proceso | EDT 1.1.5 | que Jira no tiene horas registradas (worklog vacío) y el AC del EVM se calcula con una aproximación | el costo real del proyecto esté subestimado y un sobrecosto no se detecte a tiempo | tomar decisiones de control con un CPI equivocado y ~4 h para reconstruir el costo real al cierre. |
| R08 | Requisitos | EDT 1.1.1 · 1.7 | que el 03-dic se crearon dos solicitudes nuevas (SCRUM-61 selector de cámara y SCRUM-62 dirección del ajuste ambiental) sin estimar y sin cambio formal de alcance | el equipo las implemente dentro de los Sprints 4 y 5 | quitar ~8 h a las pruebas y a la documentación, que están en la ruta hacia la entrega. |
| R09 | Requisitos | EDT 1.7.4 · 1.9.3 | que el criterio de éxito del interesado "no desactivan los avisos y los consideran útiles" no tiene métrica ni caso de prueba en la rama 1.9 | el docente o el cliente no acepten la utilidad de las alertas en la demo | ~6 h de retrabajo en mensajes y umbrales de las alertas. |
| R10 | Técnico | EDT 1.6.2 · 1.6.6 | que los umbrales del motor (`Umbrales_del_motor.md`) se fijaron con valores de referencia y los 20 casos de prueba (SCRUM-46) siguen en curso | la coherencia lógica del motor quede por debajo del 95 % | ajustar reglas y repetir los 20 casos (~6 h), e incumplir el criterio de éxito 3. |
| R11 | Técnico | EDT 1.8.3 · Supuesto 3 | que el consumo de la app completa (20,3 % de CPU, 245 MB) se midió en un Core i5-12450H y el equipo de la demo puede ser otro | con todos los módulos corriendo, la alerta tarde más de 1 s en mostrarse | ~8 h de optimización en el equipo final, e incumplir el criterio de éxito 4. |
| R12 | Externo | EDT 1.2.2 · 1.5.1 · Supuesto 1 | que solo hay un BH1750 y un SHT31, cableados por I2C en protoboard, y reponerlos depende de un proveedor externo | un sensor se dañe o se suelte al transportar el nodo a la demo | lecturas `NaN`, un panel ambiental vacío, ~10 h de reparación y $54.427 en sensores de repuesto. |
| R13 | Externo | EDT 1.10.1 · 1.10.2 | que `app/requirements.txt` declara las dependencias con `>=` (sin versión fija) y MediaPipe exige instalación manual en Windows | al instalar en el PC final se descargue una versión incompatible de MediaPipe, OpenCV o NumPy | que la app no arranque en el entorno final y ~4 h para fijar versiones y reinstalar. |
| R14 | Personas | EDT 1.9.3 · Supuesto 5 | que las pruebas con usuarios dependen de voluntarios (incluido el cliente, guardia de seguridad con turnos) y SCRUM-44 pide al menos 3 usuarios | no se consigan los usuarios antes del 07-dic | un informe 1.9.3 incompleto, una exactitud sin evidencia suficiente y ~10 h para reprogramar sesiones. |
| R15 | Técnico | EDT 1.5.1 · Supuesto 4 | que el nodo se conecta donde haya un puerto USB libre, no necesariamente junto al puesto, y el BH1750 puede recibir la luz de la pantalla | las lecturas de luz, temperatura o humedad no representen el puesto del usuario | recomendaciones ambientales equivocadas en la demo y ~2 h para reubicar y recalibrar. |
| R16 | Proceso | EDT 1.8.1 · 1.10.2.2 | que cinco personas integran por pull requests a `main` (20 merges a la fecha) y el repositorio no tiene CI que ejecute las pruebas automáticas (177 al 03-dic) | una integración rompa una funcionalidad que ya estaba lista | una regresión descubierta tarde y ~4 h para encontrarla y corregirla antes de la demo. |
| R17 | Requisitos | EDT 1.8.2 | que herramientas de depuración como `tools/perf_vision.py --camera` y el overlay de la UI manejan cuadros de video completos | una herramienta o un cambio guarde imágenes del usuario en disco | violar la exclusión de alcance "almacenamiento de video", invalidar el informe de privacidad (1.8.2.1) y ~6 h de corrección y nueva verificación. |

### Ideas descartadas (no son riesgos)

| Idea | Por qué se descartó |
|---|---|
| "Que el proyecto salga mal." | No tiene causa verificable ni evento concreto: es un miedo. |
| "Que MediaPipe no sirva." | Ya está implementado y probado (32 pruebas OK en `test_blink_detection.py`). No hay incertidumbre: es un hecho. |
| "Que el profesor sea muy exigente." | No se puede escribir con una causa verificable ni con un efecto medible sobre el proyecto. |

### Cobertura por categoría

| Categoría | Riesgos | Cantidad |
|---|---|:---:|
| Técnico | R01, R02, R10, R11, R15 | 5 |
| Personas | R04, R05, R14 | 3 |
| Requisitos | R08, R09, R17 | 3 |
| Externo (dependencias) | R03, R12, R13 | 3 |
| Proceso | R06, R07, R16 | 3 |
| **Total** | | **17** |

Los riesgos técnicos son menos de un tercio del registro. Hay riesgos de personas (disponibilidad, conocimiento concentrado, voluntarios) y de dependencias externas (red, proveedor de sensores, paquetes de PyPI).

---

## 4. Análisis cualitativo

Registro ordenado por severidad.

| ID | Riesgo (resumen) | Categoría | P | I | Impacto (h) | Severidad | Zona |
|---|---|---|:---:|:---:|:---:|:---:|:---:|
| R01 | Cámara del equipo de la demo con muy pocos fps | Técnico | 4 | 5 | 16 | **20** | 🔴 Roja |
| R03 | ESP32 sin conexión al broker en la red de la demo | Externo | 4 | 4 | 12 | **16** | 🔴 Roja |
| R04 | Baja disponibilidad del equipo en cierre de semestre | Personas | 4 | 4 | 16 | **16** | 🔴 Roja |
| R02 | Exactitud con usuarios reales < 85 % | Técnico | 3 | 5 | 20 | **15** | 🔴 Roja |
| R06 | Sprint 5 no cierra antes del 10-dic | Proceso | 3 | 4 | 10 | **12** | 🟡 Ámbar |
| R14 | No se consiguen usuarios de prueba a tiempo | Personas | 3 | 4 | 10 | **12** | 🟡 Ámbar |
| R10 | Coherencia del motor < 95 % | Técnico | 2 | 5 | 6 | **10** | 🟡 Ámbar |
| R11 | Alerta > 1 s en el equipo de la demo | Técnico | 2 | 5 | 8 | **10** | 🟡 Ámbar |
| R08 | Implementar SCRUM-61/62 sin cambio formal | Requisitos | 3 | 3 | 8 | **9** | 🟡 Ámbar |
| R09 | Alertas consideradas poco útiles | Requisitos | 3 | 3 | 6 | **9** | 🟡 Ámbar |
| R05 | Conocimiento del firmware en una sola persona | Personas | 2 | 4 | 10 | **8** | 🟡 Ámbar |
| R07 | Costo real subestimado (sin horas en Jira) | Proceso | 4 | 2 | 4 | **8** | 🟡 Ámbar |
| R12 | Daño de un sensor sin repuesto | Externo | 2 | 4 | 10 | **8** | 🟡 Ámbar |
| R17 | Una herramienta guarda imágenes del usuario | Requisitos | 1 | 5 | 6 | **5** | 🟢 Verde |
| R13 | Dependencias incompatibles al instalar | Externo | 2 | 2 | 4 | **4** | 🟢 Verde |
| R16 | Regresión al integrar en `main` | Proceso | 2 | 2 | 4 | **4** | 🟢 Verde |
| R15 | Lecturas ambientales no representativas | Técnico | 2 | 1 | 2 | **2** | 🟢 Verde |

**Por qué algunos tienen impacto 5 con 16 h o menos:** R01, R10, R11 y R17 se calificaron con impacto 5 porque, si ocurren, dejan sin cumplir un criterio de éxito o una exclusión del Acta, aunque arreglarlos tome pocas horas.

**Resumen:** 4 riesgos rojos, 9 ámbar y 4 verdes.

---

## 5. Matriz de probabilidad e impacto

Cada celda indica su zona con un color y lista los riesgos que caen en ella.

| Probabilidad ↓ / Impacto → | 1 Muy bajo | 2 Bajo | 3 Medio | 4 Alto | 5 Muy alto |
|---|:---:|:---:|:---:|:---:|:---:|
| **5 Muy alta** | 🟢 5 | 🟡 10 | 🔴 15 | 🔴 20 | 🔴 25 |
| **4 Alta** | 🟢 4 | 🟡 8<br>**R07** | 🟡 12 | 🔴 16<br>**R03, R04** | 🔴 20<br>**R01** |
| **3 Media** | 🟢 3 | 🟢 6 | 🟡 9<br>**R08, R09** | 🟡 12<br>**R06, R14** | 🔴 15<br>**R02** |
| **2 Baja** | 🟢 2<br>**R15** | 🟢 4<br>**R13, R16** | 🟢 6 | 🟡 8<br>**R05, R12** | 🟡 10<br>**R10, R11** |
| **1 Muy baja** | 🟢 1 | 🟢 2 | 🟢 3 | 🟢 4 | 🟢 5<br>**R17** |

---

## 6. Cuantificación de los riesgos rojos

**Fórmulas:**
- Costo del impacto = horas × $50.000.
- Costo esperado sin mitigación = P × costo del impacto.
- Costo esperado con mitigación = costo de la mitigación + P residual × costo del impacto residual.

Si el costo con mitigación es menor, se mitiga. Si no, se acepta y el costo esperado pasa a la reserva.

| | R01 Cámara | R02 Exactitud | R03 Red de la demo | R04 Disponibilidad |
|---|---:|---:|---:|---:|
| Impacto si ocurre | 16 h = $800.000 | 20 h = $1.000.000 | 12 h = $600.000 | 16 h = $800.000 |
| P sin mitigación | 70 % | 50 % | 70 % | 70 % |
| **Costo esperado sin mitigación** | **$560.000** | **$500.000** | **$420.000** | **$560.000** |
| Costo de la mitigación | 3 h = $150.000 | 6 h = $300.000 | 3 h = $150.000 | 2 h = $100.000 |
| P residual | 10 % | 30 % | 10 % | 50 % |
| Impacto residual | 16 h = $800.000 | 10 h = $500.000 | 4 h = $200.000 | 8 h = $400.000 |
| Costo esperado residual | $80.000 | $150.000 | $20.000 | $200.000 |
| **Costo esperado con mitigación** | **$230.000** | **$450.000** | **$170.000** | **$300.000** |
| Ahorro esperado | $330.000 | $50.000 | $250.000 | $260.000 |
| **Decisión** | **Mitigar** | **Mitigar** | **Mitigar** | **Mitigar** |
| Severidad residual | P1 × I5 = 5 🟢 | P2 × I4 = 8 🟡 | P1 × I2 = 2 🟢 | P3 × I3 = 9 🟡 |

**Justificación de cada decisión:**

- **R01: mitigar.** Medir los fps de la cámara en los 5 portátiles cuesta 3 h y baja la probabilidad del 70 % al 10 %, porque la demo se hará en un equipo con cámara comprobada. El costo esperado baja de $560.000 a $230.000. Es el mayor ahorro del registro.
- **R02: mitigar, aunque el ahorro es pequeño ($50.000).** Adelantar las sesiones al 04-dic no cambia mucho la probabilidad de no llegar al 85 %. Lo que cambia es el impacto: si el resultado sale mal, quedan 5 días para corregir en vez de 1, así que el retrabajo baja de 20 h a 10 h. Con el número a favor, mitigar sale más barato que aceptar; además, aceptar dejaría el criterio de éxito 1 al azar.
- **R03: mitigar.** Llevar una red propia (punto de acceso del celular) cuesta 3 h de configuración y ensayo y elimina la dependencia de la red del salón. El costo esperado baja de $420.000 a $170.000. Si aun así falla, el nodo simulado (`tools/nodo_simulado.py`) mantiene la demo, por eso el impacto residual es solo de 4 h.
- **R04: mitigar.** Planificar la disponibilidad real y empezar el informe final en paralelo cuesta 2 h y reduce a la mitad el retraso posible. El costo esperado baja de $560.000 a $300.000. La probabilidad residual sigue siendo media (50 %) porque la carga académica no la controla el equipo; por eso R04 queda en ámbar y se sigue vigilando.

**Totales de los riesgos rojos:**

| | Valor |
|---|---:|
| Costo esperado sin mitigar | $2.040.000 |
| Costo de las mitigaciones | $700.000 (14 h) |
| Costo esperado residual | $450.000 |
| **Costo esperado con mitigación** | **$1.150.000** |
| **Ahorro esperado** | **$890.000** |

---

## 7. Reserva de contingencia

La reserva de contingencia se calcula como la **suma de los costos esperados de los riesgos que se aceptan**, es decir, los que no tienen mitigación y cuyo efecto se absorbe si ocurre.

| ID | Riesgo | Estrategia | P | Costo del impacto | Costo esperado |
|---|---|---|:---:|---:|---:|
| R10 | Coherencia del motor < 95 % | Aceptar (activa) | 30 % | 6 h = $300.000 | $90.000 |
| R11 | Alerta > 1 s en el equipo de la demo | Aceptar (activa) | 30 % | 8 h = $400.000 | $120.000 |
| R12 | Daño de un sensor sin repuesto | Aceptar (activa) | 30 % | 10 h + sensores = $554.427 | $166.328 |
| R13 | Dependencias incompatibles | Aceptar | 30 % | 4 h = $200.000 | $60.000 |
| R15 | Lecturas ambientales no representativas | Aceptar | 30 % | 2 h = $100.000 | $30.000 |
| R16 | Regresión al integrar en `main` | Aceptar | 30 % | 4 h = $200.000 | $60.000 |
| R17 | Una herramienta guarda imágenes | Aceptar | 10 % | 6 h = $300.000 | $30.000 |
| | | | | **Reserva de contingencia** | **$556.328** |

**Lectura de la reserva:**

- **Equivale a ~11 h de trabajo del equipo.** $556.328 / $50.000 por hora.
- **Solo $16.328 son dinero:** el 30 % de los $54.427 que costarían el SHT31 y el BH1750 de repuesto (R12). El resto son horas del equipo.
- **El Acta reserva solo $50.000 para imprevistos.** Alcanza para la parte en dinero (comprar un sensor), pero no para las horas. Recomendamos actualizar la reserva del Acta a **$556.328** mediante un cambio formal, o dejar explícitas ~11 h de holgura en el Sprint 5.
- **La reserva no incluye el riesgo residual de los rojos mitigados** ($450.000, sección 6). Ese valor se vigila con los disparadores de la sección 8.

---

## 8. Plan de respuesta

### 8.1 Riesgos rojos (plan completo obligatorio)

| ID | Estrategia | Acción concreta (qué, cuándo) | Responsable | Disparador observable | Plan de contingencia si se dispara |
|---|---|---|---|---|---|
| R01 | Mitigar | **Medir** los fps de la cámara en los 5 portátiles con `python tools\perf_vision.py --profile tuned --seconds 20 --camera` el **04-dic**, **elegir** como equipo de la demo uno con ≥ 15 fps sostenidos y **dejar** el resultado en `rendimiento_vision.md`. | Sofía Quenorán | La medición da < 10 fps en el equipo elegido, o el panel ocular muestra `· ahorro` en el ensayo del 09-dic. | Pedir prestada una webcam USB al laboratorio el mismo día y repetir la medición; si no se consigue, usar el portátil de otro integrante. |
| R02 | Mitigar | **Ejecutar** las 5 sesiones de SCRUM-44 (3 usuarios; luz normal, contraluz y con gafas) el **04-dic**, **evaluar** cada CSV con `tools\blink_eval.py` ese mismo día y **llenar** la tabla de `Validacion_Exactitud_Parpadeo_SCRUM-44.md`. | Karol Burbano | La exactitud de cualquier sesión es < 85 % o la global es < 88 % (margen de seguridad). | Recalibrar con más muestras, subir `min_closed_frames` y repetir solo las sesiones fallidas el 05-dic. |
| R03 | Mitigar | **Configurar** el punto de acceso de un celular como red fija de la demo, **compilar** el firmware con ese SSID y con la IP del PC en esa red, y **ensayar** la conexión en el salón el **09-dic**. | Sebastián Castro | El tópico `fatiga/ambient/status` muestra `offline`, o pasan más de 15 s sin lecturas en `fatiga/ambient` durante el ensayo. | Cambiar a `tools/nodo_simulado.py` para continuar la demo y mostrar la evidencia de latencia ya medida en SCRUM-45. |
| R04 | Mitigar | **Publicar** el **04-dic** en el canal del equipo una tabla de disponibilidad por persona y día (04–10 dic), **reasignar** en Jira las tareas del Sprint 5 según esa tabla y **empezar** el informe final (SCRUM-52) el 04-dic, en paralelo con las pruebas. | Karol Burbano | En la reunión diaria, una tarea del Sprint 4 o 5 lleva 2 días sin avance, o alguien reporta menos de 2 h disponibles en un día. | Recortar el informe final a lo que exige la rúbrica y pasar las mejoras opcionales a "trabajo futuro". |

### 8.2 Riesgos ámbar (disparador obligatorio)

| ID | Estrategia | Acción | Responsable | Disparador observable |
|---|---|---|---|---|
| R06 | Mitigar | Dividir las tareas del Sprint 5 de más de 5 SP (SCRUM-52) en subtareas de ≤ 3 SP y revisar la aceptación cada día. | Karol Burbano | El 08-dic a las 18:00 hay menos del 30 % de los SP del Sprint 5 en *Finalizada*. |
| R14 | Mitigar | Agendar el 04-dic, por escrito, las sesiones con 3 usuarios (incluido el cliente) con fecha y hora, y tener 2 suplentes. | Jeidy Murillo | Al 05-dic hay menos de 3 sesiones confirmadas, o un usuario cancela. |
| R10 | Aceptar (activa) | Ejecutar los 20 casos de SCRUM-46 y, si alguno falla, ajustar el umbral de esa regla. | Verónica Mujica | Más de 1 caso de los 20 falla (coherencia < 95 %). |
| R11 | Aceptar (activa) | Si se dispara, bajar `runtime.cpu_duty_target` a 0,20 y `camera.fps` a 10, como indica `rendimiento_vision.md`. | Sofía Quenorán | En SCRUM-47, más de 1 de las 20 alertas tarda > 1 s, o la CPU supera el 30 % de un núcleo en el equipo de la demo. |
| R08 | Evitar | No implementar SCRUM-61 ni SCRUM-62 hasta que el equipo apruebe por escrito un cambio de alcance; si no se aprueba, pasan a "trabajo futuro". | Karol Burbano | Aparece un commit o un PR que referencia SCRUM-61 o SCRUM-62 sin el cambio aprobado. |
| R09 | Mitigar | Agregar a la prueba con usuarios (1.9.3) la pregunta "¿desactivaría este aviso?" con escala del 1 al 5 y registrar las respuestas. | Verónica Mujica | Más de 1 de 3 usuarios responde 4 o 5 (desactivaría el aviso). |
| R05 | Mitigar | Grabar una guía de 15 minutos (o un README en `firmware/`) para cambiar SSID e IP, compilar y cargar el firmware; Jeidy la ejecuta una vez antes del 08-dic. | Sebastián Castro | El 08-dic Jeidy no ha logrado cargar el firmware sola. |
| R07 | Mitigar | Registrar en Jira (worklog) las horas reales de cada tarea desde el 04-dic y recalcular el AC del EVM al cierre del Sprint 4. | Jeidy Murillo | Al cierre del Sprint 4 (07-dic), menos del 80 % de las tareas cerradas tiene horas registradas. |
| R12 | Aceptar (activa) | Transportar el nodo en una caja con el cableado fijado con cinta; si se daña un sensor, comprar el repuesto con la reserva. | Sebastián Castro | El ESP32 publica `NaN` o valores fuera de rango, o falta un sensor en el escaneo I2C (`0x23` o `0x44`). |

### 8.3 Riesgos verdes (aceptados, se revisan al cierre de cada sprint)

| ID | Estrategia | Responsable | Disparador observable |
|---|---|---|---|
| R13 | Aceptar | Jeidy Murillo | `pip install -r app/requirements.txt` falla, o la app no arranca en el PC final. Respuesta: fijar las versiones probadas (`pip freeze`) en el requirements. |
| R16 | Aceptar | Jeidy Murillo | La suite de pruebas automáticas (`python -m unittest discover -s tests`) no pasa después de un merge a `main`. Respuesta: revertir el merge y corregir en la rama. |
| R15 | Aceptar | Sebastián Castro | El BH1750 marca más de 300 lux con la luz del salón apagada (recibe la luz de la pantalla). Respuesta: reubicar el nodo junto al puesto. |
| R17 | Aceptar | Jeidy Murillo | Aparecen archivos `.png`, `.jpg` o `.mp4` nuevos en el repositorio o en `tools/data/` después de una prueba. Respuesta: borrarlos, corregir la herramienta y repetir la verificación de privacidad (SCRUM-49). |

---

## 9. Seguimiento

- **Cuándo se revisa:** en la reunión diaria del equipo, cada responsable confirma si su disparador se activó. Al cierre de cada sprint se actualizan P, I y la severidad.
- **Cuando se dispara un riesgo:** se ejecuta su plan de contingencia, se registra en Jira como tarea vinculada a la épica "Gestión del proyecto" (SCRUM-1) y se descuenta lo gastado de la reserva de contingencia.
- **Riesgos del Acta original:** los 5 riesgos de la matriz del Acta siguen cubiertos. Falsos positivos o negativos → R01 y R02. Caída del broker → R03. Latencia en la integración → R11. Baja precisión del motor → R10. Fallas físicas de los sensores → R12. Este registro agrega 11 riesgos que el Acta no tenía, sobre todo de personas, requisitos y proceso.

---

## 10. Revisión al cierre del Sprint 4 (09-dic)

Revisión con la evidencia del repositorio y del [EVM](EVM_Blinky_seguimiento.md) al 09-dic. Las severidades son las del 03-dic; la columna *Estado* dice qué pasó desde entonces.

| ID | Riesgo | Severidad (03-dic) | Estado al 09-dic | Evidencia |
|---|---|:---:|---|---|
| R01 | Cámara de la demo con pocos fps | 20 🔴 | **Abierto, vigilar.** La cámara del equipo de pruebas falló durante SCRUM-48 y la medición de fps en los 5 portátiles no está documentada. | [SCRUM-48](Pruebas_Recuperacion_SCRUM-48.md), escenario 4 |
| R02 | Exactitud con usuarios < 85 % | 15 🔴 | **Cerrado, al límite.** El disparador (global < 88 %) se activó: global 85,1 % y 3 sesiones < 85 %. El criterio de éxito 1 se cumple. | [Validación SCRUM-44](Validacion_Exactitud_Parpadeo_SCRUM-44.md) |
| R03 | ESP32 sin conexión en la red de la demo | 16 🔴 | Abierto. Depende del ensayo en el salón del 09-dic. | — |
| R04 | Baja disponibilidad en cierre de semestre | 16 🔴 | **Activo.** SCRUM-45 y 48 cerraron 1 y 2 días tarde; no hay tabla de disponibilidad publicada. | [EVM](EVM_Blinky_seguimiento.md), semana 4 |
| R05 | Firmware en una sola persona | 8 🟡 | Abierto. No hay guía de reconfiguración del firmware en `firmware/esp32/`. | Repositorio |
| R06 | Sprint 5 no cierra antes del 10-dic | 12 🟡 | Abierto. Se revisa al cierre del Sprint 5. | — |
| R07 | Costo real subestimado | 8 🟡 | **Activo.** El AC del EVM sigue siendo una aproximación sin horas registradas. | [EVM](EVM_Blinky_seguimiento.md), Anexo A |
| R08 | SCRUM-61/62 sin cambio formal | 9 🟡 | **Materializado.** Se integraron en los PR #23 (07-dic) y #27 (08-dic) sin cambio de alcance registrado. | Historial de `git` |
| R09 | Alertas consideradas poco útiles | 9 🟡 | Abierto. No hay registro de la pregunta «¿desactivaría este aviso?» en las sesiones con usuarios. | — |
| R10 | Coherencia del motor < 95 % | 10 🟡 | **Cerrado.** 20 de 20 casos pasan (100 %). | [SCRUM-46](Casos_Motor_Decision_SCRUM-46.md) |
| R11 | Alerta > 1 s en el equipo de la demo | 10 🟡 | **Cerrado.** Medido en el PC de la demo el 09-dic: 100 de 100 mediciones bajo 1 s, P95 = 13,37 ms. | [SCRUM-47](Casos_Dashboard_SCRUM-47.md) |
| R12 | Daño de un sensor sin repuesto | 8 🟡 | **Materializado y resuelto.** El BH1750 entregaba lecturas al azar por un bus I2C marginal; se corrigió en el firmware sin comprar repuesto. | PR #25, [SCRUM-48](Pruebas_Recuperacion_SCRUM-48.md) |
| R13 | Dependencias incompatibles | 4 🟢 | Abierto. `app/requirements.txt` sigue con versiones `>=`. | Repositorio |
| R14 | No se consiguen usuarios de prueba | 12 🟡 | **Cerrado.** Se hicieron las sesiones con 3 usuarios el 07-dic. | [Validación SCRUM-44](Validacion_Exactitud_Parpadeo_SCRUM-44.md) |
| R15 | Lecturas ambientales no representativas | 2 🟢 | Abierto. | — |
| R16 | Regresión al integrar en `main` | 4 🟢 | Controlado. La suite tiene 290 pruebas y los PR se integran con las pruebas en verde. | `app/tests/` |
| R17 | Una herramienta guarda imágenes | 5 🟢 | **Cerrado.** 60 min con 0 imágenes o videos guardados. | [SCRUM-49](Pruebas_Privacidad_Rendimiento.md) |

**Resumen:** 4 riesgos cerrados (R02, R10, R14, R17), 2 materializados (R08, R12), 2 activos (R04, R07) y 9 abiertos o controlados. No se usó la reserva de contingencia: la falla del sensor se resolvió sin comprar repuesto.
