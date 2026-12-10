"""Pausa guiada de 20 segundos (botón "Iniciar pausa de 20 s").

Muestra una cuenta regresiva con la instrucción de la regla 20-20-20 y suena
al terminar. Si el usuario se aleja de la cámara durante la pausa, el
detector de pausas del pipeline la registra como pausa válida.
"""

import customtkinter as ctk

from fatiga_visual.ui.theme import (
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


class GuidedPause:
    def __init__(self, master, seconds=20, sound=True):
        self.seconds = int(seconds)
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
            "Aparta la vista y mira un punto a 6 metros. Parpadea despacio.",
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

        self.window.update_idletasks()
        height = card.winfo_reqheight()
        left, top, right, bottom = get_work_area()
        x = left + (right - left - WIDTH) // 2
        y = top + (bottom - top - height) // 2
        self.window.geometry(f"{WIDTH}x{height}+{x}+{y}")
        self.window.deiconify()
        self.window.lift()
        self._job = self.window.after(1000, self._tick)

    def _tick(self):
        self._job = None
        if self.window is None:
            return
        self.remaining -= 1
        self.progress.set((self.seconds - self.remaining) / max(1, self.seconds))
        if self.remaining > 0:
            self.count.configure(text=str(self.remaining))
            self._job = self.window.after(1000, self._tick)
            return
        self.count.configure(text="¡Listo!", fg=GREEN_TEXT)
        self.message.configure(text="Pausa completada. Ya puedes continuar trabajando.")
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


def start_guided_pause(master, seconds=20, sound=True):
    previous = _current.get("pause")
    if previous is not None:
        previous.close()
    pause = GuidedPause(master, seconds=seconds, sound=sound)
    _current["pause"] = pause
    return pause
