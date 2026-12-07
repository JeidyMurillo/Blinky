"""Selector de cámara de la vista de Monitoreo (SCRUM-61).

Qué va aquí:
- Listar las cámaras conectadas y dejar elegir una.
- Pedir a CameraStream el cambio en caliente y recordar la elección.
- Avisar si la cámara elegida no abre (la anterior sigue funcionando).

La lista desplegable es propia (no CTkOptionMenu): el menú nativo de Windows
no admite bordes redondeados, iconos ni colores de la app.

Vigilancia: si la cámara en uso deja de enviar imagen nueva (por ejemplo, se
desconecta el celular de DroidCam y queda el último cuadro congelado), se
busca sola otra cámara en vivo y se cambia a ella sin que nadie pulse nada.

Detectar y cambiar de cámara bloquea (abre dispositivos), así que se hace en
un hilo y el resultado se recoge desde Tk con after(). No abrir cv2 aquí.
"""

import os
import threading
import time

import customtkinter as ctk

from fatiga_visual.core.preferences import save_camera_index
from fatiga_visual.ui.theme import (
    BORDER,
    CARD,
    GREEN_TEXT,
    MUTED,
    MUTED_SOFT,
    PURPLE,
    PURPLE_SOFT,
    TEXT_STRONG,
    fnt,
    icon_image,
)
from fatiga_visual.vision.camera import CameraStream, list_cameras

SEARCH_LABEL = "Buscar camaras"
SEARCHING_LABEL = "Buscando..."
SWITCHING_LABEL = "Cambiando..."
NONE_LABEL = "Sin camaras"

TRIGGER_BG = "#f6f7fa"
TRIGGER_HOVER = "#f4f2ff"
TRIGGER_BORDER = "#e5e8ef"
TRIGGER_TEXT = "#676f83"
ROW_HOVER = PURPLE_SOFT
# Vigilancia de imagen congelada.
WATCH_INTERVAL_MS = 1000
FROZEN_WINDOW_SECONDS = 2.0  # sin ningún cambio en este tiempo = congelada
FROZEN_RETRY_SECONDS = 10.0  # si no hay otra cámara, reintentar cada tanto
# Cada cuánto se revisa, con la lista abierta, si Blinky sigue siendo la app activa.
FOCUS_CHECK_MS = 150
# Color clave que Windows vuelve transparente: deja ver las esquinas redondeadas.
TRANSPARENT_KEY = "#010203"


def _unbind_one(widget, sequence, func_id):
    """Quita solo nuestro handler; en Python 3.10 unbind(seq, id) borra todos."""
    try:
        script = widget.bind(sequence)
        lines = script.splitlines()
        kept = "\n".join(line for line in lines if func_id not in line)
        widget.bind(sequence, kept)
        widget.deletecommand(func_id)
    except Exception:
        pass


def _foreground_window():
    """HWND de la ventana activa de Windows, o None fuera de Windows."""
    if os.name != "nt":
        return None
    try:
        import ctypes

        return int(ctypes.windll.user32.GetForegroundWindow())
    except Exception:
        return None


def _window_handle(window):
    """HWND del marco de una ventana Tk (el que Windows ve como ventana)."""
    try:
        return int(window.wm_frame(), 16)
    except Exception:
        return None


def camera_label(index):
    return f"Camara {int(index)}"


def parse_camera_label(text):
    prefix = "Camara "
    if not text.startswith(prefix):
        return None
    try:
        return int(text[len(prefix):])
    except ValueError:
        return None


class CameraSelector(ctk.CTkFrame):
    def __init__(
        self,
        master,
        stream,
        settings=None,
        on_switched=None,
        on_error=None,
        on_frozen=None,
        on_recovered=None,
        lister=None,
        run_async=None,
        watch_interval_ms=WATCH_INTERVAL_MS,
        frozen_window=FROZEN_WINDOW_SECONDS,
        frozen_retry=FROZEN_RETRY_SECONDS,
    ):
        super().__init__(
            master,
            width=172,
            height=38,
            corner_radius=8,
            fg_color=TRIGGER_BG,
            border_width=1,
            border_color=TRIGGER_BORDER,
            cursor="hand2",
        )
        self.pack_propagate(False)
        self.stream = stream
        self.settings = settings
        self.on_switched = on_switched
        self.on_error = on_error
        self.on_frozen = on_frozen
        self.on_recovered = on_recovered
        self._watch_interval_ms = int(watch_interval_ms)
        self._frozen_window = float(frozen_window)
        self._frozen_retry = float(frozen_retry)
        self._watch_job = None
        self._frozen_index = None
        self._last_auto_scan = None
        self._lister = lister or list_cameras
        self._run_async = run_async or self._thread
        self._busy = False
        self._enabled = False
        self._text = SEARCHING_LABEL
        self._values = [SEARCHING_LABEL]
        self._poll_job = None
        self._result = None
        self._popup = None
        self._outside_binding = None
        self._focus_job = None
        self.cameras = []

        self._icon = ctk.CTkLabel(
            self, text="", image=icon_image("camera", 16, TRIGGER_TEXT, 1.8), width=18
        )
        self._icon.pack(side="left", padx=(12, 6))
        self._label = ctk.CTkLabel(
            self, text=self._text, font=fnt(12, True), text_color=TRIGGER_TEXT, anchor="w"
        )
        self._label.pack(side="left", fill="x", expand=True)
        self._chevron = ctk.CTkLabel(
            self, text="", image=icon_image("chevron_down", 14, TRIGGER_TEXT, 2.0), width=16
        )
        self._chevron.pack(side="right", padx=(4, 10))

        for widget in (self, self._icon, self._label, self._chevron):
            widget.bind("<Button-1>", self._on_trigger_click)
            widget.bind("<Enter>", self._on_trigger_enter)
            widget.bind("<Leave>", self._on_trigger_leave)
        self.scan()
        if self._watch_interval_ms > 0:
            self._watch_job = self.after(self._watch_interval_ms, self._watch)

    # --- API mínima compatible con un OptionMenu ------------------------------

    def get(self):
        return self._text

    @property
    def values(self):
        return list(self._values)

    @property
    def busy(self):
        return self._busy

    @property
    def popup_open(self):
        return self._popup is not None

    # --- Disparador -----------------------------------------------------------

    def _on_trigger_enter(self, _event=None):
        if self._enabled:
            self.configure(fg_color=TRIGGER_HOVER, border_color="#d9d4fb")

    def _on_trigger_leave(self, _event=None):
        self.configure(fg_color=TRIGGER_BG, border_color=TRIGGER_BORDER)

    def _on_trigger_click(self, _event=None):
        if self._popup is not None:
            self.close_popup()
        elif self._enabled and not self._busy:
            self.open_popup()
        return "break"

    def _show(self, text, values=None, enabled=True):
        self._text = text
        self._values = list(values or [text])
        self._enabled = enabled
        self._label.configure(text=text, text_color=TRIGGER_TEXT if enabled else MUTED_SOFT)
        self.configure(cursor="hand2" if enabled else "watch")
        if not enabled:
            self.close_popup()

    # --- Lista desplegable ----------------------------------------------------

    def open_popup(self):
        self.close_popup()
        root = self.winfo_toplevel()
        popup = ctk.CTkToplevel(self)
        popup.withdraw()
        popup.overrideredirect(True)
        # Ventana "hija" de Blinky, no "siempre encima": solo puede tapar a
        # Blinky y se va con ella al minimizarla. -topmost la dejaba flotando
        # sobre las demás apps al cambiar de ventana.
        popup.transient(root)
        popup.configure(fg_color=TRANSPARENT_KEY)
        try:
            popup.attributes("-transparentcolor", TRANSPARENT_KEY)
        except Exception:
            popup.configure(fg_color=CARD)
        self._popup = popup

        card = ctk.CTkFrame(
            popup,
            fg_color=CARD,
            bg_color=TRANSPARENT_KEY,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
        )
        card.pack(fill="both", expand=True)

        ctk.CTkLabel(
            card, text="CAMARAS DISPONIBLES", font=fnt(9, True), text_color=MUTED_SOFT, anchor="w"
        ).pack(fill="x", padx=16, pady=(12, 4))

        current = int(self.stream.index)
        active = self._stream_active()
        for index in self.cameras:
            selected = index == current
            subtitle = ("En uso" if active else "Seleccionada") if selected else ""
            self._add_row(
                card,
                camera_label(index),
                "camera",
                selected=selected,
                subtitle=subtitle,
                command=lambda value=camera_label(index): self._choose(value),
            )
        if not self.cameras:
            ctk.CTkLabel(
                card,
                text="No se encontraron camaras",
                font=fnt(11),
                text_color=MUTED,
                anchor="w",
            ).pack(fill="x", padx=16, pady=(2, 6))

        ctk.CTkFrame(card, height=1, fg_color=BORDER, corner_radius=0).pack(
            fill="x", padx=12, pady=(4, 4)
        )
        self._add_row(
            card,
            SEARCH_LABEL,
            "refresh",
            muted=True,
            command=lambda: self._choose(SEARCH_LABEL),
        )
        ctk.CTkFrame(card, height=6, fg_color="transparent").pack()

        popup.update_idletasks()
        width = max(self.winfo_width() + 40, card.winfo_reqwidth())
        height = card.winfo_reqheight()
        x = self.winfo_rootx() + self.winfo_width() - width
        y = self.winfo_rooty() + self.winfo_height() + 6
        popup.geometry(f"{width}x{height}+{x}+{y}")
        popup.deiconify()
        popup.lift()
        popup.bind("<Escape>", lambda _e: self.close_popup())

        # Los bindings de la ventana principal alcanzan a todos sus hijos:
        # un clic fuera cierra la lista; mover/redimensionar la ventana también.
        self._outside_binding = (
            root,
            root.bind("<Button-1>", self._on_outside_click, add="+"),
            root.bind("<Configure>", lambda e: self._on_root_configure(e, root), add="+"),
            root.bind("<Escape>", lambda _e: self.close_popup(), add="+"),
            root.bind("<Unmap>", lambda e: self._on_root_unmap(e, root), add="+"),
        )
        self._focus_job = self.after(FOCUS_CHECK_MS, self._check_app_focus)

    def _app_has_focus(self):
        """¿Sigue Blinky (ventana principal o la lista) como app activa?"""
        foreground = _foreground_window()
        if foreground is not None:
            own = {
                _window_handle(self.winfo_toplevel()),
                _window_handle(self._popup) if self._popup is not None else None,
            }
            return foreground in own
        # Fuera de Windows: si ningún widget de la app tiene el foco, se fue.
        try:
            return self.focus_get() is not None
        except Exception:
            return True

    def _check_app_focus(self):
        self._focus_job = None
        if self._popup is None:
            return
        try:
            root_iconic = self.winfo_toplevel().state() == "iconic"
        except Exception:
            root_iconic = False
        if root_iconic or not self._app_has_focus():
            self.close_popup()
            return
        self._focus_job = self.after(FOCUS_CHECK_MS, self._check_app_focus)

    def _on_root_unmap(self, event, root):
        if event.widget is root:
            self.close_popup()

    def _add_row(self, parent, text, icon, command, selected=False, subtitle="", muted=False):
        base = PURPLE_SOFT if selected else CARD
        row = ctk.CTkFrame(parent, fg_color=base, corner_radius=8, height=42, cursor="hand2")
        row.pack(fill="x", padx=8, pady=2)
        row.pack_propagate(False)

        color = PURPLE if selected else (MUTED if muted else TRIGGER_TEXT)
        icon_label = ctk.CTkLabel(row, text="", image=icon_image(icon, 16, color, 1.8), width=18)
        icon_label.pack(side="left", padx=(10, 10))

        texts = ctk.CTkFrame(row, fg_color="transparent")
        texts.pack(side="left", fill="y", expand=True, anchor="w")
        title = ctk.CTkLabel(
            texts,
            text=text,
            font=fnt(12, selected),
            text_color=PURPLE if selected else (MUTED if muted else TEXT_STRONG),
            anchor="w",
            height=18,
        )
        widgets = [row, icon_label, texts, title]
        if subtitle:
            title.pack(fill="x", pady=(5, 0))
            sub = ctk.CTkLabel(
                texts, text=subtitle, font=fnt(9, True), text_color=GREEN_TEXT, anchor="w", height=12
            )
            sub.pack(fill="x")
            widgets.append(sub)
        else:
            title.pack(fill="x", expand=True)

        if selected:
            check = ctk.CTkLabel(row, text="", image=icon_image("check", 15, PURPLE, 2.2), width=18)
            check.pack(side="right", padx=(6, 12))
            widgets.append(check)

        def enter(_event=None):
            row.configure(fg_color=ROW_HOVER)

        def leave(_event=None):
            row.configure(fg_color=base)

        for widget in widgets:
            widget.bind("<Enter>", enter)
            widget.bind("<Leave>", leave)
            widget.bind("<Button-1>", lambda _e: command())
        return row

    def _on_root_configure(self, event, root):
        # Configure también llega de cada hijo que cambia de tamaño; solo
        # interesa cuando se mueve o redimensiona la ventana misma.
        if event.widget is root:
            self.close_popup()

    def _on_outside_click(self, event):
        widget = event.widget
        while widget is not None:
            if widget is self:
                return  # el propio disparador ya alterna la lista
            widget = getattr(widget, "master", None)
        self.close_popup()

    def close_popup(self):
        if self._outside_binding is not None:
            root, click_id, configure_id, escape_id, unmap_id = self._outside_binding
            self._outside_binding = None
            for sequence, func_id in (
                ("<Button-1>", click_id),
                ("<Configure>", configure_id),
                ("<Escape>", escape_id),
                ("<Unmap>", unmap_id),
            ):
                _unbind_one(root, sequence, func_id)
        if self._focus_job is not None:
            try:
                self.after_cancel(self._focus_job)
            except Exception:
                pass
            self._focus_job = None
        popup = self._popup
        self._popup = None
        if popup is not None:
            try:
                popup.destroy()
            except Exception:
                pass

    def _choose(self, value):
        self.close_popup()
        self._on_choice(value)

    # --- Detección y cambio ---------------------------------------------------

    @staticmethod
    def _thread(work):
        threading.Thread(target=work, daemon=True).start()

    def _stream_active(self):
        return self.stream.state() in (CameraStream.STARTING, CameraStream.RUNNING)

    def _run(self, work, done):
        """Ejecuta `work` fuera de Tk y llama a `done(resultado, error)` en Tk."""
        self._busy = True
        self._result = None
        box = {}

        def runner():
            try:
                box["value"] = work()
            except Exception as exc:  # un fallo de driver no debe tumbar la UI
                box["error"] = exc
            finally:
                self._result = box

        self._run_async(runner)
        self._poll(done)

    def _poll(self, done):
        self._poll_job = None
        if self._result is None:
            self._poll_job = self.after(60, lambda: self._poll(done))
            return
        box = self._result
        self._result = None
        self._busy = False
        done(box.get("value"), box.get("error"))

    def scan(self):
        if self._busy:
            return
        self._show(SEARCHING_LABEL, enabled=False)
        in_use = [self.stream.index] if self._stream_active() else []
        stream = self.stream

        def is_live(_index):
            # La cámara abierta se juzga por los fotogramas que ya entrega.
            wait = getattr(stream, "wait_live", None)
            return wait(2.0) if wait is not None else None

        self._run(lambda: self._lister(in_use=in_use, is_live=is_live), self._on_scanned)

    def _on_scanned(self, cameras, error):
        self.cameras = sorted(set(cameras or []))
        current = int(self.stream.index)
        if self.cameras and current not in self.cameras:
            # La cámara actual está apagada (o ya no existe): se pasa sola a
            # la primera que sí entrega imagen en vivo.
            self.select_camera(self.cameras[0])
            return
        self._refresh_menu()
        if self._frozen_index is not None and not self.cameras and self.on_frozen is not None:
            self.on_frozen(
                f"La camara {self._frozen_index} dejo de enviar imagen y no hay otra camara activa"
            )

    # --- Vigilancia de imagen congelada ---------------------------------------

    @property
    def frozen(self):
        return self._frozen_index is not None

    def _watch(self):
        self._watch_job = None
        try:
            self._check_frozen()
        finally:
            if self._watch_interval_ms > 0:
                self._watch_job = self.after(self._watch_interval_ms, self._watch)

    def _check_frozen(self):
        is_live = getattr(self.stream, "is_live", None)
        if self._busy or is_live is None or getattr(self.stream, "switching", False):
            return
        if self.stream.state() != CameraStream.RUNNING:
            return
        live = is_live(self._frozen_window)
        now = time.monotonic()
        if live is False:
            if self._frozen_index is None:
                self._frozen_index = int(self.stream.index)
                if self.on_frozen is not None:
                    self.on_frozen(
                        f"La camara {self._frozen_index} dejo de enviar imagen. "
                        "Buscando otra camara activa..."
                    )
                self._auto_scan(now)
            elif now - (self._last_auto_scan or 0.0) >= self._frozen_retry:
                # Puede haberse conectado otra cámara mientras tanto.
                self._auto_scan(now)
        elif live is True and self._frozen_index is not None:
            # La misma cámara volvió (p. ej. se reconectó el celular).
            self._frozen_index = None
            if self.on_recovered is not None:
                self.on_recovered()
            self.scan()

    def _auto_scan(self, now):
        self._last_auto_scan = now
        self.close_popup()
        self.scan()

    def _refresh_menu(self):
        values = [camera_label(i) for i in self.cameras] + [SEARCH_LABEL]
        current = int(self.stream.index)
        if current in self.cameras:
            self._show(camera_label(current), values)
        else:
            self._show(NONE_LABEL, values)

    def _on_choice(self, value):
        if self._busy:
            return
        if value == SEARCH_LABEL:
            self.scan()
            return
        index = parse_camera_label(value)
        if index is None:
            self._refresh_menu()
            return
        if index == self.stream.index and self._stream_active():
            return
        self.select_camera(index)

    def select_camera(self, index):
        index = int(index)
        self._show(SWITCHING_LABEL, enabled=False)
        self._run(lambda: self.stream.switch_to(index), lambda r, e: self._on_switched(index, r, e))

    def _on_switched(self, index, result, error):
        ok, message = result if result else (False, str(error or ""))
        if ok:
            self._frozen_index = None
            if self.settings is not None:
                save_camera_index(self.settings, index)
            if index not in self.cameras:
                self.cameras = sorted(set(self.cameras + [index]))
        self._refresh_menu()
        if ok:
            if self.on_switched is not None:
                self.on_switched(index)
        elif self.on_error is not None:
            self.on_error(message or f"No se pudo abrir la camara {index}")

    def destroy(self):
        self.close_popup()
        for attribute in ("_poll_job", "_watch_job"):
            job = getattr(self, attribute)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
                setattr(self, attribute, None)
        super().destroy()
