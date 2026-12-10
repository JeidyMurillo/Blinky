"""Pausa guiada de 20 segundos (botón "Iniciar pausa de 20 s").

Muestra la instrucción de la regla 20-20-20 y suena al terminar. Cuando la
cámara está activa, la cuenta solo avanza mientras el rostro NO está frente a
la cámara: si el usuario sigue mirando la pantalla la pausa no se da por
completada (el detector de pausas del pipeline usa el mismo criterio para
registrarla). Sin cámara real no se puede verificar y se usa un temporizador.
"""

import math

import customtkinter as ctk

from fatiga_visual.ui.theme import (
    AMBER_TEXT,
    CARD,
    GREEN,
    GREEN_TEXT,
    MUTED,
    PURPLE,
    PURPLE_DARK,
    PURPLE_SOFT,
    TEXT_STRONG,
    fnt,
    get_work_area,
    label,
)
from fatiga_visual.ui.widgets.alert_sound import play_alert_sound

WIDTH = 460
_current = {"window": None}


TICK_MS = 250


class GuidedPause:
    INSTRUCTION = "Aparta la vista y mira un punto a 6 metros. Parpadea despacio."
    NOT_AWAY = (
        "Aún te vemos frente a la cámara. Aléjate de la pantalla y mira un punto "
        "a 6 metros: la cuenta solo avanza mientras no estás frente a ella."
    )

    def __init__(self, master, seconds=20, sound=True, state=None):
        self.state = state
        self.seconds = int(seconds)
        self.elapsed = 0.0
        self.done = False
        self.remaining = self.seconds
        self.sound = sound
        self._job = None

        self.window = ctk.CTkToplevel(master)
        self.window.withdraw()
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.configure(fg_color=CARD)

        card = ctk.CTkFrame(self.window, fg_color=CARD, corner_radius=0, border_width=2, border_color=PURPLE)
        card.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=28, pady=24)

        label(inner, "PAUSA 20-20-20", 11, PURPLE, True).pack(anchor="center")
        self.count = label(inner, str(self.remaining), 54, TEXT_STRONG, True)
        self.count.pack(anchor="center", pady=(6, 0))
        self.message = label(
            inner,
            self.INSTRUCTION,
            12,
            MUTED,
            anchor="center",
            justify="center",
            wrap=WIDTH - 80,
        )
        self.message.pack(anchor="center", pady=(4, 14))
        self.progress = ctk.CTkProgressBar(inner, progress_color=PURPLE, fg_color=PURPLE_SOFT, height=8)
        self.progress.pack(fill="x")
        self.progress.set(0)
        self.button = ctk.CTkButton(
            inner,
            text="Cancelar",
            command=self.close,
            height=38,
            width=150,
            corner_radius=9,
            fg_color="#ffffff",
            hover_color="#f2f2f8",
            border_width=1,
            border_color="#e5e8ef",
            text_color="#5a4fd1",
            font=fnt(12, True),
        )
        self.button.pack(anchor="center", pady=(18, 0))

        # Reserva el alto del mensaje más largo para que no se recorte.
        self.message.configure(text=self.NOT_AWAY)
        self.window.update_idletasks()
        height = card.winfo_reqheight()
        self.message.configure(text=self.INSTRUCTION)
        left, top, right, bottom = get_work_area()
        x = left + (right - left - WIDTH) // 2
        y = top + (bottom - top - height) // 2
        self.window.geometry(f"{WIDTH}x{height}+{x}+{y}")
        self.window.deiconify()
        self.window.lift()
        self._job = self.window.after(TICK_MS, self._tick)

    def verified(self):
        """True si la cámara real puede confirmar que el usuario se alejó."""
        state = self.state
        if state is None or not getattr(state, "camera_on", False):
            return False
        status = getattr(state, "vision_status", None)
        if status is None or getattr(status, "backend", "") == "simulated":
            return False
        return True

    def _tick(self):
        self._job = None
        if self.window is None or self.done:
            return
        if self.verified():
            # Solo cuenta el tiempo seguido sin rostro frente a la cámara.
            self.elapsed = self.state.away_seconds()
            if self.elapsed <= 0:
                self.message.configure(
                    text=self.NOT_AWAY,
                    fg=AMBER_TEXT,
                )
            else:
                self.message.configure(text=self.INSTRUCTION, fg=MUTED)
        else:
            self.elapsed += TICK_MS / 1000.0
        self.remaining = max(0, math.ceil(self.seconds - self.elapsed))
        self.progress.set(min(1.0, self.elapsed / max(1, self.seconds)))
        if self.elapsed < self.seconds:
            self.count.configure(text=str(self.remaining))
            self._job = self.window.after(TICK_MS, self._tick)
            return
        self.done = True
        self.count.configure(text="¡Listo!", fg=GREEN_TEXT)
        self.message.configure(text="Pausa completada. Ya puedes continuar trabajando.", fg=MUTED)
        self.progress.configure(progress_color=GREEN)
        self.button.configure(
            text="Continuar", fg_color=PURPLE, hover_color=PURPLE_DARK, text_color="#ffffff", border_width=0
        )
        if self.sound:
            try:
                play_alert_sound("break", widget=self.window)
            except Exception:
                pass

    def close(self):
        if self.window is None:
            return
        window, self.window = self.window, None
        try:
            if self._job is not None:
                window.after_cancel(self._job)
            window.destroy()
        except Exception:
            pass
        if _current.get("pause") is self:
            _current["pause"] = None


def start_guided_pause(master, seconds=20, sound=True, state=None):
    previous = _current.get("pause")
    if previous is not None:
        previous.close()
    pause = GuidedPause(master, seconds=seconds, sound=sound, state=state)
    _current["pause"] = pause
    return pause
