"""Single command that regenerates every table and figure of the report and the deck from the data available.

    python -m analysis.build_results            # simulation baseline + REAL overlays + deck (+ report if present)
    python -m analysis.build_results --fast     # skips the slow simulation steps (collision map, Monte Carlo)
    python -m analysis.build_results --no-sim   # only the REAL overlays (keeps the current simulation outputs)

Rules (D25):
- REAL data (datos/raw/, convention in pc/analysis/real_data.py and docs/RUNBOOK_MEDIDAS.md) replaces the
  simulation for the same item; where there is no real data the SIMULATION output stays, with its label.
- A figure is never mixed: e.g. if J1 has real step responses, pid_comparacion_j1.png shows ONLY the real ones.
  Tables carry the source per row (pid_comparacion.csv can have J1 REAL and J2 SIMULATION).
- informe/tablas/fuentes.json records, item by item, which source was used; check_final.py reads it.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc"))

from analysis import real_data as rd  # noqa: E402
from analysis.step_metrics import metrics  # noqa: E402
from analysis.style import FIG_DIR, TAB_DIR, new_fig, read_table, save_fig, save_table  # noqa: E402

PY = sys.executable
UNITS = {"j1": "deg", "j2": "mm", "j3": "deg"}
LABELS = {"manual": "Manual (hand-tuned)", "simc": "SIMC (lambda)", "zn": "Ziegler-Nichols", "itae": "ITAE-optimised",
          "firmware": "Firmware default (Params.cpp)", "tune": "robotctl tune", "step": "t08 step"}


def run_simulation(fast: bool) -> None:
    skip = "cad,montecarlo" if fast else ""
    cmd = [PY, "-m", "analysis.run_all"] + (["--skip", skip] if skip else [])
    print("== simulation baseline:", " ".join(cmd[1:]), flush=True)
    subprocess.run(cmd, cwd=ROOT / "pc", check=False)


# ---------------------------------------------------------------------------------------------------------- PID
def pid_overlay(found: dict, sources: dict) -> None:
    rows = read_table("pid_comparacion")
    out = []
    for ax in rd.AXES:
        files = found["t08"].get(ax, {})
        steps = {m: rd.parse_step(p) for m, p in files.items()}
        steps = {m: s for m, s in steps.items() if s is not None and len(s["t"]) > 5}
        if not steps:
            out += [r for r in rows if r["axis"] == ax]
            sources[f"pid_{ax}"] = "SIMULATION"
            _sim_curves(ax, [r for r in rows if r["axis"] == ax])
            continue
        fig, axp = new_fig(6, 3.4)
        curves = []
        for m, s in sorted(steps.items()):
            y0, target = rd.step_target(s)
            mm = metrics(s["t"], np.full_like(s["t"], target), s["pos"], y0=y0)
            g = s["gains"] or (float("nan"),) * 3
            out.append({"axis": ax, "method": m, "label": LABELS.get(m, m), "kp": g[0], "ki": g[1], "kd": g[2],
                        "rise_s": mm["t_subida_s"], "overshoot_pct": mm["sobreoscilacion_pct"],
                        "settling_s": mm["t_establec_2pct_s"], "e_ss": mm["error_estacionario"], "ITAE": mm["ITAE"],
                        "source": "REAL"})
            axp.plot(s["t"], s["pos"] - y0, label=LABELS.get(m, m), lw=2.2 if m == "itae" else 1.3)
            curves.append({"metodo": m, "label": LABELS.get(m, m), "kp": g[0], "ki": g[1], "kd": g[2],
                           "subida": mm["t_subida_s"], "sobre": mm["sobreoscilacion_pct"],
                           "establec": mm["t_establec_2pct_s"], "itae": mm["ITAE"],
                           "t": [round(float(v), 3) for v in s["t"][::2]],
                           "y": [round(float(v), 3) for v in (s["pos"] - y0)[::2]]})
        amp = float(np.median([rd.step_target(s)[1] - rd.step_target(s)[0] for s in steps.values()]))
        axp.axhline(amp, color="k", lw=0.7, ls=":")
        axp.set_xlabel("time [s]")
        axp.set_ylabel(f"position change [{UNITS[ax]}]")
        axp.set_title(f"{ax.upper()}: measured step responses (t08)")
        axp.legend()
        save_fig(fig, f"pid_comparacion_{ax}", "REAL", "robot, test t08")
        _write_curves(ax, "REAL", curves)
        sources[f"pid_{ax}"] = "REAL"
    for r in out:
        r.setdefault("source", "SIMULATION")
    save_table(out, "pid_comparacion", title="PID: compared tunings per axis (source per row)")


def _write_curves(ax: str, source: str, curves: list[dict]) -> None:
    (TAB_DIR / f"pid_curvas_{ax}.json").write_text(json.dumps({"axis": ax, "source": source, "curves": curves},
                                                              separators=(",", ":")), encoding="utf-8")


def _sim_curves(ax: str, rows: list[dict]) -> None:
    from analysis.identify_pid import COMPARED, closed_loop
    from sim.plant import load_plant
    p = load_plant()["axes"][ax]
    curves = []
    for r in rows:
        if r["method"] not in COMPARED:
            continue
        g = {k: float(r[k]) for k in ("kp", "ki", "kd")}
        t, y, _ = closed_loop(p, g, ax)
        idx = np.arange(0, len(t), 4)
        curves.append({"metodo": r["method"], "label": r["label"], "kp": g["kp"], "ki": g["ki"], "kd": g["kd"],
                       "subida": float(r["rise_s"]), "sobre": float(r["overshoot_pct"]),
                       "establec": float(r["settling_s"]), "itae": float(r["ITAE"]),
                       "t": [round(float(t[i]), 3) for i in idx], "y": [round(float(y[i]), 3) for i in idx]})
    _write_curves(ax, "SIMULATION", curves)


# ---------------------------------------------------------------------------------------------------------- homing / ISO
def homing_overlay(found: dict, sources: dict) -> None:
    from analysis.homing_iso import homing_stats
    data = {}
    for ax, paths in sorted(found["t06"].items()):
        shifts = [v for p in paths for v in rd.parse_homing(p)]
        if len(shifts) >= 2:
            data[ax] = np.array(shifts)
    if not data:
        sources["homing"] = "PENDING:t06"
        return
    rows = []
    fig, axh = new_fig(6, 3)
    for ax, v in data.items():
        st = homing_stats(v)
        rows.append({"axis": ax, **st})
        axh.plot(np.arange(1, len(v) + 1), v, "o-", ms=3, label=f"{ax}: σ={st['desv_tipica']:.3f} {UNITS[ax]}")
    axh.set_xlabel("homing #")
    axh.set_ylabel("zero shift [deg / mm]")
    axh.set_title("Homing repeatability (t06)")
    axh.legend()
    save_fig(fig, "homing_repetibilidad", "REAL", "robot, test t06")
    save_table(rows, "homing_repetibilidad", "REAL", "Homing repeatability (t06)")
    sources["homing"] = "REAL" if len(data) == 3 else f"REAL ({', '.join(data)}); PENDING:t06 for the rest"


def iso_overlay(found: dict, sources: dict) -> None:
    if not found["iso"]:
        sources["iso9283"] = "PENDING:t10"
        return
    from analysis.homing_iso import iso9283
    path = found["iso"][-1]
    text = path.read_text(encoding="utf-8").splitlines()
    tgt = [float(t.split("=")[1]) for t in text[0].split(":", 1)[1].split()[:3]]
    meas = np.array([[float(x) for x in ln.split(",")[1:4]] for ln in text[1:]
                     if ln and not ln.startswith(("#", "ciclo")) and ln.split(",")[1].strip()])
    if len(meas) < 2:
        sources["iso9283"] = "PENDING:t10"
        return
    r = iso9283(tgt, meas)
    save_table([r], "iso9283", "REAL", "Positioning accuracy (AP) and repeatability (RP), simplified ISO 9283")
    fig, ax = new_fig(4, 4)
    ax.scatter(meas[:, 0] - tgt[0], meas[:, 1] - tgt[1], s=12, label="measurements")
    ax.plot(0, 0, "k+", ms=12, label="target")
    ax.set_aspect("equal")
    ax.set_xlabel("Δx [mm]")
    ax.set_ylabel("Δy [mm]")
    ax.set_title(f"ISO 9283: AP={r['AP_mm']:.2f} mm, RP={r['RP_mm']:.2f} mm")
    ax.legend()
    save_fig(fig, "iso9283", "REAL", "robot, test t10")
    sources["iso9283"] = "REAL"


# ---------------------------------------------------------------------------------------------------------- Z cycle
def z_overlay(found: dict, sources: dict) -> None:
    legs = found["legs"]
    if not legs:
        sources["z_cycle"] = "PENDING:t12"
        return
    save_table([{k: v for k, v in g.items() if k != "file"} | {"file": Path(g["file"]).relative_to(ROOT).as_posix()}
                for g in legs], "z_ciclo_tramos", "REAL", "Z cycle legs (t12_z_ciclo)")
    summary = rd.z_speed_by_duty(legs)
    save_table(summary, "z_ciclo", "REAL", "Z speed by duty in COUNTS/s (t12; no mm/s until t07 gives counts/mm)")
    fig, ax = new_fig(5.5, 3.2)
    for d, mk in (("up", "^"), ("down", "v")):
        pts = [s for s in summary if s["dir"] == d]
        ax.plot([s["duty"] for s in pts], [s["mean_cps"] for s in pts], mk + "-", label=f"Z {d}")
    ax.set_xlabel("PWM duty")
    ax.set_ylabel("mean speed [encoder counts/s]")
    ax.set_title("Z axis open-loop speed (t12)")
    ax.legend()
    save_fig(fig, "z_ciclo", "REAL", "robot, test t12 (counts/s; mm/s PENDING:t07)")
    sources["z_cycle"] = "REAL"


# ---------------------------------------------------------------------------------------------------------- Z with elbow
def z_elbow_overlay(found: dict, sources: dict) -> None:
    """Z up with the elbow mounted (t13): position-time figure and mean speeds. Open loop, REAL data only."""
    runs = [r for r in (rd.parse_z_up(p) for p in found["t13"]) if r]
    fixed = next((r for r in runs if r["mode"] == "fixed"), None)
    ramp = next((r for r in runs if r["mode"] == "ramp" and r["end"] == "top"), None)
    if not fixed or not ramp:
        sources["z_elbow"] = "PENDING:t13"
        return

    def rate(r, mask):
        t, c = r["t"][mask], r["counts"][mask]
        return float((c[-1] - c[0]) / (t[-1] - t[0]))

    full = (ramp["t"] >= 4.0) & (ramp["counts"] <= ramp["fast_counts"])       # after the 3 s duty ramp
    slow = ramp["counts"] >= ramp["fast_counts"] * 1.02                       # back at 0.35, up to the switch
    rows = []
    for key, duty, r, mask in (("low_035", 0.35, fixed, fixed["t"] >= 0), ("high_095", 0.95, ramp, full),
                               ("top_035", 0.35, ramp, slow)):
        rows.append({"key": key, "duty": duty, "mean_cps": round(rate(r, mask)),
                     "counts": round(float(r["counts"][mask][-1] - r["counts"][mask][0])),
                     "time_s": round(float(r["t"][mask][-1] - r["t"][mask][0]), 1),
                     "file": Path(r["file"]).relative_to(ROOT).as_posix()})
    save_table(rows, "z_codo", "REAL", "Z up with the elbow mounted (t13_z_tope, open loop)")

    fig, ax = new_fig(6.4, 3.1)
    ax.plot(fixed["t"], fixed["counts"] / 1000, label="with elbow: PWM 0.35 from the bottom switch")
    ax.plot(ramp["t"], ramp["counts"] / 1000, label="with elbow: ramp 0.35→0.95, then 0.35, to the top switch")
    legs = [g for g in found["legs"] if g["dir"] == "up" and round(g["duty"], 2) == 0.35]
    if legs:
        cps = legs[-1]["mean_cps"]
        tmax = float(fixed["counts"][-1]) / cps
        ax.plot([0, tmax], [0, cps * tmax / 1000], ls="--", color="#4f8a3a", label="without elbow: PWM 0.35 (t12 mean)")
    if fixed["end"] == "timeout":
        ax.annotate("stopped by the test time limit", (fixed["t"][-1], fixed["counts"][-1] / 1000), xytext=(-22, 0),
                    textcoords="offset points", ha="right", va="center", fontsize=7, color="#1f4e79")
    ax.set_xlabel("time from the start of the run [s]")
    ax.set_ylabel("counts climbed [thousands]")
    ax.set_title("Z axis going up, open loop")
    ax.legend(loc="lower right", fontsize=7)
    save_fig(fig, "z_codo", "REAL", "robot, tests t12 and t13")
    sources["z_elbow"] = "REAL"


# ---------------------------------------------------------------------------------------------------------- calibration / task
def calibration_overlay(found: dict, sources: dict) -> None:
    cal = [c for p in found["t07"] for c in rd.parse_cal(p)]
    cpr = [c for p in found["t02"] for c in rd.parse_counts_per_rev(p)]
    med = found["medidas"]
    rows = []
    for ax in rd.AXES:
        c = [x for x in cal if x["axis"] == ax]
        r = [x for x in cpr if x["axis"] == ax]
        rows.append({"axis": ax,
                     "cpu": c[-1]["cpu"] if c else "PENDING:t07",
                     "gear_equiv": c[-1]["gear_equiv"] if c else "PENDING:t07",
                     "encdir": c[-1]["encdir"] if c else "PENDING:t07",
                     "counts_per_output_rev": r[-1]["counts_per_output_rev"] if r else "PENDING:t07"})
    if cal or cpr or med:
        save_table(rows, "calibracion", "REAL", "Calibration (t02/t07) and hand measurements")
        sources["calibration"] = "REAL" if all(isinstance(r["cpu"], float) for r in rows) else "REAL (partial); PENDING:t07"
    else:
        sources["calibration"] = "PENDING:t07"
    task = med.get("tarea") if isinstance(med, dict) else None
    if task:
        save_table([{"metric": k, "value": v} for k, v in task.items()], "tarea_real", "REAL", "Stacking task on the robot")
        sources["task"] = "REAL"
    else:
        sources["task"] = "PENDING:task"


# ---------------------------------------------------------------------------------------------------------- main
def rebuild_outputs(deck: bool, report: bool) -> None:
    pres = ROOT / "docs" / "presentacion"
    if deck:
        for script in ("deck_data.py", "construir_deck.py"):
            print(f"== deck: {script}", flush=True)
            subprocess.run([PY, script], cwd=pres, check=False)
    build = ROOT / "informe" / "report" / "build_report.py"
    if report and build.exists():
        print("== report: build_report.py", flush=True)
        subprocess.run([PY, str(build)], cwd=build.parent, check=False)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=str(rd.RAW), help="folder with the real data (default datos/raw)")
    ap.add_argument("--fast", action="store_true", help="skip the slow simulation steps (collision map, Monte Carlo)")
    ap.add_argument("--no-sim", action="store_true", help="do not regenerate the simulation baseline")
    ap.add_argument("--no-deck", action="store_true")
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args(argv)
    if not a.no_sim:
        run_simulation(a.fast)
    found = rd.discover(Path(a.raw))
    sources: dict[str, str] = {}
    for step in (pid_overlay, homing_overlay, iso_overlay, z_overlay, z_elbow_overlay, calibration_overlay):
        step(found, sources)
    sources["identification"] = "SIMULATION (real open-loop identification: optional, see RUNBOOK §8)"
    sources["trajectories"] = "SIMULATION (t11 logs are not parsed yet)"
    sources["monte_carlo"] = "SIMULATION (digital twin; by definition)"
    (TAB_DIR / "fuentes.json").write_text(json.dumps(sources, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    rebuild_outputs(not a.no_deck, not a.no_report)
    print("\nSources used:")
    for k, v in sources.items():
        print(f"  {k:15s} {v}")
    print(f"\nFigures: {FIG_DIR}\nTables:  {TAB_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
