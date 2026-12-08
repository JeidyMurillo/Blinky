import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fatiga_visual.core.config import DEFAULTS
from fatiga_visual.core.models import AmbientReading
from fatiga_visual.ui.panels.ambient_panel import AmbientPanel, AmbientStrip


class FakeLabel:
    """Sustituye a CTkLabel para probar refresh() sin abrir una ventana."""

    def __init__(self):
        self.text = ""
        self.fg = ""

    def configure(self, **kwargs):
        if "text" in kwargs:
            self.text = kwargs["text"]
        if "fg" in kwargs:
            self.fg = kwargs["fg"]


class AmbientPanelTests(unittest.TestCase):
    def _panel(self):
        # __new__ evita construir widgets Tk: solo necesitamos las etiquetas.
        panel = AmbientPanel.__new__(AmbientPanel)
        panel.temperature = FakeLabel()
        panel.lux = FakeLabel()
        panel.humidity = FakeLabel()
        panel.status = FakeLabel()
        return panel

    def test_shows_humidity_next_to_temperature_and_lux(self):
        panel = self._panel()
        reading = AmbientReading(
            timestamp=datetime(2026, 1, 1, 12, 0, 0),
            lux=420.0,
            temperature_c=23.4,
            humidity=48.0,
            connected=True,
        )

        panel.refresh(reading)

        self.assertEqual(panel.temperature.text, "23.4")
        self.assertEqual(panel.lux.text, "420")
        self.assertEqual(panel.humidity.text, "48")
        self.assertEqual(panel.status.text, "Conectado")

    def test_missing_node_shows_placeholders(self):
        panel = self._panel()

        panel.refresh(None)

        self.assertEqual(panel.temperature.text, "--")
        self.assertEqual(panel.lux.text, "--")
        self.assertEqual(panel.humidity.text, "--")
        self.assertEqual(panel.status.text, "Sin datos")

    def test_disconnected_node_shows_placeholders(self):
        panel = self._panel()
        reading = AmbientReading(
            timestamp=datetime(2026, 1, 1, 12, 0, 0),
            lux=420.0,
            temperature_c=23.4,
            humidity=48.0,
            connected=False,
        )

        panel.refresh(reading)

        self.assertEqual(panel.humidity.text, "--")
        self.assertEqual(panel.status.text, "Sin datos")


class AmbientStripTests(unittest.TestCase):
    def _strip(self):
        strip = AmbientStrip.__new__(AmbientStrip)
        strip.settings = None
        strip.temperature = FakeLabel()
        strip.temperature_note = FakeLabel()
        strip.humidity = FakeLabel()
        strip.humidity_note = FakeLabel()
        strip.lux = FakeLabel()
        strip.lux_note = FakeLabel()
        return strip

    def test_strip_shows_all_three_sensor_values(self):
        strip = self._strip()
        reading = AmbientReading(
            timestamp=datetime(2026, 1, 1, 12, 0, 0),
            lux=420.0,
            temperature_c=23.4,
            humidity=48.0,
            connected=True,
        )

        strip.refresh(reading)

        self.assertEqual(strip.temperature.text, "23.4")
        self.assertEqual(strip.humidity.text, "48")
        self.assertEqual(strip.lux.text, "420")
        self.assertEqual(strip.temperature_note.text, "Óptima")
        self.assertEqual(strip.humidity_note.text, "Confortable")
        self.assertEqual(strip.lux_note.text, "Adecuada")

    def test_strip_without_node_shows_placeholders(self):
        strip = self._strip()

        strip.refresh(None)

        self.assertEqual(strip.temperature.text, "--")
        self.assertEqual(strip.humidity.text, "--")
        self.assertEqual(strip.lux.text, "--")
        self.assertEqual(strip.temperature_note.text, "Sin datos")
        self.assertEqual(strip.humidity_note.text, "Sin datos")
        self.assertEqual(strip.lux_note.text, "Sin datos")

    def _refresh_at(self, temperature_c, humidity, lux):
        strip = self._strip()
        strip.refresh(AmbientReading(
            timestamp=datetime(2026, 1, 1, 12, 0, 0),
            lux=lux,
            temperature_c=temperature_c,
            humidity=humidity,
            connected=True,
        ))
        return strip

    def test_strip_says_direction_below_inside_and_above_each_threshold(self):
        t = DEFAULTS["thresholds"]
        below = self._refresh_at(t["temperature_min"] - 1, t["humidity_min"] - 1, t["lux_min"] - 1)
        inside = self._refresh_at(t["temperature_min"], t["humidity_max"], t["lux_min"])
        above = self._refresh_at(t["temperature_max"] + 1, t["humidity_max"] + 1, t["lux_max"] + 1)

        self.assertEqual(below.temperature_note.text, "Baja: sube la temperatura")
        self.assertEqual(below.humidity_note.text, "Baja: aire seco")
        self.assertEqual(below.lux_note.text, "Baja: aumenta la luz")
        self.assertEqual(inside.temperature_note.text, "Óptima")
        self.assertEqual(inside.humidity_note.text, "Confortable")
        self.assertEqual(inside.lux_note.text, "Adecuada")
        self.assertEqual(above.temperature_note.text, "Alta: ventila o enfría")
        self.assertEqual(above.humidity_note.text, "Alta: ventila el espacio")
        self.assertEqual(above.lux_note.text, "Alta: reduce el brillo")

    def test_strip_keeps_last_values_when_node_is_offline(self):
        strip = self._strip()
        reading = AmbientReading(
            timestamp=datetime(2026, 1, 1, 12, 0, 0),
            lux=420.0,
            temperature_c=23.4,
            humidity=48.0,
            connected=False,
        )

        strip.refresh(reading)

        self.assertEqual(strip.temperature.text, "23.4")
        self.assertEqual(strip.humidity.text, "48")
        self.assertEqual(strip.lux.text, "420")
        self.assertEqual(strip.temperature_note.text, "Sin señal")
        self.assertEqual(strip.humidity_note.text, "Sin señal")
        self.assertEqual(strip.lux_note.text, "Sin señal")


if __name__ == "__main__":
    unittest.main()
