"""Fuentes de datos y grafo de ejecución del sistema.

- pipeline.py: visión + exposición + motor de decisión sobre el bus.
- simulated.py: fuente demo (mismos eventos EventBus, sin hardware).
- real_pipeline.py: grafo real completo (IoT + visión + exposición + motor +
  storage + UI), arrancado automáticamente sin intervención manual.
- iot.py / storage_wiring.py: cableado del ESP32 y de SQLite al bus.
"""

from fatiga_visual.runtime.pipeline import RuntimePipeline
from fatiga_visual.runtime.real_pipeline import RealPipeline
from fatiga_visual.runtime.simulated import SimulatedPipeline

__all__ = ["RuntimePipeline", "RealPipeline", "SimulatedPipeline"]
