"""Regenera todas las figuras y tablas del informe (informe/figuras, informe/tablas) desde la simulación.

    python -m analysis.run_all [--quick] [--skip cad,montecarlo]

Pasos (cada uno es independiente; un fallo no detiene los demás):
  cinematica   kinematics_derivation: DH, matrices T, docs/KINEMATICS.md
  espacio      workspace: espacio de trabajo y prueba ida-vuelta FK/IK
  pid          identify_pid: identificación y comparación de PID (SIM)
  homing       homing_iso: repetibilidad del homing e ISO 9283 (plantillas/datos SINTÉTICOS si no hay REALES)
  trayectorias trajectories: movej frente a movel
  cad          sim.twin map: mapa de colisiones a partir del CAD
  montecarlo   sim.task_sim: tarea de apilado nominal + Monte Carlo
Resumen en informe/tablas/run_all.md.

--quick sobrescribe el mapa de colisiones y el Monte Carlo con versiones de baja resolución
(sirve para comprobar que todo funciona); para el informe, ejecutar sin --quick.
"""

from __future__ import annotations

import argparse
import importlib
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc"))

# (paso, módulo, función, argumentos); "--quick" solo se pasa en modo rápido
STEPS = [
    ("cinematica", "analysis.kinematics_derivation", "main", None),
    ("espacio", "analysis.workspace", "run", None),
    # Siempre completo (8 s): con --quick la fila "optimizado" saldría igual a la manual y la tabla
    # dejaría de coincidir con las ganancias de firmware/src/Params.cpp
    ("pid", "analysis.identify_pid", "main", []),
    ("homing", "analysis.homing_iso", "main", []),
    ("trayectorias", "analysis.trajectories", "main", []),
    ("cad", "sim.twin", "main", ["map", "--quick"]),
    # Z limitado a su velocidad REAL (t12) al maxduty por defecto del firmware (0,40): ciclo realista (ANALISIS_TIEMPO_Z.md)
    ("montecarlo", "sim.task_sim", "main", ["--quick", "--z-duty", "0.40"]),
    ("tiempo_z", "sim.task_sim", "main", ["--z-study"]),
]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="versiones rápidas (pid sin optimizar, mapa grueso, 8 Monte Carlo)")
    ap.add_argument("--skip", default="", help="pasos a omitir, separados por comas")
    a = ap.parse_args(argv)
    skip = {s.strip() for s in a.skip.split(",") if s.strip()}
    rows = []
    for name, mod, fn, args in STEPS:
        if name in skip:
            rows.append((name, "omitido", 0.0))
            continue
        if args is not None and not a.quick:
            args = [x for x in args if x != "--quick"]
        print(f"== {name}: {mod}.{fn}({' '.join(args or [])})", flush=True)
        t0 = time.time()
        try:
            f = getattr(importlib.import_module(mod), fn)
            rc = f() if args is None else f(args)
            st = "ok" if rc in (0, None) or isinstance(rc, dict) else f"código {rc}"
        except SystemExit as e:
            st = "ok" if e.code in (0, None) else f"código {e.code}"
        except Exception as e:  # noqa: BLE001 - se informa y se sigue
            traceback.print_exc()
            st = f"error: {type(e).__name__}: {e}"
        rows.append((name, st, time.time() - t0))
    md = ["# Figures and tables regenerated (run_all)", "", f"Mode: {'quick' if a.quick else 'full'}", "",
          "| step | result | time [s] |", "|---|---|---|"]
    md += [f"| {n} | {s} | {t:.1f} |" for n, s, t in rows]
    out = ROOT / "informe" / "tablas" / "run_all.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0 if all(s in ("ok", "omitido") for _, s, _ in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
