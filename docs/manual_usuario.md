# Manual de instalación y uso de Blinky

Este manual explica cómo instalar, conectar y usar **Blinky** (monitor de fatiga visual) paso a paso. Está pensado para que una persona ajena al equipo pueda instalar y usar el sistema siguiendo solo este documento.

## 1. Qué hace Blinky

Blinky es una aplicación de escritorio para Windows que ayuda a detectar fatiga visual mientras trabajas frente al computador. Puede usar:

- **Webcam**: para detectar el rostro, estimar parpadeos y medir tiempo frente a la pantalla.
- **Nodo ambiental (ESP32 + sensores)**: para medir luz (lux), temperatura y humedad del puesto de trabajo.
- **Modo simulado (sin hardware)**: para probar la aplicación sin cámara ni sensor.

La aplicación tiene 4 pestañas: **Monitoreo**, **Estadísticas**, **Recomendaciones** y **Ajustes**.

---

## 2. Qué necesitas

### 2.1 Para la aplicación (mínimo)
- Computador con **Windows 10 o Windows 11**.
- **Python 3.10 o superior** (recomendado 3.11 o 3.12).
  - Descárgalo desde https://www.python.org/downloads/
  - Durante la instalación marca la casilla **"Add Python to PATH"**.
- Conexión a internet **solo la primera vez** que se use la detección facial real (se descarga un modelo automáticamente).

### 2.2 Para modo real con cámara
- Una **webcam** (integrada o USB).
- Buena iluminación frontal (evita tener una ventana fuerte detrás).

### 2.3 Para el nodo ambiental (opcional)
- 1 tarjeta **ESP32-S3 DevKitC-1** (o ESP32 compatible).
- 1 sensor de luz **BH1750**.
- 1 sensor de temperatura/humedad **SHT31**.
- Cables Dupont y cable USB de datos.
- Red Wi‑Fi de **2.4 GHz** (el ESP32 y el computador deben estar en la misma red).
- **Docker Desktop** (recomendado) para ejecutar el broker MQTT, o Mosquitto instalado.
- **VS Code + extensión PlatformIO** (recomendado) para cargar el firmware al ESP32.

---

## 3. Instalación de la aplicación

### 3.1 Obtener el proyecto
1. Descarga o clona el proyecto en una carpeta, por ejemplo:
   ```powershell
   git clone git@github.com:JeidyMurillo/Blinky.git
   cd Blinky
   ```
   Si ya tienes la carpeta, solo ábrela.

2. Verifica que dentro de la carpeta existan: `app/`, `broker/`, `firmware/` y `docs/`.

### 3.2 Abrir PowerShell en la carpeta del proyecto
- En el Explorador de archivos, abre la carpeta del proyecto.
- Escribe `powershell` en la barra de ruta y presiona Enter.
- También puedes abrir PowerShell y usar `cd` hasta la carpeta.

### 3.3 (Recomendado) Crear un entorno virtual
Esto evita conflictos con otras instalaciones de Python.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Si aparece un error de permisos al activar, ejecuta esto una vez y vuelve a intentar:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Cuando el entorno esté activo, verás `(.venv)` al inicio de la línea.

### 3.4 Instalar dependencias
```powershell
cd app
pip install -r requirements.txt
```

Espera a que termine sin errores.

> **Si aparece un problema con MediaPipe/OpenCV en Windows**, ejecuta:
> ```powershell
> pip install --no-deps mediapipe==1.2.3
> pip install absl-py flatbuffers matplotlib sounddevice
> pip install -r requirements.txt
> ```

### 3.5 Comprobar la instalación (prueba rápida)
Ejecuta el modo simulado (no necesita cámara ni sensor):

```powershell
cd src
python -m fatiga_visual.main --simulated
```

Si se abre la ventana de Blinky y muestra datos, la instalación quedó bien. Cierra la ventana para continuar.

---

## 4. Cómo ejecutar Blinky

Todos los comandos se ejecutan desde la carpeta `app/src`:

```powershell
cd <carpeta-del-proyecto>\app\src
```

### 4.1 Modo simulado (sin hardware)
Sirve para probar la interfaz:

```powershell
python -m fatiga_visual.main --simulated
```

Con un escenario específico:

```powershell
python -m fatiga_visual.main --simulated --scenario normal
python -m fatiga_visual.main --simulated --scenario low-light
python -m fatiga_visual.main --simulated --scenario hot
python -m fatiga_visual.main --simulated --scenario unstable
```

Escenarios:
- `normal`: valores normales.
- `low-light`: luz baja y parpadeo bajo.
- `hot`: temperatura/humedad altas.
- `unstable`: valores variables.

### 4.2 Modo real (con hardware)
```powershell
python -m fatiga_visual.main
```

Este es el modo normal del sistema. Usa la cámara y, si el nodo está configurado, también recibe datos ambientales por MQTT.

> La configuración principal está en `app/config/settings.yaml`. Normalmente no necesitas editarla para el primer uso.

---

## 5. Conexión del nodo ambiental (ESP32)

Esta sección es opcional. Si no tienes el nodo, Blinky igual funciona con la cámara; el panel ambiental mostrará "Sin datos".

### Paso 1: Iniciar el broker MQTT en el computador

El broker recibe los datos del ESP32 y los entrega a la app.

1. Abre **Docker Desktop** y espera a que esté iniciado.
2. En PowerShell, desde la carpeta del proyecto:
   ```powershell
   cd broker
   docker compose up -d
   ```
3. Comprueba que esté activo:
   ```powershell
   docker compose ps
   ```
   Debe aparecer el servicio `blinky-mosquitto` corriendo en el puerto `1883`.

Para ver logs:
```powershell
docker compose logs -f mosquitto
```

Para detenerlo más adelante:
```powershell
docker compose down
```

### Paso 2: Obtener la IP del computador

El ESP32 necesita la IP del computador donde corre el broker.

En PowerShell:
```powershell
ipconfig
```

Busca el adaptador de tu Wi‑Fi y anota la **Dirección IPv4**, por ejemplo `192.168.1.10`. Esa IP va en la configuración del ESP32.

### Paso 3: Armar el nodo (cableado)

Conecta BH1750 y SHT31 al ESP32 por I2C (ambos comparten SDA y SCL):

| Sensor | Pin sensor | Pin ESP32 |
|---|---|---|
| BH1750 VCC | VCC | 3.3V |
| BH1750 GND | GND | GND |
| BH1750 SDA | SDA | GPIO 21 |
| BH1750 SCL | SCL | GPIO 22 |
| SHT31 VCC | VCC/VIN | 3.3V |
| SHT31 GND | GND | GND |
| SHT31 SDA | SDA | GPIO 21 |
| SHT31 SCL | SCL | GPIO 22 |

Notas:
- La dirección I2C esperada es **BH1750 = 0x23** y **SHT31 = 0x44** (según `firmware/esp32/src/config.h`).
- Si tu montaje usa otros pines, deben coincidir con los pines configurados en el firmware que cargues.
- Antes de cerrar la caja/protoboard, confirma que los cables estén firmes.

### Paso 4: Configurar el firmware

1. Abre la carpeta `firmware/esp32` en VS Code.
2. Instala la extensión **PlatformIO IDE** si no la tienes.
3. Edita el archivo `firmware/esp32/src/config.h` con tus datos reales:

   ```c
   #define WIFI_SSID "TU_WIFI"
   #define WIFI_PASSWORD "TU_CLAVE_WIFI"
   #define MQTT_HOST "192.168.1.10"   // IP de tu computador
   ```

   Reemplaza:
   - `TU_WIFI`: nombre exacto de tu red Wi‑Fi.
   - `TU_CLAVE_WIFI`: contraseña de la red.
   - `192.168.1.10`: la IP IPv4 de tu computador.

4. Revisa que los pines y tópicos coincidan con tu montaje:
   - `I2C_SDA 21`, `I2C_SCL 22`
   - Tópico de datos: `fatiga/ambient`
   - Tópico de estado: `fatiga/ambient/status`

> **Importante:** no subas credenciales reales a repositorios públicos. El archivo `config.local.h` puede usarse para credenciales locales.

### Paso 5: Cargar el firmware al ESP32

1. Conecta el ESP32 al computador por USB (cable de datos).
2. En PlatformIO (VS Code), abre el proyecto `firmware/esp32`.
3. Haz clic en **Upload** (flecha) o usa la terminal:
   ```powershell
   cd firmware\esp32
   pio run -t upload
   ```
4. Abre el monitor serial:
   ```powershell
   pio device monitor
   ```

Qué deberías ver:
- Mensajes de conexión WiFi.
- Mensajes de conexión MQTT.
- Confirmación de sensores (BH1750/SHT3x OK) o errores si hay problema de cableado.

### Paso 6: Comprobar que el nodo envía datos

El nodo publica cada 2 segundos un mensaje JSON en `fatiga/ambient`, por ejemplo:

```json
{"lux": 420.5, "temperature": 23.4, "humidity": 48.0, "seq": 128}
```

También publica `online`/`offline` en `fatiga/ambient/status`.

Si el monitor serial muestra lecturas y el broker está activo, el nodo está funcionando.

### Paso 7: Iniciar Blinky con el nodo conectado

1. Asegúrate de que el broker Docker esté activo.
2. Asegúrate de que el ESP32 esté encendido y conectado al WiFi.
3. Inicia la app:
   ```powershell
   cd app\src
   python -m fatiga_visual.main
   ```
4. Ve a **Monitoreo** y revisa el panel ambiental: debe mostrar temperatura, humedad y luz.

---

## 6. Calibración de la detección de parpadeo

La calibración ajusta el umbral de parpadeo a tu rostro, distancia y luz. Mejora la precisión.

### 6.1 Cuándo calibrar
- La primera vez que uses la cámara.
- Si cambió la iluminación.
- Si cambió la persona frente a la cámara.
- Si cambiaste de cámara o de posición.
- Si Blinky cuenta parpadeos de más o de menos.

### 6.2 Calibración automática
En modo real, Blinky calibra automáticamente cuando detecta tu rostro por primera vez en la sesión.

Durante esos segundos:
- Siéntate como trabajas normalmente.
- Mira al frente a la pantalla.
- Mantén los ojos abiertos de forma natural.
- Evita mover mucho la cabeza.

### 6.3 Calibración manual (desde Ajustes)
1. Abre Blinky en modo real con la cámara activa.
2. Ve a la pestaña **Ajustes**.
3. Busca la tarjeta **"Calibrar mis ojos"**.
4. Haz clic en **"Calibrar ahora"**.
5. Mira de frente a la cámara con los ojos abiertos.
6. Espera el mensaje de calibración lista (verás el progreso/estado).

Si dice que la cámara real no está activa, primero inicia el modo real y verifica que la cámara esté funcionando.

### 6.4 Resultado de la calibración
- Blinky calcula un umbral personal de EAR (apertura ocular).
- El valor se guarda localmente en `app/blinky_calibration.json`.
- La calibración se vuelve a realizar al inicio de sesión para adaptarse a la luz actual.

---

## 7. Uso del dashboard

## 7.1 Pestaña Monitoreo
Es la pantalla principal.

- **Panel de cámara**: muestra el video en vivo. Si la cámara está iniciando verás "Conectando"; si falla, verás un estado de error.
- **Estado del sistema**: indica si el monitoreo está activo/pausado.
- **Botón de pausar/reanudar**: pausa o reanuda el monitoreo.
- **Métricas oculares**: parpadeos por minuto, total de parpadeos, duración/cierres y nivel de fatiga visual.
- **Tiempo continuo frente a pantalla**: cronómetro de la sesión y progreso hacia la pausa recomendada.
- **Panel ambiental**: temperatura, humedad y luz. Muestra si están en rango óptimo o fuera de rango.
- **Alerta/recomendación activa**: cuando detecta una condición de riesgo, muestra una recomendación (por ejemplo pausa visual o ajustar luz).

Cómo usarla:
1. Inicia Blinky.
2. Colócate frente a la cámara.
3. Revisa que el rostro sea detectado.
4. Trabaja normalmente; Blinky actualiza métricas en tiempo real.
5. Atiende las recomendaciones cuando aparezcan.

## 7.2 Pestaña Estadísticas
Muestra el historial guardado localmente.

- **Sesión actual**: resumen de la sesión en curso.
- **Promedio del día**: métricas agregadas del día.
- **Historial**: sesiones anteriores con duración, parpadeos y alertas.

Úsala para revisar tendencias (por ejemplo, si bajan los parpadeos o aumentan las alertas en ciertos horarios).

## 7.3 Pestaña Recomendaciones
Muestra las recomendaciones activas y su prioridad.

- Recomendaciones de descanso (regla 20-20-20).
- Recomendaciones por parpadeo bajo/cierre prolongado.
- Recomendaciones ambientales (luz, temperatura, humedad).
- Recomendaciones combinadas (por ejemplo parpadeo bajo + luz inadecuada).

Puedes marcar una recomendación como atendida. Si la condición se corrige, el sistema también puede resolverla.

## 7.4 Pestaña Ajustes
Permite personalizar el comportamiento.

Incluye:
- **Cámara**: selección de cámara.
- **Calibrar mis ojos**: recalibración manual.
- **Pausas y avisos**: tiempos de descanso y avisos.
- **Detección de fatiga**: umbrales de parpadeo/fatiga.
- **Ambiente**: rangos de luz, temperatura y humedad.
- **Alertas**: opciones de notificación.
- **Guardar / Restaurar valores**.

Recomendación: cambia un valor a la vez y observa el efecto antes de modificar varios.

---

## 8. Cerrar la aplicación

- Cierra la ventana normalmente.
- Al cerrar, Blinky detiene la cámara/conexiones y guarda la sesión en la base local.
- Los datos quedan en `app/blinky.db`.

---

## 9. Solución de problemas comunes

## 9.1 La aplicación no inicia

**Síntoma:** error al ejecutar `python -m fatiga_visual.main`.

**Revisa:**
- Que Python esté instalado: `python --version`.
- Que el entorno virtual esté activado (`(.venv)`).
- Que instalaste dependencias: `pip install -r requirements.txt` (dentro de `app`).
- Que estás en la carpeta correcta: `app/src`.

## 9.2 "pip" o "python" no se reconoce

- Reinstala Python marcando **Add Python to PATH**.
- Cierra y abre PowerShell.
- Prueba con `py -m pip install -r requirements.txt`.

## 9.3 La cámara no enciende o muestra error

**Revisa:**
- Cierra apps que usen la cámara (Zoom, Teams, Meet, navegador).
- En Windows: Configuración > Privacidad y seguridad > Cámara > permitir acceso.
- Prueba otro índice de cámara en `app/config/settings.yaml`:
  ```yaml
  camera:
    index: 0
  ```
  Cambia a `1` si tienes más de una cámara.
- Revisa que la cámara funcione en otra app.

## 9.4 No detecta rostro o no cuenta parpadeos

**Revisa:**
- Siéntate frente a la cámara, a una distancia normal.
- Mejora la luz frontal (no contraluz).
- Quita objetos que tapen la cara (si es posible).
- En Ajustes, pulsa **Calibrar ahora**.
- Espera a que termine la calibración mirando al frente.

## 9.5 El panel ambiental muestra "Sin datos"

Esto puede ser normal si no hay nodo conectado.

Si sí deberías tener nodo:
- Verifica que Docker Desktop esté abierto.
- Verifica el broker:
  ```powershell
  cd broker
  docker compose ps
  ```
- Verifica que el ESP32 esté encendido.
- Verifica que `mqtt.enabled: true` en `app/config/settings.yaml`.
- Verifica que el ESP32 y el computador estén en la misma red Wi‑Fi.
- Verifica la IP en `MQTT_HOST` dentro de `firmware/esp32/src/config.h`.

## 9.6 El ESP32 no conecta al WiFi

**Revisa:**
- SSID y contraseña en `config.h` (respetan mayúsculas/minúsculas).
- La red debe ser 2.4 GHz.
- Acerca el ESP32 al router.
- Revisa el monitor serial:
  ```powershell
  pio device monitor
  ```

## 9.7 El ESP32 conecta a WiFi pero no a MQTT

**Revisa:**
- `MQTT_HOST` debe ser la IP IPv4 del computador (no `localhost`).
- El broker debe estar corriendo en puerto 1883.
- El firewall de Windows puede estar bloqueando el puerto 1883. Permite la conexión en redes privadas/locales.
- Confirma que el puerto está publicado por Docker (`1883:1883`).

## 9.8 El sensor no responde (BH1750/SHT31)

**Revisa:**
- Cableado SDA/SCL correcto.
- Alimentación a 3.3V y GND común.
- Direcciones: BH1750 `0x23`, SHT31 `0x44`.
- Que los pines del firmware coincidan con el cableado real.
- En el monitor serial, revisa mensajes "no responde en el bus I2C".

Si los valores salen como inválidos, el firmware no los publica (esto evita datos basura).

## 9.9 La app no guarda estadísticas

**Revisa:**
- `storage.enabled: true` en `app/config/settings.yaml`.
- Que la carpeta `app/` tenga permisos de escritura.
- Que cierres la app normalmente.
- El archivo de base de datos se crea como `app/blinky.db`.

## 9.10 Docker no inicia el broker

**Revisa:**
- Docker Desktop está abierto y en ejecución.
- Ejecuta de nuevo:
  ```powershell
  cd broker
  docker compose up -d
  ```
- Si el puerto 1883 está ocupado, cierra el programa que lo usa o cambia el puerto (también habría que cambiar la configuración de la app/ESP32).

## 9.11 Modo demo rápido para una presentación (sin hardware)

```powershell
cd app\src
python -m fatiga_visual.main --simulated --scenario low-light
```

Este comando abre la app completa con datos simulados.

---

## 10. Lista de verificación final

Marca cada punto cuando funcione:

- [ ] Python instalado (`python --version`).
- [ ] Dependencias instaladas (`pip install -r requirements.txt`).
- [ ] La app abre en modo simulado.
- [ ] La app abre en modo real.
- [ ] La cámara muestra imagen.
- [ ] La calibración manual termina correctamente.
- [ ] (Opcional) Broker MQTT activo en puerto 1883.
- [ ] (Opcional) ESP32 conectado a WiFi y enviando datos.
- [ ] (Opcional) El panel ambiental muestra luz, temperatura y humedad.
- [ ] Las estadísticas se guardan al cerrar y reabrir la app.

Si todos los puntos aplicables están marcados, Blinky está instalado y funcionando.