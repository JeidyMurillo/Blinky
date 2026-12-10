"""Ventana con el detalle de una recomendación (qué es, qué hacer, rangos).

Se abre al hacer clic en una recomendación o en un consejo de la pestaña
Recomendaciones. El contenido viene de decision/details.py.
"""

import customtkinter as ctk

from fatiga_visual.decision.details import recommendation_detail
from fatiga_visual.ui.theme import (
    BORDER,
    CARD,
    MUTED,
    PURPLE,
    PURPLE_DARK,
    PURPLE_SOFT,
    TEXT_STRONG,
    fnt,
    icon_image,
    label,
)

WIDTH = 560
_open = {"window": None}


def _section(parent, title):
    label(parent, title, 12, TEXT_STRONG, True).pack(anchor="w", pady=(16, 6))


def show_recommendation_detail(master, rec_id, settings=None):
    """Abre (o reemplaza) la ventana de detalle. Devuelve la ventana o None."""
    detail = recommendation_detail(rec_id, settings)
    if detail is None:
        return None
    previous = _open.get("window")
    if previous is not None:
        try:
            previous.destroy()
        except Exception:
            pass
        _open["window"] = None

    window = ctk.CTkToplevel(master)
    window.withdraw()
    window.title(detail["title"])
    window.configure(fg_color=CARD)
    window.resizable(False, False)
    try:
        window.transient(master.winfo_toplevel())
    except Exception:
        pass

    card = ctk.CTkFrame(window, fg_color=CARD, corner_radius=0, border_width=2, border_color=PURPLE)
    card.pack(fill="both", expand=True)
    inner = ctk.CTkFrame(card, fg_color="transparent")
    inner.pack(fill="both", expand=True, padx=26, pady=22)

    head = ctk.CTkFrame(inner, fg_color="transparent")
    head.pack(fill="x")
    tile = ctk.CTkFrame(head, width=44, height=44, fg_color=PURPLE_SOFT, corner_radius=11)
    tile.pack(side="left")
    tile.pack_propagate(False)
    ctk.CTkLabel(
        tile, text="", image=icon_image("eye", 24, PURPLE_DARK, 1.9), fg_color=PURPLE_SOFT
    ).place(relx=0.5, rely=0.5, anchor="center")
    label(head, detail["title"], 17, TEXT_STRONG, True).pack(side="left", padx=(12, 0))

    label(inner, detail["about"], 11, MUTED, wrap=WIDTH - 60).pack(anchor="w", pady=(14, 0))

    _section(inner, "Qué hacer")
    for index, step in enumerate(detail["steps"], start=1):
        row = ctk.CTkFrame(inner, fg_color="transparent")
        row.pack(fill="x", pady=(0, 6))
        badge = ctk.CTkFrame(row, width=24, height=24, fg_color=PURPLE_SOFT, corner_radius=7)
        badge.pack(side="left", anchor="n")
        badge.pack_propagate(False)
        ctk.CTkLabel(
            badge, text=str(index), font=fnt(11, True), text_color=PURPLE_DARK, fg_color=PURPLE_SOFT
        ).place(relx=0.5, rely=0.5, anchor="center")
        label(row, step, 11, TEXT_STRONG, wrap=WIDTH - 110).pack(side="left", padx=(10, 0), anchor="w")

    if detail.get("ranges"):
        _section(inner, "Rangos de referencia")
        table = ctk.CTkFrame(inner, fg_color="#f7f8fc", corner_radius=10, border_width=1, border_color=BORDER)
        table.pack(fill="x")
        table.grid_columnconfigure(0, weight=2)
        table.grid_columnconfigure(1, weight=3)
        for row_index, (name, value) in enumerate(detail["ranges"]):
            label(table, name, 11, MUTED, True, bg="#f7f8fc").grid(
                row=row_index, column=0, sticky="w", padx=(14, 6), pady=6
            )
            label(table, value, 11, TEXT_STRONG, bg="#f7f8fc", wrap=300).grid(
                row=row_index, column=1, sticky="w", padx=(6, 14), pady=6
            )

    ctk.CTkButton(
        inner,
        text="Entendido",
        command=window.destroy,
        height=38,
        width=150,
        corner_radius=9,
        fg_color=PURPLE,
        hover_color=PURPLE_DARK,
        text_color="#ffffff",
        font=fnt(12, True),
    ).pack(anchor="e", pady=(18, 0))

    window.update_idletasks()
    height = card.winfo_reqheight()
    root = master.winfo_toplevel()
    x = root.winfo_rootx() + max(0, (root.winfo_width() - WIDTH) // 2)
    y = root.winfo_rooty() + max(0, (root.winfo_height() - height) // 2)
    window.geometry(f"{WIDTH}x{height}+{x}+{y}")
    window.deiconify()
    window.lift()
    window.focus_force()
    _open["window"] = window
    return window
