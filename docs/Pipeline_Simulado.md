# Pipeline simulado (SCRUM-40)

Este documento explica el modo **simulado** del runtime de Blinky: qué hace,
cómo se ejecuta con un solo comando, qué escenarios incluye, cómo se conecta con
el motor de decisión, el dashboard y el almacenamiento, y qué límites tiene.

El objetivo de SCRUM-40 es poder correr el sistema completo —visión, exposición,
ambiente, motor de decisión, alertas, dashboard y SQLite— **sin cámara, sin ESP32
y sin broker MQTT**, con un único comando y con datos coherentes con un escenario
elegido.

---

## 1. Qué es y por qué existe

Blinky tiene tres fuentes de datos (`runtime.source` en `app/config/settings.yaml`):

| Fuente      | Archivo                     | Necesita hardware | Uso                                  |
|-------------|-----------------------------|-------------------|--------------------------------------|
| `ui`        | `app_state` (simulación UI) | No                | Comportamiento anterior de la app    |
| `simulated` | `runtime/simulated.py`      | No                | Demos, pruebas y desarrollo sin HW   |
| `real`      | `runtime/real_pipeline.py`  | Sí (cámara+ESP32) | Operación real                       |

El modo `simulated` reemplaza a la cámara y al nodo IoT con un hilo que genera
las mismas métricas que produciría el pipeline real y las publica en el mismo
`EventBus`. Nadie aguas abajo (dashboard, motor, storage) distingue si los datos
vienen de la cámara o del simulador: **solo cambia el origen**.

Esto permite:

- Demostrar el producto sin montar hardware.
- Probar la UI, las alertas y la persistencia en cualquier máquina.
- Seguir desarrollando cuando MediaPipe o el ESP32 no están disponibles.
- Reproducir situaciones concretas (luz baja, calor, sesión inestable) de forma
  determinista y coherente.

---

## 2. Cómo funciona por dentro

### 2.1 Flujo de datos

```
SimulatedPipeline (hilo "runtime-simulated")
   │
   ├── blink.metrics ............... métricas de parpadeo simuladas
   ├── vision.status ............... estado del backend "simulated"
   ├── exposure.metrics ............ tiempo de sesión / continua / pausas
   ├── exposure.break .............. pausa automática (20-20-20)
   ├── ambient.reading ............. lux / temperatura / humedad
   └── decision.recommendation ..... alertas generadas por DecisionEngine
             │
             ▼
          EventBus  ──►  AppState / paneles del dashboard
                    ──►  StorageRepository (SQLite)
```

El `EventBus` es el único canal de salida. El pipeline simulado **nunca toca
widgets directamente**: publica eventos y cada consumidor reacciona igual que
con datos reales.

### 2.2 Componentes reutilizados

- **`ExposureTimer`**: lleva la sesión, el tiempo continuo frente a pantalla y
  las pausas tomadas. Cuando se cumple el ciclo (20 min por defecto) marca
  `break_due` y el simulador publica una pausa de tipo `finished`.
- **`DecisionEngine`**: evalúa cada muestra con las reglas de `decision/rules.py`
  y publica `decision.recommendation` cuando corresponde, respetando el
  *cooldown* por alerta.
- **`ExposureBusPublisher`**: da formato y publica los eventos de exposición.
- **`AmbientState`**: (en `main.py`) acumula la última lectura ambiental y la
  marca como vencida si deja de llegar.

### 2.3 El bucle (`_tick`)

En cada iteración el pipeline hace, en orden:

1. Avanza el `ExposureTimer` con el tiempo transcurrido.
2. Publica la presencia una sola vez (rostro presente, confianza 1.0).
3. Si toca pausa, la ejecuta y publica `exposure.break`.
4. Publica una lectura ambiental cada `ambient_seconds` (jitter gaussiano).
5. Genera una tasa de parpadeo gaussiana alrededor del objetivo del escenario
   (mínimo 4 bpm) y acumula el contador de parpadeos.
6. Construye un `BlinkMetrics` y un `VisionStatus` simulados.
7. Publica `blink.metrics`, `vision.status` y `exposure.metrics`.
8. Llama a `DecisionEngine.evaluate(blink, exposure, ambient)`.

La cadencia la controla `runtime.publish_seconds` (por defecto `0.5` s), con un
mínimo de `0.05` s.

---

## 3. Escenarios

Cada escenario define a la vez el **perfil visual** (tasa de parpadeo objetivo)
y el **perfil ambiental** (lux, temperatura, humedad). Así las alertas y el
dashboard quedan coherentes entre sí.

| Escenario   | Lux  | Temp (°C) | Humedad (%) | Parpadeo (bpm) | Qué demuestra                                  |
|-------------|------|-----------|-------------|----------------|------------------------------------------------|
| `normal`    | 420  | 23.4      | 48          | 18             | Todo en rango: sin alertas ambientales         |
| `low-light` | 120  | 23.4      | 48          | 10             | Luz baja + parpadeo bajo (combinada `blink-light`) |
| `hot`       | 500  | 29.5      | 68          | 16             | Temperatura y humedad altas                    |
| `unstable`  | 380  | 24.0      | 52          | 14             | Sesión con parpadeo bajo sostenido             |

Los valores viven en el diccionario `SCENARIOS` de
`app/src/fatiga_visual/runtime/simulated.py`.

### Precedencia de configuración

1. Si se pasa `--scenario` por CLI, **manda el escenario** (aunque sea `normal`).
2. Si no, se toma `runtime.simulated.scenario` del YAML (por defecto `normal`).
3. Solo en `normal` sin escenario explícito se respetan los ajustes finos del
   YAML (`blink_rate`, `ambient_lux`, `ambient_temperature`, `ambient_humidity`)
   para no romper configuraciones existentes.

Esto permite dos formas de trabajo:

- **Demo rápida**: `--scenario low-light` ignora los valores del YAML.
- **Ajuste fino**: con `normal`, se puede editar `settings.yaml` para probar
  umbrales concretos.

---

## 4. Cómo ejecutarlo

Requisitos: Python con las dependencias del proyecto instaladas (las mismas que
para la app normal). No hace falta cámara, ESP32 ni broker MQTT.

```powershell
cd app\src
python -m fatiga_visual.main --simulated
```

Con escenario explícito:

```powershell
python -m fatiga_visual.main --simulated --scenario low-light
python -m fatiga_visual.main --simulated --scenario hot
python -m fatiga_visual.main --simulated --scenario unstable
python -m fatiga_visual.main --simulated --scenario normal
```

Opciones de línea de comandos:

| Opción             | Descripción                                                    |
|--------------------|----------------------------------------------------------------|
| `--source {ui,simulated,real}` | Fuente de datos (equivale a `runtime.source`).    |
| `--simulated`      | Atajo de `--source simulated` (sin hardware).                  |
| `--scenario NOMBRE`| Escenario simulado: `normal`, `low-light`, `hot`, `unstable`.  |

`--scenario` solo acepta esos cuatro nombres: un nombre mal escrito (por ejemplo
`lowlight`) detiene la app con un error de argumentos en vez de caer en
`normal`. Si se pasa `--scenario` con una fuente distinta de `simulated` (por
ejemplo, sin `--simulated` y con `runtime.source: real`), la app avisa por
consola que el escenario se ignora.

También se puede fijar el modo en `app/config/settings.yaml` y ejecutar sin
flags:

```yaml
runtime:
  source: simulated
  simulated:
    scenario: low-light
```

```powershell
python -m fatiga_visual.main
```

> En modo `simulated` el cliente MQTT **no se inicia**: las lecturas ambientales
> las genera el propio pipeline (`simulate_ambient=True`). Si además hay un
> `AmbientState` con lecturas de otra fuente, el motor usará esas.

---

## 5. Qué se ve en la aplicación

Al arrancar con `--simulated` se abre la ventana normal de Blinky
(`MainWindow`) enganchada al `EventBus`. Como los eventos son los mismos que en
producción, el dashboard se comporta igual:

- **Monitoreo**: feed/estado simulado (`vision.status` con backend `simulated`),
  tasa de parpadeo, PERCLOS y contador de parpadeos.
- **Exposición**: tiempo de sesión, tiempo continuo y pausas tomadas.
- **Ambiente**: lux, temperatura y humedad del escenario.
- **Alertas / recomendaciones**: aparecen según las reglas del motor.
- **Historial / SQLite**: las muestras se guardan si `storage.enabled: true`
  (por defecto escribe en `app/blinky.db`).

### Alertas esperadas por escenario

| Escenario   | Alertas típicas                                                        |
|-------------|-----------------------------------------------------------------------|
| `normal`    | Ninguna ambiental (puede aparecer `blink-low` solo tras la ventana)    |
| `low-light` | `light-low` inmediata y combinada `blink-light` (luz + parpadeo bajo)  |
| `hot`       | `temperature-high` y `humidity-high`                                  |
| `unstable`  | `blink-low` sostenida cuando la ventana de confirmación se cumple     |

Las alertas ambientales se disparan en la primera lectura; las de parpadeo
respetan la ventana de confirmación (`blink_low_window_seconds: 60`,
`blink_low_min_samples: 3`) y el *cooldown* (`cooldown_seconds: 300`).

---

## 6. Reglas de decisión relevantes

Los umbrales están en `app/config/settings.yaml` → `thresholds:` y el motor en
`app/src/fatiga_visual/decision/`. Las reglas que se ven en simulado:

- **Luz**: `lux < lux_min (300)` → `light-low`; `lux > lux_max (1000)` →
  `light-high`.
- **Temperatura**: fuera de `[18, 26] °C` → `temperature-high` / `-low`.
- **Humedad**: fuera de `[30, 60] %` → `humidity-high` / `-low`.
- **Parpadeo bajo**: `blink_rate < blink_rate_low (15)` confirmado en ventana.
- **Combinada**: luz baja **y** parpadeo bajo → `blink-light` (prioriza la
  causa ambiental).
- **PERCLOS**: `perclos > 0.15` tras ≥ 60 s observados.
- **Microsueño**: ≥ 3 cierres largos por minuto.
- **20-20-20**: pausa automática cada `continuous_minutes (20)`.

Cada alerta respeta el `cooldown_seconds` para no repetirse de forma redundante.

---

## 7. Configuración

Bloque relevante de `app/config/settings.yaml`:

```yaml
runtime:
  source: real              # real | simulated | ui
  publish_seconds: 0.5
  simulated:
    scenario: normal        # normal | low-light | hot | unstable
    blink_rate: 18.0        # solo se usa en "normal" sin escenario explícito
    ambient_seconds: 5.0    # cada cuánto se publica una lectura ambiental
    jitter: 2.0             # desviación de la tasa de parpadeo
    ambient_lux: 420
    ambient_temperature: 23.4
    ambient_humidity: 48
```

Los valores por defecto también están en
`app/src/fatiga_visual/core/config.py` (`DEFAULTS`), por lo que la app arranca
aunque falte alguna clave en el YAML.

---

## 8. Pruebas automatizadas

Las pruebas de este comportamiento viven en `app/tests/test_runtime.py`, clase
`SimulatedScenarioTests`:

- `test_low_light_scenario_warns_light_and_low_blink`: `low-light` produce
  `lux < 300`, objetivo de parpadeo 10 bpm y alerta `light-low`.
- `test_hot_scenario_warns_temperature_and_humidity`: `hot` produce temperatura
  > 26 °C, humedad > 60 % y alertas `temperature-high` + `humidity-high`.
- `test_normal_scenario_warns_nothing_ambient`: `normal` se mantiene en rango y
  no emite alertas ambientales.
- `test_low_light_scenario_emits_combined_blink_light`: `low-light` emite la
  alerta combinada `blink-light`.
- `test_unstable_scenario_confirms_sustained_low_blink`: `unstable` confirma
  `blink-low` (con ventana de confirmación acortada) sin alertas ambientales.
- `test_unknown_scenario_falls_back_to_normal_profile`: un nombre desconocido
  usado desde código cae en el perfil `normal`.

La clase `MainCliTests` cubre la línea de comandos: `--scenario` válido,
rechazo de un nombre inválido, aviso cuando el escenario no aplica y paso del
escenario al pipeline con `--simulated`.

Ejecutar solo estas pruebas:

```powershell
cd app
python -m pytest -q tests/test_runtime.py
```

---

## 9. Limitaciones y notas

- No reproduce la variabilidad real de MediaPipe ni del sensor; las métricas son
  ruido gaussiano alrededor del objetivo del escenario.
- `perclos` y las duraciones de parpadeo son valores plausibles pero no
  derivados de un modelo fisiológico.
- El escenario `unstable` no cambia de estado en el tiempo: es un perfil fijo
  con parpadeo algo bajo.
- En `simulated` no hay MQTT; si se necesita probar el nodo IoT, usar
  `tools/nodo_simulado.py` con el pipeline `real`.
- La demo escribe en SQLite si `storage.enabled: true`; para no ensuciar la base,
  usar una ruta temporal en `storage.path` o desactivarlo.

---

## 10. Mapa de archivos

| Archivo                                             | Rol                                                  |
|-----------------------------------------------------|------------------------------------------------------|
| `app/src/fatiga_visual/runtime/simulated.py`        | `SimulatedPipeline`, `SCENARIOS`, generación de datos |
| `app/src/fatiga_visual/main.py`                     | CLI `--simulated` / `--scenario`, orquestación        |
| `app/src/fatiga_visual/core/config.py`              | Valores por defecto (`runtime.simulated.scenario`)   |
| `app/config/settings.yaml`                          | Configuración editable y escenario por defecto        |
| `app/src/fatiga_visual/decision/engine.py`          | Evaluación de reglas y publicación de alertas         |
| `app/src/fatiga_visual/decision/rules.py`           | Reglas (luz, temperatura, humedad, parpadeo, PERCLOS) |
| `app/src/fatiga_visual/exposure/exposure_timer.py`  | Sesión, tiempo continuo y pausas 20-20-20             |
| `app/src/fatiga_visual/runtime/real_pipeline.py`    | Pipeline real equivalente (referencia)               |
| `app/tests/test_runtime.py`                         | Pruebas del pipeline y de los escenarios              |
