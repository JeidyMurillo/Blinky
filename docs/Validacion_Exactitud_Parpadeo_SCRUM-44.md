# Validación de exactitud de detección de parpadeo (SCRUM-44)

## Objetivo

Validar que el sistema detecta parpadeos con **exactitud ≥ 85 %**, comparando los parpadeos detectados por el pipeline de visión contra un conteo manual de referencia en varias sesiones y usuarios.

**Criterio de aceptación (Jira SCRUM-44):** exactitud ≥ 85 % documentada con la metodología y los datos de la prueba.

## Metodología

### Herramientas

- `tools/record_ear.py`: captura la señal EAR desde la cámara, ejecuta la calibración personal y permite etiquetar cierres reales (verdad de campo).
- `tools/blink_eval.py`: evalúa un CSV grabado y compara el umbral fijo (`0.21`) contra el umbral calibrado, reportando métricas por fotograma y por evento de parpadeo.

La métrica oficial para SCRUM-44 es la **exactitud por evento de parpadeo**, porque es la métrica del sistema. La exactitud por fotograma se conserva como diagnóstico.

### Procedimiento por sesión

1. Desde la raíz del repositorio, grabar una sesión:

   ```powershell
   python tools\record_ear.py --output tools\data\scrum44\<usuario>_sesion<N>.csv
   ```

2. Durante la calibración (4 s), mirar al frente sin parpadear.
3. Tras la calibración, realizar parpadeos naturales y etiquetar cada cierre real con **ESPACIO** en el momento del cierre. Alternativa sin teclado: `--auto-cues`.
4. Registrar al menos **10 parpadeos** por sesión, con mezcla de parpadeos naturales y pausas.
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

## Plan de sesiones

Se requieren varias sesiones y usuarios. Recomendación mínima para la evidencia:

| ID | Usuario | Condición | Archivo CSV | Parpadeos reales | TP | FP | FN | Exactitud | Precisión | Recall | Umbral calibrado | Observaciones |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| S1 | U1 | Luz normal | `tools/data/scrum44/u1_sesion1.csv` | | | | | | | | | |
| S2 | U1 | Luz baja/contraluz | `tools/data/scrum44/u1_sesion2.csv` | | | | | | | | | |
| S3 | U2 | Luz normal | `tools/data/scrum44/u2_sesion1.csv` | | | | | | | | | |
| S4 | U2 | Con/sin gafas u otra distancia | `tools/data/scrum44/u2_sesion2.csv` | | | | | | | | | |
| S5 | U3 | Luz normal | `tools/data/scrum44/u3_sesion1.csv` | | | | | | | | | |

> Los CSV se guardan en `tools/data/`, ignorado por Git. Para Jira se adjuntan la salida del evaluador, capturas/registro de la sesión y este documento con los resultados.

## Resultado global

| Métrica | Valor |
|---|---:|
| Sesiones evaluadas | |
| Usuarios evaluados | |
| Parpadeos reales totales | |
| TP totales | |
| FP totales | |
| FN totales | |
| **Exactitud global (eventos)** | |
| Precisión global | |
| Recall global | |
| Cumple criterio ≥ 85 % | |

## Evidencia de soporte automatizada

Además de las sesiones manuales con cámara, la suite de regresión de detección de parpadeos verifica el comportamiento determinista del detector:

```powershell
cd app
python -B -m unittest discover -s tests -p test_blink_detection.py -v
```

Resultado de referencia ejecutado el 2026-12-03 sobre `origin/main` actualizado: **32 pruebas OK**. Incluye `ReferenceSequenceTests`, que valida 5 parpadeos de referencia con 5 TP, 0 FP, 0 FN y rechazo de caídas de un solo fotograma.

Esta evidencia automatizada **no reemplaza** la validación con usuarios reales; sirve como soporte de regresión y control del detector.

## Conclusiones

- Completar tras ejecutar las sesiones con usuarios.
- Incluir incidencias encontradas (iluminación, gafas, distancia, pérdida de rostro, falsos positivos, etc.).
- Si la exactitud global es < 85 %, documentar la causa y las acciones correctivas antes de cerrar SCRUM-44.
