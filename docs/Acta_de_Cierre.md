# Acta de Cierre del Proyecto

| Campo | Información |
| :--- | :--- |
| **Nombre del proyecto:** | Sistema inteligente para la prevención de fatiga visual mediante detección de parpadeos, monitoreo del tiempo de exposición a pantallas y condiciones ambientales (iluminación, temperatura y humedad), **Blinky**. |
| **Gerente del proyecto:** | Karol Nasner |
| **Cliente:** | Oscar Eduardo Materon (Guardia de Seguridad) |
| **Docente evaluador:** | Alvaro Salazar Victoria |
| **Equipo:** | Karol Burbano (gerencia), Sebastián Castro (IoT y firmware), Verónica Mujica (motor y dashboard), Sofía Quenorán (integración y pruebas), Jeidy Murillo (privacidad, rendimiento y seguimiento) |
| **Fecha de inicio:** | 26-oct-2026 (Acta de Constitución); ejecución en sprints desde el 10-nov-2026 |
| **Fecha de finalización planeada:** | 10-dic-2026 |
| **Fecha de cierre real:** | 10-dic-2026 |
| **Tarea de Jira:** | SCRUM-54, Acta de cierre y lecciones aprendidas |

---

## 1. Resumen del cierre

El proyecto entregó el 10 de diciembre de 2026, en la fecha comprometida, un prototipo funcional que detecta parpadeos con la cámara del PC, recibe luz, temperatura y humedad desde un nodo ESP32 por MQTT, combina esas señales con el tiempo frente a la pantalla en un motor de reglas y muestra las recomendaciones en un dashboard de escritorio. **Los cinco criterios de éxito del [Acta de Constitución](Acta_de_Constitución_de_Proyecto.md) se cumplen.** El costo cerró dentro del presupuesto aprobado y la reserva de imprevistos ($50.000) no se usó.

---

## 2. Cumplimiento de los criterios de éxito del Acta

| N.° | Criterio de éxito | Meta del Acta | Resultado obtenido | Evidencia | Estado |
| :---: | :--- | :--- | :--- | :--- | :---: |
| 1 | Exactitud en la detección de parpadeos | ≥ 85 % en pruebas con usuarios | **85,1 %** por evento con umbral calibrado (74/87); 88,5 % con umbral fijo 0,21. 3 usuarios, 6 sesiones, 84 parpadeos reales. Precisión 96,1 % | [Validación SCRUM-44](Validacion_Exactitud_Parpadeo_SCRUM-44.md) | ✅ Cumple |
| 2 | Latencia de datos ambientales (ESP32 → PC por MQTT) | < 2 s en P95 durante 10 min continuos | **P95 = 84,75 ms**; 600/600 mensajes sin pérdidas; media 30,37 ms; máxima 342,20 ms (ida y vuelta, cota superior) | [Evidencia SCRUM-45](evidencias/scrum45_mqtt_10min.txt) | ✅ Cumple |
| 3 | Coherencia lógica del motor de decisión | ≥ 95 % en 20 casos | **100 %** (20/20 casos coherentes) | [Casos SCRUM-46](Casos_Motor_Decision_SCRUM-46.md) | ✅ Cumple |
| 4 | Tiempo de despliegue de alertas en el dashboard | < 1 s en ≥ 95 % de 20 pruebas | **100 %** bajo 1 s (100 mediciones: 20 casos × 5 corridas); P95 = 13,37 ms en el PC de la demo | [Casos SCRUM-47](Casos_Dashboard_SCRUM-47.md) | ✅ Cumple |
| 5 | Entrega del prototipo | A más tardar el 10-dic-2026 | Prototipo desplegado (SCRUM-50) y demostración en vivo (SCRUM-53) el **10-dic-2026** | Jira SCRUM-50 y SCRUM-53 | ✅ Cumple |

### Cumplimiento de los objetivos

| Objetivo del Acta | Resultado |
| :--- | :--- |
| 1. Monitoreo del parpadeo en tiempo real con la cámara del PC | Cumplido. EAR con MediaPipe, calibración por usuario, histéresis y métricas por minuto. Criterio 1. |
| 2. Nodo IoT ambiental (ESP32 + BH1750 + SHT31) | Cumplido. Firmware con reconexión y LWT, broker Mosquitto y nodo simulado. Criterio 2. |
| 3. Motor de decisión con reglas unificadas | Cumplido. Reglas de parpadeo bajo, 20-20-20, luz, temperatura y humedad con umbrales configurables. Criterio 3. |
| 4. Dashboard de alertas preventivas | Cumplido. Paneles de parpadeo, ambiente y alertas, historial, pausa guiada y resumen de sesión. Criterio 4. |

### Criterios complementarios verificados

| Verificación | Resultado | Evidencia |
| :--- | :--- | :--- |
| Privacidad: el video solo se procesa en memoria | 0 imágenes o videos guardados en 60 min; la calibración solo guarda números (< 1 KB) | [Privacidad y rendimiento SCRUM-49](Pruebas_Privacidad_Rendimiento.md) |
| Rendimiento | CPU media 18,2 % de un núcleo (2,3 % del equipo); RSS pico 191,5 MB; sin fugas en 60 min | [Privacidad y rendimiento SCRUM-49](Pruebas_Privacidad_Rendimiento.md) |
| Recuperación ante fallos | 4 de 5 escenarios probados con el nodo real sin reinicio manual ni pérdida de datos; la pérdida de cámara solo se verificó con prueba automatizada | [Recuperación SCRUM-48](Pruebas_Recuperacion_SCRUM-48.md) |
| Calidad del código | Más de 340 pruebas automáticas; integración por pull requests con las pruebas en verde | `app/tests/` |

---

## 3. Entregables aceptados

| EDT / Épica | Entregable | Tareas de Jira | Estado al cierre |
| :--- | :--- | :--- | :--- |
| E1 (`SCRUM-1`) | Gestión del proyecto: Acta, EDT, historias de usuario, cronograma, riesgos, EVM, plan de calidad, retrospectivas | SCRUM-55 a 60 y tareas de gestión | ✅ Aceptado |
| E2 (`SCRUM-2`) | Nodo IoT ambiental y MQTT: contratos JSON/MQTT, firmware ESP32, broker, nodo simulado | Sprint 1 | ✅ Aceptado |
| E3 (`SCRUM-3`) | Visión y detección de parpadeos: cámara, landmarks, EAR, calibración, optimización | SCRUM-21 a 24 | ✅ Aceptado |
| E4 (`SCRUM-4`) | Tiempo frente a la pantalla: presencia, cronómetro, pausas | SCRUM-25 a 28 | ✅ Aceptado |
| E5 (`SCRUM-5`) | Motor de decisión: reglas, 20-20-20, ambiente, umbrales | SCRUM-29 a 33 | ✅ Aceptado |
| E6 (`SCRUM-6`) | Dashboard: paneles, tiempo real < 1 s, historial | SCRUM-34 a 38 | ✅ Aceptado |
| E7 (`SCRUM-7`) | Integración, runtime y storage: pipelines real y simulado, SQLite, `main.py`, privacidad | SCRUM-39 a 43 | ✅ Aceptado |
| E8 (`SCRUM-8`) | Pruebas y validación de los criterios del Acta | SCRUM-44 a 49 | ✅ Aceptado |
| E9 (`SCRUM-9`) | Despliegue, documentación y cierre | SCRUM-50 despliegue ✅, SCRUM-51 [manual](manual_usuario.md) ✅, SCRUM-52 informe final ✅, SCRUM-53 demo ✅, SCRUM-54 esta acta ✅ | ✅ Aceptado |

**Entregado y fuera de la línea base:** SCRUM-61 (selector de cámara) y SCRUM-62 (mensajes ambientales que indican si subir o bajar el valor). Mejoran la app a partir de las pruebas con usuarios, no cambian el BAC y se registran en esta acta como cambio de alcance aceptado al cierre.

---

## 4. Desempeño de costo y cronograma (EVM)

Fuente: [Seguimiento EVM](EVM_Blinky_seguimiento.md). BAC = **$4.468.927 COP** (84 h de trabajo + componentes). Reserva de imprevistos: $50.000.

| Indicador | Semana 1 | Semana 2 | Semana 3 | Semana 4 | Cierre (10-dic) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| SPI | 0,74 🔴 | 1,00 🟢 | 0,84 🔴 | 0,97 🟢 | 1,00 🟢 |
| CPI | 1,00 🟢 | 1,00 🟢 | 0,84 🔴 | 0,97 🟢 | 1,00 🟢 |
| % completado | 20,8 % | 48,9 % | 63,7 % | 84,7 % | 100 % |
| EAC | $4.468.927 | $4.468.927 | $5.292.649 | $4.630.667 | $4.468.927 |

- **Costo final:** EAC = BAC = $4.468.927 (VAC = $0). Componentes comprados al precio del Acta ($268.927). **La reserva de $50.000 no se usó.**
- **Plazo:** el prototipo y la demostración se entregaron el 10-dic-2026, la fecha del Acta.
- **Limitación:** el AC del sueldo es una aproximación, porque el equipo no registró horas en Jira (ver lecciones aprendidas).

---

## 5. Desviaciones

| # | Desviación | Causa | Impacto | Cómo se resolvió |
| :---: | :--- | :--- | :--- | :--- |
| 1 | Sprint 1 cerró con SPI 0,74 | 14 SP de gestión (SCRUM-55 a 60) creados a mitad del sprint y cerrados el 18-nov | Atraso de 1 día en E1 | Las tareas de gestión se crean al planificar el sprint (aplicado desde el Sprint 2) |
| 2 | Sprint 3 cerró con SPI y CPI 0,84 | Baja disponibilidad del equipo (R04) y tareas grandes (SCRUM-24, 37, 39 y 40, de 5–8 SP) | 23 SP cerrados un día tarde (01-dic) | Se recuperó en el Sprint 4; se recomendó partir tareas > 5 SP |
| 3 | SCRUM-45 y SCRUM-48 cerraron 1 y 2 días tarde | Lecturas de luz al azar por un bus I2C marginal en el nodo real (riesgo R12) | E8 al 75 % al corte del Sprint 4 | Bus I2C a 10 kHz y descarte de tramas inválidas (PR #25), sin comprar repuestos |
| 4 | Exactitud de parpadeo al límite (85,1 %) | Usuarios con EAR calibrado bajo: dos sesiones con 75 % y 64,3 % | Criterio cumplido sin margen (R02) | Documentado; ajuste de `calibration_ratio` y `calibration_floor` como trabajo futuro |
| 5 | Trabajo fuera de la línea base | SCRUM-61 y 62 se implementaron sin cambio formal de alcance (R08) | Sin impacto en costo ni plazo | Se aceptan en esta acta como cambio de alcance |
| 6 | Pérdida de cámara no probada en hardware | La cámara de pruebas fallaba | Escenario 4 de SCRUM-48 solo con prueba automatizada | Documentado en las pruebas de recuperación |

---

## 6. Lecciones aprendidas

| Categoría | Lección |
| :--- | :--- |
| **Lo que funcionó** | Definir primero el contrato MQTT y un nodo simulado permitió que el equipo avanzara sin esperar el hardware. Integrar por pull requests con las pruebas en verde evitó regresiones en `main` (R16 controlado). |
| **Lo que haríamos distinto** | Probar con el nodo real desde el primer sprint de integración: el fallo I2C apareció en el Sprint 4 y atrasó SCRUM-45 y 48. Registrar horas en Jira para tener un costo real (AC) en el EVM. |
| **Reto técnico** | La exactitud depende de cada ojo: la calibración por usuario fue clave y aún puede mejorar para usuarios con EAR bajo. |
| **Cómo ayudó PMBOK** | El Acta fijó metas medibles; la EDT, el cronograma y el EVM mostraron cada desviación a tiempo para corregirla en el sprint siguiente. |
| **Gestión del equipo** | Crear las tareas de gestión al planificar el sprint, partir tareas de más de 5 SP y responder la daily todos los días reducen los cierres tardíos. |
| **Control del alcance** | Registrar el cambio de alcance antes de abrir el PR, aunque la mejora venga de los usuarios. |

### Recomendaciones para trabajo futuro

1. Ajustar la calibración (`vision.calibration_ratio` y `calibration_floor`) para reducir los parpadeos no detectados en usuarios con EAR bajo.
2. Probar la pérdida de cámara con hardware real.
3. Fijar el cableado del nodo (o pasarlo a PCB) para evitar fallos del bus I2C al transportarlo.

---

## 7. Estado final de los riesgos

Revisión completa en [Gestión de Riesgos](Gestión_Riesgos.md) y [Seguimiento y retrospectivas](Seguimiento_Retrospectivas.md).

| Estado | Riesgos |
| :--- | :--- |
| Materializados y resueltos | R12 (falla del bus I2C, resuelta sin comprar repuesto), R08 (SCRUM-61 y 62 sin cambio formal, se cierra con esta acta) |
| Cerrados | R02 (exactitud, al límite), R10 (motor 20/20), R11 (alertas < 1 s), R14 (usuarios de prueba), R17 (no se guardan imágenes) |
| Controlado | R16 (regresiones: PR con pruebas en verde) |
| Cerrados con la entrega del 10-dic | R01 (cámara de la demo), R03 (red de la demo), R06 (cierre del Sprint 5) |
| Activos al cierre, sin efecto en la entrega | R04 (disponibilidad del equipo) y R07 (horas sin registrar en Jira): pasan a lecciones aprendidas |
| Abiertos, se transfieren al mantenimiento | R05 (firmware en una sola persona), R09 (utilidad percibida de las alertas), R13 (versiones `>=` en `requirements.txt`), R15 (ubicación de los sensores) |

---

## 8. Transferencia y archivo

- **Código y documentación:** repositorio del proyecto, rama `main`.
- **Instalación y uso:** [Manual de usuario](manual_usuario.md).
- **Arquitectura y contratos:** [architecture.md](architecture.md) y `contracts/`.
- **Evidencias de pruebas:** `docs/evidencias/` y los documentos de validación SCRUM-44 a 49.
- **Seguimiento:** Jira (proyecto SCRUM), [EVM](EVM_Blinky_seguimiento.md) y [retrospectivas](Seguimiento_Retrospectivas.md).

---

## 9. Aprobación de cierre

Con la firma de esta acta se da por cerrado formalmente el proyecto y se aceptan los entregables descritos, con el resultado obtenido frente a los criterios de éxito del Acta de Constitución.

| Nombre | Rol | Firma | Fecha |
| :--- | :--- | :--- | :--- |
| Karol Nasner | Gerente del Proyecto | ____________________ | [10/12/2026] |
| Alvaro Salazar Victoria | Docente | ____________________ | [10/12/2026] |
