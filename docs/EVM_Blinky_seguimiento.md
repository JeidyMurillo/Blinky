# Seguimiento EVM semanal: Proyecto Blinky

> **Fuente de datos:** tablero SCRUM de Jira (Sprints 1 a 5), exportado el **03-dic-2026**, y la sección Presupuesto del Acta de Constitución. **Actualizado el 09-dic-2026** con las fechas en que la evidencia de cada tarea del Sprint 4 se integró a `main` (pull requests de GitHub).
> **Semana 5 proyectada:** supone que el Sprint 5 (SCRUM-50 a 54) se termina y se acepta el **10-dic-2026**, como dice el sprint. Se confirma o se corrige al cierre.
> **Unidad de medida:** pesos colombianos (COP) para PV, EV y AC.
> **Período de reporte:** 1 semana = 1 sprint, con corte al cierre de cada sprint.

## Contenido

1. [Resumen ejecutivo](#resumen-ejecutivo)
2. [7.1 Línea base](#71-línea-base)
3. [7.2 Curva S](#72-curva-s)
4. [7.3 Tabla de seguimiento semanal](#73-tabla-de-seguimiento-semanal)
5. [Avance por entregable](#avance-por-entregable)
6. [7.4 Reglas de validez](#74-reglas-de-validez)
7. [7.5 Reportes semanales](#75-reportes-semanales)
8. [Anexo A: Metodología de cálculo](#anexo-a-metodología-de-cálculo)
9. [Anexo B: Tareas de Jira](#anexo-b-tareas-de-jira)

---

## Resumen ejecutivo

| | Semana 1 | Semana 2 | Semana 3 | Semana 4 | Semana 5 (proyectada) |
|---|:---:|:---:|:---:|:---:|:---:|
| **SPI** | 0,74 🔴 | 1,00 🟢 | 0,84 🔴 | 0,97 🟢 | 1,00 🟢 |
| **CPI** | 1,00 🟢 | 1,00 🟢 | 0,84 🔴 | 0,97 🟢 | 1,00 🟢 |
| **EAC** | $4.468.927 | $4.468.927 | $5.292.649 | $4.630.667 | $4.468.927 |
| **% completado** | 20,8 % | 48,9 % | 63,7 % | 84,7 % | 100 % |

Al cierre del Sprint 4 (07-dic) se ganaron **$3.784.145** de un BAC de **$4.468.927** (84,7 %). Cuatro de las seis pruebas cerraron a tiempo; SCRUM-45 (latencia MQTT) y SCRUM-48 (recuperación ante fallos) se integraron el 08-dic y el 09-dic. Si el Sprint 5 se termina el **10-dic-2026**, el proyecto cierra con el 100 % del BAC ganado, SPI = CPI = 1,00 y sin usar la reserva de imprevistos.

---

## 7.1 Línea base

### Presupuesto

Fuente: Acta de Constitución, sección Presupuesto.

| Rubro | Descripción | Cantidad | Costo unitario (COP) | Costo total (COP) | Entregable |
|---|---|:---:|---:|---:|:---:|
| Sueldo | Sueldo del equipo (horas de trabajo) | 84 h | $50.000 | $4.200.000 | E1–E9 |
| Hardware | ESP32 (microcontrolador con Wi-Fi) | 5 | $38.900 | $194.500 | E2 |
| Hardware | Sensor de luz BH1750 | 1 | $11.500 | $11.500 | E2 |
| Hardware | Sensor de temperatura y humedad SHT31 | 1 | $42.927 | $42.927 | E2 |
| Hardware | Cables, protoboard y fuente de alimentación USB | 1 | $20.000 | $20.000 | E2 |
| Infraestructura | Broker MQTT (Mosquitto, software libre) en el PC | 1 | $0 | $0 | — |
| Desarrollo | Software (Python, OpenCV, MediaPipe), licencias libres | 1 | $0 | $0 | — |
| **BAC** | **Subtotal: sueldo + componentes** | | | **$4.468.927** | |
| Reserva | Imprevistos (reserva de contingencia, fuera del BAC) | 1 | $50.000 | $50.000 | — |
| **TOTAL** | **Presupuesto total aprobado (BAC + reserva)** | | | **$4.518.927** | |

**Mi BAC = 4.468.927 unidades: pesos colombianos (COP).**

- **Sueldo → pesos:** el alcance se sigue en Jira con story points (SP). Cada SP vale el sueldo del Acta dividido entre los SP del backlog: $4.200.000 / 184 SP = **$22.826 por SP** (0,457 h por SP).
- **Componentes:** se compraron al precio del Acta y estaban disponibles al cierre del Sprint 1 (17-nov), cuando se terminó el firmware del ESP32. Su costo real es igual al presupuestado: $268.927.
- **Imprevistos:** los $50.000 son una reserva de contingencia. No tienen trabajo planificado, así que quedan fuera del BAC. Así el EV puede llegar al 100 %.

### Entregables

Cada entregable corresponde a una épica de Jira. **Ojo:** la numeración E1–E9 de este documento no es la de las épicas E1–E6 de [Historias de Usuario](Historias_de_Usuario.md). En Jira, E1 a E9 son las épicas `SCRUM-1` a `SCRUM-9`. Equivalencias con las historias: E1 → `SCRUM-1` (gestión); E2 → épica E3 de las historias (nodo IoT); E3 → E1 (parpadeos); E4 → E2 (exposición); E5 → E4 (motor); E6 → E5 (dashboard); E7, E8 y E9 → E6 (privacidad, rendimiento, validación, despliegue y cierre).

| Entregable | Descripción breve | SP | Sueldo (COP) | Componentes (COP) | BAC parcial (COP) | % del BAC |
|---|---|---:|---:|---:|---:|---:|
| E1: Gestión del proyecto | Backlog, riesgos, Acta/EDT, seguimiento EVM, plan de calidad y acciones correctivas | 24 | $547.826 | $0 | $547.826 | 12,3 % |
| E2: Nodo IoT ambiental y MQTT | Contratos JSON/MQTT, firmware ESP32 (BH1750 + SHT31), broker, nodo simulado y componentes electrónicos | 21 | $479.348 | $268.927 | $748.275 | 16,7 % |
| E3: Visión y detección de parpadeos | Cámara, landmarks, EAR, métricas de parpadeo, calibración y optimización | 21 | $479.348 | $0 | $479.348 | 10,7 % |
| E4: Seguimiento del tiempo frente a la pantalla | Presencia, cronómetro de exposición, pausas y eventos al bus | 13 | $296.739 | $0 | $296.739 | 6,6 % |
| E5: Motor de decisión | Reglas de parpadeo, regla 20-20-20, ambiente, umbrales y alertas | 12 | $273.913 | $0 | $273.913 | 6,1 % |
| E6: Dashboard de métricas y alertas | Paneles de parpadeo, ambiente y alertas, tiempo real (< 1 s) e historial | 19 | $433.696 | $0 | $433.696 | 9,7 % |
| E7: Integración, runtime y storage | Pipelines real y simulado, SQLite, `main.py` y privacidad del video | 26 | $593.478 | $0 | $593.478 | 13,3 % |
| E8: Pruebas y validación | Exactitud, latencia, motor, dashboard, recuperación, privacidad y rendimiento | 24 | $547.826 | $0 | $547.826 | 12,3 % |
| E9: Despliegue, documentación y cierre | Despliegue, manuales, informe final, demo del 10-dic y acta de cierre | 24 | $547.826 | $0 | $547.826 | 12,3 % |
| **TOTAL** | | **184** | **$4.200.000** | **$268.927** | **$4.468.927** | **100 %** |

### Cronograma por entregable

| Entregable | Semana inicio | Semana fin | Fecha inicio | Fecha fin |
|---|:---:|:---:|---|---|
| E1 | 1 | 2 | 10-nov-2026 | 23-nov-2026 |
| E2 | 1 | 1 | 10-nov-2026 | 17-nov-2026 |
| E3 | 2 | 3 | 18-nov-2026 | 30-nov-2026 |
| E4 | 2 | 2 | 18-nov-2026 | 23-nov-2026 |
| E5 | 2 | 3 | 18-nov-2026 | 30-nov-2026 |
| E6 | 3 | 3 | 24-nov-2026 | 30-nov-2026 |
| E7 | 3 | 3 | 24-nov-2026 | 30-nov-2026 |
| E8 | 4 | 4 | 01-dic-2026 | 07-dic-2026 |
| E9 | 5 | 5 | 08-dic-2026 | 10-dic-2026 |

### Cronograma de sprints

| Semana / Sprint | Nombre | Objetivo | Inicio | Fin (corte) | SP | Valor planificado (COP) |
|:---:|---|---|---|---|---:|---:|
| 1 | Contratos, nodo IoT y broker | Contratos MQTT/JSON, nodo ESP32, broker y nodo simulado publicando | 10-nov | 17-nov | 43 | $1.250.449 |
| 2 | Módulos de entrada y motor de reglas | Visión, exposición y ambiente en el bus; motor de reglas con umbrales | 18-nov | 23-nov | 41 | $935.870 |
| 3 | Runtime, storage y UI | Runtime real y simulado, SQLite y vistas de la UI de extremo a extremo | 24-nov | 30-nov | 52 | $1.186.957 |
| 4 | Integración y pruebas | Validar los criterios de éxito del Acta | 01-dic | 07-dic | 24 | $547.826 |
| 5 | Despliegue y cierre | Despliegue, documentación y demo en vivo el 10-dic | 08-dic | 10-dic | 24 | $547.826 |
| | | | | **Total** | **184** | **$4.468.927** |

El Sprint 1 incluye los componentes electrónicos ($268.927).

**Notas de la línea base**

- Las fechas de los sprints salen de Jira, en hora de Colombia (UTC−5).
- SCRUM-55 a SCRUM-60 (14 SP de gestión EVM y calidad) se crearon el 18-nov dentro del Sprint 1 y se cuentan en la línea base de ese sprint.
- SCRUM-61 y SCRUM-62 (creadas el 03-dic, sin estimar y sin sprint) **no** están en el BAC. Solo entran si se aprueba un cambio formal de alcance.

---

## 7.2 Curva S

| Semana | Fecha de corte | PV planif. (sem.) | PV acumulado | EV real (sem.) | EV acumulado | AC real (sem.) | AC acumulado |
|:---:|---|---:|---:|---:|---:|---:|---:|
| 0 | 10-nov-2026 | $0 | $0 | $0 | $0 | $0 | $0 |
| 1 | 17-nov-2026 | $1.250.449 | $1.250.449 | $930.884 | $930.884 | $930.884 | $930.884 |
| 2 | 23-nov-2026 | $935.870 | $2.186.318 | $1.255.435 | $2.186.318 | $1.255.435 | $2.186.318 |
| 3 | 30-nov-2026 | $1.186.957 | $3.373.275 | $661.957 | $2.848.275 | $1.186.957 | $3.373.275 |
| 4 | 07-dic-2026 | $547.826 | $3.921.101 | $935.870 | $3.784.145 | $547.826 | $3.921.101 |
| 5 (proyectada) | 10-dic-2026 | $547.826 | $4.468.927 | $684.782 | $4.468.927 | $547.826 | $4.468.927 |

El PV de todo el proyecto se conoce desde el inicio. EV y AC se llenan al cerrar cada sprint. La semana 5 es una proyección: supone que SCRUM-50 a 54 se aceptan el 10-dic.

```mermaid
---
config:
  xyChart:
    width: 700
    height: 380
  themeVariables:
    xyChart:
      plotColorPalette: "#7F7F7F, #2E75B6, #C00000"
---
xychart-beta
    title "Curva S (millones de COP) - gris: PV, azul: EV, rojo: AC"
    x-axis "Semana (sprint)" [0, 1, 2, 3, 4, 5]
    y-axis "Millones de COP" 0 --> 5
    line [0, 1.25, 2.19, 3.37, 3.92, 4.47]
    line [0, 0.93, 2.19, 2.85, 3.78, 4.47]
    line [0, 0.93, 2.19, 3.37, 3.92, 4.47]
```

> En las semanas 0–2, EV y AC tienen los mismos valores, así que sus líneas se superponen. En la semana 5 (proyectada) las tres líneas llegan al BAC.
> Si el gráfico no se ve en tu plataforma de git, los mismos valores están en la tabla de arriba.

---

## 7.3 Tabla de seguimiento semanal

| Indicador | Fórmula | Semana 1 | Sem. | Semana 2 | Sem. | Semana 3 | Sem. | Semana 4 | Sem. | Semana 5 (proy.) | Sem. |
|---|---|---:|:---:|---:|:---:|---:|:---:|---:|:---:|---:|:---:|
| Fecha de corte | cierre del sprint | 17-nov | | 23-nov | | 30-nov | | 07-dic | | 10-dic | |
| BAC | fijo | $4.468.927 | — | $4.468.927 | — | $4.468.927 | — | $4.468.927 | — | $4.468.927 | — |
| % plan | PV / BAC | 28,0 % | — | 48,9 % | — | 75,5 % | — | 87,7 % | — | 100 % | — |
| PV | % plan × BAC | $1.250.449 | — | $2.186.318 | — | $3.373.275 | — | $3.921.101 | — | $4.468.927 | — |
| % real | EV / BAC | 20,8 % | — | 48,9 % | — | 63,7 % | — | 84,7 % | — | 100 % | — |
| EV | % real completado × BAC | $930.884 | — | $2.186.318 | — | $2.848.275 | — | $3.784.145 | — | $4.468.927 | — |
| AC | costo real hasta hoy | $930.884 | — | $2.186.318 | — | $3.373.275 | — | $3.921.101 | — | $4.468.927 | — |
| SV | EV − PV | −$319.565 | 🔴 | $0 | 🟢 | −$525.000 | 🔴 | −$136.956 | 🟢 | $0 | 🟢 |
| CV | EV − AC | $0 | 🟢 | $0 | 🟢 | −$525.000 | 🔴 | −$136.956 | 🟢 | $0 | 🟢 |
| SPI | EV / PV | 0,74 | 🔴 | 1,00 | 🟢 | 0,84 | 🔴 | 0,97 | 🟢 | 1,00 | 🟢 |
| CPI | EV / AC | 1,00 | 🟢 | 1,00 | 🟢 | 0,84 | 🔴 | 0,97 | 🟢 | 1,00 | 🟢 |
| EAC | BAC / CPI | $4.468.927 | — | $4.468.927 | — | $5.292.649 | — | $4.630.667 | — | $4.468.927 | — |
| ETC | EAC − AC | $3.538.043 | — | $2.282.609 | — | $1.919.374 | — | $709.566 | — | $0 | — |
| VAC | BAC − EAC | $0 | — | $0 | — | −$823.722 | — | −$161.740 | — | $0 | — |
| TCPI | (BAC − EV) / (BAC − AC) | 1,00 | 🟢 | 1,00 | 🟢 | 1,48 | 🔴 | 1,25 | 🔴 | — | — |

**Criterios del semáforo**

| Indicador | 🟢 Verde | 🟡 Ámbar | 🔴 Rojo |
|---|---|---|---|
| SPI, CPI (SV y CV se leen con ellos) | ≥ 0,95 | 0,85 – 0,94 | < 0,85 |
| TCPI | ≤ 1 (alcanzable) | 1 – 1,2 (exigente) | > 1,2 (muy difícil) |

La semana 4 reemplaza el corte parcial del 03-dic (SPI 1,00; CPI 0,86) por el cierre del Sprint 4 al 07-dic. La semana 5 es una proyección con todo el Sprint 5 aceptado el 10-dic; el TCPI no aplica porque ya no queda trabajo ni presupuesto por gastar.

---

## Avance por entregable

PV y EV acumulados en COP (regla 0/100) en cada corte. Un entregable va al día cuando su EV es igual a su PV.

| Entregable | BAC parcial | PV S1 | EV S1 | PV S2 | EV S2 | PV S3 | EV S3 | PV S4 | EV S4 | PV S5 (proy.) | EV S5 (proy.) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E1 | $547.826 | $502.174 | $182.609 | $547.826 | $547.826 | $547.826 | $547.826 | $547.826 | $547.826 | $547.826 | $547.826 |
| E2 | $748.275 | $748.275 | $748.275 | $748.275 | $748.275 | $748.275 | $748.275 | $748.275 | $748.275 | $748.275 | $748.275 |
| E3 | $479.348 | $0 | $0 | $365.217 | $365.217 | $479.348 | $365.217 | $479.348 | $479.348 | $479.348 | $479.348 |
| E4 | $296.739 | $0 | $0 | $296.739 | $296.739 | $296.739 | $296.739 | $296.739 | $296.739 | $296.739 | $296.739 |
| E5 | $273.913 | $0 | $0 | $228.261 | $228.261 | $273.913 | $273.913 | $273.913 | $273.913 | $273.913 | $273.913 |
| E6 | $433.696 | $0 | $0 | $0 | $0 | $433.696 | $319.565 | $433.696 | $433.696 | $433.696 | $433.696 |
| E7 | $593.478 | $0 | $0 | $0 | $0 | $593.478 | $296.739 | $593.478 | $593.478 | $593.478 | $593.478 |
| E8 | $547.826 | $0 | $0 | $0 | $0 | $0 | $0 | $547.826 | $410.870 | $547.826 | $547.826 |
| E9 | $547.826 | $0 | $0 | $0 | $0 | $0 | $0 | $0 | $0 | $547.826 | $547.826 |
| **TOTAL** | **$4.468.927** | **$1.250.449** | **$930.884** | **$2.186.318** | **$2.186.318** | **$3.373.275** | **$2.848.275** | **$3.921.101** | **$3.784.145** | **$4.468.927** | **$4.468.927** |

**Lectura de la tabla**

- En la semana 1, el único entregable atrasado es E1 ($182.609 de $502.174), por las tareas de gestión SCRUM-55 a 60.
- En la semana 3 hay 3 entregables atrasados: E3 ($365.217 de $479.348), E6 ($319.565 de $433.696) y E7 ($296.739 de $593.478).
- En la semana 4 el único entregable atrasado es E8 ($410.870 de $547.826), por SCRUM-45 y SCRUM-48, que se integraron el 08-dic y el 09-dic.
- En la semana 5 (proyectada) todos los entregables quedan completos.

---

## 7.4 Reglas de validez

- [x] **El BAC está definido y no cambia salvo cambio formal de alcance.** BAC = $4.468.927 (sueldo del equipo $4.200.000 + componentes $268.927). Los imprevistos ($50.000) son reserva fuera del BAC. SCRUM-61 y SCRUM-62 quedan fuera hasta aprobar un cambio formal.
- [x] **El PV refleja el % del plan que debería estar listo hoy.** PV = sueldo de las tareas cuyo sprint ya cerró + componentes cuya compra estaba planificada hasta el corte.
- [x] **El EV solo sube cuando un entregable está terminado y aceptado (0/100).** EV solo cuenta tareas en estado *Finalizada* (con fecha de resolución) y componentes recibidos. Las tareas *En curso* valen 0.
- [ ] **El AC refleja lo que realmente se gastó.** *Se cumple parcialmente.* Los componentes están al costo real pagado. Para el sueldo, Jira no tiene horas registradas, así que se usa como aproximación el valor de las tareas ya iniciadas (ver [Anexo A](#anexo-a-metodología-de-cálculo)). Acción: registrar horas reales en Jira (worklog).
- [x] **PV, EV y AC usan la misma unidad.** Todo está en pesos colombianos (COP).

---

## 7.5 Reportes semanales

### Semana 1: Sprint 1 (10–17 nov)

| Pregunta | Respuesta |
|---|---|
| ¿Cuál es el SPI? | **0,74 🔴** ($930.884 / $1.250.449) |
| ¿Cuál es el CPI? ¿Estoy gastando bien? | **1,00 🟢** ($930.884 / $930.884). Todo lo que se empezó se terminó, y los componentes costaron lo presupuestado. |
| ¿Qué causó el atraso o el sobrecosto? | El trabajo técnico (contratos, firmware ESP32, broker y nodo simulado) y la compra de componentes cerraron a tiempo. El atraso son 6 tareas de gestión (SCRUM-55 a 60, 14 SP = $319.565): reporte de seguimiento, SPI/CPI, avances 0/100, curva S, plan de calidad y acciones correctivas. Se crearon y cerraron el 18-nov, un día después del cierre del sprint. |
| ¿Cuál es el EAC? ¿Es aceptable? | **$4.468.927** = BAC (VAC = $0). Aceptable. |
| ¿Qué acción voy a tomar? | **Reasignar:** crear las tareas de gestión y seguimiento al planificar el sprint, no al cerrarlo, y cerrarlas el primer día del Sprint 2. |

### Semana 2: Sprint 2 (18–23 nov)

| Pregunta | Respuesta |
|---|---|
| ¿Cuál es el SPI? | **1,00 🟢** ($2.186.318 / $2.186.318) |
| ¿Cuál es el CPI? ¿Estoy gastando bien? | **1,00 🟢** ($2.186.318 / $2.186.318) |
| ¿Qué causó el atraso o el sobrecosto? | No hay atraso. Se cerró todo el Sprint 2 ($935.870) más la gestión que venía del Sprint 1 ($319.565). |
| ¿Cuál es el EAC? ¿Es aceptable? | **$4.468.927** (VAC = $0). Aceptable. |
| ¿Qué acción voy a tomar? | Mantener el ritmo y revisar la aceptación a mitad del Sprint 3, que es el más grande. |

### Semana 3: Sprint 3 (24–30 nov)

| Pregunta | Respuesta |
|---|---|
| ¿Cuál es el SPI? | **0,84 🔴** ($2.848.275 / $3.373.275), apenas debajo del umbral de ámbar (0,85). |
| ¿Cuál es el CPI? ¿Estoy gastando bien? | **0,84 🔴** ($2.848.275 / $3.373.275). Hay $525.000 de trabajo iniciado sin aceptar al corte. |
| ¿Qué causó el atraso o el sobrecosto? | El Sprint 3 era el más cargado (52 SP = $1.186.957) y tenía las tareas más grandes del proyecto. Cuatro se cerraron en Jira el **01-dic**, un día después del corte (tabla abajo). Con la regla 0/100 valen $0 al corte, aunque estuvieran casi listas. El CPI baja por los mismos $525.000: no es un sobrecosto real, es el mismo retraso visto desde el costo. |
| ¿Cuál es el EAC? ¿Es aceptable? | **$5.292.649** (VAC = −$823.722; TCPI = 1,48 🔴). Supera el presupuesto total aprobado ($4.518.927) aunque se use la reserva. Si la tendencia sigue, no es aceptable. |
| ¿Qué acción voy a tomar? | **Reasignar y dividir:** terminar las 4 tareas el 01-dic (hecho), partir las tareas de más de 5 SP y revisar la aceptación cada día. No se recorta alcance ni se usa la reserva. |

Tareas que causaron el atraso de la semana 3:

| Tarea | Entregable | SP | Valor (COP) | Resuelta |
|---|---|---:|---:|---|
| SCRUM-39 Pipeline real en runtime/ | E7 | 8 | $182.609 | 01-dic |
| SCRUM-40 Pipeline simulado en runtime/ | E7 | 5 | $114.130 | 01-dic |
| SCRUM-37 Actualización en tiempo real del dashboard (< 1 s) | E6 | 5 | $114.130 | 01-dic |
| SCRUM-24 Optimizar el consumo de CPU y memoria de visión | E3 | 5 | $114.130 | 01-dic |
| **Total** | | **23** | **$525.000** | |

### Semana 4: Sprint 4 (01–07 dic)

| Pregunta | Respuesta |
|---|---|
| ¿Cuál es el SPI? | **0,97 🟢** ($3.784.145 / $3.921.101) |
| ¿Cuál es el CPI? ¿Estoy gastando bien? | **0,97 🟢** ($3.784.145 / $3.921.101). Hay $136.956 de trabajo iniciado sin aceptar al corte. |
| ¿Qué causó el atraso o el sobrecosto? | Cuatro de las seis pruebas cerraron a tiempo, el 07-dic: SCRUM-46 y SCRUM-47 (casos del motor y del dashboard, en revisión al 06-dic), SCRUM-49 (privacidad, CPU y memoria) y SCRUM-44 (exactitud de parpadeo). SCRUM-45 (latencia MQTT con el ESP32 real) se integró el 08-dic, después de corregir la lectura I2C de los sensores, y SCRUM-48 (recuperación ante fallos con el nodo real) el 09-dic. Con la regla 0/100 valen $0 al corte. Como en la semana 3, el CPI baja por los mismos $136.956: no es un sobrecosto real. Además se hicieron SCRUM-61 (selector de cámara, 07-dic) y SCRUM-62 (mensajes ambientales con dirección, 08-dic), que están fuera de la línea base. |
| ¿Cuál es el EAC? ¿Es aceptable? | **$4.630.667** (VAC = −$161.740; TCPI = 1,25 🔴). Supera el presupuesto total aprobado ($4.518.927), pero solo por la aproximación del AC: las dos pruebas atrasadas ya cuentan en AC y todavía no en EV. Al aceptarlas (08 y 09-dic) el EAC vuelve al BAC, así que no hace falta negociar. |
| ¿Qué acción voy a tomar? | Aceptar SCRUM-45 y SCRUM-48 el 08 y 09-dic y no abrir más trabajo fuera de la línea base antes de la demo. Registrar SCRUM-61 y SCRUM-62 como cambio de alcance aprobado (sin cambiar el BAC) o como mejora fuera del proyecto. |

### Semana 5: Sprint 5 (08–10 dic), proyectada

*Proyección:* supone que SCRUM-50 a 54 (despliegue, manual de instalación y de usuario, informe final, demo y acta de cierre) se terminan y se aceptan el 10-dic, como dice el sprint. Se confirma o se corrige al cierre.

| Pregunta | Respuesta |
|---|---|
| ¿Cuál es el SPI? | **1,00 🟢** ($4.468.927 / $4.468.927) |
| ¿Cuál es el CPI? ¿Estoy gastando bien? | **1,00 🟢** ($4.468.927 / $4.468.927). Todo el trabajo iniciado queda aceptado. |
| ¿Qué causó el atraso o el sobrecosto? | No hay atraso si el sprint cierra a tiempo. Las dos pruebas del Sprint 4 que se cerraron tarde (SCRUM-45 y SCRUM-48, $136.956) entran en el EV de esta semana. |
| ¿Cuál es el EAC? ¿Es aceptable? | **$4.468.927** = BAC (VAC = $0). Aceptable; la reserva de imprevistos ($50.000) no se usa. |
| ¿Qué acción voy a tomar? | Cerrar el proyecto: aprobar el acta de cierre, registrar lecciones aprendidas (crear las tareas de gestión al planificar el sprint, dividir tareas grandes y registrar horas reales en Jira) y actualizar esta proyección con las fechas reales de Jira. |

---

## Anexo A: Metodología de cálculo

| Variable | Cómo se calcula |
|---|---|
| **BAC** | Sueldo del equipo (84 h × $50.000 = $4.200.000) + componentes electrónicos ($268.927) = **$4.468.927**. |
| **Valor de una tarea** | SP de la tarea × $22.826 (sueldo del Acta / 184 SP del backlog). |
| **PV** (al corte) | Valor de las tareas cuyo sprint cierra en la fecha de corte o antes + componentes con compra planificada hasta el corte. |
| **EV** (al corte) | Valor de las tareas en estado *Finalizada* con fecha de resolución en la fecha de corte o antes (regla 0/100) + componentes recibidos, a su valor presupuestado. |
| **AC** (al corte) | Componentes al costo real pagado + **aproximación del sueldo:** valor de todas las tareas en las que ya se estaba trabajando al corte, terminadas o no. Una tarea empieza en la fecha más tardía entre su creación y el inicio de su sprint. |

**Limitación del AC.** Jira no tiene horas registradas (worklog vacío, sin estimación de tiempo), así que el sueldo realmente gastado no está medido. Con esta aproximación, las tareas en curso cuentan completas en el AC. Por eso el CPI baja mientras hay trabajo abierto y sube cuando ese trabajo se acepta. Para que el AC sea un costo real, el equipo debe registrar horas en Jira.

**Supuesto de los componentes.** Se pagaron al precio del Acta y estaban disponibles el 17-nov, cuando se terminó el firmware del ESP32. Si el precio o la fecha real fueron otros, hay que actualizar la hoja Línea base del Excel.

---

## Anexo B: Tareas de Jira

Estado al 09-dic-2026. Valor = SP × $22.826. Las fechas de SCRUM-45 y 48 son las fechas en que su evidencia se integró a `main` (GitHub). Las de SCRUM-44, 46, 47 y 49 se fijan en el cierre del sprint (07-dic) porque al 06-dic ninguna estaba *Finalizada* en Jira ([Seguimiento](Seguimiento_Retrospectivas.md), sección 6.1); las de SCRUM-50 a 54 son proyectadas (*10-dic, proy.*). Hay que confirmarlas con Jira.

| Clave | Resumen | Entregable | Sprint | SP | Valor (COP) | Estado | Resuelta |
|---|---|:---:|:---:|---:|---:|---|---|
| SCRUM-10 | Redactar historias de usuario y ordenar el backlog | E1 | 1 | 3 | $68.478 | Finalizada | 16-nov |
| SCRUM-11 | Actualizar la matriz de riesgos del Acta | E1 | 1 | 2 | $45.652 | Finalizada | 16-nov |
| SCRUM-12 | Alinear Acta, cronograma y EDT (SHT31, fecha de entrega, códigos) | E1 | 1 | 3 | $68.478 | Finalizada | 16-nov |
| SCRUM-13 | Registrar seguimiento semanal y retrospectivas por sprint | E1 | 2 | 2 | $45.652 | Finalizada | 23-nov |
| SCRUM-14 | Definir contracts/: schema JSON y tópicos MQTT | E2 | 1 | 3 | $68.478 | Finalizada | 17-nov |
| SCRUM-15 | Firmware ESP32: lectura de BH1750 y SHT31 | E2 | 1 | 5 | $114.130 | Finalizada | 17-nov |
| SCRUM-16 | Firmware ESP32: Wi-Fi, reconexión y publicación MQTT | E2 | 1 | 5 | $114.130 | Finalizada | 17-nov |
| SCRUM-17 | Configurar el broker MQTT (broker/) | E2 | 1 | 3 | $68.478 | Finalizada | 17-nov |
| SCRUM-18 | Implementar tools/nodo_simulado.py | E2 | 1 | 3 | $68.478 | Finalizada | 17-nov |
| SCRUM-19 | Corregir mqtt_latency_test | E2 | 1 | 2 | $45.652 | Finalizada | 17-nov |
| SCRUM-20 | Captura de cámara y landmarks faciales | E3 | 2 | 5 | $114.130 | Finalizada | 21-nov |
| SCRUM-21 | Cálculo de EAR y detección de parpadeo | E3 | 2 | 5 | $114.130 | Finalizada | 23-nov |
| SCRUM-22 | Métricas de parpadeo y publicación al bus | E3 | 2 | 3 | $68.478 | Finalizada | 22-nov |
| SCRUM-23 | Calibración del umbral EAR por usuario | E3 | 2 | 3 | $68.478 | Finalizada | 22-nov |
| SCRUM-24 | Optimizar el consumo de CPU y memoria de visión | E3 | 3 | 5 | $114.130 | Finalizada | 01-dic |
| SCRUM-25 | Detección de presencia frente a la pantalla | E4 | 2 | 5 | $114.130 | Finalizada | 23-nov |
| SCRUM-26 | Cronómetro de tiempo continuo frente a la pantalla | E4 | 2 | 3 | $68.478 | Finalizada | 21-nov |
| SCRUM-27 | Detección de pausas y reinicio del conteo | E4 | 2 | 3 | $68.478 | Finalizada | 21-nov |
| SCRUM-28 | Publicar eventos de exposición al bus | E4 | 2 | 2 | $45.652 | Finalizada | 23-nov |
| SCRUM-29 | Reglas de parpadeo bajo y umbrales | E5 | 2 | 3 | $68.478 | Finalizada | 23-nov |
| SCRUM-30 | Regla 20-20-20 de descanso visual | E5 | 2 | 2 | $45.652 | Finalizada | 23-nov |
| SCRUM-31 | Recomendaciones ambientales (luz, temperatura y humedad) | E5 | 2 | 3 | $68.478 | Finalizada | 21-nov |
| SCRUM-32 | Umbrales configurables y documentados | E5 | 2 | 2 | $45.652 | Finalizada | 22-nov |
| SCRUM-33 | Publicar recomendaciones y alertas al bus | E5 | 3 | 2 | $45.652 | Finalizada | 30-nov |
| SCRUM-34 | Panel de parpadeo en el dashboard | E6 | 3 | 3 | $68.478 | Finalizada | 27-nov |
| SCRUM-35 | Panel ambiental en el dashboard | E6 | 3 | 3 | $68.478 | Finalizada | 27-nov |
| SCRUM-36 | Panel de alertas y recomendaciones | E6 | 3 | 3 | $68.478 | Finalizada | 30-nov |
| SCRUM-37 | Actualización en tiempo real del dashboard (< 1 s) | E6 | 3 | 5 | $114.130 | Finalizada | 01-dic |
| SCRUM-38 | Vista de historial y estadísticas de la sesión | E6 | 3 | 5 | $114.130 | Finalizada | 30-nov |
| SCRUM-39 | Pipeline real en runtime/ | E7 | 3 | 8 | $182.609 | Finalizada | 01-dic |
| SCRUM-40 | Pipeline simulado en runtime/ | E7 | 3 | 5 | $114.130 | Finalizada | 01-dic |
| SCRUM-41 | Almacenamiento SQLite en storage/ | E7 | 3 | 5 | $114.130 | Finalizada | 30-nov |
| SCRUM-42 | main.py: arranque, configuración y modos de ejecución | E7 | 3 | 5 | $114.130 | Finalizada | 26-nov |
| SCRUM-43 | Privacidad: procesar video solo en memoria | E7 | 3 | 3 | $68.478 | Finalizada | 27-nov |
| SCRUM-44 | Validar exactitud de detección de parpadeo (≥ 85 %) | E8 | 4 | 5 | $114.130 | Finalizada | 07-dic (por confirmar) |
| SCRUM-45 | Validar latencia MQTT P95 < 2 s | E8 | 4 | 3 | $68.478 | Finalizada | 08-dic |
| SCRUM-46 | 20 casos de prueba del motor de decisión | E8 | 4 | 5 | $114.130 | Finalizada | 07-dic (por confirmar) |
| SCRUM-47 | 20 casos de prueba del dashboard (< 1 s) | E8 | 4 | 5 | $114.130 | Finalizada | 07-dic (por confirmar) |
| SCRUM-48 | Pruebas de recuperación ante fallos | E8 | 4 | 3 | $68.478 | Finalizada | 09-dic |
| SCRUM-49 | Pruebas de privacidad, CPU y memoria | E8 | 4 | 3 | $68.478 | Finalizada | 07-dic (por confirmar) |
| SCRUM-50 | Despliegue del sistema en el equipo objetivo | E9 | 5 | 5 | $114.130 | Finalizada (proy.) | 10-dic (proy.) |
| SCRUM-51 | Manual de instalación y de usuario | E9 | 5 | 5 | $114.130 | Finalizada (proy.) | 10-dic (proy.) |
| SCRUM-52 | Informe final del proyecto | E9 | 5 | 8 | $182.609 | Finalizada (proy.) | 10-dic (proy.) |
| SCRUM-53 | Preparar y ensayar la demostración en vivo (10 dic) | E9 | 5 | 3 | $68.478 | Finalizada (proy.) | 10-dic (proy.) |
| SCRUM-54 | Acta de cierre y lecciones aprendidas | E9 | 5 | 3 | $68.478 | Finalizada (proy.) | 10-dic (proy.) |
| SCRUM-55 | Reporte de seguimiento | E1 | 1 | 3 | $68.478 | Finalizada | 18-nov |
| SCRUM-56 | Cálculo de SPI y CPI | E1 | 1 | 3 | $68.478 | Finalizada | 18-nov |
| SCRUM-57 | Cálculo de los avances (0/100) | E1 | 1 | 2 | $45.652 | Finalizada | 18-nov |
| SCRUM-58 | Realizar curva S: PV, EV y AC | E1 | 1 | 2 | $45.652 | Finalizada | 18-nov |
| SCRUM-59 | Realización del plan de calidad | E1 | 1 | 2 | $45.652 | Finalizada | 18-nov |
| SCRUM-60 | Realización de la matriz de acciones correctivas | E1 | 1 | 2 | $45.652 | Finalizada | 18-nov |
| | **Total** | | | **184** | **$4.200.000** | | |

Los valores por tarea están redondeados al peso; el total exacto es $4.200.000.

**Fuera de la línea base** (sin estimar y sin sprint; no suman al PV ni al EV):

| Clave | Resumen | Estado | Creada | Integrada a `main` |
|---|---|---|---|---|
| SCRUM-61 | Agregar botón para seleccionar la cámara entre las disponibles | Hecha (PR #23) | 03-dic | 07-dic |
| SCRUM-62 | Mensajes de métricas ambientales fuera de rango: indicar si hay que subir o bajar | Hecha (PR #27) | 03-dic | 08-dic |

Se implementaron sin un cambio formal de alcance. Falta registrar ese cambio o dejarlas como mejoras fuera del proyecto.
