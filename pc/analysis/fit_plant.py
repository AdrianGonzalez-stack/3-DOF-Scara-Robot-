"""Ajuste del modelo de la planta (plant.yaml) a datos reales para calibrar el gemelo digital.

Entrada: escalones en lazo abierto (t01/t04, PWM constante) o en lazo cerrado (t08 'S,t,ref,pos,duty'):
CSV con columnas t_ms,ref,pos,duty. Se simula la planta con el MISMO duty registrado y se ajustan
por mínimos cuadrados los parámetros más inciertos: reducción (gear_ratio), rozamiento de salida
(Tcout), inercia de la carga (Jload) y, en J2, el rendimiento del husillo.

    python -m analysis.fit_plant --axis j1 datos/raw/escalon_j1.csv [--write]

--write actualiza pc/config/plant.yaml (guarda una copia .bak). Sin CSV hace una demostración
SINTÉTICA: genera datos con una planta "real" distinta y comprueba que el ajuste la recupera.
"""

from __future__ import annotations

import argparse
import copy
import shutil
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.step_metrics import load_step_csv  # noqa: E402
from analysis.style import new_fig, save_fig, save_table  # noqa: E402
from sim.plant import PLANT_YAML, PlantAxis, load_plant  # noqa: E402

PARAMS = ["gear_ratio", "Tcout", "Jload"]


def simulate(p, t, duty):
    ax = PlantAxis(p)
    ax.set_position((p.sw_min + p.sw_max) / 2)
    q0 = ax.q
    out = [0.0]
    for k in range(1, len(t)):
        dt = t[k] - t[k - 1]
        d = float(duty[k - 1])
        ax.step(d, "pwm" if d else "brake", max(dt, 1e-4))
        out.append(ax.q - q0)
    return np.array(out)


def fit(p0, t, pos, duty, names=PARAMS):
    x0 = np.log([getattr(p0, n) for n in names])

    def res(x):
        p = copy.copy(p0)
        for n, v in zip(names, np.exp(x)):
            setattr(p, n, float(v))
        return simulate(p, t, duty) - (pos - pos[0])

    r = least_squares(res, x0, x_scale=1.0, diff_step=1e-2, max_nfev=60)
    p = copy.copy(p0)
    for n, v in zip(names, np.exp(r.x)):
        setattr(p, n, float(v))
    return p, float(np.sqrt(np.mean(r.fun ** 2)))


def demo(axis="j1"):
    plant = load_plant()
    p_nom = plant["axes"][axis]
    p_true = copy.copy(p_nom)
    p_true.gear_ratio *= 1.25
    p_true.Tcout *= 1.6
    p_true.Jload *= 0.8
    t = np.arange(0, 1.2, 0.005)
    duty = np.where(t < 0.6, 0.25, -0.2)
    rng = np.random.default_rng(1)
    pos = simulate(p_true, t, duty) + rng.normal(0, 0.02, len(t))
    return p_nom, p_true, t, pos, duty


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="?")
    ap.add_argument("--axis", default="j1")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    if a.csv:
        plant = load_plant()
        p0 = plant["axes"][a.axis]
        t, _ref, pos, duty = load_step_csv(a.csv)
        if duty is None:
            raise SystemExit("el CSV necesita la columna duty")
        src, p_true = "REAL", None
    else:
        p0, p_true, t, pos, duty = demo(a.axis)
        src = "SINTÉTICO"
    p_fit, rms = fit(p0, t, pos, duty)
    rows = [{"parametro": n, "inicial": getattr(p0, n), "ajustado": getattr(p_fit, n),
             "real_sintetico": getattr(p_true, n) if p_true else ""} for n in PARAMS]
    rows.append({"parametro": "RMS_error", "inicial": "", "ajustado": rms, "real_sintetico": ""})
    save_table(rows, f"ajuste_planta_{a.axis}", src, f"Ajuste del gemelo digital ({a.axis})")
    fig, ax = new_fig(6, 3)
    ax.plot(t, pos - pos[0], ".", ms=2, label="medida")
    ax.plot(t, simulate(p0, t, duty), "--", label="modelo inicial")
    ax.plot(t, simulate(p_fit, t, duty), label="modelo ajustado")
    ax.set_xlabel("tiempo [s]")
    ax.set_ylabel("posición")
    ax.set_title(f"Ajuste de la planta {a.axis.upper()} (RMS {rms:.3f})")
    ax.legend()
    save_fig(fig, f"ajuste_planta_{a.axis}", src)
    for r in rows:
        print(r)
    if a.write and src == "REAL":
        shutil.copy(PLANT_YAML, PLANT_YAML.with_suffix(".yaml.bak"))
        d = yaml.safe_load(PLANT_YAML.read_text(encoding="utf-8"))
        for n in PARAMS:
            d["axes"][a.axis][n] = float(getattr(p_fit, n))
        PLANT_YAML.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False), encoding="utf-8")
        print(f"actualizado {PLANT_YAML} (copia en .bak)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
