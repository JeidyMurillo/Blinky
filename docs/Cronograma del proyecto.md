# Cronograma del proyecto

> **Fuentes:** sprints y tareas del tablero SCRUM de Jira, [seguimiento EVM](EVM_Blinky_seguimiento.md), [EDT](edt.md) y [Acta de Constitución](Acta_de_Constitución_de_Proyecto.md).
> **Periodo:** el Acta fija el inicio el 26-oct-2026 y la entrega el 10-dic-2026. La formulación (Acta, EDT y plan inicial del módulo de visión, ver [Anexo A](#anexo-a-línea-base-inicial-del-módulo-de-visión)) se hizo antes del Sprint 1. El desarrollo se ejecutó en **5 sprints de una semana, del 10-nov al 10-dic-2026**.

## 1. Esfuerzo

El alcance se estima en story points (SP) en Jira. Las 84 h de trabajo del Acta se reparten entre los 184 SP del backlog: **0,457 h por SP** (la misma conversión que usa el EVM: $4.200.000 / 184 SP = $22.826 por SP).

## 2. Cronograma por sprint

| Sprint | Nombre | Objetivo | Inicio | Fin | SP | Horas | Entregables (EDT) |
|:---:|---|---|---|---|---:|---:|---|
| 1 | Contratos, nodo IoT y broker | Contratos MQTT/JSON, nodo ESP32, broker y nodo simulado publicando | 10-nov | 17-nov | 43 | 19,6 | E1 (1.1), E2 (1.2, 1.5) |
| 2 | Módulos de entrada y motor de reglas | Visión, exposición y ambiente en el bus; motor de reglas con umbrales | 18-nov | 23-nov | 41 | 18,7 | E1 (1.1), E3 (1.3), E4 (1.4), E5 (1.6) |
| 3 | Runtime, storage y UI | Runtime real y simulado, SQLite y vistas de la UI de extremo a extremo | 24-nov | 30-nov | 52 | 23,7 | E3 (1.3), E5 (1.6), E6 (1.7), E7 (1.8) |
| 4 | Integración y pruebas | Validar los criterios de éxito del Acta | 01-dic | 07-dic | 24 | 11,0 | E8 (1.9) |
| 5 | Despliegue y cierre | Despliegue, documentación y demo en vivo el 10-dic | 08-dic | 10-dic | 24 | 11,0 | E9 (1.10, 1.11) |
| | | | | **Total** | **184** | **84,0** | |

Los días 16-nov (Independencia de Cartagena) y 2-nov (Todos los Santos) son festivos en Colombia.

## 3. Entregables, dependencias y fechas

Los entregables E1–E9 son los del [EVM](EVM_Blinky_seguimiento.md#entregables), corresponden a las épicas `SCRUM-1` a `SCRUM-9` de Jira y a las ramas de la EDT. En la línea de tiempo de Jira, la épica `SCRUM-6` (dashboard) se extiende hasta el 07-dic; las fechas de esta tabla son las de la línea base del EVM.

| Entregable | Ramas de la EDT | SP | Predecesoras | Inicio | Fin |
|---|---|---:|---|---|---|
| E1: Gestión del proyecto | 1.1 | 24 | — | 10-nov | 23-nov |
| E2: Nodo IoT ambiental y MQTT | 1.2, 1.5 | 21 | — | 10-nov | 17-nov |
| E3: Visión y detección de parpadeos | 1.3 | 21 | — | 18-nov | 30-nov |
| E4: Tiempo frente a la pantalla | 1.4 | 13 | E3 (presencia a partir del rostro) | 18-nov | 23-nov |
| E5: Motor de decisión | 1.6 | 12 | E2, E3, E4 (contratos y métricas de entrada) | 18-nov | 30-nov |
| E6: Dashboard de métricas y alertas | 1.7 | 19 | E5 | 24-nov | 30-nov |
| E7: Integración, runtime y storage | 1.8 | 26 | E2, E3, E4, E5 | 24-nov | 30-nov |
| E8: Pruebas y validación | 1.9 | 24 | E6, E7 | 01-dic | 07-dic |
| E9: Despliegue, documentación y cierre | 1.10, 1.11 | 24 | E8 | 08-dic | 10-dic |

## 4. Ruta crítica

Los sprints son bloques de tiempo fijos y consecutivos, así que el proyecto no tiene holgura: cualquier tarea que no cierre en su sprint pasa al siguiente y presiona la fecha del 10-dic.

La ruta crítica es **E3 → E5 → E7 → E8 → E9** (visión → motor → integración → pruebas → despliegue y cierre). E2 (nodo IoT) se adelantó al Sprint 1 para que el contrato MQTT y el nodo simulado estuvieran listos antes del motor; por eso no está en la ruta crítica.

## 5. Hitos del Acta

| Hito del Acta | Sprint | Fecha | Evidencia |
|---|:---:|---|---|
| Aprobación del Acta de Constitución | — | 23-oct | Firma de la gerente en el Acta |
| Prototipo IoT (Fase 2) | 1 | 17-nov | SCRUM-14 a 19 |
| Prototipo de visión artificial (Fase 1) | 2 | 23-nov | SCRUM-20 a 23 |
| Motor de decisión (Fase 3) | 2–3 | 30-nov | SCRUM-29 a 33 |
| Dashboard de alertas preventivas (Fase 4) | 3 | 01-dic | SCRUM-34 a 38 |
| Integración del sistema | 3 | 01-dic | SCRUM-39 a 43 |
| Pruebas | 4 | 07-dic | SCRUM-44 a 49 (SCRUM-45 y 48 cerraron el 08 y 09-dic) |
| Cierre del proyecto y presentación | 5 | 10-dic | SCRUM-50 a 54 |

El presupuesto del Acta se convirtió en la línea base del EVM al inicio del Sprint 1. La numeración de fases del Acta no es el orden de ejecución: el nodo IoT (Fase 2) se hizo antes que la visión (Fase 1).

El detalle de tareas por sprint, con responsable y estado, está en el [Anexo B del EVM](EVM_Blinky_seguimiento.md#anexo-b-tareas-de-jira) y en [Seguimiento y retrospectivas](Seguimiento_Retrospectivas.md).

---

## Anexo A: Línea base inicial del módulo de visión

Plan elaborado durante la formulación, antes de organizar el trabajo en sprints. Estimaba solo el módulo de detección de parpadeos (rama 1.3 de la EDT) entre el 26-oct y el 5-nov. En la ejecución, ese módulo se hizo en el Sprint 2 (18–23 nov, SCRUM-20 a 23) y se optimizó en el Sprint 3 (SCRUM-24). Se conserva como registro de la planificación inicial.

**Nota sobre las 84 h:** las 84 h de esta tabla coinciden con las horas de trabajo del presupuesto del Acta, que el EVM usa para todo el proyecto (sección 1). El presupuesto no se cambió para no alterar la línea base del EVM.

### A.1 Actividades y duración

Para estimar las duraciones se considera una jornada productiva de 6 horas por integrante al día:
duración (días) = esfuerzo (h) ÷ (integrantes asignados × 6 h).

| Código | Paquete de trabajo | Esfuerzo (h) | Integrantes asignados | Duración (días) | Predecesora |
|---|---|---:|---:|---:|---|
| 1.3.1.1 | Módulo de captura de la cámara del PC | 12 | 2 | 1 | — |
| 1.3.1.2 | Detector de rostro y puntos de los ojos | 18 | 2 | 1,5 | 1.3.1.1 |
| 1.3.1.3 | Algoritmo de EAR y detección de parpadeos | 24 | 2 | 2 | 1.3.1.2 |
| 1.3.2.1 | Métricas de parpadeo | 18 | 2 | 1,5 | 1.3.1.3 |
| 1.3.2.2 | Calibración del umbral de EAR | 12 | 1 | 2 | 1.3.2.1 |
| **Total** | | **84 h** | **5 integrantes disponibles** | | |

### A.2 Dependencias de las actividades

Las actividades se organizan de manera secuencial, ya que cada una utiliza los resultados de la anterior. Primero se obtiene el módulo de captura de la cámara; después se detectan el rostro y los puntos de referencia de los ojos. Con esta información se calcula el EAR para detectar los parpadeos, se obtienen las métricas de frecuencia y, finalmente, se calibra el umbral individual para mejorar la exactitud del sistema.

### A.3 Cronograma y ruta crítica

Se considera que las actividades se ejecutan de forma secuencial, que las duraciones corresponden a días hábiles (lunes a viernes) y que el proyecto inicia el 26 de octubre de 2026. El lunes 2 de noviembre de 2026 es festivo en Colombia (Todos los Santos), por eso no se cuenta como día hábil.

| Código | ES | EF | LS | LF | Holgura | Inicio | Fin |
|---|---:|---:|---:|---:|---:|---|---|
| 1.3.1.1 | 0 | 1 | 0 | 1 | 0 | 26 oct | 26 oct |
| 1.3.1.2 | 1 | 2,5 | 1 | 2,5 | 0 | 27 oct | 28 oct (mediodía) |
| 1.3.1.3 | 2,5 | 4,5 | 2,5 | 4,5 | 0 | 28 oct (tarde) | 30 oct (mediodía) |
| 1.3.2.1 | 4,5 | 6 | 4,5 | 6 | 0 | 30 oct (tarde) | 3 nov |
| 1.3.2.2 | 6 | 8 | 6 | 8 | 0 | 4 nov | 5 nov |

- **ES:** inicio temprano.
- **EF:** finalización temprana.
- **LS:** inicio tardío.
- **LF:** finalización tardía.
- **Holgura:** tiempo que puede retrasarse una actividad sin retrasar la fecha final del módulo.

La ruta crítica es **1.3.1.1 → 1.3.1.2 → 1.3.1.3 → 1.3.2.1 → 1.3.2.2**, con una duración total de **8 días hábiles**, que terminan el **5 de noviembre de 2026**. Todas las actividades tienen holgura cero, por lo que un retraso en cualquiera de ellas afectaría la fecha de finalización del módulo.
