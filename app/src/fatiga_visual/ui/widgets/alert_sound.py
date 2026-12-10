"""Sonido de las alertas de escritorio.

Qué va aquí:
- Generar (una sola vez) tonos WAV cortos, uno por tipo de alerta:
  * break: arpegio de tres notas para la pausa 20-20-20.
  * fatigue: doble pitido agudo repetido, el más urgente (parpadeo bajo,
    cierres prolongados).
  * ambient: dos notas graves y suaves (luz, temperatura, humedad).
  * notification: dos notas para el resto de sugerencias.
- Reproducirlos sin bloquear la interfaz: en Windows con `winsound` en modo
  asíncrono; en otros sistemas, o si falla, con el "bell" de Tk.

No usa dependencias nuevas: los WAV se escriben con `wave` y `math` de la
biblioteca estándar en la carpeta temporal del sistema.
"""

import math
import os
import struct
import tempfile
import wave

SAMPLE_RATE = 22050

# (frecuencia Hz, duración s) por nota; frecuencia 0 = silencio.
TONES = {
    "break": ((659.25, 0.16), (783.99, 0.16), (1046.5, 0.34)),
    "fatigue": (
        (1318.5, 0.11), (0, 0.04), (1318.5, 0.11), (0, 0.16),
        (1318.5, 0.11), (0, 0.04), (1318.5, 0.11), (0, 0.16),
        (1318.5, 0.11), (0, 0.04), (1318.5, 0.18),
    ),
    "ambient": ((523.25, 0.22), (392.0, 0.36)),
    "notification": ((880.0, 0.12), (1174.66, 0.22)),
}
VOLUMES = {"fatigue": 0.45, "ambient": 0.3}

_paths = {}


def _note_samples(frequency, seconds, volume=0.35):
    total = int(SAMPLE_RATE * seconds)
    if frequency <= 0:
        return [0] * total
    attack = max(1, int(SAMPLE_RATE * 0.01))
    samples = []
    for index in range(total):
        # Envolvente: subida corta y caída exponencial (suena a campanita).
        envelope = min(1.0, index / attack) * math.exp(-3.5 * index / total)
        value = math.sin(2 * math.pi * frequency * index / SAMPLE_RATE)
        value += 0.25 * math.sin(4 * math.pi * frequency * index / SAMPLE_RATE)
        samples.append(int(32767 * volume * envelope * value / 1.25))
    return samples


def write_tone(path, kind="notification"):
    samples = []
    volume = VOLUMES.get(kind, 0.35)
    for frequency, seconds in TONES.get(kind, TONES["notification"]):
        samples.extend(_note_samples(frequency, seconds, volume))
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return path


def tone_path(kind="notification"):
    kind = kind if kind in TONES else "notification"
    path = _paths.get(kind)
    if path is None or not os.path.exists(path):
        # El nombre lleva una huella del tono: si cambia, no se reusa un WAV viejo.
        stamp = abs(hash(TONES[kind])) % 100000
        path = os.path.join(tempfile.gettempdir(), f"blinky_{kind}_{stamp}.wav")
        write_tone(path, kind)
        _paths[kind] = path
    return path


def play_alert_sound(kind="notification", widget=None):
    """Reproduce el aviso sin bloquear. Devuelve True si sonó algo."""
    if os.name == "nt":
        try:
            import winsound

            winsound.PlaySound(
                tone_path(kind),
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
            return True
        except Exception:
            try:
                import winsound

                winsound.MessageBeep(winsound.MB_ICONASTERISK)
                return True
            except Exception:
                pass
    if widget is not None:
        try:
            widget.bell()
            return True
        except Exception:
            pass
    return False
