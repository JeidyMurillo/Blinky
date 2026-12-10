"""Alertas de escritorio: Blinky avisa aunque esté en segundo plano.

Qué va aquí:
- NotificationToast: ventana pequeña en la esquina inferior derecha, encima
  de las demás apps, con cada advertencia o recomendación nueva.
- BreakReminderWindow: ventana centrada que aparece a los 20 minutos con las
  instrucciones de la pausa y que indica cuándo se puede seguir trabajando.
- DesktopAlerts: decide qué mostrar a partir de AppState; no calcula reglas.

Cada alerta nueva suena (ver alert_sound.py; `alerts.sound` en settings.yaml).
"Recordármelo luego" cierra la ventana de pausa y la vuelve a mostrar tras
`alerts.remind_minutes` si la pausa sigue pendiente.

Las ventanas son "siempre encima" y no dependen de la principal: siguen
apareciendo con Blinky minimizada. Las funciones puras (`new_recommendations`
y `break_phase`) concentran la lógica para poder probarla sin Tk.
"""

import traceback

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
from fatiga_visual.core.models import Recommendation
from fatiga_visual.ui.widgets.alert_sound import play_alert_sound

BREAK_ID = "break-20"
FATIGUE_IDS = {"blink-low", "eye-closure", "blink-light"}
AMBIENT_GROUP_ID = "ambient-group"
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
TOAST_TIMEOUT_MS = 12000
AMBIENT_PREFIXES = {"light", "temperature", "humidity"}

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


def break_min_seconds(state):
    settings = getattr(state, "settings", None)
    get = getattr(settings, "get", None)
    try:
        return int(float(get("exposure.break_min_seconds", 20))) if get else 20
    except (TypeError, ValueError):
        return 20


def incomplete_break_text(state):
    """Mensaje cuando el usuario volvió antes de cumplir la pausa mínima."""
    event = getattr(state, "last_incomplete_break", None)
    if event is None:
        return None
    away = int(round(float(getattr(event, "duration_seconds", 0) or 0)))
    needed = break_min_seconds(state)
    return (
        f"Aún no completas la pausa: estuviste {away} s lejos de la pantalla y se "
        f"necesitan al menos {needed} s. Vuelve a apartar la vista y mira a lo lejos."
    )


def sound_for(recommendation):
    """Tono según el tipo de alerta: fatiga (urgente), ambiente o general."""
    rec_id = getattr(recommendation, "id", "") or ""
    if rec_id == BREAK_ID:
        return "break"
    if rec_id in FATIGUE_IDS:
        return "fatigue"
    if rec_id.split("-")[0] in AMBIENT_PREFIXES:
        return "ambient"
    return "notification"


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

    def __init__(
        self,
        master,
        recommendation,
        on_open=None,
        on_closed=None,
        timeout_ms=12000,
        on_snooze=None,
        snooze_minutes=10,
        action=None,
        recommendation_ids=None,
    ):
        """`action` = (texto, función) para el botón principal de la alerta."""
        self.recommendation_ids = list(recommendation_ids or [recommendation.id])
        self.kind = "ambient" if recommendation.id == AMBIENT_GROUP_ID or sound_for(recommendation) == "ambient" else ""
        self.on_open = on_open
        self.on_closed = on_closed
        self.on_snooze = on_snooze
        self.recommendation_id = recommendation.id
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
        buttons = ctk.CTkFrame(body, fg_color="transparent")
        if action is not None or on_snooze is not None:
            buttons.pack(anchor="w", pady=(8, 0))
        if action is not None:
            text, callback = action

            def run_action():
                self.close()
                callback()

            ctk.CTkButton(
                buttons,
                text=text,
                command=run_action,
                height=28,
                width=150,
                corner_radius=7,
                fg_color=PURPLE,
                hover_color=PURPLE_DARK,
                text_color="#ffffff",
                font=fnt(10, True),
            ).pack(side="left", padx=(0, 8))
        if on_snooze is not None:
            ctk.CTkButton(
                buttons,
                text=f"Posponer {snooze_minutes} min",
                command=self._snooze,
                height=28,
                width=130,
                corner_radius=7,
                fg_color="#ffffff",
                hover_color="#f2f2f8",
                border_width=1,
                border_color=BORDER,
                text_color="#5a4fd1",
                font=fnt(10, True),
            ).pack(side="left")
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
        # Aplicar la posición antes de mover la siguiente: si no, al apilar
        # varias notificaciones Tk podía dejarlas todas en la misma esquina.
        self.window.update_idletasks()
        self.window.deiconify()
        self.window.lift()

    def _open(self, _event=None):
        if self.on_open is not None:
            self.on_open()
        self.close()

    def _snooze(self):
        if self.on_snooze is not None:
            for recommendation_id in self.recommendation_ids:
                self.on_snooze(recommendation_id)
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

    def __init__(self, master, state, on_close=None, on_open_app=None, on_remind_later=None):
        self.state = state
        self.on_close = on_close
        self.on_open_app = on_open_app
        self.on_remind_later = on_remind_later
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
        self.status_label.pack(fill="x", padx=14, pady=(11, 11))
        # Avance hacia los 20 s sin rostro (solo visible mientras te alejas).
        self.away_bar = ctk.CTkProgressBar(
            self.status, height=8, progress_color="#3c72b8", fg_color="#d6e6fa"
        )
        self.away_bar.set(0)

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
        phase_key = None
        incomplete = incomplete_break_text(self.state) if phase == PHASE_PENDING else None
        away_fn = getattr(self.state, "away_seconds", None)
        away = away_fn() if (phase == PHASE_PENDING and away_fn is not None) else 0.0
        needed = break_min_seconds(self.state)
        if phase == PHASE_PENDING and away >= 1:
            self.subtitle.configure(text="Pausa en curso. Sigue mirando a lo lejos.")
            shown = min(int(away), needed)
            text = f"Llevas {shown} de {needed} s lejos de la pantalla. No vuelvas todavía."
            colors = ("#eaf3ff", "#3c72b8")
            button = "Recordármelo luego"
            phase_key = "away"
            incomplete = None
        elif incomplete:
            self.subtitle.configure(text=f"Llevas {minutes} minutos seguidos frente a la pantalla.")
            text = incomplete
            colors = ("#fdeceb", "#b0473a")
            button = "Recordármelo luego"
            phase_key = "incomplete"
        elif phase == PHASE_PENDING:
            self.subtitle.configure(text=f"Llevas {minutes} minutos seguidos frente a la pantalla.")
            text = (
                "Esperando tu pausa: aléjate de la cámara al menos "
                f"{break_min_seconds(self.state)} s y Blinky la registrará automáticamente."
            )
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
        if phase_key is None:
            phase_key = phase
        if phase_key != getattr(self, "_phase_key", None):
            self._phase_key = phase_key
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
        if phase_key == "away":
            self.away_bar.set(min(1.0, away / max(1, needed)))
            if not getattr(self, "_bar_shown", False):
                self.away_bar.pack(fill="x", padx=14, pady=(0, 12))
                self._bar_shown = True
        elif getattr(self, "_bar_shown", False):
            self.away_bar.pack_forget()
            self._bar_shown = False

    def _primary(self):
        remind = self.phase == PHASE_PENDING and self.on_remind_later is not None
        self.close()
        if remind:
            self.on_remind_later()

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
        self._remind_job = None
        self._last_incomplete = getattr(state, "last_incomplete_break", None)
        self._deferred = []

    # Se leen en cada uso: la pestaña Ajustes los cambia sin reiniciar.
    def _setting(self, key, default):
        get = getattr(getattr(self.state, "settings", None), "get", None)
        return get(key, default) if get else default

    @property
    def sound_enabled(self):
        return bool(self._setting("alerts.sound", True))

    @property
    def remind_ms(self):
        try:
            remind = float(self._setting("alerts.remind_minutes", 5))
        except (TypeError, ValueError):
            remind = 5.0
        return max(0, int(remind * 60 * 1000))

    def _play_sound(self, kind):
        if not self.sound_enabled:
            return
        try:
            play_alert_sound(kind, widget=self.master)
        except Exception:
            traceback.print_exc()

    def on_state(self, topic):
        if topic == "recommendations":
            self._sync_recommendations()
        elif topic == "unsnoozed":
            self._notify_unsnoozed()
        elif topic in ("tick", "break", "presence", "vision") and self.break_window is not None and not self._creating_break:
            self.break_window.refresh()
        if topic == "break":
            self._check_incomplete_break()
            self._flush_deferred()

    def _check_incomplete_break(self):
        """Pausa interrumpida antes del mínimo: se avisa que aún no cuenta."""
        event = getattr(self.state, "last_incomplete_break", None)
        if event is None or event is self._last_incomplete:
            return
        self._last_incomplete = event
        pending = any(item.id == BREAK_ID for item in self.state.recommendations)
        if not pending or break_phase(self.state) != PHASE_PENDING:
            return
        if self.break_window is None:
            self.show_break_window()
        else:
            self.break_window.window.lift()
            self._play_sound("notification")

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
                    is_snoozed = getattr(self.state, "is_snoozed", None)
                    if is_snoozed is not None and is_snoozed(recommendation.id):
                        continue
                    # Un fallo en una alerta no debe impedir mostrar las demás.
                    try:
                        if recommendation.id == BREAK_ID:
                            self.show_break_window()
                        else:
                            self.notify(recommendation)
                    except Exception:
                        traceback.print_exc()
                if not self._sync_again:
                    break
        finally:
            self._syncing = False

    def _notify_unsnoozed(self):
        """Una alerta pospuesta que sigue activa vuelve a notificarse."""
        take = getattr(self.state, "take_unsnoozed", None)
        if take is None:
            return
        for recommendation in take():
            try:
                if recommendation.id == BREAK_ID:
                    self.show_break_window()
                else:
                    self.notify(recommendation)
            except Exception:
                traceback.print_exc()

    def _snooze(self, recommendation_id):
        snooze = getattr(self.state, "snooze_recommendation", None)
        if snooze is not None:
            snooze(recommendation_id)

    def _action_for(self, recommendation):
        """Botón principal de la notificación según el tipo de alerta."""
        settings = getattr(self.state, "settings", None)
        if recommendation.id == AMBIENT_GROUP_ID:
            if self.on_open_app is None:
                return None
            return ("Ver ajustes", self.on_open_app)
        kind = sound_for(recommendation)
        if kind == "fatigue":
            def start_pause():
                from fatiga_visual.ui.widgets.guided_pause import start_guided_pause

                start_guided_pause(self.master, break_min_seconds(self.state), sound=self.sound_enabled, state=self.state)

            return ("Iniciar pausa de 20 s", start_pause)

        from fatiga_visual.decision.details import recommendation_detail

        if recommendation_detail(recommendation.id, settings) is None:
            return None

        def open_detail():
            from fatiga_visual.ui.widgets.recommendation_detail import show_recommendation_detail

            show_recommendation_detail(self.master, recommendation.id, settings)

        return ("Ver cómo corregirlo" if kind == "ambient" else "Ver detalle", open_detail)

    def _group_ambient(self, recommendation):
        """Varias alertas de entorno a la vez se muestran en una sola notificación."""
        open_ambient = [toast for toast in self.toasts if toast.kind == "ambient" and toast.window is not None]
        if not open_ambient:
            return recommendation, [recommendation.id]
        active = {item.id: item for item in self.state.recommendations}
        ids = []
        for toast in open_ambient:
            ids.extend(rec_id for rec_id in toast.recommendation_ids if rec_id in active)
            toast.on_closed = None
            toast.close()
            if toast in self.toasts:
                self.toasts.remove(toast)
        ids = [rec_id for rec_id in dict.fromkeys(ids) if rec_id != recommendation.id] + [recommendation.id]
        items = [active.get(rec_id, recommendation if rec_id == recommendation.id else None) for rec_id in ids]
        items = [item for item in items if item is not None]
        if len(items) < 2:
            return recommendation, [recommendation.id]
        severity = min((item.severity for item in items), key=lambda value: SEVERITY_ORDER.get(value, 3))
        grouped = Recommendation(
            id=AMBIENT_GROUP_ID,
            title=f"Ajusta tu entorno ({len(items)} avisos)",
            message="\n".join(f"• {item.title}" for item in items),
            severity=severity,
        )
        return grouped, ids

    def notify(self, recommendation):
        # Durante una pausa el usuario no está: los avisos que no son de
        # fatiga esperan a que vuelva, para no acumular ventanas.
        if getattr(self.state, "break_active", False) and sound_for(recommendation) != "fatigue":
            if all(item.id != recommendation.id for item in self._deferred):
                self._deferred.append(recommendation)
            return
        ids = [recommendation.id]
        if sound_for(recommendation) == "ambient":
            recommendation, ids = self._group_ambient(recommendation)
        while len(self.toasts) >= self.MAX_TOASTS:
            self.toasts[0].close()
        can_snooze = hasattr(self.state, "snooze_recommendation")
        # Las alertas de fatiga (prioridad alta) se quedan hasta que el usuario las atienda.
        timeout = 0 if recommendation.severity == "high" else TOAST_TIMEOUT_MS
        toast = NotificationToast(
            self.master,
            recommendation,
            on_open=self.on_open_app,
            on_closed=self._toast_closed,
            on_snooze=self._snooze if can_snooze else None,
            snooze_minutes=getattr(self.state, "snooze_minutes", 10),
            action=self._action_for(recommendation),
            recommendation_ids=ids,
            timeout_ms=timeout,
        )
        self.toasts.append(toast)
        self._layout_toasts()
        self._play_sound("ambient" if recommendation.id == AMBIENT_GROUP_ID else sound_for(recommendation))

    def _flush_deferred(self):
        """Al volver de la pausa se muestran los avisos que siguen activos."""
        if getattr(self.state, "break_active", False) or not self._deferred:
            return
        pending, self._deferred = self._deferred, []
        active = {item.id: item for item in self.state.recommendations}
        is_snoozed = getattr(self.state, "is_snoozed", lambda _id: False)
        for recommendation in pending:
            current = active.get(recommendation.id)
            if current is None or is_snoozed(current.id):
                continue
            try:
                self.notify(current)
            except Exception:
                traceback.print_exc()

    def show_break_window(self):
        self._cancel_remind()
        if self._creating_break:
            return
        if self.break_window is not None:
            self.break_window.refresh()
            self.break_window.window.lift()
            return
        self._creating_break = True
        try:
            self.break_window = BreakReminderWindow(
                self.master,
                self.state,
                on_close=self._break_closed,
                on_open_app=self.on_open_app,
                on_remind_later=self._remind_later,
            )
        finally:
            self._creating_break = False
        self._play_sound("break")

    def _remind_later(self):
        """"Recordármelo luego": vuelve a avisar si la pausa sigue pendiente."""
        self._cancel_remind()
        if not self.remind_ms:
            return
        try:
            self._remind_job = self.master.after(self.remind_ms, self._remind_now)
        except Exception:
            self._remind_job = None

    def _remind_now(self):
        self._remind_job = None
        if self.break_window is None and break_phase(self.state) == PHASE_PENDING:
            self.show_break_window()

    def _cancel_remind(self):
        if self._remind_job is not None:
            try:
                self.master.after_cancel(self._remind_job)
            except Exception:
                pass
            self._remind_job = None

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
        self._cancel_remind()
        for toast in list(self.toasts):
            toast.close()
        if self.break_window is not None:
            self.break_window.close()
