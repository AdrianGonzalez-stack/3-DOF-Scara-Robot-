"""Simulación de la tarea (apilar cubos) y análisis Monte Carlo sobre la planta.

- run_task(): homing + programa (.rbt) en el simulador Python en proceso (tiempo simulado,
  determinista). Registra la trayectoria, el tiempo de ciclo, el error de posición del TCP en
  cada 'grip' (instante de coger/soltar) y, opcionalmente, la holgura mínima con el gemelo CAD.
- monte_carlo(): repite la tarea con la planta perturbada (rozamientos, holguras, inercias,
  rendimiento de la reductora, tensión de la fuente) dentro de márgenes ESTIMADOS.
  No se perturba la reductora ni el encoder: el firmware los calibra con 'cal'.

Salidas: informe/figuras/tarea_*.png, informe/tablas/montecarlo_tarea.md/.csv,
         pc/sim/viewer/trayectoria_demo.json (para el visor 3D).

Uso:  python -m sim.task_sim [--n 40] [--quick] [--program demo_stack] [--no-collision]
Todos los puntos y la altura de los cubos son de EJEMPLO (firmware/data): resultados de SIMULACIÓN.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import shutil
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc"))

from robotctl import kinematics as kn  # noqa: E402
from sim.fake_robot import NAMES, Axis, FakeRobot  # noqa: E402
from sim.plant import PlantAxis  # noqa: E402

DATA = ROOT / "firmware" / "data"
VIEWER = ROOT / "pc" / "sim" / "viewer"
REC_DT = 0.02          # s, muestreo de la trayectoria registrada
# Perturbaciones (factor multiplicativo uniforme en [1-r, 1+r]); márgenes ESTIMADOS
PERTURB = {"Tcout": 0.3, "Tcm": 0.3, "backlash": 0.5, "Jload": 0.2, "gear_eff": 0.1, "bm": 0.3}
VS_RANGE = (11.4, 12.6)  # V, fuente de laboratorio ±5 %


def perturbed_axes(robot: FakeRobot, rng: np.random.Generator | None, vs: float) -> None:
    """Sustituye la planta de cada eje por una perturbada (misma posición inicial)."""
    axes = []
    for name, old in zip(NAMES, robot.axes):
        p = robot.plantcfg["axes"][name]
        if rng is not None:
            p = dataclasses.replace(p, **{k: getattr(p, k) * rng.uniform(1 - r, 1 + r) for k, r in PERTURB.items()})
        axes.append(Axis(name, PlantAxis(p, vs)))
    robot.axes = axes


# ---------------------------------------------------------------------------------------------------------------
# Tarea parametrizada (nº y tamaño de cubos) y velocidad REAL de Z (fase 3, docs/ANALISIS_TIEMPO_Z.md)
# ---------------------------------------------------------------------------------------------------------------
STRIP_SUM = 265.15          # q1 + q3: cubos a escuadra con la mesa, codo + (D19)
PILE_Q = (175.0, -89.85)    # pila, codo − (D19)
D2_PICK = 20.0              # d2 de los puntos de EJEMPLO (firmware/data/points.csv)
J1_SOFT = (157.6, 192.7)    # límites blandos de J1 (D17)
GRIPPER_HALF_MM = 25.0      # media anchura de la carcasa de la pinza (D19)


def z_measured(path: Path | None = None) -> dict:
    import yaml
    from sim.plant import PLANT_YAML
    d = yaml.safe_load(Path(path or PLANT_YAML).read_text(encoding="utf-8"))
    return d["z_medida_t12"]


def z_speed_cps(duty: float, z: dict) -> float:
    """Velocidad REAL de Z (cuentas/s) a un duty: interpolación lineal entre los duties medidos en t12, tomando el
    sentido más lento (subida) para que la referencia sea alcanzable. Fuera del rango medido, extrapolación lineal."""
    pts = sorted((float(k), min(float(v["sube"]), float(v["baja"]))) for k, v in z["cps_por_duty"].items())
    (d0, c0), (d1, c1) = pts[0], pts[-1]
    return c0 + (c1 - c0) * (duty - d0) / (d1 - d0)


def cube_points(n: int) -> tuple[list[tuple], float]:
    """Puntos de EJEMPLO para n cubos en la franja «cubo a escuadra» (codo +) + la pila (codo −).
    Devuelve [(nombre, q1, d2, q3)] y la separación mínima entre cubos contiguos [mm]."""
    if n <= 3:
        q1s = [162.0 + 12.0 * i for i in range(n)]
    else:   # se reparte la ventana de J1 (con 0,4° de margen sobre los límites blandos)
        lo, hi = J1_SOFT[0] + 0.4, J1_SOFT[1] - 0.4
        q1s = [lo + (hi - lo) * i / (n - 1) for i in range(n)]
    pts = [(f"c{i + 1}", q1, D2_PICK, STRIP_SUM - q1) for i, q1 in enumerate(q1s)]
    pts.append(("pila", PILE_Q[0], D2_PICK, PILE_Q[1]))
    pts.append(("park", 175.0, 100.0, -30.0))
    g = kn.Geometry.load()
    xy = [kn.fk(g, q1, d2, q3)[:2] for _, q1, d2, q3 in pts[:n]]
    sep = min((math.dist(a, b) for a, b in zip(xy, xy[1:])), default=float("nan"))
    return pts, sep


def stack_program(n: int, cube_mm: float, approach: float, speed: float) -> str:
    """Igual que firmware/data/programs/demo_stack.rbt, para n cubos de cube_mm y aproximación approach."""
    out = [f"// GENERADO por task_sim (EJEMPLO): {n} cubos de {cube_mm:g} mm, aproximación {approach:g} mm",
           f"speed {speed:g}", "grip open"]
    for i in range(n):
        lvl = i * cube_mm
        out += [f"p go c{i + 1} {approach:g}", f"p gol c{i + 1} 0", "grip close", f"p gol c{i + 1} {approach:g}",
                f"p go pila {lvl + approach:g}", f"p gol pila {lvl:g}", "grip open", f"p gol pila {lvl + approach:g}"]
    out.append("p go park")
    return "\n".join(out) + "\n"


def task_config(n_cubes=3, cube_mm=25.0, approach=40.0, speed=40.0, z_duty=None, cpm=None) -> dict:
    """Programa, puntos y órdenes previas para run_task. z_duty=None: Z como en el firmware (vmax 15 mm/s);
    si no, la vmax de J2 se fija a la velocidad REAL de Z a ese duty (t12) con cpm cuentas/mm (PENDING:t07)."""
    pts, sep = cube_points(n_cubes)
    setup = []
    zinfo = {}
    if z_duty is not None:
        z = z_measured()
        cpm = float(cpm or z.get("cuentas_por_mm") or z["cuentas_por_mm_hipotesis"])
        v_mm = z_speed_cps(z_duty, z) / cpm
        # speed escala vmax de todos los ejes: se compensa para que Z vaya al 90 % de lo alcanzable a ese duty
        vmax_j2 = 0.9 * v_mm / (speed / 100.0)
        setup = [f"set j2 maxduty {min(z_duty, 0.95):g}", f"set j2 vmax {vmax_j2:.4f}", f"set j2 amax {max(4 * vmax_j2, 1):.3f}"]
        zinfo = {"z_duty": z_duty, "cpm": cpm, "z_cps": z_speed_cps(z_duty, z), "z_mm_s": 0.9 * v_mm}
    csv = "# GENERADO por task_sim (EJEMPLO)\n" + "".join(f"{nm},{q1:.3f},{d2:.3f},{q3:.3f},\n" for nm, q1, d2, q3 in pts)
    return {"program_name": "stack_gen", "program": stack_program(n_cubes, cube_mm, approach, speed), "points_csv": csv,
            "setup": setup, "n_cubes": n_cubes, "cube_mm": cube_mm, "approach": approach, "speed": speed,
            "min_sep_mm": sep, **zinfo}


def run_task(program: str = "demo_stack", seed: int | None = None, collision=None, max_s: float = 600.0,
             cfg: dict | None = None) -> dict:
    """Ejecuta homing + programa. seed=None: planta nominal. cfg (task_config): programa y puntos generados y
    órdenes previas (velocidad real de Z)."""
    tmp = tempfile.TemporaryDirectory(prefix="task_")
    shutil.copytree(DATA, Path(tmp.name) / "data")
    if cfg:
        (Path(tmp.name) / "data" / "points.csv").write_text(cfg["points_csv"], encoding="utf-8")
        (Path(tmp.name) / "data" / "programs" / f"{cfg['program_name']}.rbt").write_text(cfg["program"], encoding="utf-8")
        program = cfg["program_name"]
    robot = FakeRobot(data_dir=Path(tmp.name) / "data")
    rng = np.random.default_rng(seed) if seed is not None else None
    vs = float(rng.uniform(*VS_RANGE)) if rng is not None else robot.plantcfg["vs"]
    perturbed_axes(robot, rng, vs)

    grips = []
    orig_exec = robot.execute

    def spy(line, ch):
        if ch == "prog" and line.startswith("grip"):
            q, qr = robot.q(), robot.qref()
            p, pr = kn.fk(robot.geo, *q)[:3], kn.fk(robot.geo, *qr)[:3]
            grips.append({"t": robot.t, "cmd": line, "err_mm": math.dist(p, pr), "err_z_mm": p[2] - pr[2]})
        return orig_exec(line, ch)
    robot.execute = spy

    assert orig_exec("en", "usb") == "ok"
    assert orig_exec("home all", "usb") == "ok"
    t, q, nxt = [], [], 0.0
    while robot.state != "READY" and robot.t < 120:
        robot.tick()
    if robot.state != "READY":
        tmp.cleanup()
        return {"ok": False, "error": f"homing: {robot.state}", "seed": seed}
    for cmd in (cfg or {}).get("setup", []):
        r = orig_exec(cmd, "usb")
        if not r.startswith("ok"):
            tmp.cleanup()
            return {"ok": False, "error": f"{cmd}: {r}", "seed": seed}
    r = orig_exec(f"prog run {program}", "usb")
    if not r.startswith("ok"):
        tmp.cleanup()
        return {"ok": False, "error": r, "seed": seed}
    t0 = robot.t
    events = []
    while robot.t - t0 < max_s:
        robot.tick()
        if robot.t >= nxt:
            t.append(robot.t - t0)
            q.append(robot.q())
            nxt = robot.t + REC_DT
        if robot.events:
            events += robot.events
            robot.events = []
        if robot.prog is None and not robot.busy():
            break
    tmp.cleanup()
    for g in grips:
        g["t"] -= t0
    done = next((e for e in events if e.startswith("evt prog done")), None)
    err = next((e for e in events if e.startswith("evt prog error")), None)
    q = np.array(q)
    out = {"ok": done is not None and err is None, "seed": seed, "vs": vs, "cycle_s": robot.t - t0,
           "error": err, "grips": grips, "t": t, "q": q.tolist(),
           "grip_err_max_mm": max((g["err_mm"] for g in grips), default=float("nan")),
           "grip_err_mean_mm": float(np.mean([g["err_mm"] for g in grips])) if grips else float("nan"),
           "settle_timeouts": sum("settled=0" in e for e in events),
           "z_travel_mm": float(np.abs(np.diff(q[:, 1])).sum()) if len(q) > 1 else 0.0,
           "faults": [e for e in events if "fault" in e or "follow" in e][:3]}
    p = np.array([kn.fk(robot.geo, *qi)[:3] for qi in q]) if len(q) else np.zeros((0, 3))
    out["keepout_samples"] = int(sum(kn.in_keepout(robot.geo, *pi) for pi in p))
    if collision is not None and len(q):
        c = collision.check_trajectory([tuple(x) for x in q], step=5)
        out["clearance_min_mm"] = c["holgura_min_mm"]
        out["clearance_t_s"] = t[c["index"]] if c["index"] is not None else None
    return out


def _mc_one(args) -> dict:
    seed, cfg, max_s = args if isinstance(args, tuple) else (args, None, 600.0)
    r = run_task(seed=seed, cfg=cfg, max_s=max_s)
    r.pop("q", None)
    r.pop("t", None)
    return r


def monte_carlo(n: int = 40, workers: int | None = None, cfg: dict | None = None, max_s: float = 600.0) -> list[dict]:
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(_mc_one, [(s, cfg, max_s) for s in range(1, n + 1)]))


def _nominal_one(cfg: dict) -> dict:
    r = run_task(seed=None, cfg=cfg, max_s=cfg.get("max_s", 7200.0))
    keep = ("ok", "cycle_s", "grip_err_max_mm", "z_travel_mm", "settle_timeouts", "keepout_samples", "error", "faults")
    return {**{k: cfg[k] for k in ("n_cubes", "cube_mm", "approach", "speed", "z_duty", "cpm", "z_cps", "z_mm_s",
                                   "min_sep_mm") if k in cfg}, **{k: r.get(k) for k in keep}}


def z_study(duties=(0.35, 0.40, 0.60, 0.95), cubes=(2, 3, 4), approaches=(40.0, 15.0), cube_mm=25.0, speed=40.0,
            cpm=None, workers=None) -> list[dict]:
    """Tiempo de ciclo con la velocidad REAL de Z (t12) según duty, nº de cubos y altura de aproximación."""
    grid = []
    for d in duties:                                  # A) duty, 3 cubos, aproximación 40
        grid.append(task_config(3, cube_mm, 40.0, speed, d, cpm))
    for n in cubes:                                   # B) nº de cubos a 0,40 y 0,95
        for d in (0.40, 0.95):
            if n != 3:
                grid.append(task_config(n, cube_mm, 40.0, speed, d, cpm))
    for ap in approaches:                             # C) aproximación justa
        if ap != 40.0:
            for d in (0.40, 0.95):
                grid.append(task_config(3, cube_mm, ap, speed, d, cpm))
    grid.append(task_config(3, cube_mm, 40.0, speed, None))   # referencia: Z como en el firmware (15 mm/s)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(_nominal_one, grid))


def report(nominal: dict, runs: list[dict], cfg: dict | None = None) -> dict:
    from matplotlib.patches import Rectangle

    from analysis.style import new_fig, save_fig, save_table
    t, q =np.array(nominal["t"]), np.array(nominal["q"])
    fig, axs = new_fig(9, 5.5, 2, 2)
    for i, (lab, unit) in enumerate((("θ1", "deg"), ("d2", "mm"), ("θ3", "deg"))):
        ax = axs.flat[i]
        ax.plot(t, q[:, i])
        for gr in nominal["grips"]:
            ax.axvline(gr["t"], color="#999", lw=0.4)   # instantes de 'grip'
        ax.set_xlabel("t [s]")
        ax.set_ylabel(f"{lab} [{unit}]")
    g = kn.Geometry.load()
    p = np.array([kn.fk(g, *qi)[:3] for qi in q])
    ax = axs.flat[3]
    ax.plot(p[:, 0], p[:, 1])
    ax.add_patch(Rectangle((g.keep_xmin, g.keep_ymin), g.keep_xmax - g.keep_xmin, g.keep_ymax - g.keep_ymin,
                           fill=False, ls="--", color="#c0504d"))
    ax.set_aspect("equal")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("y [mm]")
    ax.set_title("TCP top view (– – keep-out zone)")
    save_fig(fig, "tarea_trayectoria", "SIMULATION", "demo_stack, EXAMPLE points, nominal plant")

    ok = [r for r in runs if r["ok"]]
    cyc = np.array([r["cycle_s"] for r in ok])
    gerr = np.array([r["grip_err_max_mm"] for r in ok])
    fig, axs = new_fig(9, 3.2, 1, 2)
    if len(ok):
        axs[0].hist(cyc, bins=12)
        axs[1].hist(gerr, bins=12)
    axs[0].set_xlabel("cycle time [s]")
    axs[1].set_xlabel("max TCP error when gripping/releasing [mm]")
    axs[0].set_ylabel("runs")
    save_fig(fig, "tarea_montecarlo", "SIMULATION", f"{len(runs)} runs, perturbed plant (ESTIMATED margins)")

    def pct(a, k):
        return float(np.percentile(a, k)) if len(a) else float("nan")
    # Machine-readable: the report and the deck read these keys from montecarlo_tarea.csv
    rows = [
        {"metric": "runs_ok", "value": len(ok), "description": "successful runs"},
        {"metric": "runs_total", "value": len(runs), "description": "Monte Carlo runs"},
        {"metric": "cycle_nominal_s", "value": round(nominal["cycle_s"], 1), "description": "nominal cycle time [s]"},
        {"metric": "cycle_mean_s", "value": round(float(cyc.mean()), 1) if len(cyc) else "nan", "description": "mean cycle time [s]"},
        {"metric": "cycle_std_s", "value": round(float(cyc.std()), 1) if len(cyc) else "nan", "description": "cycle time std [s]"},
        {"metric": "grip_err_nominal_max_mm", "value": round(nominal["grip_err_max_mm"], 2), "description": "max TCP error at grip/release, nominal [mm]"},
        {"metric": "grip_err_p95_mm", "value": round(pct(gerr, 95), 2), "description": "p95 of the max TCP error at grip/release [mm]"},
        {"metric": "settle_timeouts", "value": sum(r["settle_timeouts"] for r in runs), "description": "settle timeouts (total)"},
        {"metric": "keepout_samples", "value": nominal["keepout_samples"], "description": "TCP samples inside the keep-out zone (nominal)"},
    ]
    cfg = cfg or {}
    rows += [{"metric": "n_cubes", "value": cfg.get("n_cubes", 3), "description": "cubes stacked (EXAMPLE positions)"},
             {"metric": "cube_mm", "value": cfg.get("cube_mm", 25.0), "description": "cube edge [mm] (EXAMPLE)"},
             {"metric": "z_model", "value": (f"real_t12_duty_{cfg['z_duty']:g}" if cfg.get("z_duty") is not None else "firmware_vmax"),
              "description": (f"Z limited to its REAL speed at duty {cfg['z_duty']:g} ({cfg['z_cps']:.0f} counts/s; "
                              f"{cfg['cpm']:.0f} counts/mm hypothesis PENDING:t07)" if cfg.get("z_duty") is not None
                              else "Z at the firmware vmax (15 mm/s): much faster than the real Z (docs/ANALISIS_TIEMPO_Z.md)")}]
    if "clearance_min_mm" in nominal:
        rows.append({"metric": "clearance_min_mm", "value": round(nominal["clearance_min_mm"], 1),
                     "description": f"min clearance to the CAD along the task [mm] (t = {nominal['clearance_t_s']:.1f} s)"})
    fails = [r for r in runs if not r["ok"]]
    if fails:
        rows.append({"metric": "failures", "value": len(fails),
                     "description": "; ".join(f"seed {r['seed']}: {r['error']}" for r in fails[:5]).replace(",", " ")})
    save_table(rows, "montecarlo_tarea", "SIMULATION", "Stacking task: nominal simulation and Monte Carlo")
    VIEWER.mkdir(parents=True, exist_ok=True)
    (VIEWER / "trayectoria_demo.json").write_text(json.dumps(
        {"name": "demo_stack (SIMULATION, EXAMPLE points)", "t": [round(x, 3) for x in nominal["t"]],
         "q": [[round(v, 3) for v in qi] for qi in nominal["q"]]}, separators=(",", ":")), encoding="utf-8")
    return {"rows": rows}


def z_report(rows: list[dict]) -> None:
    """informe/tablas/tiempo_z.csv + informe/figuras/tiempo_z.png. Simulación de la tarea con la velocidad REAL de Z
    (t12, cuentas/s) convertida con la hipótesis de cuentas/mm (PENDING:t07): el origen es SIMULATION."""
    from analysis.style import new_fig, save_fig, save_table
    out = []
    for r in rows:
        out.append({"n_cubes": r["n_cubes"], "cube_mm": r["cube_mm"], "approach_mm": r["approach"],
                    "z_duty": r.get("z_duty", "firmware"), "z_counts_s": round(r["z_cps"]) if "z_cps" in r else "",
                    "counts_per_mm": r.get("cpm", ""), "z_mm_s": round(r["z_mm_s"], 2) if "z_mm_s" in r else 15.0,
                    "ok": r["ok"], "cycle_s": round(r["cycle_s"], 1), "z_travel_mm": round(r["z_travel_mm"], 1),
                    "z_time_s": round(r["z_travel_mm"] / r["z_mm_s"], 1) if r.get("z_mm_s") else "",
                    "min_cube_sep_mm": round(r["min_sep_mm"], 1), "grip_err_max_mm": round(r["grip_err_max_mm"], 2),
                    "error": (r["error"] or "").replace(",", " ")[:60]})
    save_table(out, "tiempo_z", "SIMULATION",
               "Stacking cycle time with the REAL Z speed (t12 counts/s; counts/mm hypothesis PENDING:t07)")
    fig, ax = new_fig(6, 3.4)
    for n in sorted({r["n_cubes"] for r in out}):
        pts = sorted((r["z_duty"], r["cycle_s"]) for r in out
                     if r["n_cubes"] == n and r["approach_mm"] == 40.0 and isinstance(r["z_duty"], float) and r["ok"])
        if pts:
            ax.plot([p[0] for p in pts], [p[1] / 60 for p in pts], "o-", label=f"{n} cubes")
    ref = [r for r in out if r["z_duty"] == "firmware"]
    if ref:
        ax.axhline(ref[0]["cycle_s"] / 60, color="k", ls=":", lw=0.8, label="Z at 15 mm/s (firmware vmax)")
    ax.set_xlabel("J2 PWM duty (maxduty)")
    ax.set_ylabel("cycle time [min]")
    ax.set_title("Stacking cycle vs Z speed (approach 40 mm)")
    ax.legend()
    cpm = next((r["counts_per_mm"] for r in out if r["counts_per_mm"]), "?")
    save_fig(fig, "tiempo_z", "SIMULATION", f"Z speed REAL (t12) / {cpm} counts/mm (hypothesis, PENDING:t07)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=40, help="ejecuciones Monte Carlo")
    ap.add_argument("--quick", action="store_true", help="8 ejecuciones")
    ap.add_argument("--program", default="demo_stack")
    ap.add_argument("--no-collision", action="store_true", help="sin comprobar la holgura con el CAD")
    ap.add_argument("--cubes", type=int, default=None, help="nº de cubos (programa generado en lugar de demo_stack)")
    ap.add_argument("--cube-mm", type=float, default=25.0, help="arista del cubo [mm] (EJEMPLO 25)")
    ap.add_argument("--approach", type=float, default=40.0, help="altura de aproximación [mm]")
    ap.add_argument("--z-duty", type=float, default=None, help="limita Z a su velocidad REAL a este duty (t12)")
    ap.add_argument("--cpm", type=float, default=None, help="cuentas/mm de Z (por defecto la hipótesis de plant.yaml)")
    ap.add_argument("--z-study", action="store_true", help="tabla de tiempo de ciclo frente a duty, cubos y aproximación")
    a = ap.parse_args(argv)
    if a.z_study:
        rows = z_study(cpm=a.cpm)
        z_report(rows)
        for r in rows:
            print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items() if k != "faults"})
        return 0
    cfg = None
    if a.cubes is not None or a.z_duty is not None:
        cfg = task_config(a.cubes or 3, a.cube_mm, a.approach, 40.0, a.z_duty, a.cpm)
    max_s = 7200.0 if a.z_duty is not None else 600.0
    coll = None
    if not a.no_collision:
        from sim.twin import CollisionModel
        coll = CollisionModel(voxel=6.0)
    nominal = run_task(a.program, seed=None, collision=coll, cfg=cfg, max_s=max_s)
    print(f"nominal: ok={nominal['ok']} ciclo={nominal['cycle_s']:.1f} s error_coger_max={nominal['grip_err_max_mm']:.2f} mm"
          + (f" holgura_min={nominal['clearance_min_mm']:.1f} mm" if "clearance_min_mm" in nominal else ""))
    if not nominal["ok"]:
        print(nominal["error"], nominal.get("faults"))
        return 1
    runs = monte_carlo(8 if a.quick else a.n, cfg=cfg, max_s=max_s)
    for r in report(nominal, runs, cfg)["rows"]:
        print(f"  {r['metric']}: {r['value']}  ({r['description']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
