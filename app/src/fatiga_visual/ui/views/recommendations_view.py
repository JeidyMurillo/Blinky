"""Interfaz 3: Recomendaciones.

Qué va aquí:
- Recomendaciones activas generadas por decision.engine.
- Rutina de alivio visual y lecturas del entorno.
- El panel de alertas ordena por prioridad y hora, y permite descartar cada aviso.
"""

import customtkinter as ctk

from fatiga_visual.decision.details import EYE_TIPS
from fatiga_visual.ui.panels.alerts_panel import AlertsPanel
from fatiga_visual.ui.panels.ambient_panel import AmbientPanel
from fatiga_visual.ui.theme import (
    BG,
    GAP,
    MUTED,
    MUTED_SOFT,
    PAD,
    PURPLE,
    PURPLE_SOFT,
    TEXT,
    TEXT_STRONG,
    bind_tree,
    card_frame,
    fnt,
    icon_image,
    label,
)
from fatiga_visual.ui.widgets.recommendation_detail import show_recommendation_detail

class RecommendationsView(ctk.CTkFrame):
    def __init__(self, master, state):
        super().__init__(master, fg_color=BG)
        self.state = state

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=PAD, pady=(28, 36))

        header = ctk.CTkFrame(main, fg_color="transparent")
        header.pack(fill="x")
        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left")
        label(left, "RECOMENDACIONES", 11, "#6b5ce7", True, bg=BG).pack(anchor="w")
        label(left, "Cuida tu vista", 36, TEXT, True, bg=BG).pack(anchor="w", pady=(5, 0))
        label(
            left,
            "Ejercicios y habitos generados a partir de tu monitoreo.",
            14,
            MUTED,
            bg=BG,
        ).pack(anchor="w", pady=(7, 0))

        self.count_pill = ctk.CTkFrame(header, fg_color=PURPLE_SOFT, corner_radius=15)
        self.count_pill.pack(side="right", anchor="s", pady=(0, 4))
        self.count_label = label(self.count_pill, "", 12, "#5a4fd1", True, bg=PURPLE_SOFT)
        self.count_label.pack(padx=16, pady=6)

        grid = ctk.CTkFrame(main, fg_color="transparent")
        grid.pack(fill="both", expand=True, pady=(24, 0))
        grid.grid_columnconfigure(0, weight=3, uniform="recs")
        grid.grid_columnconfigure(1, weight=2, uniform="recs")
        grid.grid_rowconfigure(0, weight=1)

        self.list_card = card_frame(grid)
        self.list_card.grid(row=0, column=0, sticky="nsew", padx=(0, GAP))
        top = ctk.CTkFrame(self.list_card, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(18, 0))
        titles = ctk.CTkFrame(top, fg_color="transparent")
        titles.pack(side="left")
        label(titles, "Para ti ahora", 15, TEXT_STRONG, True).pack(anchor="w")
        label(titles, "Basado en tu sesion de hoy", 11, MUTED_SOFT).pack(anchor="w", pady=(3, 0))
        self.list_hint = label(top, "", 11, "#8b93a2")
        self.list_hint.pack(side="right", anchor="n", pady=(2, 0))

        self.list_body = ctk.CTkScrollableFrame(
            self.list_card, fg_color="transparent", scrollbar_button_color="#e1e4eb", height=470
        )
        self.list_body.pack(fill="both", expand=True, padx=12, pady=(10, 16))
        self.alerts_panel = AlertsPanel(self.list_body, state)
        self.alerts_panel.pack(fill="x")

        side = ctk.CTkFrame(grid, fg_color="transparent")
        side.grid(row=0, column=1, sticky="nsew")

        routine = card_frame(side)
        routine.pack(fill="x")
        top = ctk.CTkFrame(routine, fg_color="transparent")
        top.pack(fill="x", padx=17, pady=(17, 0))
        titles = ctk.CTkFrame(top, fg_color="transparent")
        titles.pack(side="left")
        label(titles, "Rutina 20-20-20", 15, TEXT_STRONG, True).pack(anchor="w")
        label(titles, "Alivio rapido para tus ojos", 11, MUTED_SOFT).pack(anchor="w", pady=(3, 0))
        ctk.CTkButton(
            top,
            text="Ver detalle",
            command=lambda: self._show_detail("break-20"),
            height=28,
            width=96,
            corner_radius=7,
            fg_color=PURPLE_SOFT,
            hover_color="#e4e0ff",
            text_color="#5a4fd1",
            font=fnt(10, True),
        ).pack(side="right", anchor="n")

        steps = ctk.CTkFrame(routine, fg_color="transparent")
        steps.pack(fill="x", padx=17, pady=(13, 17))
        for index, (title, detail) in enumerate(
            (
                ("Cada 20 minutos", "Haz una pausa breve de la pantalla."),
                ("Mira a 6 metros", "Enfoca un objeto lejano durante 20 segundos."),
                ("Parpadea lento", "Cierra los ojos y respira profundo."),
            )
        ):
            row = ctk.CTkFrame(steps, fg_color="transparent")
            row.pack(fill="x", pady=(0 if index == 0 else 10, 0))
            badge = ctk.CTkFrame(row, width=28, height=28, fg_color=PURPLE_SOFT, corner_radius=8)
            badge.pack(side="left")
            badge.pack_propagate(False)
            ctk.CTkLabel(
                badge,
                text=str(index + 1),
                font=fnt(12, True),
                text_color="#5a4fd1",
                fg_color=PURPLE_SOFT,
            ).place(relx=0.5, rely=0.5, anchor="center")
            text = ctk.CTkFrame(row, fg_color="transparent")
            text.pack(side="left", padx=(10, 0), fill="x", expand=True)
            label(text, title, 12, TEXT_STRONG, True).pack(anchor="w")
            label(text, detail, 10, MUTED).pack(anchor="w", pady=(1, 0))

        self.ambient_panel = AmbientPanel(side)
        self.ambient_panel.pack(fill="x", pady=(14, 0))

        # Consejos generales de cuidado visual: clic para ver el detalle.
        tips = card_frame(side)
        tips.pack(fill="x", pady=(14, 0))
        top = ctk.CTkFrame(tips, fg_color="transparent")
        top.pack(fill="x", padx=17, pady=(13, 0))
        label(top, "Mas consejos para tu vista", 15, TEXT_STRONG, True).pack(side="left")
        label(top, "Clic para ver detalle", 10, MUTED_SOFT).pack(side="right")
        tip_rows = ctk.CTkFrame(tips, fg_color="transparent")
        tip_rows.pack(fill="x", padx=11, pady=(8, 11))
        for tip_id, title, _summary in EYE_TIPS:
            row = ctk.CTkFrame(tip_rows, fg_color="#fafbfc", corner_radius=9, cursor="hand2")
            row.pack(fill="x", pady=(0, 4))
            # Una sola línea por consejo para que la tarjeta quepa en la columna.
            label(row, title, 11, TEXT_STRONG, True, bg="#fafbfc").pack(
                side="left", padx=(10, 4), pady=5
            )
            ctk.CTkLabel(
                row, text="", image=icon_image("chevron_right", 14, "#9aa1b2", 1.8), fg_color="#fafbfc"
            ).pack(side="right", padx=(0, 10))
            bind_tree(row, "<Button-1>", lambda _event, rec=tip_id: self._show_detail(rec))
        self.refresh()

    def _show_detail(self, rec_id):
        self.after(0, lambda: show_recommendation_detail(self, rec_id, getattr(self.state, "settings", None)))

    def refresh(self, topic=None):
        self.ambient_panel.refresh(self.state.ambient)
        if topic not in (None, "recommendations"):
            return

        recommendations = self.state.visible_recommendations()
        total = len(recommendations)
        self.count_label.configure(text=f"{total} activas" if total else "Todo al dia")
        self.list_hint.configure(text=f"{total} sugerencias" if total else "")
        self.alerts_panel.refresh()
