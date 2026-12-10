"""Resumen de la sesión al cerrar Blinky.

Qué va aquí:
- `session_summary(state)`: tiempo frente a la pantalla, parpadeos, ritmo
  medio, pausas y alertas de la sesión, más un consejo según los datos.
- SessionSummaryWindow: ventana centrada con el resumen y dos botones,
  «Cerrar Blinky» y «Seguir trabajando».

Si la sesión duró menos de MIN_SESSION_SECONDS, la app se cierra sin resumen.
"""

import customtkinter as ctk

from fatiga_visual.ui.theme import (
    BORDER,
    CARD,
    GREEN_SOFT,
    GREEN_TEXT,
    MUTED,
    PURPLE,
    PURPLE_DARK,
    PURPLE_SOFT,
    TEXT_STRONG,
    AMBER_SOFT,
    AMBER_TEXT,
    fnt,
    format_clock,
    get_work_area,
    icon_image,
    label,
)

MIN_SESSION_SECONDS = 60


def _setting(state, key, default):
    get = getattr(getattr(state, "settings", None), "get", None)
    try:
        return float(get(key, default)) if get else float(default)
    except (TypeError, ValueError):
        return float(default)


def session_summary(state):
    """Datos del resumen a partir de AppState. No toca la interfaz."""
    seconds = max(0, int(getattr(state, "session_seconds", 0) or 0))
    blinks = max(0, int(getattr(state, "blinks", 0) or 0))
    exposure = getattr(state, "exposure", None)
    breaks = max(0, int(getattr(exposure, "breaks_taken", 0) or 0))
    alerts = max(0, int(getattr(state, "alerts_received", 0) or 0))
    minutes = seconds / 60.0
    rate = round(blinks / minutes, 1) if minutes >= 1 else 0.0

    low_rate = _setting(state, "thresholds.blink_rate_low", 15)
    every = max(1.0, _setting(state, "thresholds.continuous_minutes", 20))
    expected_breaks = int(minutes // every)

    if minutes < 1:
        tip = "Sesión muy corta para sacar conclusiones."
        good = True
    elif rate and rate < low_rate:
        tip = (
            f"Parpadeaste {rate:g} veces por minuto, por debajo de {low_rate:g}. "
            "Mañana intenta parpadear a propósito cuando leas o programes."
        )
        good = False
    elif breaks < expected_breaks:
        tip = (
            f"Tomaste {breaks} de las {expected_breaks} pausas recomendadas. "
            "Mañana intenta no posponer la pausa 20-20-20."
        )
        good = False
    else:
        tip = "Buen trabajo: parpadeo normal y pausas al día. Sigue así."
        good = True

    return {
        "seconds": seconds,
        "time": format_clock(seconds),
        "blinks": blinks,
        "rate": rate,
        "breaks": breaks,
        "expected_breaks": expected_breaks,
        "alerts": alerts,
        "tip": tip,
        "good": good,
    }


def should_show_summary(state):
    return int(getattr(state, "session_seconds", 0) or 0) >= MIN_SESSION_SECONDS


class SessionSummaryWindow:
    WIDTH = 560

    def __init__(self, master, state, on_close_app, on_keep_working=None):
        self.on_close_app = on_close_app
        self.on_keep_working = on_keep_working
        data = session_summary(state)

        self.window = ctk.CTkToplevel(master)
        self.window.withdraw()
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.configure(fg_color=CARD)

        card = ctk.CTkFrame(self.window, fg_color=CARD, corner_radius=0, border_width=2, border_color=PURPLE)
        card.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=28, pady=24)

        head = ctk.CTkFrame(inner, fg_color="transparent")
        head.pack(fill="x")
        tile = ctk.CTkFrame(head, width=48, height=48, fg_color=PURPLE_SOFT, corner_radius=12)
        tile.pack(side="left")
        tile.pack_propagate(False)
        ctk.CTkLabel(
            tile, text="", image=icon_image("chart", 26, PURPLE_DARK, 1.9), fg_color=PURPLE_SOFT
        ).place(relx=0.5, rely=0.5, anchor="center")
        titles = ctk.CTkFrame(head, fg_color="transparent")
        titles.pack(side="left", padx=(14, 0))
        label(titles, "Resumen de tu sesión", 18, TEXT_STRONG, True).pack(anchor="w")
        label(titles, "Así cuidaste tu vista hoy con Blinky.", 11, MUTED).pack(anchor="w", pady=(3, 0))

        grid = ctk.CTkFrame(inner, fg_color="transparent")
        grid.pack(fill="x", pady=(20, 0))
        items = (
            ("clock", "Tiempo frente a la pantalla", data["time"]),
            ("eye", "Parpadeos", f"{data['blinks']}  ({data['rate']:g}/min)"),
            ("pause", "Pausas tomadas", f"{data['breaks']} de {data['expected_breaks']} recomendadas"),
            ("alert", "Alertas recibidas", str(data["alerts"])),
        )
        for index, (icon, title, value) in enumerate(items):
            row = ctk.CTkFrame(grid, fg_color="transparent")
            row.pack(fill="x", pady=(0 if index == 0 else 10, 0))
            box = ctk.CTkFrame(row, width=30, height=30, fg_color="#f4f5f9", corner_radius=8)
            box.pack(side="left")
            box.pack_propagate(False)
            ctk.CTkLabel(box, text="", image=icon_image(icon, 16, "#6b7280", 1.7), fg_color="#f4f5f9").place(
                relx=0.5, rely=0.5, anchor="center"
            )
            label(row, title, 12, MUTED).pack(side="left", padx=(10, 0))
            label(row, value, 13, TEXT_STRONG, True).pack(side="right")

        tip_bg, tip_fg = (GREEN_SOFT, GREEN_TEXT) if data["good"] else (AMBER_SOFT, AMBER_TEXT)
        tip = ctk.CTkFrame(inner, fg_color=tip_bg, corner_radius=10)
        tip.pack(fill="x", pady=(18, 0))
        label(tip, data["tip"], 11, tip_fg, True, bg=tip_bg, wrap=self.WIDTH - 100).pack(
            fill="x", padx=14, pady=11
        )

        buttons = ctk.CTkFrame(inner, fg_color="transparent")
        buttons.pack(fill="x", pady=(18, 0))
        ctk.CTkButton(
            buttons,
            text="Cerrar Blinky",
            command=self._close_app,
            height=40,
            width=170,
            corner_radius=9,
            fg_color=PURPLE,
            hover_color=PURPLE_DARK,
            text_color="#ffffff",
            font=fnt(12, True),
        ).pack(side="right")
        ctk.CTkButton(
            buttons,
            text="Seguir trabajando",
            command=self._keep_working,
            height=40,
            width=170,
            corner_radius=9,
            fg_color="#ffffff",
            hover_color="#f2f2f8",
            border_width=1,
            border_color=BORDER,
            text_color="#5a4fd1",
            font=fnt(12, True),
        ).pack(side="right", padx=(0, 10))

        self.window.update_idletasks()
        height = card.winfo_reqheight()
        left, top, right, bottom = get_work_area()
        x = left + (right - left - self.WIDTH) // 2
        y = top + (bottom - top - height) // 2
        self.window.geometry(f"{self.WIDTH}x{height}+{x}+{y}")
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()

    def close(self):
        if self.window is None:
            return
        window, self.window = self.window, None
        try:
            window.destroy()
        except Exception:
            pass

    def _close_app(self):
        self.close()
        self.on_close_app()

    def _keep_working(self):
        self.close()
        if self.on_keep_working is not None:
            self.on_keep_working()
