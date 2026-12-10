"""Interfaz 3: Recomendaciones.

Qué va aquí:
- "Para ahora": la recomendación más prioritaria, con acción directa
  (pausa guiada de 20 s o ver cómo corregirlo), detalle y descartar.
- "Ajustes del entorno": luz, temperatura y humedad con su lectura actual y
  lo que conviene hacer (o "En rango" si todo está bien).
- "Otras recomendaciones": el resto de avisos activos, si los hay.
- "Hábitos y ejercicios": rutina 20-20-20 y consejos desplegables.

Al hacer clic en una recomendación se abre su detalle (decision/details.py).
"""

import customtkinter as ctk

from fatiga_visual.decision.details import (
    EYE_TIPS,
    ambient_ranges,
    recommendation_detail,
    short_action,
)
from fatiga_visual.ui.theme import (
    BG,
    BORDER,
    CARD,
    MUTED,
    PAD,
    PURPLE,
    PURPLE_DARK,
    PURPLE_SOFT,
    TEXT,
    TEXT_STRONG,
    bind_tree,
    card_frame,
    fnt,
    icon_image,
    label,
)
from fatiga_visual.ui.widgets.guided_pause import start_guided_pause
from fatiga_visual.ui.widgets.recommendation_detail import show_recommendation_detail

# fondo, borde, acento, texto de la etiqueta, fondo de la etiqueta
SEVERITY_STYLE = {
    "high": ("#fff3ef", "#f3d8d1", "#b5473a", "Prioridad alta", "#fbe1da"),
    "medium": ("#fff9ec", "#f3e6c9", "#9c6d21", "Prioridad media", "#fdefd2"),
    "low": ("#eef8f3", "#d4ecdf", "#27845e", "Sugerencia", "#dcf1e6"),
}
OK_STYLE = ("#eef8f3", "#d4ecdf", "#27845e", "En rango", "#dcf1e6")
NO_DATA_STYLE = ("#f6f7fa", "#e5e8ef", "#8b93a2", "Sin datos", "#eceef3")

AMBIENT_METRICS = (
    # clave, icono, color icono, fondo icono, título si está bien, atributo, formato
    ("light", "sun", "#cb9821", "#fff7d9", "Iluminación adecuada", "lux", "{:.0f} lux"),
    ("temperature", "thermo", "#d0603f", "#fdece6", "Temperatura confortable", "temperature_c", "{:.1f} °C"),
    ("humidity", "droplet", "#4786d4", "#e9f3ff", "Humedad adecuada", "humidity", "{:.0f} %"),
)
AMBIENT_PREFIXES = {metric[0] for metric in AMBIENT_METRICS}
PAUSE_IDS = {"break-20", "blink-low", "eye-closure", "blink-light"}
HABITS = (("break-20", "Rutina 20-20-20", "Alivio rápido para tus ojos"),) + tuple(
    (tip_id, title, summary) for tip_id, title, summary in EYE_TIPS
)


def _family(rec_id):
    return (rec_id or "").split("-")[0]


def split_message(message):
    """Primera frase (contexto) y el resto (qué hacer) para el bloque principal."""
    text = (message or "").strip()
    head, sep, tail = text.partition(". ")
    if not sep or not tail:
        return text, ""
    return head + ".", tail.strip()


def _pill(parent, text, fg, bg, parent_bg):
    pill = ctk.CTkFrame(parent, fg_color=bg, corner_radius=8, bg_color=parent_bg)
    label(pill, text, 10, fg, True, bg=bg).pack(padx=9, pady=3)
    return pill


class RecommendationsView(ctk.CTkFrame):
    def __init__(self, master, state):
        super().__init__(master, fg_color=BG)
        self.state = state
        self.settings = getattr(state, "settings", None)
        self._hero_signature = None
        self._ambient_signature = None
        self._extra_signature = None
        self._open_habit = None
        self._habit_bodies = {}
        self._ambient_values = {}

        self.page = ctk.CTkScrollableFrame(
            self,
            fg_color=BG,
            scrollbar_button_color="#dfe3ea",
            scrollbar_button_hover_color="#cfd5df",
        )
        self.page.pack(fill="both", expand=True, padx=(max(0, PAD - 6), max(0, PAD - 17)))
        main = ctk.CTkFrame(self.page, fg_color="transparent")
        main.pack(fill="x", expand=True, pady=(22, 36))
        self.main = main

        header = ctk.CTkFrame(main, fg_color="transparent")
        header.pack(fill="x")
        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left")
        label(left, "RECOMENDACIONES", 11, "#6b5ce7", True, bg=BG).pack(anchor="w")
        label(left, "Cuida tu vista", 36, TEXT, True, bg=BG).pack(anchor="w", pady=(5, 0))
        label(left, "Ejercicios y hábitos generados a partir de tu monitoreo.", 14, MUTED, bg=BG).pack(
            anchor="w", pady=(7, 0)
        )
        self.count_pill = ctk.CTkFrame(header, fg_color=PURPLE_SOFT, corner_radius=10)
        self.count_pill.pack(side="right", anchor="s", pady=(0, 4))
        self.count_label = label(self.count_pill, "", 11, "#5a4fd1", True, bg=PURPLE_SOFT)
        self.count_label.pack(padx=12, pady=4)

        self.hero_slot = ctk.CTkFrame(main, fg_color="transparent")
        self.hero_slot.pack(fill="x", pady=(22, 0))

        # Ajustes del entorno
        self.ambient_card = card_frame(main)
        self.ambient_card.pack(fill="x", pady=(20, 0))
        top = ctk.CTkFrame(self.ambient_card, fg_color="transparent")
        top.pack(fill="x", padx=22, pady=(18, 0))
        titles = ctk.CTkFrame(top, fg_color="transparent")
        titles.pack(side="left")
        label(titles, "Ajustes del entorno", 17, TEXT_STRONG, True).pack(anchor="w")
        label(titles, "Lecturas y sugerencias del sensor ambiental", 11, MUTED).pack(anchor="w", pady=(2, 0))
        self.status_slot = ctk.CTkFrame(top, fg_color="transparent")
        self.status_slot.pack(side="right", anchor="n")
        self.ambient_rows = ctk.CTkFrame(self.ambient_card, fg_color="transparent")
        self.ambient_rows.pack(fill="x", padx=22, pady=(10, 16))

        # Otras recomendaciones (solo si hay)
        self.extra_card = card_frame(main)
        self.extra_rows = None

        # Hábitos y ejercicios
        self.habits_card = card_frame(main)
        self.habits_card.pack(fill="x", pady=(20, 0))
        top = ctk.CTkFrame(self.habits_card, fg_color="transparent")
        top.pack(fill="x", padx=22, pady=(18, 0))
        label(top, "Hábitos y ejercicios", 17, TEXT_STRONG, True).pack(anchor="w")
        label(top, "Consulta la rutina y los consejos cuando los necesites.", 11, MUTED).pack(
            anchor="w", pady=(2, 0)
        )
        habits = ctk.CTkFrame(self.habits_card, fg_color="transparent")
        habits.pack(fill="x", padx=22, pady=(12, 18))
        habits.grid_columnconfigure(0, weight=1, uniform="habits")
        habits.grid_columnconfigure(1, weight=1, uniform="habits")
        for index, (rec_id, title, subtitle) in enumerate(HABITS):
            if index == 0:
                cell = ctk.CTkFrame(habits, fg_color="transparent")
                cell.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
                self._habit(cell, rec_id, title, subtitle, featured=True)
            else:
                row, column = (index + 1) // 2, (index - 1) % 2
                cell = ctk.CTkFrame(habits, fg_color="transparent")
                cell.grid(row=row, column=column, sticky="new", padx=(0, 4) if column == 0 else (4, 0), pady=(0, 8))
                self._habit(cell, rec_id, title, None)

        self.refresh()

    # ------------------------------------------------------------------ util
    def _show_detail(self, rec_id):
        self.after(0, lambda: show_recommendation_detail(self, rec_id, self.settings))

    def _dismiss(self, rec_id):
        self.after(0, lambda: self.state.dismiss_recommendation(rec_id))

    def _snooze(self, rec_id):
        self.after(0, lambda: self.state.snooze_recommendation(rec_id))

    def _snooze_text(self):
        return f"Posponer {getattr(self.state, 'snooze_minutes', 10)} min"

    def _start_pause(self):
        sound = True
        get = getattr(self.settings, "get", None)
        if get:
            sound = bool(get("alerts.sound", True))
        self.after(0, lambda: start_guided_pause(self, 20, sound=sound, state=self.state))

    def _link(self, parent, text, command, bg, color="#5a4fd1"):
        widget = label(parent, text, 10, color, True, bg=bg)
        widget.configure(cursor="hand2")
        widget.bind("<Button-1>", lambda _event: command())
        return widget

    # ------------------------------------------------------------------ hero
    def _build_hero(self, recommendation):
        for child in self.hero_slot.winfo_children():
            child.destroy()
        if recommendation is None:
            bg, border, accent, tag, tag_bg = OK_STYLE
            icon = "check"
            title = "Estás al día"
            context = "No hay alertas activas en este momento."
            action = "Sigue con tus pausas cada 20 minutos para mantener la vista descansada."
            pill_text = "Sin alertas"
        else:
            bg, border, accent, tag, tag_bg = SEVERITY_STYLE.get(recommendation.severity, SEVERITY_STYLE["low"])
            icon = "alert" if recommendation.severity == "high" else "eye"
            title = recommendation.title
            context, action = split_message(recommendation.message)
            pill_text = tag

        hero = ctk.CTkFrame(self.hero_slot, fg_color=bg, corner_radius=14, border_width=1, border_color=border)
        hero.pack(fill="x")
        body = ctk.CTkFrame(hero, fg_color="transparent")
        body.pack(fill="x", padx=24, pady=22)

        tile = ctk.CTkFrame(body, width=44, height=44, fg_color="#ffffff", corner_radius=10)
        tile.pack(side="left", anchor="n", padx=(0, 16))
        tile.pack_propagate(False)
        ctk.CTkLabel(tile, text="", image=icon_image(icon, 22, accent, 1.9), fg_color="#ffffff").place(
            relx=0.5, rely=0.5, anchor="center"
        )

        side = ctk.CTkFrame(body, fg_color="transparent")
        side.pack(side="right", anchor="n", padx=(16, 0))
        is_pause = recommendation is None or recommendation.id in PAUSE_IDS
        if is_pause:
            button_text = "Iniciar pausa de 20 s"
            command = self._start_pause
        else:
            button_text = "Ver cómo corregirlo"
            command = lambda rec_id=recommendation.id: self._show_detail(rec_id)
        ctk.CTkButton(
            side,
            text=button_text,
            image=icon_image("play", 14, "#ffffff", 2.0) if is_pause else None,
            compound="left",
            command=command,
            height=44,
            width=210,
            corner_radius=9,
            fg_color=PURPLE,
            hover_color=PURPLE_DARK,
            text_color="#ffffff",
            font=fnt(12, True),
        ).pack(anchor="e")
        # Un CTkFrame vacío mide 200x200 por defecto: solo se crea si lleva
        # contenido (si no, estiraba el bloque y bajaba el texto).
        if is_pause:
            note = ctk.CTkFrame(side, fg_color="transparent")
            note.pack(anchor="center", pady=(8, 0))
            ctk.CTkLabel(note, text="", image=icon_image("clock", 13, MUTED, 1.7), fg_color=bg).pack(side="left")
            label(note, "Solo toma 20 segundos", 10, MUTED, bg=bg).pack(side="left", padx=(5, 0))
        if recommendation is not None:
            links = ctk.CTkFrame(side, fg_color="transparent")
            links.pack(anchor="center", pady=(6, 0))
            rec_id = recommendation.id
            # "Ver detalle" solo cuando el botón principal es la pausa; si no,
            # el botón principal ("Ver cómo corregirlo") ya abre el detalle.
            if is_pause and recommendation_detail(rec_id, self.settings) is not None:
                self._link(links, "Ver detalle", lambda: self._show_detail(rec_id), bg).pack(side="left")
                label(links, "·", 10, MUTED, bg=bg).pack(side="left", padx=6)
            if hasattr(self.state, "snooze_recommendation"):
                self._link(links, self._snooze_text(), lambda: self._snooze(rec_id), bg).pack(side="left")
                label(links, "·", 10, MUTED, bg=bg).pack(side="left", padx=6)
            self._link(links, "Descartar", lambda: self._dismiss(rec_id), bg, MUTED).pack(side="left")

        content = ctk.CTkFrame(body, fg_color="transparent")
        content.pack(side="left", fill="x", expand=True, anchor="n")
        meta = ctk.CTkFrame(content, fg_color="transparent")
        meta.pack(anchor="w")
        label(meta, "PARA AHORA", 10, accent, True, bg=bg).pack(side="left")
        _pill(meta, pill_text, accent, tag_bg, bg).pack(side="left", padx=(10, 0))
        label(content, title, 22, TEXT_STRONG, True, bg=bg, wrap=760).pack(anchor="w", pady=(8, 0))
        label(content, context, 12, MUTED, bg=bg, wrap=760).pack(anchor="w", pady=(6, 0))
        if action:
            label(content, action, 12, TEXT_STRONG, bg=bg, wrap=760).pack(anchor="w", pady=(4, 0))

    # --------------------------------------------------------------- ambient
    def _ambient_recommendation(self, metric, items):
        for item in items:
            if _family(item.id) == metric:
                return item
        return None

    def _build_ambient(self, items, connected):
        for child in self.ambient_rows.winfo_children():
            child.destroy()
        for child in self.status_slot.winfo_children():
            child.destroy()
        if connected:
            status = ctk.CTkFrame(self.status_slot, fg_color="#e9f7f0", corner_radius=8)
            dot = ctk.CTkFrame(status, width=8, height=8, corner_radius=4, fg_color="#27845e")
            dot.pack(side="left", padx=(10, 6))
            label(status, "Conectado", 10, "#27845e", True, bg="#e9f7f0").pack(side="left", padx=(0, 10), pady=4)
        else:
            status = _pill(self.status_slot, "Sin datos del sensor", "#b5473a", "#fbe1da", CARD)
        status.pack()

        ranges = ambient_ranges(self.settings)
        self._ambient_values = {}
        for index, (metric, icon, icon_color, icon_bg, ok_title, attribute, fmt) in enumerate(AMBIENT_METRICS):
            recommendation = self._ambient_recommendation(metric, items)
            if index:
                ctk.CTkFrame(self.ambient_rows, height=1, corner_radius=0, fg_color="#edf0f5").pack(fill="x")
            row = ctk.CTkFrame(self.ambient_rows, fg_color="transparent", cursor="hand2")
            row.pack(fill="x", pady=8)
            tile = ctk.CTkFrame(row, width=36, height=36, fg_color=icon_bg, corner_radius=9)
            tile.pack(side="left")
            tile.pack_propagate(False)
            ctk.CTkLabel(tile, text="", image=icon_image(icon, 18, icon_color, 1.7), fg_color=icon_bg).place(
                relx=0.5, rely=0.5, anchor="center"
            )
            if recommendation is not None:
                title = recommendation.title
                subtitle = short_action(recommendation.id) or split_message(recommendation.message)[1]
                style = SEVERITY_STYLE.get(recommendation.severity, SEVERITY_STYLE["low"])
                detail_id = recommendation.id
            elif connected:
                title, subtitle, style = ok_title, f"Dentro del rango recomendado: {ranges[metric]}", OK_STYLE
                detail_id = f"{metric}-low"
            else:
                title, subtitle, style = ok_title.split()[0], "Esperando lecturas del sensor ESP32.", NO_DATA_STYLE
                detail_id = f"{metric}-low"
            _pill(row, style[3], style[2], style[4], CARD).pack(side="right", padx=(18, 0))
            value = label(row, "--", 14, TEXT_STRONG, True)
            value.pack(side="right")
            self._ambient_values[metric] = (value, attribute, fmt)
            text = ctk.CTkFrame(row, fg_color="transparent")
            text.pack(side="left", padx=(14, 0), fill="x", expand=True)
            label(text, title, 12, TEXT_STRONG, True).pack(anchor="w")
            label(text, subtitle, 10, MUTED).pack(anchor="w", pady=(1, 0))
            bind_tree(row, "<Button-1>", lambda _event, rec=detail_id: self._show_detail(rec))

    def _refresh_ambient_values(self, ambient, connected):
        for metric, (widget, attribute, fmt) in self._ambient_values.items():
            value = getattr(ambient, attribute, None) if connected else None
            try:
                widget.configure(text=fmt.format(float(value)) if value is not None else "--")
            except Exception:
                pass

    # ----------------------------------------------------------------- extra
    def _build_extra(self, items):
        self.extra_card.pack_forget()
        for child in self.extra_card.winfo_children():
            child.destroy()
        if not items:
            return
        self.extra_card.pack(fill="x", pady=(20, 0), after=self.ambient_card)
        top = ctk.CTkFrame(self.extra_card, fg_color="transparent")
        top.pack(fill="x", padx=22, pady=(18, 0))
        label(top, "Otras recomendaciones", 17, TEXT_STRONG, True).pack(anchor="w")
        rows = ctk.CTkFrame(self.extra_card, fg_color="transparent")
        rows.pack(fill="x", padx=22, pady=(8, 16))
        for index, item in enumerate(items):
            if index:
                ctk.CTkFrame(rows, height=1, corner_radius=0, fg_color="#edf0f5").pack(fill="x")
            style = SEVERITY_STYLE.get(item.severity, SEVERITY_STYLE["low"])
            row = ctk.CTkFrame(rows, fg_color="transparent", cursor="hand2")
            row.pack(fill="x", pady=8)
            tile = ctk.CTkFrame(row, width=36, height=36, fg_color=style[0], corner_radius=9)
            tile.pack(side="left")
            tile.pack_propagate(False)
            ctk.CTkLabel(
                tile, text="", image=icon_image("eye_closed" if item.severity == "high" else "eye", 18, style[2], 1.7),
                fg_color=style[0],
            ).place(relx=0.5, rely=0.5, anchor="center")
            rec_id = item.id
            self._link(row, "Descartar", lambda rec=rec_id: self._dismiss(rec), CARD, MUTED).pack(
                side="right", padx=(14, 0)
            )
            if hasattr(self.state, "snooze_recommendation"):
                self._link(row, self._snooze_text(), lambda rec=rec_id: self._snooze(rec), CARD).pack(
                    side="right", padx=(14, 0)
                )
            _pill(row, style[3], style[2], style[4], CARD).pack(side="right")
            text = ctk.CTkFrame(row, fg_color="transparent")
            text.pack(side="left", padx=(14, 0), fill="x", expand=True)
            label(text, item.title, 12, TEXT_STRONG, True).pack(anchor="w")
            label(text, short_action(rec_id) or split_message(item.message)[0], 10, MUTED).pack(
                anchor="w", pady=(1, 0)
            )
            if recommendation_detail(rec_id, self.settings) is not None:
                bind_tree(row, "<Button-1>", lambda _event, rec=rec_id: self._show_detail(rec))

    # ---------------------------------------------------------------- habits
    def _habit(self, cell, rec_id, title, subtitle, featured=False):
        bg = PURPLE_SOFT if featured else "#f6f7fb"
        box = ctk.CTkFrame(cell, fg_color=bg, corner_radius=10)
        box.pack(fill="x")
        head = ctk.CTkFrame(box, fg_color="transparent", cursor="hand2")
        head.pack(fill="x", padx=12, pady=8 if featured else 9)
        if featured:
            tile = ctk.CTkFrame(head, width=32, height=32, fg_color="#ffffff", corner_radius=8)
            tile.pack(side="left", padx=(0, 12))
            tile.pack_propagate(False)
            ctk.CTkLabel(tile, text="", image=icon_image("clock", 16, PURPLE, 1.8), fg_color="#ffffff").place(
                relx=0.5, rely=0.5, anchor="center"
            )
        chevron = ctk.CTkLabel(head, text="", image=icon_image("chevron_down", 14, "#6b7385", 1.8), fg_color=bg)
        chevron.pack(side="right")
        text = ctk.CTkFrame(head, fg_color="transparent")
        text.pack(side="left", fill="x", expand=True)
        label(text, title, 12, "#5a4fd1" if featured else TEXT_STRONG, True, bg=bg).pack(anchor="w")
        if subtitle:
            label(text, subtitle, 10, MUTED, bg=bg).pack(anchor="w")

        body = ctk.CTkFrame(box, fg_color="transparent")
        detail = recommendation_detail(rec_id, self.settings) or {"about": "", "steps": [], "ranges": []}
        wrap = 1200 if featured else 620
        label(body, detail["about"], 10, MUTED, bg=bg, wrap=wrap).pack(anchor="w", padx=14, pady=(0, 6))
        for index, step in enumerate(detail["steps"], start=1):
            label(body, f"{index}. {step}", 11, TEXT_STRONG, bg=bg, wrap=wrap).pack(anchor="w", padx=14, pady=1)
        if detail["ranges"]:
            ranges = " · ".join(f"{name}: {value}" for name, value in detail["ranges"])
            label(body, ranges, 10, "#5a4fd1", True, bg=bg, wrap=wrap).pack(anchor="w", padx=14, pady=(6, 0))
        ctk.CTkFrame(body, height=10, fg_color="transparent").pack()
        self._habit_bodies[rec_id] = (body, chevron, bg)
        bind_tree(head, "<Button-1>", lambda _event: self._toggle_habit(rec_id))

    def _toggle_habit(self, rec_id):
        previous = self._open_habit
        if previous is not None and previous in self._habit_bodies:
            body, chevron, bg = self._habit_bodies[previous]
            body.pack_forget()
            chevron.configure(image=icon_image("chevron_down", 14, "#6b7385", 1.8))
        self._open_habit = None
        if previous == rec_id:
            return
        body, chevron, bg = self._habit_bodies[rec_id]
        body.pack(fill="x")
        chevron.configure(image=icon_image("chevron_right", 14, "#6b7385", 1.8))
        self._open_habit = rec_id

    # --------------------------------------------------------------- refresh
    def refresh(self, topic=None):
        ambient = getattr(self.state, "ambient", None)
        connected = ambient is not None and bool(getattr(ambient, "connected", False))
        if topic not in (None, "recommendations", "ambient"):
            return

        items = list(self.state.visible_recommendations())
        total = len(items)
        self.count_label.configure(text=f"{total} activas" if total else "Todo al día")

        hero = items[0] if items else None
        hero_signature = None if hero is None else (hero.id, hero.severity, hero.title, hero.message)
        if hero_signature != self._hero_signature or self._hero_signature is None and not self.hero_slot.winfo_children():
            self._hero_signature = hero_signature
            self._build_hero(hero)

        rest = items[1:]
        ambient_items = [item for item in rest if _family(item.id) in AMBIENT_PREFIXES]
        if hero is not None and _family(hero.id) in AMBIENT_PREFIXES:
            # El aviso principal también se refleja en su fila del entorno.
            ambient_items = [hero] + ambient_items
        ambient_signature = (tuple((item.id, item.severity, item.title) for item in ambient_items), connected)
        if ambient_signature != self._ambient_signature:
            self._ambient_signature = ambient_signature
            self._build_ambient(ambient_items, connected)
        self._refresh_ambient_values(ambient, connected)

        extra = [item for item in rest if _family(item.id) not in AMBIENT_PREFIXES]
        extra_signature = tuple((item.id, item.severity, item.title, item.message) for item in extra)
        if extra_signature != self._extra_signature:
            self._extra_signature = extra_signature
            self._build_extra(extra)
