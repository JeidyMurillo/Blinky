"""Interfaz 4: Ajustes.

Qué va aquí:
- Ajustes de pausas y alertas con botones − / + (ver core/user_settings.py).
  Se guardan en blinky_prefs.json y se aplican en vivo, sin reiniciar.
- «Calibrar mis ojos»: pide al pipeline de visión un umbral EAR nuevo. Sirve
  cuando cambia la luz, la distancia a la cámara o la persona frente al PC.
"""

import customtkinter as ctk

from fatiga_visual.core.user_settings import (
    USER_SETTINGS,
    current_values,
    reset_user_settings,
    save_user_settings,
)
from fatiga_visual.ui.theme import (
    BG,
    BORDER,
    CARD,
    GREEN_TEXT,
    MUTED,
    MUTED_SOFT,
    PAD,
    PURPLE,
    PURPLE_DARK,
    PURPLE_SOFT,
    TEXT,
    TEXT_STRONG,
    card_frame,
    fnt,
    icon_image,
    label,
)
from fatiga_visual.vision.calibration import RECALIBRATE_TOPIC


def format_setting(setting, value):
    if setting.kind == "bool":
        return "Activado" if value else "Desactivado"
    return f"{int(value)} {setting.unit}".strip()


def step_value(setting, value, direction):
    """Valor tras pulsar − (direction=-1) o + (direction=1), dentro del rango."""
    number = int(value) + int(direction) * int(setting.step)
    return int(max(setting.minimum, min(setting.maximum, number)))


PHASE_IDLE = "idle"
PHASE_REQUESTED = "requested"
PHASE_RUNNING = "running"
PHASE_DONE = "done"


def calibration_available(state):
    status = getattr(state, "vision_status", None)
    if status is None:
        return False
    return getattr(status, "backend", "") != "simulated" and bool(getattr(status, "available", True))


def next_phase(phase, state):
    """Avanza pedida -> en curso -> lista según lo que publica la visión."""
    calibrating = bool(getattr(getattr(state, "vision_status", None), "calibrating", False))
    if phase == PHASE_REQUESTED and calibrating:
        return PHASE_RUNNING
    if phase == PHASE_RUNNING and not calibrating:
        return PHASE_DONE
    return phase


def calibration_text(state, phase=PHASE_IDLE):
    """Texto de estado de la calibración para la tarjeta de Ajustes."""
    status = getattr(state, "vision_status", None)
    if not calibration_available(state):
        return "La cámara real no está activa: la calibración no está disponible.", MUTED
    threshold = float(getattr(status, "threshold", 0.0) or 0.0)
    if phase == PHASE_RUNNING or (phase == PHASE_IDLE and getattr(status, "calibrating", False)):
        progress = int(round(float(getattr(state, "calibration_progress", 0.0)) * 100))
        return f"Calibrando… {progress} %. Mira de frente a la pantalla.", PURPLE
    if phase == PHASE_REQUESTED:
        if not getattr(status, "face_found", False):
            return "Esperando tu rostro frente a la cámara para calibrar…", PURPLE
        return "Calibración pedida. Mira de frente a la pantalla…", PURPLE
    if phase == PHASE_DONE:
        return f"Calibración lista. Umbral nuevo: {threshold:.3f}.", GREEN_TEXT
    if threshold:
        return f"Umbral actual de parpadeo: {threshold:.3f}.", MUTED
    return "", MUTED


class SettingsView(ctk.CTkFrame):
    def __init__(self, master, state):
        super().__init__(master, fg_color=BG)
        self.state = state
        self.settings = state.settings
        self.values = current_values(self.settings)
        self._value_labels = {}
        self._switches = {}
        self._calibration_phase = PHASE_IDLE

        page = ctk.CTkScrollableFrame(
            self,
            fg_color=BG,
            scrollbar_button_color="#dfe3ea",
            scrollbar_button_hover_color="#cfd5df",
        )
        page.pack(fill="both", expand=True, padx=(PAD - 6, PAD - 14))
        main = ctk.CTkFrame(page, fg_color="transparent")
        main.pack(fill="x", expand=True, pady=(22, 36))

        label(main, "AJUSTES", 11, "#6b5ce7", True, bg=BG).pack(anchor="w")
        label(main, "Configura Blinky a tu medida", 36, TEXT, True, bg=BG).pack(anchor="w", pady=(5, 0))
        label(
            main,
            "Los cambios se aplican al momento y se guardan en este equipo.",
            14,
            MUTED,
            bg=BG,
        ).pack(anchor="w", pady=(7, 0))

        columns = ctk.CTkFrame(main, fg_color="transparent")
        columns.pack(fill="x", pady=(24, 0))
        columns.grid_columnconfigure(0, weight=3, uniform="settings")
        columns.grid_columnconfigure(1, weight=2, uniform="settings")

        self._build_preferences(columns)
        self._build_calibration(columns)
        self.refresh()

    # ------------------------------------------------------------ ajustes
    def _build_preferences(self, parent):
        card = card_frame(parent)
        card.grid(row=0, column=0, sticky="new", padx=(0, 20))
        label(card, "Pausas y alertas", 15, TEXT_STRONG, True).pack(anchor="w", padx=20, pady=(18, 0))
        label(card, "Ajusta cuándo y cómo te avisa Blinky.", 11, MUTED_SOFT).pack(anchor="w", padx=20, pady=(3, 8))

        for index, setting in enumerate(USER_SETTINGS):
            if index:
                ctk.CTkFrame(card, height=1, fg_color="#eef0f5", corner_radius=0).pack(fill="x", padx=20)
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=10)
            text = ctk.CTkFrame(row, fg_color="transparent")
            text.pack(side="left", fill="x", expand=True)
            label(text, setting.title, 12, TEXT_STRONG, True).pack(anchor="w")
            label(text, setting.help, 10, MUTED, wrap=430).pack(anchor="w", pady=(2, 0))
            if setting.kind == "bool":
                switch = ctk.CTkSwitch(
                    row,
                    text="",
                    width=46,
                    progress_color=PURPLE,
                    command=lambda key=setting.key: self._toggle(key),
                )
                switch.pack(side="right")
                self._switches[setting.key] = switch
                continue
            controls = ctk.CTkFrame(row, fg_color="transparent")
            controls.pack(side="right")
            self._stepper_button(controls, "−", setting, -1).pack(side="left")
            value = label(controls, "", 12, TEXT_STRONG, True, anchor="center")
            value.configure(width=9)
            value.pack(side="left", padx=6)
            self._value_labels[setting.key] = value
            self._stepper_button(controls, "+", setting, 1).pack(side="left")

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.pack(fill="x", padx=20, pady=(10, 18))
        ctk.CTkButton(
            buttons,
            text="Guardar cambios",
            command=self._save,
            height=38,
            width=170,
            corner_radius=9,
            fg_color=PURPLE,
            hover_color=PURPLE_DARK,
            text_color="#ffffff",
            font=fnt(11, True),
        ).pack(side="left")
        ctk.CTkButton(
            buttons,
            text="Restablecer",
            command=self._reset,
            height=38,
            width=130,
            corner_radius=9,
            fg_color="#ffffff",
            hover_color="#f2f2f8",
            border_width=1,
            border_color=BORDER,
            text_color="#5a4fd1",
            font=fnt(11, True),
        ).pack(side="left", padx=(10, 0))
        self.status_label = label(buttons, "", 11, GREEN_TEXT, True)
        self.status_label.pack(side="left", padx=(14, 0))

    def _stepper_button(self, parent, text, setting, direction):
        return ctk.CTkButton(
            parent,
            text=text,
            command=lambda: self._step(setting, direction),
            width=34,
            height=32,
            corner_radius=8,
            fg_color=PURPLE_SOFT,
            hover_color="#e2deff",
            text_color=PURPLE_DARK,
            font=fnt(14, True),
        )

    def _step(self, setting, direction):
        self.values[setting.key] = step_value(setting, self.values[setting.key], direction)
        self._show_values()
        self._set_status("Cambios sin guardar.", MUTED)

    def _toggle(self, key):
        self.values[key] = bool(self._switches[key].get())
        self._set_status("Cambios sin guardar.", MUTED)

    def _show_values(self):
        for setting in USER_SETTINGS:
            value = self.values[setting.key]
            if setting.kind == "bool":
                switch = self._switches[setting.key]
                switch.select() if value else switch.deselect()
            else:
                self._value_labels[setting.key].configure(text=format_setting(setting, value))

    def _set_status(self, text, color=GREEN_TEXT):
        self.status_label.configure(text=text, fg=color)

    def _save(self):
        ok, _applied = save_user_settings(self.settings, self.values, bus=self.state.bus)
        self.values = current_values(self.settings)
        self._show_values()
        self.state.emit("recommendations")
        if ok:
            self._set_status("Guardado. Ya está activo.")
        else:
            self._set_status("Aplicado, pero no se pudo guardar en el disco.", "#b0473a")

    def _reset(self):
        ok, _defaults = reset_user_settings(self.settings, bus=self.state.bus)
        self.values = current_values(self.settings)
        self._show_values()
        self.state.emit("recommendations")
        self._set_status("Valores originales restablecidos." if ok else "No se pudo guardar.", GREEN_TEXT if ok else "#b0473a")

    # --------------------------------------------------------- calibración
    def _build_calibration(self, parent):
        card = card_frame(parent)
        card.grid(row=0, column=1, sticky="new")
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=20, pady=(18, 0))
        tile = ctk.CTkFrame(head, width=38, height=38, fg_color=PURPLE_SOFT, corner_radius=10)
        tile.pack(side="left")
        tile.pack_propagate(False)
        ctk.CTkLabel(
            tile, text="", image=icon_image("eye", 20, PURPLE_DARK, 1.8), fg_color=PURPLE_SOFT
        ).place(relx=0.5, rely=0.5, anchor="center")
        titles = ctk.CTkFrame(head, fg_color="transparent")
        titles.pack(side="left", padx=(12, 0))
        label(titles, "Calibrar mis ojos", 15, TEXT_STRONG, True).pack(anchor="w")
        label(titles, "Mejora la detección de parpadeos", 11, MUTED_SOFT).pack(anchor="w", pady=(2, 0))

        steps = (
            "Siéntate como trabajas normalmente, frente a la cámara.",
            "Pulsa «Calibrar ahora» y mira la pantalla con los ojos abiertos.",
            "En unos segundos Blinky guarda un umbral nuevo para ti.",
        )
        for index, text in enumerate(steps, start=1):
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=(12 if index == 1 else 6, 0))
            label(row, f"{index}.", 11, PURPLE, True).pack(side="left", anchor="n")
            label(row, text, 11, MUTED, wrap=300).pack(side="left", padx=(6, 0))
        label(
            card,
            "Hazlo de nuevo si cambias de lugar, de luz o de persona, o si notas que "
            "Blinky cuenta parpadeos de más o de menos.",
            10,
            MUTED_SOFT,
            wrap=360,
        ).pack(anchor="w", padx=20, pady=(12, 0))

        self.calibrate_button = ctk.CTkButton(
            card,
            text="Calibrar ahora",
            command=self._recalibrate,
            height=38,
            width=170,
            corner_radius=9,
            fg_color=PURPLE,
            hover_color=PURPLE_DARK,
            text_color="#ffffff",
            font=fnt(11, True),
        )
        self.calibrate_button.pack(anchor="w", padx=20, pady=(16, 0))
        self.calibration_label = label(card, "", 11, MUTED, True, wrap=360)
        self.calibration_label.pack(anchor="w", padx=20, pady=(10, 18))

    def _recalibrate(self):
        bus = getattr(self.state, "bus", None)
        if bus is None:
            self.calibration_label.configure(text="No hay pipeline de visión activo.", fg=MUTED)
            return
        self._calibration_phase = PHASE_REQUESTED
        bus.publish(RECALIBRATE_TOPIC)
        self.calibration_label.configure(text="Calibración pedida. Mira de frente a la pantalla…", fg=PURPLE)

    # ------------------------------------------------------------ refresco
    def refresh(self, topic=None):
        if topic is None:
            self.values = current_values(self.settings)
            self._show_values()
        if topic in (None, "vision", "tick"):
            self._calibration_phase = next_phase(self._calibration_phase, self.state)
            text, color = calibration_text(self.state, self._calibration_phase)
            if text:
                self.calibration_label.configure(text=text, fg=color)
