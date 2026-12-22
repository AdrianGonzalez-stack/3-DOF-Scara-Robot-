"""Identificación del motor y diseño del PID (calculado y optimizado).

1. Identificación: escalón de PWM en lazo abierto -> velocidad de salida. Modelo
   G(s) = K·e^(−L·s) / (s·(τ·s + 1))  [unidades/s por unidad de duty]  (K, τ, L).
2. Diseño:
   - SIMC / lambda (Skogestad, proceso integrador con retardo y polo):
       Kc = 1 / (K·(τc + L)),  τI = 4(τc + L),  τD = τ   (forma serie -> paralelo)
   - Ziegler–Nichols de última ganancia a partir del modelo (Ku, Tu en la fase −180°).
   - Optimizado: minimiza ITAE + penalización de sobreoscilación (scipy, Nelder–Mead).
3. Comparación en lazo cerrado (PID idéntico al del firmware + planta pc/sim/plant.py):
   manual (valores por defecto del firmware) vs SIMC vs ZN vs optimizado.

Por defecto usa la planta SIMULADA (plant.yaml, ESTIMADA): resultados marcados SIM.
Con datos reales: --open-loop-csv <t08/tune>.csv (columnas t_ms,ref,pos,duty con ref constante).
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares, minimize

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.step_metrics import metrics  # noqa: E402
from analysis.style import new_fig, save_fig, save_table  # noqa: E402
from sim.fake_robot import DEFAULTS, Pid  # noqa: E402
from sim.plant import PlantAxis, load_plant  # noqa: E402

DT = 0.005
UNITS = {"j1": "deg", "j2": "mm", "j3": "deg"}
# Ajuste a mano inicial (antes de optimizar). El firmware usa ahora los valores OPTIMIZADOS.
MANUAL = {"j1": {"kp": 0.03, "ki": 0.02, "kd": 0.004}, "j2": {"kp": 0.18, "ki": 0.15, "kd": 0.0005},
          "j3": {"kp": 0.03, "ki": 0.02, "kd": 0.0005}}


def open_loop_step(p, duty=0.25, seconds=0.8):
    ax = PlantAxis(p)
    # cerca del extremo inferior: el escalón avanza en + y J1 solo tiene 43° de ventana (D17); desde el centro llegaría al tope
    ax.set_position(p.sw_min + 0.1 * (p.sw_max - p.sw_min))
    q0 = ax.q
    t, q = [0.0], [0.0]
    for k in range(int(seconds / DT)):
        ax.step(duty, "pwm", DT)
        if ax.q >= p.sw_max:                  # se para en el final de carrera, como en el robot (J1 recorre su ventana en < 0,8 s)
            break
        t.append((k + 1) * DT)
        q.append(ax.q - q0)
    return np.array(t), np.array(q)


def identify(t, q, duty):
    """Ajusta K, τ, L a la VELOCIDAD medida (derivada de la posición)."""
    v = np.gradient(q, t)

    def model(par, tt):
        K, tau, L = par
        x = np.clip(tt - L, 0, None)
        return K * duty * (1 - np.exp(-x / max(tau, 1e-4)))

    res = least_squares(lambda par: model(par, t) - v, x0=[max(float(v.max()), 1e-3) / duty, 0.05, 0.005],
                        bounds=([1e-6, 1e-4, 0.0], [1e7, 5.0, 0.2]))
    K, tau, L = res.x
    return {"K": float(K), "tau": float(tau), "L": float(L)}, model(res.x, t), v


def simc(m, tauc=None):
    K, tau, L = m["K"], m["tau"], max(m["L"], DT)
    tauc = tauc if tauc is not None else max(L, 0.08)
    Kc = 1.0 / (K * (tauc + L))
    tI, tD = 4 * (tauc + L), tau
    # serie -> paralelo
    f = 1 + tD / tI
    return {"kp": Kc * f, "ki": Kc / tI, "kd": Kc * tD}


def ziegler_nichols(m):
    K, tau, L = m["K"], m["tau"], max(m["L"], DT)
    # fase(ω) = −90° − atan(ωτ) − ωL = −180°
    f = lambda w: math.atan(w * tau) + w * L - math.pi / 2  # noqa: E731
    lo, hi = 1e-3, 1e4
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    w = math.sqrt(lo * hi)
    Ku = w * math.sqrt(1 + (w * tau) ** 2) / K
    Tu = 2 * math.pi / w
    kp = 0.6 * Ku
    return {"kp": kp, "ki": kp / (Tu / 2), "kd": kp * Tu / 8}


def closed_loop(p, gains, axis, amp=10.0, seconds=2.0, extra=None):
    c = dict(DEFAULTS[axis])
    c.update(gains)
    if extra:
        c.update(extra)
    ax = PlantAxis(p)
    ax.set_position((p.sw_min + p.sw_max) / 2)
    pid = Pid()
    y0 = ax.q
    pid.reset(0.0)
    t, y, u = [], [], []
    for k in range(int(seconds / DT)):
        meas = ax.q - y0
        d = pid.update(c, amp, meas, DT, c["ff"])
        ax.step(d, "pwm" if d else "brake", DT)
        t.append(k * DT)
        y.append(ax.q - y0)
        u.append(d)
    return np.array(t), np.array(y), np.array(u)


def cost(p, axis, g, amp=10.0):
    t, y, _ = closed_loop(p, g, axis, amp)
    m = metrics(t, np.full_like(t, amp), y, y0=0.0)
    return m["ITAE"] + 0.2 * max(0.0, m["sobreoscilacion_pct"] - 2.0) + 5 * m["error_estacionario"]


def optimize(p, axis, g0):
    keys = ("kp", "ki", "kd")
    x0 = np.log([max(g0[k], 1e-5) for k in keys])
    res = minimize(lambda x: cost(p, axis, dict(zip(keys, map(float, np.exp(x))))), x0, method="Nelder-Mead",
                   options={"maxiter": 150, "xatol": 1e-3, "fatol": 1e-4})
    return dict(zip(keys, map(float, np.exp(res.x))))


def optimize_multistart(p, axis, starts):
    """Nelder-Mead is local: run it from several starting points and keep the lowest cost (deterministic)."""
    best, best_c = None, float("inf")
    for g0 in starts:
        g = optimize(p, axis, g0)
        c = cost(p, axis, g)
        if c < best_c:
            best, best_c = g, c
    return best


# Method identifiers used in informe/tablas/pid_comparacion.csv (the report and the deck read them from there).
# "firmware" = the defaults compiled in firmware/src/Params.cpp (mirrored by sim.fake_robot.DEFAULTS; test_coherence
# checks it). It is evaluated on the same plant so the report can show what the robot runs today.
METHODS = (("manual", "Manual (hand-tuned)"), ("simc", "SIMC (lambda)"), ("zn", "Ziegler-Nichols"),
           ("itae", "ITAE-optimised"), ("firmware", "Firmware default (Params.cpp)"))
COMPARED = ("manual", "simc", "zn", "itae")   # the four tunings compared in the figures and in the deck


def run(source="SIMULATION", axes=("j1", "j2", "j3"), quick=False) -> list[dict]:
    plant = load_plant()
    rows, idrows = [], []
    for axis in axes:
        p = plant["axes"][axis]
        t, q = open_loop_step(p)
        m, vfit, v = identify(t, q, 0.25)
        idrows.append({"axis": axis, "K_units_s_per_duty": m["K"], "tau_s": m["tau"], "L_s": m["L"]})
        fig, ax = new_fig(5.5, 3)
        ax.plot(t, v, label="velocity (plant model)")
        ax.plot(t, vfit, "--", label=f"fit: K={m['K']:.0f}, τ={m['tau'] * 1000:.0f} ms, L={m['L'] * 1000:.1f} ms")
        ax.set_xlabel("time [s]")
        ax.set_ylabel(f"velocity [{UNITS[axis]}/s]")
        ax.set_title(f"{axis.upper()} identification (open-loop PWM step 0.25)")
        ax.legend()
        save_fig(fig, f"identificacion_{axis}", source, "estimated plant (plant.yaml)")
        gains = {"manual": MANUAL[axis], "simc": simc(m), "zn": ziegler_nichols(m)}
        gains["firmware"] = {k: DEFAULTS[axis][k] for k in ("kp", "ki", "kd")}
        gains["itae"] = gains["manual"] if quick else optimize_multistart(
            p, axis, (gains["simc"], gains["manual"], gains["firmware"]))
        fig, axp = new_fig(6, 3.4)
        for mid, label in METHODS:
            g = gains[mid]
            tt, y, _ = closed_loop(p, g, axis)
            mm = metrics(tt, np.full_like(tt, 10.0), y, y0=0.0)
            rows.append({"axis": axis, "method": mid, "label": label, "kp": g["kp"], "ki": g["ki"], "kd": g["kd"],
                         "rise_s": mm["t_subida_s"], "overshoot_pct": mm["sobreoscilacion_pct"],
                         "settling_s": mm["t_establec_2pct_s"], "e_ss": mm["error_estacionario"], "ITAE": mm["ITAE"]})
            if mid in COMPARED:
                axp.plot(tt, y, label=label, lw=2.2 if mid == "itae" else 1.3)
        axp.axhline(10, color="k", lw=0.7, ls=":")
        axp.set_xlabel("time [s]")
        axp.set_ylabel(f"position [{UNITS[axis]}]")
        axp.set_title(f"{axis.upper()}: 10 {UNITS[axis]} step, four PID tunings")
        axp.legend()
        save_fig(fig, f"pid_comparacion_{axis}", source, "estimated plant (plant.yaml)")
    save_table(idrows, "identificacion_motores", source, "Motor identification (integrator + first order + delay)")
    save_table(rows, "pid_comparacion", source, "PID: manual vs SIMC vs Ziegler-Nichols vs ITAE-optimised")
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="sin optimización (pruebas)")
    a = ap.parse_args(argv)
    for r in run(quick=a.quick):
        print(f"{r['axis']} {r['method']:7s} kp={r['kp']:.4f} ki={r['ki']:.4f} kd={r['kd']:.5f} "
              f"OS={r['overshoot_pct']:.1f}% ts={r['settling_s']:.3f}s ITAE={r['ITAE']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
