"""Ventana principal: barra, navegacion entre las 3 interfaces y reloj global.

Contenido:
- Marco sin bordes de 1512x1000 centrado, arrastrable y con controles.
- Pestanas Monitoreo / Estadisticas / Recomendaciones.
- Tick de 1 segundo que avanza AppState y anima el parpadeo simulado.
- Alertas de escritorio (notificaciones y ventana de pausa) aunque esté minimizada.
- Miniatura de "cámara activa" en segundo plano (minimizada o detrás de otra app).
"""

import ctypes
import os
import traceback

import customtkinter as ctk

from fatiga_visual.ui.state import AppState
from fatiga_visual.ui.theme import (
    BG,
    TEXT_STRONG,
    bind_tree,
    fnt,
    get_work_area,
    icon_image,
    label,
)
from fatiga_visual.ui.views.main_view import MainView
from fatiga_visual.ui.views.recommendations_view import RecommendationsView
from fatiga_visual.ui.views.settings_view import SettingsView
from fatiga_visual.ui.views.stats_view import StatsView
from fatiga_visual.ui.widgets.camera_indicator import CameraIndicator
from fatiga_visual.ui.widgets.desktop_alerts import DesktopAlerts
from fatiga_visual.ui.widgets.session_summary import SessionSummaryWindow, should_show_summary

TABS = (
    ("monitoring", "Monitoreo"),
    ("stats", "Estadisticas"),
    ("recommendations", "Recomendaciones"),
    ("settings", "Ajustes"),
)

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
WS_EX_TOPMOST = 0x00000008
HWND_NOTOPMOST = -2


class MainWindow(ctk.CTk):
    DASHBOARD_POLL_MS = 250
    DASHBOARD_WAKE_EVENT = "<<StateUpdate>>"

    def __init__(self, state: AppState, repository=None):
        super().__init__(fg_color=BG)
        self.app_state = state
        self.repository = repository
        self.title("Blinky")
        self.overrideredirect(True)
        self.resizable(False, False)
        left, top, right, bottom = get_work_area()
        x = left + (right - left - 1512) // 2
        y = top + (bottom - top - 1000) // 2
        self._normal_geometry = f"1512x1000+{x}+{y}"
        self.geometry(self._normal_geometry)
        self.configure(fg_color=BG)

        self._views = {}
        self._current = None
        self._tab_buttons = {}
        self._drag_offset = (0, 0)
        self._tick_job = None
        self._poll_job = None
        self._pending_borderless = False
        self._state_wakeup_bound = False
        self._summary = None

        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Map>", self._on_map)
        self._build_bar()
        self._content = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self._content.pack(fill="both", expand=True)

        self.show("monitoring")
        self.desktop_alerts = DesktopAlerts(self, state, on_open_app=self.bring_to_front)
        self.camera_indicator = CameraIndicator(self, state, on_open=self._restore_from_indicator)
        self.bind("<Unmap>", self._on_visibility_change, add="+")
        self._bind_state_wakeup()
        self._tick_job = self.after(1000, self._tick)
        self._poll_job = self.after(self.DASHBOARD_POLL_MS, self._poll_state)

    def _build_bar(self):
        bar = ctk.CTkFrame(self, fg_color="#ffffff", corner_radius=0, height=50)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        brand = ctk.CTkFrame(bar, fg_color="transparent")
        brand.pack(side="left", padx=20)

        mark = ctk.CTkFrame(brand, width=32, height=32, fg_color="#6357dc", corner_radius=9)
        mark.pack(side="left", padx=(0, 10))
        mark.pack_propagate(False)
        ctk.CTkLabel(
            mark, text="", image=icon_image("eye", 21, "#ffffff", 1.8), fg_color="#6357dc"
        ).place(relx=0.5, rely=0.5, anchor="center")

        label(brand, "Blinky", 15, TEXT_STRONG, True, bg="#ffffff").pack(side="left")
        separator = ctk.CTkFrame(brand, width=1, height=18, fg_color="#dde1e9", corner_radius=0)
        separator.pack(side="left", padx=9)
        label(brand, "Monitor de fatiga ocular", 13, "#667087", bg="#ffffff").pack(side="left")

        nav = ctk.CTkFrame(bar, fg_color="transparent")
        nav.pack(side="left", padx=(26, 0))
        for key, text in TABS:
            button = ctk.CTkButton(
                nav,
                text=text,
                command=lambda selected=key: self.show(selected),
                height=38,
                width=126 if key != "recommendations" else 168,
                corner_radius=8,
                fg_color="transparent",
                hover_color="#f2f2f8",
                text_color="#6b7385",
                font=fnt(12, True),
            )
            button.pack(side="left", padx=(0, 4))
            self._tab_buttons[key] = button

        controls = ctk.CTkFrame(bar, fg_color="transparent", corner_radius=0)
        controls.pack(side="right", fill="y")
        ctk.CTkButton(
            controls,
            text="",
            image=icon_image("minimize", 19, "#667087", 1.9),
            command=self._minimize,
            width=52,
            height=50,
            corner_radius=0,
            fg_color="transparent",
            hover_color="#edf0f5",
        ).pack(side="left")
        ctk.CTkButton(
            controls,
            text="",
            image=icon_image("close", 18, "#667087", 1.9),
            command=self._close,
            width=52,
            height=50,
            corner_radius=0,
            fg_color="transparent",
            hover_color="#e85555",
        ).pack(side="left")

        border = ctk.CTkFrame(self, height=1, fg_color="#e4e8f1", corner_radius=0)
        border.pack(fill="x")

        self._make_draggable(brand)

    def _make_view(self, key):
        if key == "monitoring":
            return MainView(
                self._content,
                self.app_state,
                on_stats=lambda: self.show("stats"),
                on_recommendations=lambda: self.show("recommendations"),
            )
        if key == "stats":
            return StatsView(self._content, self.app_state, repository=self.repository)
        if key == "settings":
            return SettingsView(self._content, self.app_state)
        return RecommendationsView(self._content, self.app_state)

    def show(self, key):
        if self._current == key:
            return
        # Se construye la vista nueva antes de ocultar la actual: si algo falla
        # al crearla, la ventana no se queda en blanco (parecía un cierre).
        if key not in self._views:
            try:
                self._views[key] = self._make_view(key)
            except Exception:
                traceback.print_exc()
                return
        if self._current is not None:
            self._views[self._current].pack_forget()
        self._current = key
        self._views[key].pack(fill="both", expand=True)
        try:
            self._views[key].refresh()
        except Exception:
            traceback.print_exc()
        self._update_tabs()

    def _update_tabs(self):
        for key, button in self._tab_buttons.items():
            if key == self._current:
                button.configure(fg_color="#eeecff", text_color="#5a4fd1", hover_color="#e9e7ff")
            else:
                button.configure(fg_color="transparent", text_color="#6b7385", hover_color="#f2f2f8")

    def _bind_state_wakeup(self):
        """Despierta el hilo de Tk cuando llega un evento del bus."""
        if self._state_wakeup_bound:
            return

        def wakeup():
            try:
                self.event_generate(self.DASHBOARD_WAKE_EVENT, when="tail")
            except Exception:
                # Si la ventana ya no existe, el polling de respaldo evita fugas.
                pass

        self.bind(self.DASHBOARD_WAKE_EVENT, self._on_state_wakeup)
        self.app_state.wakeup = wakeup
        self._state_wakeup_bound = True

    def _on_state_wakeup(self, _event=None):
        self._flush_state_events()

    def _flush_state_events(self):
        seen = set()
        for topic in self.app_state.drain_events():
            if topic in seen:
                continue
            seen.add(topic)
            self._on_state(topic)
            if topic == "blink":
                self.after(180, self.app_state.release_blink_visual)

    def _on_state(self, topic):
        current = self._views.get(self._current)
        if current is not None:
            current.refresh(topic)
        alerts = getattr(self, "desktop_alerts", None)
        if alerts is not None:
            try:
                alerts.on_state(topic)
            except Exception:
                # Una notificación fallida no debe detener el panel, pero se
                # registra en consola para poder diagnosticarla.
                traceback.print_exc()
        if topic in ("camera", "presence", "break"):
            self._update_camera_indicator()

    def _is_minimized(self):
        try:
            return self.state() in ("iconic", "withdrawn")
        except Exception:
            return False

    def _is_in_background(self):
        """Minimizada, o con otra aplicación en primer plano.

        Las ventanas propias de Blinky (notificaciones, pausa, miniatura)
        comparten proceso, así que tocarlas no cuenta como segundo plano.
        """
        if self._is_minimized():
            return True
        if os.name != "nt":
            return False
        try:
            user32 = ctypes.windll.user32
            user32.GetForegroundWindow.restype = ctypes.c_void_p
            user32.GetWindowThreadProcessId.argtypes = (
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_ulong),
            )
            foreground = user32.GetForegroundWindow()
            if not foreground:
                return False
            pid = ctypes.c_ulong(0)
            user32.GetWindowThreadProcessId(foreground, ctypes.byref(pid))
            if pid.value != os.getpid():
                return True
            # Usar la propia miniatura (arrastrarla, retraerla) no es volver a Blinky.
            return self._is_indicator_handle(foreground, user32)
        except Exception:
            return False

    def _is_indicator_handle(self, handle, user32):
        indicator = getattr(self, "camera_indicator", None)
        window = getattr(indicator, "window", None)
        if window is None:
            return False
        try:
            user32.GetAncestor.restype = ctypes.c_void_p
            user32.GetAncestor.argtypes = (ctypes.c_void_p, ctypes.c_uint)
            own = user32.GetAncestor(window.winfo_id(), 2)
            return bool(own) and user32.GetAncestor(handle, 2) == own
        except Exception:
            return False

    def _update_camera_indicator(self):
        indicator = getattr(self, "camera_indicator", None)
        if indicator is None:
            return
        try:
            indicator.update(self.app_state.camera_on, self._is_in_background())
        except Exception:
            # La miniatura es informativa: un fallo no debe detener el panel.
            pass

    def _on_visibility_change(self, event=None):
        if event is not None and event.widget is not self:
            return
        # El estado "iconic" se aplica justo después del evento.
        self.after(50, self._update_camera_indicator)

    def _restore_from_indicator(self):
        if self._is_minimized():
            self.deiconify()
        self.show("monitoring")
        self.lift()
        self.focus_force()
        # Sin "-topmost": al restaurar desde minimizada la ventana se recrea
        # (overrideredirect) y el estilo "siempre encima" podía quedar pegado.
        # El clic en la miniatura da permiso para pasar al primer plano.
        self.after(150, self._bring_to_foreground)
        self.after(300, self._update_camera_indicator)

    def _bring_to_foreground(self):
        self.lift()
        if os.name != "nt":
            return
        try:
            handle, user32 = self._window_handle()
            user32.SetForegroundWindow.argtypes = (ctypes.c_void_p,)
            user32.SetForegroundWindow(handle)
        except Exception:
            pass

    def _clear_stuck_topmost(self):
        """Blinky nunca debe tapar a las demás apps de forma permanente."""
        if os.name != "nt":
            return
        try:
            handle, user32 = self._window_handle()
            if user32.GetWindowLongW(handle, GWL_EXSTYLE) & WS_EX_TOPMOST:
                user32.SetWindowPos(
                    handle,
                    HWND_NOTOPMOST,
                    0,
                    0,
                    0,
                    0,
                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
                )
        except Exception:
            pass

    def bring_to_front(self):
        """Muestra Blinky desde una notificación, aunque esté minimizada."""
        if self.state() == "iconic":
            self.deiconify()
        self.show("recommendations")
        self.lift()
        self.focus_force()

    def _poll_state(self):
        self._poll_job = None
        try:
            self._flush_state_events()
            self._update_camera_indicator()
            self._clear_stuck_topmost()
        finally:
            self._poll_job = self.after(self.DASHBOARD_POLL_MS, self._poll_state)

    def _tick(self):
        self._tick_job = None
        try:
            if self.app_state.tick():
                self.after(180, self.app_state.finish_blink)
            self._update_camera_indicator()
        finally:
            self._tick_job = self.after(1000, self._tick)

    def _make_draggable(self, widget):
        bind_tree(widget, "<ButtonPress-1>", self._drag_start)
        bind_tree(widget, "<B1-Motion>", self._drag_move)

    def _drag_start(self, event):
        self._drag_offset = (event.x_root - self.winfo_x(), event.y_root - self.winfo_y())

    def _drag_move(self, event):
        x = event.x_root - self._drag_offset[0]
        y = event.y_root - self._drag_offset[1]
        self.geometry(f"+{x}+{y}")
        self._normal_geometry = f"1512x1000+{x}+{y}"

    def _window_handle(self):
        user32 = ctypes.windll.user32
        user32.GetAncestor.restype = ctypes.c_void_p
        user32.GetAncestor.argtypes = (ctypes.c_void_p, ctypes.c_uint)
        user32.GetWindowLongW.restype = ctypes.c_long
        user32.GetWindowLongW.argtypes = (ctypes.c_void_p, ctypes.c_int)
        user32.SetWindowLongW.restype = ctypes.c_long
        user32.SetWindowLongW.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_long)
        user32.SetWindowPos.argtypes = (
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        )
        handle = user32.GetAncestor(self.winfo_id(), 2)
        return handle or self.winfo_id(), user32

    def _ensure_taskbar_entry(self):
        if os.name != "nt":
            return
        try:
            handle, user32 = self._window_handle()
            style = user32.GetWindowLongW(handle, GWL_EXSTYLE)
            style = (style | WS_EX_APPWINDOW) & ~WS_EX_TOOLWINDOW
            user32.SetWindowLongW(handle, GWL_EXSTYLE, style)
            user32.SetWindowPos(
                handle,
                0,
                0,
                0,
                0,
                0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED,
            )
        except Exception:
            pass

    def _minimize(self):
        # Una ventana overrideredirect NO tiene botón en la barra de tareas:
        # si se iconifica directamente queda inaccesible. Se vuelve normal,
        # se le asegura entrada en la barra y entonces sí se iconifica.
        if os.name == "nt":
            self.overrideredirect(False)
            self.update_idletasks()
            self._ensure_taskbar_entry()
        self._pending_borderless = True
        self.iconify()

    def _on_map(self, event):
        if event is None or event.widget is self:
            self.after(50, self._update_camera_indicator)
        if self._pending_borderless:
            self.after_idle(self._restore_borderless)

    def _restore_borderless(self):
        if not self._pending_borderless:
            return
        if self.state() != "normal":
            self.after(100, self._restore_borderless)
            return
        self._pending_borderless = False
        self.overrideredirect(True)
        self.geometry(self._normal_geometry)
        self._ensure_taskbar_entry()
        self.lift()
        self.focus_force()

    def _close(self):
        """Antes de cerrar muestra el resumen de la sesión (si duró ≥ 1 min)."""
        if self._summary is not None:
            return
        try:
            if should_show_summary(self.app_state):
                if self._is_minimized():
                    self.deiconify()
                self._summary = SessionSummaryWindow(
                    self,
                    self.app_state,
                    on_close_app=self.destroy,
                    on_keep_working=self._summary_closed,
                )
                return
        except Exception:
            traceback.print_exc()
        self.destroy()

    def _summary_closed(self):
        self._summary = None

    def destroy(self):
        for attribute in ("_tick_job", "_poll_job"):
            job = getattr(self, attribute)
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
                setattr(self, attribute, None)
        alerts = getattr(self, "desktop_alerts", None)
        if alerts is not None:
            alerts.close()
            self.desktop_alerts = None
        indicator = getattr(self, "camera_indicator", None)
        if indicator is not None:
            indicator.close()
            self.camera_indicator = None
        summary = getattr(self, "_summary", None)
        if summary is not None:
            summary.close()
            self._summary = None
        for view in list(self._views.values()):
            try:
                view.destroy()
            except Exception:
                pass
        self._views.clear()
        if self._state_wakeup_bound and getattr(self.app_state, "wakeup", None):
            self.app_state.wakeup = None
        super().destroy()
