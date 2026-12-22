"""Trayectorias movej vs movel en el simulador Python (en proceso, tiempo simulado).

Para un mismo par de puntos (c1 -> c3, de EJEMPLO en firmware/data/points.csv) registra la
referencia y la posición simulada y dibuja:
  - trayectorias_articulares.png: θ1, d2, θ3 (referencia y simulada) y velocidades (perfil trapezoidal)
  - trayectorias_cartesianas.png: TCP en planta y desviación respecto a la recta
  - tabla trayectorias.md: duración, desviación máxima de la recta, error de seguimiento máximo por eje

Uso:  python -m analysis.trajectories
"""

from __future__ import annotations

import math
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc"))

from analysis.style import new_fig, save_fig, save_table  # noqa: E402
from robotctl import kinematics as kn  # noqa: E402
from sim.fake_robot import FakeRobot  # noqa: E402

# c1 -> c3 (mismo lado del robot). La recta c1 -> pila no vale para movel: a +40 mm pasa sobre la base
# por debajo de keep_z (KEEP_OUT) y, más alta, entra en el radio mínimo que permite θ3 ≤ 115° (OUT_OF_RANGE).
A_POINT, B_POINT, LIFT = "c1", "c3", 40.0


def _robot(tmp: Path) -> FakeRobot:
    shutil.copytree(ROOT / "firmware" / "data", tmp / "data")
    r = FakeRobot(data_dir=tmp / "data")
    r.execute("en", "usb")
    r.execute("home all", "usb")
    while r.state != "READY" and r.t < 120:
        r.tick()
    assert r.state == "READY", r.state
    return r


def record(robot: FakeRobot, cmd: str, max_s: float = 60.0) -> dict:
    resp = robot.execute(cmd, "usb")
    if not resp.startswith("ok"):
        raise RuntimeError(f"{cmd}: {resp}")
    t0, t, q, qr = robot.t, [], [], []
    while robot.t - t0 < max_s:
        robot.tick()
        t.append(robot.t - t0)
        q.append(robot.q())
        qr.append(robot.qref())
        if not robot.busy():
            break
    return {"cmd": cmd, "t": np.array(t), "q": np.array(q), "qref": np.array(qr)}


def line_deviation(p: np.ndarray, a, b) -> np.ndarray:
    a, b = np.asarray(a), np.asarray(b)
    u = (b - a) / np.linalg.norm(b - a)
    d = p - a
    return np.linalg.norm(d - np.outer(d @ u, u), axis=1)


def run() -> dict:
    with tempfile.TemporaryDirectory(prefix="traj_") as tmp:
        r = _robot(Path(tmp))
        g = r.geo
        pa, pb = r.points[A_POINT], r.points[B_POINT]
        qa = (pa.j1, pa.j2 + LIFT, pa.j3)
        qb = (pb.j1, pb.j2 + LIFT, pb.j3)
        xb = kn.fk(g, *qb)[:3]
        out = {}
        for kind in ("movej", "movel"):
            record(r, f"movej {qa[0]:.3f} {qa[1]:.3f} {qa[2]:.3f}")
            cmd = (f"movej {qb[0]:.3f} {qb[1]:.3f} {qb[2]:.3f}" if kind == "movej"
                   else f"movel {xb[0]:.3f} {xb[1]:.3f} {xb[2]:.3f}")
            out[kind] = record(r, cmd)
    xa = kn.fk(g, *qa)[:3]
    names = (("θ1", "deg"), ("d2", "mm"), ("θ3", "deg"))

    fig, axs = new_fig(9, 5.5, 2, 3)
    for k, (kind, d) in enumerate(out.items()):
        for i, (lab, unit) in enumerate(names):
            ax = axs[0, i]
            ax.plot(d["t"], d["qref"][:, i], label=f"{kind} reference", ls="--" if k else "-")
            ax.plot(d["t"], d["q"][:, i], label=f"{kind} simulated", lw=0.8)
            ax.set_title(f"{lab} [{unit}]")
            v = np.gradient(d["qref"][:, i], d["t"])
            axs[1, i].plot(d["t"], v, label=kind)
            axs[1, i].set_title(f"reference velocity {lab} [{unit}/s]")
            axs[1, i].set_xlabel("t [s]")
    axs[0, 0].legend()
    axs[1, 0].legend()
    save_fig(fig, "trayectorias_articulares", "SIMULATION",
             f"{A_POINT} → {B_POINT} (+{LIFT:.0f} mm), EXAMPLE points, speed 50 %")

    fig, axs = new_fig(9, 3.4, 1, 2)
    rows = []
    for kind, d in out.items():
        p = np.array([kn.fk(g, *q)[:3] for q in d["q"]])
        pr = np.array([kn.fk(g, *q)[:3] for q in d["qref"]])
        dev, devr = line_deviation(p, xa, xb), line_deviation(pr, xa, xb)
        axs[0].plot(p[:, 0], p[:, 1], label=kind)
        axs[1].plot(d["t"], dev, label=f"{kind} (simulated)")
        track = np.abs(d["q"] - d["qref"]).max(axis=0)
        rows.append({"move": kind, "duration_s": float(d["t"][-1]),
                     # on the reference: the simulated position is quantised by the encoder and adds fake length
                     "tcp_path_ref_mm": float(np.sum(np.linalg.norm(np.diff(pr, axis=0), axis=1))),
                     "line_dev_ref_max_mm": float(devr.max()), "line_dev_sim_max_mm": float(dev.max()),
                     "track_err_j1_deg": float(track[0]), "track_err_j2_mm": float(track[1]),
                     "track_err_j3_deg": float(track[2]), "final_tcp_err_mm": float(math.dist(p[-1], xb))})
    axs[0].plot([xa[0], xb[0]], [xa[1], xb[1]], "k:", lw=0.8, label="straight line")
    axs[0].set_aspect("equal")
    axs[0].set_xlabel("x [mm]")
    axs[0].set_ylabel("y [mm]")
    axs[0].legend()
    axs[1].set_yscale("symlog", linthresh=1.0)
    axs[1].set_xlabel("t [s]")
    axs[1].set_ylabel("distance to the straight line [mm]")
    axs[1].legend()
    save_fig(fig, "trayectorias_cartesianas", "SIMULATION", "TCP of movej (arc) vs movel (line)")
    save_table(rows, "trayectorias", "SIMULATION", f"movej vs movel ({A_POINT} → {B_POINT}, EXAMPLE points)")
    return {"rows": rows}


def main(argv=None) -> int:
    for r in run()["rows"]:
        print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
