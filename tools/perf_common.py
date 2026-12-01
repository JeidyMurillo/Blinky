"""Utilidades compartidas por los benchmarks de Blinky.

No usamos psutil para no añadir dependencias al proyecto: la CPU del proceso
sale de `time.process_time()` (en Windows incluye todos los hilos) y la RAM de
contadores nativos o de /proc. Las mediciones son del proceso, no del sistema.
"""

import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "src"))

try:
    from ruamel.yaml import YAML

    def load_values(path=None):
        target = Path(path) if path else ROOT / "app" / "config" / "settings.yaml"
        with Path(target).open("r", encoding="utf-8") as file:
            return YAML(typ="safe").load(file.read()) or {}

except Exception:  # pragma: no cover - ruamel.yaml es dependencia declarada
    def load_values(path=None):
        target = Path(path) if path else ROOT / "app" / "config" / "settings.yaml"
        text = Path(target).read_text(encoding="utf-8")
        try:
            import yaml

            return yaml.safe_load(text) or {}
        except Exception:
            return {}


def deep_update(target, overrides):
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            deep_update(target[key], value)
        else:
            target[key] = value
    return target


def rss_bytes():
    """Resident Set Size actual en bytes (0 si la plataforma no lo expone)."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class MemoryCounters(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            counters = MemoryCounters()
            counters.cb = ctypes.sizeof(MemoryCounters)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            process = kernel32.GetCurrentProcess()
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.c_void_p,
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            if psapi.GetProcessMemoryInfo(process, ctypes.byref(counters), counters.cb):
                return int(counters.WorkingSetSize)
        except Exception:
            return 0
    if sys.platform.startswith("linux"):
        try:
            with open("/proc/self/statm", "r", encoding="ascii") as file:
                return int(file.read().split()[1]) * os.sysconf("SC_PAGE_SIZE")
        except Exception:
            return 0
    return 0


class ResourceSampler:
    """Mide CPU y RSS del proceso en segundo plano durante una prueba."""

    def __init__(self, interval=0.1):
        self.interval = interval
        self._stop = threading.Event()
        self._thread = None
        self._cpu_start = 0.0
        self._cpu_end = 0.0
        self._rss_start = 0
        self._rss_peak = 0

    def start(self):
        self._cpu_start = time.process_time()
        self._rss_start = rss_bytes()
        self._rss_peak = self._rss_start
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        self._cpu_end = time.process_time()
        self._rss_peak = max(self._rss_peak, rss_bytes())
        return self

    def _run(self):
        while not self._stop.wait(self.interval):
            self._rss_peak = max(self._rss_peak, rss_bytes())

    def summary(self, wall_seconds):
        cpu_seconds = max(0.0, self._cpu_end - self._cpu_start)
        wall = max(1e-6, wall_seconds)
        return {
            "wall_seconds": round(wall, 2),
            "cpu_seconds": round(cpu_seconds, 2),
            "cpu_cores_equivalent": round(cpu_seconds / wall, 3),
            "cpu_percent_of_one_core": round(100.0 * cpu_seconds / wall, 1),
            "rss_start_mb": round(self._rss_start / (1024 * 1024), 1),
            "rss_peak_mb": round(self._rss_peak / (1024 * 1024), 1),
        }


def percentile(values, fraction):
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round((len(ordered) - 1) * fraction)))
    return ordered[index]


def write_json(path, payload):
    import json

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
