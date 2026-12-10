"""Indicador flotante de cámara activa mientras Blinky trabaja en segundo plano.

Qué va aquí:
- CameraIndicator: miniatura "siempre encima" que avisa que la cámara sigue
  encendida cuando la ventana está minimizada o detrás de otra aplicación.
  - Expandida: icono, "Cámara activa" y si hay un rostro frente a la cámara.
    Un clic abre Blinky; el botón "–" la retrae.
  - Retraída: solo el icono de la cámara con el punto verde. Un clic la expande.
  - Se arrastra a cualquier sitio sin cambiar de tamaño. La posición y el modo
    se guardan en las preferencias del usuario.
- Funciones puras (`indicator_visible`, `indicator_detail`, `clamp_position`,
  `resize_anchored`, `is_drag`) para probar la lógica sin Tk.

No muestra vídeo: solo informa del estado (la captura vive en vision.camera).
"""

import ctypes
import os

import customtkinter as ctk

from fatiga_visual.core.preferences import load_preferences, save_preference
from fatiga_visual.ui.theme import (
    BORDER,
    CARD,
    GREEN,
    MUTED,
    PURPLE,
    TEXT_STRONG,
    get_work_area,
    icon_image,
    label,
)

PREFERENCE_KEY = "camera_indicator"
DOT_DIM = "#a6e3c7"
GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
DRAG_THRESHOLD = 4


def indicator_visible(camera_on, in_background):
    """La miniatura solo aparece con la cámara encendida y Blinky en segundo plano."""
    return bool(camera_on) and bool(in_background)


def indicator_detail(state):
    """Texto secundario de la miniatura según la presencia detectada."""
    if getattr(state, "break_active", False):
        return "Pausa en curso · midiendo tu descanso"
    if getattr(state, "user_present", True):
        return "Monitoreando tus ojos · rostro detectado"
    return "Monitoreando · no se detecta rostro"


def clamp_position(x, y, width, height, work_area):
    """Mantiene la miniatura completa dentro del área de trabajo."""
    left, top, right, bottom = work_area
    x = max(left, min(int(x), right - width))
    y = max(top, min(int(y), bottom - height))
    return x, y


def resize_anchored(x, y, old_width, new_width, new_height, work_area):
    """Posición al cambiar de tamaño sin que la miniatura "salte".

    Si está en la mitad derecha de la pantalla conserva el borde derecho
    (crece hacia la izquierda); si no, conserva el borde izquierdo.
    """
    left, _top, right, _bottom = work_area
    if x + old_width / 2 > (left + right) / 2:
        x = x + old_width - new_width
    return clamp_position(x, y, new_width, new_height, work_area)


def is_drag(dx, dy, threshold=DRAG_THRESHOLD):
    """Un movimiento corto sigue siendo un clic."""
    return abs(dx) > threshold or abs(dy) > threshold


def _walk_without_buttons(widget):
    """El widget y sus hijos, sin entrar en botones (tienen su propio clic)."""
    if isinstance(widget, ctk.CTkButton):
        return
    yield widget
    for child in widget.winfo_children():
        yield from _walk_without_buttons(child)


class CameraIndicator:
    """Miniatura flotante, retráctil y arrastrable, que indica cámara activa."""

    WIDTH = 400
    COLLAPSED_SIZE = 56
    MARGIN = 18
    PULSE_MS = 700

    def __init__(self, master, state, on_open=None, settings=None):
        self.master = master
        self.state = state
        self.on_open = on_open
        self.settings = settings if settings is not None else getattr(state, "settings", None)
        self.window = None
        self.detail_label = None
        self._expanded_frame = None
        self._collapsed_frame = None
        self._dots = []
        self._pulse_job = None
        self._pulse_on = True
        self._detail = ""
        self._expanded_height = 0
        self._drag = None
        self._building = False
        prefs = self._load_prefs()
        self.collapsed = bool(prefs.get("collapsed", False))
        self._position = self._saved_position(prefs)

    # ---------------------------------------------------------- preferencias
    def _load_prefs(self):
        if self.settings is None:
            return {}
        try:
            data = load_preferences(self.settings).get(PREFERENCE_KEY, {})
        except Exception:
            return {}
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _saved_position(prefs):
        x, y = prefs.get("x"), prefs.get("y")
        if all(isinstance(v, int) and not isinstance(v, bool) for v in (x, y)):
            return x, y
        return None

    def _save_prefs(self):
        if self.settings is None or self._position is None:
            return
        try:
            save_preference(
                self.settings,
                PREFERENCE_KEY,
                {"x": int(self._position[0]), "y": int(self._position[1]), "collapsed": self.collapsed},
            )
        except Exception:
            pass

    # ---------------------------------------------------------------- estado
    @property
    def visible(self):
        return self.window is not None

    def size(self):
        if self.collapsed:
            return self.COLLAPSED_SIZE, self.COLLAPSED_SIZE
        return self.WIDTH, self._expanded_height

    def update(self, camera_on, in_background):
        """Muestra, actualiza u oculta la miniatura según el estado actual."""
        if self._building:
            # CTkToplevel llama a update() en su constructor y eso vuelve a
            # ejecutar el sondeo: sin este freno se crearían miniaturas
            # huérfanas que nunca se ocultan.
            return
        if indicator_visible(camera_on, in_background):
            if self.window is None:
                self._build()
            self._refresh_detail()
        elif self._drag is None:
            # No se oculta a mitad de un arrastre.
            self.hide()

    # ------------------------------------------------------------ construcción
    def _build(self):
        self._building = True
        try:
            self._build_window()
        finally:
            self._building = False

    def _build_window(self):
        window = ctk.CTkToplevel(self.master)
        window.withdraw()
        window.overrideredirect(True)
        window.attributes("-topmost", True)
        window.configure(fg_color=CARD)
        self.window = window
        self._dots = []
        self._expanded_frame = self._build_expanded(window)
        self._collapsed_frame = self._build_collapsed(window)

        window.update_idletasks()
        self._expanded_height = self._expanded_frame.winfo_reqheight()
        self._show_mode()
        window.deiconify()
        window.lift()
        self._make_non_activating(window)
        self._pulse_on = True
        self._pulse_job = window.after(self.PULSE_MS, self._pulse)

    @staticmethod
    def _make_non_activating(window):
        """Clicar o arrastrar la miniatura no quita el foco a la app en uso."""
        if os.name != "nt":
            return
        try:
            user32 = ctypes.windll.user32
            user32.GetAncestor.restype = ctypes.c_void_p
            user32.GetAncestor.argtypes = (ctypes.c_void_p, ctypes.c_uint)
            user32.GetWindowLongW.restype = ctypes.c_long
            user32.GetWindowLongW.argtypes = (ctypes.c_void_p, ctypes.c_int)
            user32.SetWindowLongW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_long)
            handle = user32.GetAncestor(window.winfo_id(), 2) or window.winfo_id()
            style = user32.GetWindowLongW(handle, GWL_EXSTYLE)
            user32.SetWindowLongW(handle, GWL_EXSTYLE, style | WS_EX_NOACTIVATE)
        except Exception:
            pass

    def _camera_tile(self, parent, size, icon_px):
        tile = ctk.CTkFrame(parent, width=size, height=size, fg_color=PURPLE, corner_radius=9)
        tile.pack_propagate(False)
        ctk.CTkLabel(
            tile, text="", image=icon_image("camera", icon_px, "#ffffff", 1.8), fg_color=PURPLE
        ).place(relx=0.5, rely=0.5, anchor="center")
        return tile

    def _make_dot(self, parent, size=9):
        dot = ctk.CTkFrame(parent, width=size, height=size, fg_color=GREEN, corner_radius=size // 2 + 1)
        self._dots.append(dot)
        return dot

    def _build_expanded(self, window):
        card = ctk.CTkFrame(window, fg_color=CARD, corner_radius=0, border_width=1, border_color=BORDER)
        ctk.CTkFrame(card, width=5, height=1, fg_color=GREEN, corner_radius=0).pack(side="left", fill="y")

        self._camera_tile(card, 34, 19).pack(side="left", padx=(12, 0), pady=10)

        ctk.CTkButton(
            card,
            text="",
            image=icon_image("minimize", 14, "#8b93a2", 1.8),
            command=self.collapse,
            width=26,
            height=26,
            corner_radius=13,
            fg_color="transparent",
            hover_color="#f0f2f6",
        ).pack(side="right", padx=(0, 8))

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(side="left", fill="both", expand=True, padx=(10, 6), pady=8)
        head = ctk.CTkFrame(body, fg_color="transparent")
        head.pack(fill="x")
        self._make_dot(head).pack(side="left", pady=(2, 0))
        label(head, "Cámara activa", 12, TEXT_STRONG, True).pack(side="left", padx=(6, 0))
        label(head, "Blinky", 10, MUTED).pack(side="right")
        self.detail_label = label(body, "", 10, MUTED)
        self.detail_label.pack(anchor="w", pady=(1, 0))
        self._refresh_detail()

        self._bind_pointer(card, self._open)
        return card

    def _build_collapsed(self, window):
        size = self.COLLAPSED_SIZE
        card = ctk.CTkFrame(
            window, width=size, height=size, fg_color=CARD, corner_radius=0,
            border_width=1, border_color=BORDER,
        )
        card.pack_propagate(False)
        self._camera_tile(card, 40, 22).place(relx=0.5, rely=0.5, anchor="center")
        # Punto con borde blanco sobre la esquina del icono.
        ring = ctk.CTkFrame(card, width=16, height=16, fg_color=CARD, corner_radius=8)
        ring.place(relx=1.0, x=-3, y=3, anchor="ne")
        ring.pack_propagate(False)
        self._make_dot(ring, 10).place(relx=0.5, rely=0.5, anchor="center")
        self._bind_pointer(card, self.expand)
        return card

    def _bind_pointer(self, root, on_click):
        """Clic = acción; arrastrar = mover. Aplica a textos e iconos también."""
        for widget in _walk_without_buttons(root):
            widget.bind("<ButtonPress-1>", self._drag_start)
            widget.bind("<B1-Motion>", self._drag_move)
            widget.bind("<ButtonRelease-1>", lambda event: self._drag_end(event, on_click))
            try:
                widget.configure(cursor="hand2")
            except Exception:
                pass

    # ------------------------------------------------------- modos y posición
    def _default_position(self, width):
        left, top, right, bottom = get_work_area()
        return right - width - self.MARGIN, top + self.MARGIN

    def _show_mode(self):
        if self.window is None:
            return
        width, height = self.size()
        if self.collapsed:
            self._expanded_frame.pack_forget()
            self._collapsed_frame.pack(fill="both", expand=True)
        else:
            self._collapsed_frame.pack_forget()
            self._expanded_frame.pack(fill="both", expand=True)
        if self._position is None:
            self._position = self._default_position(width)
        x, y = clamp_position(*self._position, width, height, get_work_area())
        self._position = (x, y)
        self.window.geometry(f"{width}x{height}+{x}+{y}")

    def _switch(self, collapsed):
        if self.collapsed == collapsed:
            return
        old_width = self.size()[0]
        self.collapsed = collapsed
        width, height = self.size()
        if self._position is not None:
            self._position = resize_anchored(
                *self._position, old_width, width, height, get_work_area()
            )
        self._show_mode()
        self._save_prefs()

    def collapse(self):
        self._switch(True)

    def expand(self):
        self._switch(False)

    # -------------------------------------------------------------- arrastre
    def _drag_start(self, event):
        if self.window is None:
            return
        self._drag = {
            "x_root": event.x_root,
            "y_root": event.y_root,
            "x": self.window.winfo_x(),
            "y": self.window.winfo_y(),
            "moved": False,
        }

    def _drag_move(self, event):
        drag = self._drag
        if drag is None or self.window is None:
            return
        dx = event.x_root - drag["x_root"]
        dy = event.y_root - drag["y_root"]
        if not drag["moved"] and not is_drag(dx, dy):
            return
        drag["moved"] = True
        width, height = self.size()
        x, y = clamp_position(drag["x"] + dx, drag["y"] + dy, width, height, get_work_area())
        self._position = (x, y)
        # Solo posición: el tamaño no cambia al arrastrar.
        self.window.geometry(f"+{x}+{y}")

    def _drag_end(self, _event, on_click):
        drag, self._drag = self._drag, None
        if drag is None:
            return
        if drag["moved"]:
            self._save_prefs()
        else:
            on_click()

    # ------------------------------------------------------------- contenido
    def _refresh_detail(self):
        if self.detail_label is None:
            return
        detail = indicator_detail(self.state)
        if detail != self._detail:
            self._detail = detail
            self.detail_label.configure(text=detail)

    def _pulse(self):
        self._pulse_job = None
        if self.window is None:
            return
        self._pulse_on = not self._pulse_on
        for dot in self._dots:
            dot.configure(fg_color=GREEN if self._pulse_on else DOT_DIM)
        self._pulse_job = self.window.after(self.PULSE_MS, self._pulse)

    def _open(self):
        if self.on_open is not None:
            self.on_open()

    def hide(self):
        if self.window is None:
            return
        window, self.window = self.window, None
        self.detail_label = None
        self._expanded_frame = None
        self._collapsed_frame = None
        self._dots = []
        self._detail = ""
        self._drag = None
        if self._pulse_job is not None:
            try:
                window.after_cancel(self._pulse_job)
            except Exception:
                pass
        self._pulse_job = None
        try:
            window.destroy()
        except Exception:
            pass

    def close(self):
        self.hide()
