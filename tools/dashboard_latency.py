"""Mide el tiempo de despliegue del dashboard para SCRUM-47.

Ejecuta los 20 casos de app/tests/test_dashboard_cases.py varias veces y
registra el tiempo de cada caso (publicar el evento + refrescar el panel +
procesar Tk). Criterio del Acta: la alerta aparece en menos de 1 s en al
menos el 95 % de 20 pruebas.

Uso, desde la raíz del repositorio:
    python tools/dashboard_latency.py --runs 5 --out docs/evidencias/scrum47/dashboard_latency.json
"""
import argparse
import json
import os
import platform
import statistics
import sys
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app" / "tests"))

import test_dashboard_cases as cases  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=5, help="repeticiones de los 20 casos")
    parser.add_argument("--out", default="", help="archivo JSON con el resultado")
    args = parser.parse_args()

    samples = {}
    original = cases.DashboardCases.measure

    def measure(self, action):
        ms = original(self, action)
        samples.setdefault(self._testMethodName, []).append(ms)
        return ms

    cases.DashboardCases.measure = measure

    failures = 0
    for run in range(1, args.runs + 1):
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(cases.DashboardCases)
        with open(os.devnull, "w") as sink:
            result = unittest.TextTestRunner(verbosity=0, stream=sink).run(suite)
        bad = len(result.failures) + len(result.errors)
        failures += bad
        print(f"corrida {run}: {result.testsRun} casos, {bad} fallos, {len(result.skipped)} omitidos")

    def order(name):
        return int(name.split("_")[1][1:])

    per_case = {}
    for name in sorted(samples, key=order):
        values = samples[name]
        per_case[name] = {
            "n": len(values),
            "mean_ms": round(statistics.mean(values), 2),
            "max_ms": round(max(values), 2),
        }
        print(f"{name:62s} media {per_case[name]['mean_ms']:8.2f} ms  máx {per_case[name]['max_ms']:8.2f} ms")

    values = sorted(v for vs in samples.values() for v in vs)
    if not values:
        print("No se midió nada: revisa que Tk esté disponible.")
        return 1
    under = sum(v < 1000 for v in values)
    p95 = values[max(0, int(round(0.95 * len(values))) - 1)]
    summary = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "runs": args.runs,
        "measurements": len(values),
        "under_1s": under,
        "under_1s_pct": round(100.0 * under / len(values), 1),
        "p95_ms": round(p95, 2),
        "max_ms": round(values[-1], 2),
        "failures": failures,
        "per_case": per_case,
    }
    print(
        f"\n{len(values)} mediciones: {under} bajo 1 s ({summary['under_1s_pct']} %), "
        f"P95 {summary['p95_ms']} ms, máx {summary['max_ms']} ms, fallos {failures}"
    )
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Resultado guardado en {out}")
    return 0 if failures == 0 and under / len(values) >= 0.95 else 1


if __name__ == "__main__":
    sys.exit(main())
