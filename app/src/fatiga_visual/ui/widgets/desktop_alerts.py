"""Alertas de escritorio: Blinky avisa aunque esté en segundo plano.

Qué va aquí:
- NotificationToast: ventana pequeña en la esquina inferior derecha, encima
  de las demás apps, con cada advertencia o recomendación nueva.
- BreakReminderWindow: ventana centrada que aparece a los 20 minutos con las
  instrucciones de la pausa y que indica cuándo se puede seguir trabajando.
- DesktopAlerts: decide qué mostrar a partir de AppState; no calcula reglas.

Las ventanas son "siempre encima" y no dependen de la principal: siguen
apareciendo con Blinky minimizada. Las funciones puras (`new_recommendations`
y `break_phase`) concentran la lógica para poder probarla sin Tk.
"""

import customtkinter as ctk

from fatiga_visual.ui.theme import (
    BORDER,
    CARD,
    GREEN,
    GREEN_SOFT,
    GREEN_TEXT,
    MUTED,
    PURPLE,
    PURPLE_DARK,
    PURPLE_SOFT,
    TEXT_STRONG,
    fnt,
    format_clock,
    get_work_area,
    icon_image,
    label,
)

BREAK_ID = "break-20"

SEVERITY_COLORS = {
    "high": ("#d9604a", "#fdeceb"),
    "medium": ("#e7a83d", "#fff5df"),
    "low": ("#4786d4", "#eaf3ff"),
}

BREAK_STEPS = (
    ("Aparta la vista de la pantalla", "Levántate o gira la silla; Blinky detecta que te alejaste."),
    ("Mira a 6 metros durante 20 segundos", "Enfoca un objeto lejano, por ejemplo por la ventana."),
    ("Parpadea despacio", "Cierra los ojos unos segundos y respira profundo."),
    ("Vuelve cuando estés listo", "Al detectarte de nuevo, el contador se reinicia y puedes continuar."),
)

PHASE_PENDING = "pending"
PHASE_ACTIVE = "active"
PHASE_DONE = "done"


def new_recommendations(known_ids, recommendations):
    """Recomendaciones cuyo id no estaba activo en la revisión anterior."""
    return [item for item in recommendations if item.id not in known_ids]


def break_phase(state):
    """Fase de la pausa: pendiente, en curso o completada."""
    if getattr(state, "break_active", False):
        return PHASE_ACTIVE
    if state.continuous_seconds < state.break_after_seconds:
        return PHASE_DONE
    return PHASE_PENDING


def _topmost_window(master):
    window = ctk.CTkToplevel(master)
    window.withdraw()
    window.overrideredirect(True)
    window.attributes("-topmost", True)
    window.configure(fg_color=CARD)
    return window


class NotificationToast:
    """Notificación en la esquina inferior derecha que se cierra sola."""

    WIDTH = 460
    MARGIN = 18
    GAP = 12

    def __init__(self, master, recommendation, on_open=None, on_closed=None, timeout_ms=12000):
        self.on_open = on_open
        self.on_closed = on_closed
        self.window = _topmost_window(master)
        self._job = None

        accent, soft = SEVERITY_COLORS.get(recommendation.severity, SEVERITY_COLORS["low"])
        card = ctk.CTkFrame(
            self.window, fg_color=CARD, corner_radius=0, border_width=1, border_color=BORDER
        )
        card.pack(fill="both", expand=True)
        ctk.CTkFrame(card, width=6, height=1, fg_color=accent, corner_radius=0).pack(side="left", fill="y")

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True, padx=(14, 8), pady=12)

        head = ctk.CTkFrame(body, fg_color="transparent")
        head.pack(fill="x")
        tile = ctk.CTkFrame(head, width=26, height=26, fg_color=PURPLE, corner_radius=7)
        tile.pack(side="left")
        tile.pack_propagate(False)
        ctk.CTkLabel(
            tile, text="", image=icon_image("eye", 17, "#ffffff", 1.8), fg_color=PURPLE
        ).place(relx=0.5, rely=0.5, anchor="center")
        label(head, "Blinky", 11, MUTED, True).pack(side="left", padx=(8, 0))
        pill = ctk.CTkLabel(
            head,
            text={"high": "Advertencia", "medium": "Atención"}.get(recommendation.severity, "Sugerencia"),
            font=fnt(9, True),
            text_color=accent,
            fg_color=soft,
            corner_radius=8,
            height=20,
        )
        pill.pack(side="left", padx=(8, 0))
        ctk.CTkButton(
            head,
            text="",
            image=icon_image("close", 14, "#8b93a2", 1.8),
            command=self.close,
            width=26,
            height=26,
            corner_radius=13,
            fg_color="transparent",
            hover_color="#f0f2f6",
        ).pack(side="right")

        label(body, recommendation.title, 13, TEXT_STRONG, True).pack(anchor="w", pady=(8, 0))
        label(body, recommendation.message, 11, MUTED, wrap=self.WIDTH - 60).pack(
            anchor="w", pady=(3, 0)
        )
        for widget in (body, card):
            widget.bind("<Button-1>", self._open)

        self.window.update_idletasks()
        self.height = card.winfo_reqheight()
        if timeout_ms:
            self._job = self.window.after(timeout_ms, self.close)

    def place(self, offset):
        """Coloca la notificación `offset` píxeles por encima de la esquina."""
        left, top, right, bottom = get_work_area()
        x = right - self.WIDTH - self.MARGIN
        y = bottom - self.height - self.MARGIN - offset
        self.window.geometry(f"{self.WIDTH}x{self.height}+{x}+{max(top, y)}")
        self.window.deiconify()
        self.window.lift()

    def _open(self, _event=None):
        if self.on_open is not None:
            self.on_open()
        self.close()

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
        if self.on_closed is not None:
            self.on_closed(self)


class BreakReminderWindow:
    """Ventana de pausa a los 20 minutos con instrucciones para continuar."""

    WIDTH = 620

    def __init__(self, master, state, on_close=None, on_open_app=None):
        self.state = state
        self.on_close = on_close
        self.on_open_app = on_open_app
        self.window = _topmost_window(master)
        self.phase = None

        card = ctk.CTkFrame(
            self.window, fg_color=CARD, corner_radius=0, border_width=2, border_color=PURPLE
        )
        card.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=28, pady=24)

        head = ctk.CTkFrame(inner, fg_color="transparent")
        head.pack(fill="x")
        tile = ctk.CTkFrame(head, width=52, height=52, fg_color=PURPLE_SOFT, corner_radius=12)
        tile.pack(side="left")
        tile.pack_propagate(False)
        ctk.CTkLabel(
            tile, text="", image=icon_image("clock", 28, PURPLE_DARK, 1.9), fg_color=PURPLE_SOFT
        ).place(relx=0.5, rely=0.5, anchor="center")
        titles = ctk.CTkFrame(head, fg_color="transparent")
        titles.pack(side="left", padx=(14, 0))
        label(titles, "Es momento de hacer una pausa", 18, TEXT_STRONG, True).pack(anchor="w")
        self.subtitle = label(titles, "", 11, MUTED)
        self.subtitle.pack(anchor="w", pady=(3, 0))

        label(inner, "Regla 20-20-20 · sigue estos pasos antes de continuar:", 12, TEXT_STRONG, True).pack(
            anchor="w", pady=(20, 8)
        )
        for index, (title, detail) in enumerate(BREAK_STEPS, start=1):
            row = ctk.CTkFrame(inner, fg_color="transparent")
            row.pack(fill="x", pady=(0, 10))
            badge = ctk.CTkFrame(row, width=30, height=30, fg_color=PURPLE_SOFT, corner_radius=8)
            badge.pack(side="left", anchor="n")
            badge.pack_propagate(False)
            ctk.CTkLabel(
                badge, text=str(index), font=fnt(12, True), text_color=PURPLE_DARK, fg_color=PURPLE_SOFT
            ).place(relx=0.5, rely=0.5, anchor="center")
            text = ctk.CTkFrame(row, fg_color="transparent")
            text.pack(side="left", padx=(12, 0), fill="x", expand=True)
            label(text, title, 12, TEXT_STRONG, True).pack(anchor="w")
            label(text, detail, 10, MUTED, wrap=self.WIDTH - 140).pack(anchor="w", pady=(1, 0))

        self.status = ctk.CTkFrame(inner, fg_color="#fff5df", corner_radius=10)
        self.status.pack(fill="x", pady=(8, 0))
        self.status_label = label(
            self.status, "", 11, "#9c6d21", True, bg="#fff5df", wrap=self.WIDTH - 100
        )
        self.status_label.pack(fill="x", padx=14, pady=11)

        buttons = ctk.CTkFrame(inner, fg_color="transparent")
        buttons.pack(fill="x", pady=(18, 0))
        self.primary = ctk.CTkButton(
            buttons,
            text="",
            command=self._primary,
            height=40,
            width=210,
            corner_radius=9,
            fg_color=PURPLE,
            hover_color=PURPLE_DARK,
            text_color="#ffffff",
            font=fnt(12, True),
        )
        self.primary.pack(side="right")
        self.secondary = ctk.CTkButton(
            buttons,
            text="Abrir Blinky",
            command=self._open_app,
            height=40,
            width=150,
            corner_radius=9,
            fg_color="#ffffff",
            hover_color="#f2f2f8",
            border_width=1,
            border_color=BORDER,
            text_color="#5a4fd1",
            font=fnt(12, True),
        )
        self.secondary.pack(side="right", padx=(0, 10))

        self.refresh()
        self.window.update_idletasks()
        height = card.winfo_reqheight()
        left, top, right, bottom = get_work_area()
        x = left + (right - left - self.WIDTH) // 2
        y = top + (bottom - top - height) // 2
        self.window.geometry(f"{self.WIDTH}x{height}+{x}+{y}")
        self.window.deiconify()
        self.window.lift()
        self.window.focus_force()

    def refresh(self):
        if self.window is None:
            return
        phase = break_phase(self.state)
        minutes = self.state.continuous_seconds // 60
        if phase == PHASE_PENDING:
            self.subtitle.configure(text=f"Llevas {minutes} minutos seguidos frente a la pantalla.")
            text = "Esperando tu pausa: aléjate de la cámara y Blinky la registrará automáticamente."
            colors = ("#fff5df", "#9c6d21")
            button = "Recordármelo luego"
        elif phase == PHASE_ACTIVE:
            started = getattr(self.state.active_break, "started_at", None)
            self.subtitle.configure(text="Pausa detectada. Descansa la vista.")
            text = "Pausa en curso" + (f" desde las {started:%H:%M:%S}" if started else "") + ". Vuelve cuando termines los pasos."
            colors = ("#eaf3ff", "#3c72b8")
            button = "Ocultar"
        else:
            self.subtitle.configure(text="Tu contador de tiempo continuo se reinició.")
            text = (
                "¡Pausa completada! Ya puedes continuar trabajando. "
                f"Próxima pausa en {format_clock(max(0, self.state.break_after_seconds - self.state.continuous_seconds))}."
            )
            colors = (GREEN_SOFT, GREEN_TEXT)
            button = "Continuar trabajando"
        if phase != self.phase:
            self.phase = phase
            self.status.configure(fg_color=colors[0])
            self.status_label.configure(bg=colors[0], fg=colors[1])
            self.primary.configure(
                text=button, fg_color=GREEN if phase == PHASE_DONE else PURPLE,
                hover_color=GREEN_TEXT if phase == PHASE_DONE else PURPLE_DARK,
            )
            if phase == PHASE_DONE:
                # El usuario vuelve a la pantalla: que la ventana se vea.
                self.window.lift()
        self.status_label.configure(text=text)

    def _primary(self):
        self.close()

    def _open_app(self):
        if self.on_open_app is not None:
            self.on_open_app()

    def close(self):
        if self.window is None:
            return
        window, self.window = self.window, None
        try:
            window.destroy()
        except Exception:
            pass
        if self.on_close is not None:
            self.on_close()


class DesktopAlerts:
    """Muestra notificaciones y la ventana de pausa a partir de AppState."""

    MAX_TOASTS = 3

    def __init__(self, master, state, on_open_app=None):
        self.master = master
        self.state = state
        self.on_open_app = on_open_app
        # Lo que ya estaba activo al abrir la app no se notifica de nuevo.
        self.known_ids = {item.id for item in state.recommendations}
        self.toasts = []
        self.break_window = None
        self._syncing = False
        self._sync_again = False
        self._creating_break = False

    def on_state(self, topic):
        if topic == "recommendations":
            self._sync_recommendations()
        elif topic in ("tick", "break", "presence") and self.break_window is not None and not self._creating_break:
            self.break_window.refresh()

    def _sync_recommendations(self):
        # Crear una ventana CTkToplevel ejecuta update() y puede volver a
        # entrar aquí: se pospone para no duplicar notificaciones.
        if self._syncing:
            self._sync_again = True
            return
        self._syncing = True
        try:
            while True:
                self._sync_again = False
                current = list(self.state.recommendations)
                fresh = new_recommendations(self.known_ids, current)
                self.known_ids = {item.id for item in current}
                for recommendation in fresh:
                    if recommendation.id == BREAK_ID:
                        self.show_break_window()
                    else:
                        self.notify(recommendation)
                if not self._sync_again:
                    break
        finally:
            self._syncing = False

    def notify(self, recommendation):
        while len(self.toasts) >= self.MAX_TOASTS:
            self.toasts[0].close()
        toast = NotificationToast(
            self.master, recommendation, on_open=self.on_open_app, on_closed=self._toast_closed
        )
        self.toasts.append(toast)
        self._layout_toasts()

    def show_break_window(self):
        if self._creating_break:
            return
        if self.break_window is not None:
            self.break_window.refresh()
            self.break_window.window.lift()
            return
        self._creating_break = True
        try:
            self.break_window = BreakReminderWindow(
                self.master, self.state, on_close=self._break_closed, on_open_app=self.on_open_app
            )
        finally:
            self._creating_break = False

    def _toast_closed(self, toast):
        if toast in self.toasts:
            self.toasts.remove(toast)
            self._layout_toasts()

    def _break_closed(self):
        self.break_window = None

    def _layout_toasts(self):
        offset = 0
        for toast in reversed(self.toasts):
            if toast.window is None:
                continue
            toast.place(offset)
            offset += toast.height + NotificationToast.GAP

    def close(self):
        for toast in list(self.toasts):
            toast.close()
        if self.break_window is not None:
            self.break_window.close()
