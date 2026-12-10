# Casos de prueba del motor de decisión (SCRUM-46)

## Objetivo

Verificar que el motor de decisión evalúa en tiempo real las reglas que combinan
parpadeo, tiempo frente a la pantalla, iluminación, temperatura y humedad, y
determina la alerta correcta.

**Criterio de éxito 3 del [Acta](Acta_de_Constitución_de_Proyecto.md):** al
menos **95 % de coherencia lógica** en un conjunto de **20 casos de prueba**
definidos.

**Criterio de aceptación (Jira SCRUM-46):** los 20 casos documentados con su
salida esperada y ejecutados con resultado.

## Resultado

| Casos | Coherentes | Coherencia | Meta | Estado |
|---:|---:|---:|---:|:---:|
| 20 | 20 | **100 %** | ≥ 95 % | ✅ Cumple |

Ejecución del 2026-12-10 sobre `main` (commit `cd1ceaa`), Python 3.13.
Salida completa: [`evidencias/scrum46/test_decision_cases.txt`](evidencias/scrum46/test_decision_cases.txt).

## Metodología

- Los casos están en [`app/tests/test_decision_cases.py`](../app/tests/test_decision_cases.py)
  (PR #21). Cada caso fija una entrada (métricas de parpadeo, de exposición y
  lectura ambiental) y la salida esperada: el `id` de la recomendación, o
  ninguna.
- Los umbrales son los de producción: `Settings({}).section("thresholds")`,
  los mismos de `app/config/settings.yaml` (ver [Umbrales del motor](Umbrales_del_motor.md)).
- C1 a C19 prueban cada regla por separado. C20 prueba el `DecisionEngine`
  completo: emisión, cooldown y resolución de las alertas cuando la condición
  desaparece.
- **Coherencia lógica** = casos cuya salida coincide con la esperada ÷ 20.

## Casos

| ID | Escenario | Entrada | Salida esperada | Resultado |
|---|---|---|---|:---:|
| C1 | Parpadeo bajo sostenido | Tasa 9 bpm en t = 0, 30 y 60 s | `blink-low` solo en la tercera muestra | ✅ |
| C2 | Parpadeo normal | Tasa 18 bpm durante 90 s | Sin alerta | ✅ |
| C3 | Calentamiento | Tasa 9 bpm con 10 s observados | Sin alerta (gracia de arranque) | ✅ |
| C4 | Confianza baja | Tasa 9 bpm con confianza 0,1 | Sin alerta | ✅ |
| C5 | Recuperación | 9 → 18 → 9 bpm | La ventana se reinicia; sin alerta | ✅ |
| C6 | Hueco sin muestras | 9 bpm en 0 y 30 s, luego en 120 s | La ventana se reinicia (1 muestra); sin alerta | ✅ |
| C7 | Regla 20-20-20 | 19 y luego 20 min continuos | `break-20` a los 20 min, con instrucciones | ✅ |
| C8 | 20-20-20 sin pausa | 20, 25 y 40 min sin pausa | Avisa una sola vez | ✅ |
| C9 | 20-20-20 tras pausa | Pausa válida (`breaks_taken` sube) | Se rearma y vuelve a avisar a los 20 min | ✅ |
| C10 | Luz baja | 120 lux | `light-low` | ✅ |
| C11 | Luz alta | 1400 lux | `light-high` | ✅ |
| C12 | Temperatura alta | 29 °C | `temperature-high` | ✅ |
| C13 | Humedad baja | 20 %HR | `humidity-low` | ✅ |
| C14 | Nodo desconectado | Valores fuera de rango con `connected=False` | Ninguna regla ambiental dispara | ✅ |
| C15 | Sin lectura ambiental | `AmbientReading` ausente | Ninguna regla ambiental dispara | ✅ |
| C16 | Parpadeo bajo + luz baja | 8 bpm y 120 lux | `blink-light` con severidad alta | ✅ |
| C17 | Combinada incompleta | Solo una de las dos condiciones | Sin alerta combinada | ✅ |
| C18 | PERCLOS alto | PERCLOS 0,20 con 60 s observados | `eye-closure` | ✅ |
| C19 | PERCLOS sin observación suficiente | PERCLOS 0,20 con 30 s observados | Sin alerta | ✅ |
| C20 | Motor completo | Parpadeo bajo + luz baja + 25 min; luego condiciones normales | Emite `blink-light`, `light-low` y `break-20`, y las resuelve en orden de llegada | ✅ |

## Cobertura por variable

| Variable del Acta | Casos |
|---|---|
| Parpadeo | C1–C6, C16–C19 |
| Tiempo frente a la pantalla (20-20-20) | C7–C9, C20 |
| Iluminación | C10, C11, C16, C17 |
| Temperatura | C12 |
| Humedad | C13 |
| Ambiente no disponible | C14, C15 |
| Motor integrado | C20 |

## Cómo reproducirlo

```powershell
cd app
python -m unittest tests.test_decision_cases -v
```

## Limitaciones

- Las reglas `temperature-low`, `humidity-high` y la de cierres prolongados por
  minuto (`long_closures_per_minute`) no tienen un caso propio entre los 20;
  están cubiertas por `app/tests/test_rules.py` (temperatura baja y humedad alta) y `app/tests/test_blink_detection.py` (cierres prolongados).
- Los casos usan datos sintéticos. El comportamiento con datos reales se
  observó en las pruebas con el nodo y la cámara (SCRUM-44, 48 y 49).
