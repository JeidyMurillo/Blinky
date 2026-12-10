# Casos de prueba del dashboard: alertas en menos de 1 s (SCRUM-47)

## Objetivo

Verificar que el dashboard muestra en tiempo real las métricas, el estado del
ambiente y las recomendaciones del motor de decisión.

**Criterio de éxito 4 del [Acta](Acta_de_Constitución_de_Proyecto.md):** la
alerta aparece en **menos de 1 segundo** desde que el motor genera la
recomendación, en **al menos el 95 % de 20 pruebas**.

**Criterio de aceptación (Jira SCRUM-47):** 20 casos del dashboard ejecutados,
con el tiempo de cada uno documentado.

## Resultado

| Equipo | Mediciones | Bajo 1 s | % bajo 1 s | P95 | Máximo | Meta | Estado |
|---|---:|---:|---:|---:|---:|---:|:---:|
| PC de la demo (Windows 11, Python 3.15.2) | 100 (20 casos × 5 corridas) | 100 | **100 %** | 13,37 ms | 18,10 ms | ≥ 95 % bajo 1 s | ✅ Cumple |
| Contenedor Linux con Xvfb (Python 3.12.3) | 100 (20 casos × 5 corridas) | 100 | **100 %** | 13,93 ms | 16,28 ms | ≥ 95 % bajo 1 s | ✅ Cumple |

En el PC de la demo, la medición más lenta fue la del panel de alertas
mostrando una recomendación (D14): 18,10 ms, más de 50 veces por debajo del
límite. Ninguna de las 200 mediciones falló.

Ejecuciones del 2026-12-09 (Windows, en el equipo de la demo) y del 2026-12-10
(contenedor), ambas sobre `main` (commit `cd1ceaa`). Datos:
[`evidencias/scrum47/dashboard_latency_windows.json`](evidencias/scrum47/dashboard_latency_windows.json)
y [`evidencias/scrum47/dashboard_latency_contenedor.json`](evidencias/scrum47/dashboard_latency_contenedor.json).
En Windows aparecen avisos de Tk como `invalid command name ...update` o
`..._windows_set_titlebar_icon`. Salen porque CustomTkinter deja tareas
programadas cuando la prueba cierra la ventana, y no afectan el resultado.

## Metodología

- Los casos están en [`app/tests/test_dashboard_cases.py`](../app/tests/test_dashboard_cases.py)
  (PR #21). Cada uno crea los paneles reales de la interfaz (CustomTkinter),
  publica un evento en el `EventBus` y comprueba lo que queda en pantalla.
- **Tiempo medido:** desde que se publica el evento (o se pide el refresco)
  hasta que Tk terminó de dibujar (`root.update()`), con `time.perf_counter()`.
- [`tools/dashboard_latency.py`](../tools/dashboard_latency.py) repite los 20
  casos varias veces, guarda el tiempo de cada uno y calcula el porcentaje bajo
  1 s, el P95 y el máximo.
- Los casos D13, D14, D15, D16 y D20 son los de alertas: la recomendación llega
  al estado, aparece en el panel, se retira al resolverse, el panel vacío y el
  ciclo completo.

## Casos

| ID | Caso | Qué se comprueba | Media Windows (ms) | Máx. Windows (ms) | Media Linux (ms) | Máx. Linux (ms) | Resultado |
|---|---|---|---:|---:|---:|---:|:---:|
| D1 | Panel ambiental con valores | Lectura conectada | 0,10 | 0,11 | 0,14 | 0,17 | ✅ |
| D2 | Panel ambiental sin datos | Sin lectura: muestra marcadores vacíos | 0,09 | 0,10 | 0,32 | 0,53 | ✅ |
| D3 | Panel ambiental desconectado | Muestra «Sin datos» | 0,07 | 0,08 | 0,11 | 0,12 | ✅ |
| D4 | Franja ambiental en rango | Valores óptimos | 0,12 | 0,12 | 0,28 | 0,31 | ✅ |
| D5 | Franja ambiental fuera de rango | 60 lux, 31 °C, 75 %HR | 0,16 | 0,30 | 0,39 | 0,46 | ✅ |
| D6 | Franja ambiental offline | Conserva los últimos valores | 0,15 | 0,25 | 0,35 | 0,46 | ✅ |
| D7 | Estado recibe lectura ambiental | Evento `ambient.reading` | 0,02 | 0,02 | 0,10 | 0,11 | ✅ |
| D8 | Estado offline | Conserva la última lectura | 0,01 | 0,02 | 0,15 | 0,38 | ✅ |
| D9 | Estado recibe métricas de parpadeo | Evento `blink.metrics` | 0,01 | 0,02 | 0,10 | 0,12 | ✅ |
| D10 | Panel ocular con métricas | Conteo, tasa y duración | 3,30 | 8,76 | 1,57 | 1,63 | ✅ |
| D11 | Estado sin rostro | `VisionStatus` sin cara | 0,02 | 0,03 | 0,13 | 0,17 | ✅ |
| D12 | Panel ocular sin rostro | Muestra el estado sin rostro | 1,86 | 2,98 | 1,35 | 1,44 | ✅ |
| D13 | Recomendación llega al estado (alerta) | Evento `decision.recommendation` | 0,02 | 0,02 | 0,14 | 0,16 | ✅ |
| D14 | Panel de alertas muestra la recomendación (alerta) | Alerta visible con su título | 13,46 | 18,10 | 13,35 | 13,98 | ✅ |
| D15 | Recomendación resuelta (alerta) | Evento `...resolved` la retira | 0,02 | 0,05 | 0,14 | 0,18 | ✅ |
| D16 | Panel de alertas vacío (alerta) | «No hay alertas activas» | 13,34 | 16,06 | 2,04 | 2,11 | ✅ |
| D17 | Presencia | Evento `exposure.presence` | 0,03 | 0,05 | 0,13 | 0,15 | ✅ |
| D18 | Pausa en el historial | Evento `exposure.break` | 0,01 | 0,02 | 0,11 | 0,12 | ✅ |
| D19 | Métricas de exposición | Tiempo de sesión y continuo | 0,01 | 0,01 | 0,09 | 0,09 | ✅ |
| D20 | Ciclo completo (alerta) | Ambiente + parpadeo + alerta en 4 paneles | 13,51 | 14,56 | 14,94 | 16,28 | ✅ |

## Tiempo en la aplicación real

En la app, `MainWindow` recibe los eventos de dos formas: un aviso inmediato
(`app_state.wakeup`) cuando llega un evento, y un sondeo de respaldo cada
250 ms (`DASHBOARD_POLL_MS`). En el peor caso la alerta espera el sondeo y se
dibuja: unos 250 ms + 18 ms, que sigue muy por debajo de 1 s.

## Cómo reproducirlo

Desde la raíz del repositorio, con la app cerrada:

```powershell
python tools\dashboard_latency.py --runs 5 --out docs\evidencias\scrum47\dashboard_latency_windows.json
```

O solo los 20 casos, sin medir:

```powershell
cd app
python -m unittest tests.test_dashboard_cases -v
```

## Limitaciones

- Los casos usan recomendaciones genéricas. No hay un caso por cada tipo de
  recomendación del Acta (20-20-20, descanso, luz, ventilación y
  humidificación), pero todas pasan por el mismo panel y el mismo camino.
- No mide el tiempo del motor ni el de la cámara; solo el del dashboard, que es
  lo que pide el criterio 4. El motor evalúa las reglas en menos de 50 ms
  (`app/tests/test_alert_latency.py`).
