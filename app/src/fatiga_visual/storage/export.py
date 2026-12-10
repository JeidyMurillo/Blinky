"""Exportar el historial de sesiones a CSV (botón en Estadísticas).

El archivo usa `;` como separador, coma decimal y UTF-8 con BOM, para que
Excel en español lo abra con las columnas y las tildes bien.
"""

import csv
from datetime import datetime

COLUMNS = (
    ("Inicio", "started_at", "datetime"),
    ("Fin", "ended_at", "datetime"),
    ("Duración (min)", "duration_minutes", 1),
    ("Parpadeos", "blinks", 0),
    ("Ritmo medio (parpadeos/min)", "avg_blink_rate", 1),
    ("Duración media del parpadeo (ms)", "avg_blink_duration_ms", 0),
    ("PERCLOS medio (%)", "avg_perclos_pct", 1),
    ("Cierres largos", "long_closures", 0),
    ("Tiempo frente a la pantalla (min)", "exposure_minutes", 1),
    ("Mayor tiempo continuo (min)", "max_continuous_minutes", 1),
    ("Pausas", "breaks_taken", 0),
    ("Alertas", "alerts", 0),
)


def _parse(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        return None


def _minutes(seconds):
    return None if seconds is None else float(seconds) / 60.0


def session_row(session):
    """Valores derivados de una fila de Repository.session_history()."""
    start = _parse(session.get("started_at"))
    end = _parse(session.get("ended_at"))
    duration = (end - start).total_seconds() / 60.0 if start and end else None
    perclos = session.get("avg_perclos")
    return {
        "started_at": start,
        "ended_at": end,
        "duration_minutes": duration,
        "blinks": session.get("blinks"),
        "avg_blink_rate": session.get("avg_blink_rate"),
        "avg_blink_duration_ms": session.get("avg_blink_duration_ms"),
        "avg_perclos_pct": None if perclos is None else float(perclos) * 100.0,
        "long_closures": session.get("long_closures"),
        "exposure_minutes": _minutes(session.get("exposure_seconds")),
        "max_continuous_minutes": _minutes(session.get("max_continuous_seconds")),
        "breaks_taken": session.get("breaks_taken"),
        "alerts": session.get("alerts"),
    }


def format_cell(value, kind):
    if value is None:
        return ""
    if kind == "datetime":
        return value.strftime("%Y-%m-%d %H:%M")
    number = float(value)
    if kind == 0:
        return str(int(round(number)))
    return f"{number:.{kind}f}".replace(".", ",")


def write_sessions_csv(sessions, path):
    """Escribe las sesiones (más antigua primero). Devuelve cuántas filas."""
    rows = sorted(sessions, key=lambda item: (str(item.get("started_at") or ""), item.get("id") or 0))
    with open(path, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow([title for title, _key, _kind in COLUMNS])
        for session in rows:
            values = session_row(session)
            writer.writerow([format_cell(values[key], kind) for _title, key, kind in COLUMNS])
    return len(rows)


def export_sessions_csv(repository, path, limit=100000):
    """Lee todas las sesiones de SQLite y las guarda en `path`."""
    return write_sessions_csv(repository.session_history(limit=limit), path)
