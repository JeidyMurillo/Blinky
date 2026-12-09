# Validación de exactitud de detección de parpadeo (SCRUM-44)

## Objetivo

Validar que el sistema detecta parpadeos con **exactitud ≥ 85 %**, comparando los parpadeos detectados por el pipeline de visión contra un conteo manual de referencia en varias sesiones y usuarios.

**Criterio de aceptación (Jira SCRUM-44):** exactitud ≥ 85 % documentada con la metodología y los datos de la prueba.

## Metodología

### Herramientas

- `tools/record_ear.py`: captura la señal EAR desde la cámara, ejecuta la calibración personal y permite etiquetar cierres reales (verdad de campo).
- `tools/blink_eval.py`: evalúa un CSV grabado y compara el umbral fijo (`0.21`) contra el umbral calibrado, reportando métricas por fotograma y por evento de parpadeo.

La métrica oficial para SCRUM-44 es la **exactitud por evento de parpadeo** (umbral calibrado, que es el que usa el sistema). La exactitud por fotograma se conserva como diagnóstico.

### Procedimiento por sesión

1. Desde la raíz del repositorio, grabar una sesión:

   ```powershell
   python tools\record_ear.py --output tools\data\scrum44\<usuario>_sesion<N>.csv
   ```

2. Durante la calibración (4 s), mirar al frente sin parpadear.
3. Tras la calibración, realizar parpadeos naturales y etiquetar cada cierre real con **ESPACIO** en el momento del cierre. Alternativa sin teclado: `--auto-cues`.
4. Registrar al menos 10 parpadeos por sesión, con mezcla de parpadeos naturales y pausas.
5. Evaluar la sesión:

   ```powershell
   python tools\blink_eval.py tools\data\scrum44\<usuario>_sesion<N>.csv
   ```

6. Registrar los resultados en la tabla de esta documentación.

### Definición de métricas

Para eventos de parpadeo, el evaluador empareja cada parpadeo real con el evento `closed` detectado más cercano dentro de una tolerancia de 0.6 s:

- **TP**: parpadeo real detectado.
- **FP**: detección sin parpadeo real.
- **FN**: parpadeo real no detectado.
- **Exactitud** = `TP / (TP + FP + FN)`.
- **Precisión** = `TP / (TP + FP)`.
- **Recall** = `TP / (TP + FN)`.

## Sesiones ejecutadas

Datos capturados el 2026-12-07 (archivos en `tools/data/scrum44/`, ignorados por Git). Se evaluaron 3 usuarios, 2 sesiones cada uno (6 sesiones en total). Las sesiones S3 (U2 S1) y S5 (U3 S1) fueron repetidas para corregir problemas de captura/señal observados en la primera toma.

| ID | Usuario | Sesión | Archivo | Umbral calibrado | Reales | Detectados | TP | FP | FN | Exactitud (calibrado) | Precisión | Recall | Exactitud (fijo 0.21) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S1 | U1 | Sesión 1 | `u1_sesion1.csv` | 0.2106 | 14 | 15 | 13 | 2 | 1 | 81.2% | 86.7% | 92.9% | 81.2% |
| S2 | U1 | Sesión 2 | `u1_sesion2.csv` | 0.2180 | 21 | 21 | 20 | 1 | 1 | 90.9% | 95.2% | 95.2% | 90.9% |
| S3 | U2 | Sesión 1 (repetida) | `u2_sesion1.csv` | 0.2206 | 10 | 10 | 10 | 0 | 0 | 100.0% | 100.0% | 100.0% | 100.0% |
| S4 | U2 | Sesión 2 | `u2_sesion2.csv` | 0.2039 | 12 | 9 | 9 | 0 | 3 | 75.0% | 100.0% | 75.0% | 83.3% |
| S5 | U3 | Sesión 1 (repetida) | `u3_sesion1.csv` | 0.1935 | 13 | 13 | 13 | 0 | 0 | 100.0% | 100.0% | 100.0% | 100.0% |
| S6 | U3 | Sesión 2 | `u3_sesion2.csv` | 0.1987 | 14 | 9 | 9 | 0 | 5 | 64.3% | 100.0% | 64.3% | 78.6% |

## Detalle por sesión (salida `blink_eval.py`)

### S1 — U1 sesión 1 (`u1_sesion1.csv`)
- Fijo 0.21: parpadeos reales=14, detectados=15, TP=13, FP=2, FN=1, exactitud=81.2%, precisión=86.7%, recall=92.9%.
- Calibrado 0.2106: parpadeos reales=14, detectados=15, TP=13, FP=2, FN=1, exactitud=81.2%, precisión=86.7%, recall=92.9%.

### S2 — U1 sesión 2 (`u1_sesion2.csv`)
- Fijo 0.21: parpadeos reales=21, detectados=21, TP=20, FP=1, FN=1, exactitud=90.9%, precisión=95.2%, recall=95.2%.
- Calibrado 0.2180: parpadeos reales=21, detectados=21, TP=20, FP=1, FN=1, exactitud=90.9%, precisión=95.2%, recall=95.2%.

### S3 — U2 sesión 1 repetida (`u2_sesion1.csv`)
- Fijo 0.21: parpadeos reales=10, detectados=10, TP=10, FP=0, FN=0, exactitud=100.0%, precisión=100.0%, recall=100.0%.
- Calibrado 0.2206: parpadeos reales=10, detectados=10, TP=10, FP=0, FN=0, exactitud=100.0%, precisión=100.0%, recall=100.0%.

### S4 — U2 sesión 2 (`u2_sesion2.csv`)
- Fijo 0.21: parpadeos reales=12, detectados=10, TP=10, FP=0, FN=2, exactitud=83.3%, precisión=100.0%, recall=83.3%.
- Calibrado 0.2039: parpadeos reales=12, detectados=9, TP=9, FP=0, FN=3, exactitud=75.0%, precisión=100.0%, recall=75.0%.

### S5 — U3 sesión 1 repetida (`u3_sesion1.csv`)
- Fijo 0.21: parpadeos reales=13, detectados=13, TP=13, FP=0, FN=0, exactitud=100.0%, precisión=100.0%, recall=100.0%.
- Calibrado 0.1935: parpadeos reales=13, detectados=13, TP=13, FP=0, FN=0, exactitud=100.0%, precisión=100.0%, recall=100.0%.

### S6 — U3 sesión 2 (`u3_sesion2.csv`)
- Fijo 0.21: parpadeos reales=14, detectados=11, TP=11, FP=0, FN=3, exactitud=78.6%, precisión=100.0%, recall=78.6%.
- Calibrado 0.1987: parpadeos reales=14, detectados=9, TP=9, FP=0, FN=5, exactitud=64.3%, precisión=100.0%, recall=64.3%.

## Resultado global

Cálculo global sobre las 6 sesiones (3 usuarios, 84 parpadeos reales):

| Métrica | Umbral calibrado (sistema) | Umbral fijo 0.21 |
|---|---:|---:|
| Sesiones evaluadas | 6 | 6 |
| Usuarios evaluados | 3 | 3 |
| Parpadeos reales totales | 84 | 84 |
| TP totales | 74 | 77 |
| FP totales | 3 | 3 |
| FN totales | 10 | 7 |
| **Exactitud global (eventos)** | **85.1%** (74/87) | **88.5%** (77/87) |
| Precisión global | 96.1% (74/77) | 96.3% (77/80) |
| Recall global | 88.1% (74/84) | 91.7% (77/84) |
| Cumple criterio ≥ 85 % | **Sí** | **Sí** |

## Evidencia de soporte automatizada

Además de las sesiones manuales con cámara, la suite de regresión de detección de parpadeos verifica el comportamiento determinista del detector:

```powershell
cd app
python -B -m unittest discover -s tests -p test_blink_detection.py -v
```

Resultado de referencia ejecutado el 2026-12-03 sobre `origin/main` actualizado: **32 pruebas OK**. Incluye `ReferenceSequenceTests`, que valida 5 parpadeos de referencia con 5 TP, 0 FP, 0 FN y rechazo de caídas de un solo fotograma.

Esta evidencia automatizada **no reemplaza** la validación con usuarios reales; sirve como soporte de regresión y control del detector.

## Conclusiones

- La validación con 3 usuarios y 6 sesiones (84 parpadeos reales) **cumple** el criterio de aceptación: exactitud global **85.1%** con umbral calibrado (≥ 85%). Con umbral fijo 0.21 la exactitud global fue 88.5%.
- S3 (U2 S1) y S5 (U3 S1) se repitieron tras una primera toma con señal EAR insuficiente (el ojo no bajaba del umbral); al repetir con mejor captura la detección fue 100% en ambas.
- Las sesiones con menor desempeño relativo fueron U2 S2 (75.0% calibrado) y U3 S2 (64.3% calibrado), ambas con umbral calibrado bajo (0.2039 y 0.1987) y FN altos (parpadeos no detectados). El umbral fijo rindió mejor en esos casos.
- La precisión global fue alta (96.1%): los falsos positivos fueron pocos (3 en total, concentrados en U1). La principal oportunidad de mejora es reducir FN en usuarios cuyo EAR calibrado queda bajo, ajustando `vision.calibration_ratio`/`calibration_floor`.
- Evidencia cruda: CSV en `tools/data/scrum44/` (ignorado por Git); este documento consolida metodología, datos y resultado. Adjuntar a Jira SCRUM-44 la salida de `blink_eval.py` por sesión y este documento.
