"""Espacio de trabajo (vista superior y lateral) y validación FK <-> IK (ida y vuelta)."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.style import new_fig, save_fig, save_table  # noqa: E402
from robotctl import kinematics as kn  # noqa: E402


def sample_workspace(g: kn.Geometry, n1=181, n3=181):
    lims = g.lims()
    q1 = np.linspace(*lims[0], n1)
    q3 = np.linspace(*lims[2], n3)
    Q1, Q3 = np.meshgrid(q1, q3)
    t1, t13 = np.radians(Q1), np.radians(Q1 + Q3)
    X = g.L1 * np.cos(t1) + g.L3 * np.cos(t13)
    Y = g.L1 * np.sin(t1) + g.L3 * np.sin(t13)
    return X.ravel(), Y.ravel()


def roundtrip(g: kn.Geometry, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    errs = []
    for _ in range(n):
        r = rng.uniform(abs(g.L1 - g.L3) + 1, g.L1 + g.L3 - 1)
        a = rng.uniform(-math.pi, math.pi)
        p = (r * math.cos(a), r * math.sin(a), rng.uniform(-40, 200))
        for q in kn.ik_both(g, *p):
            errs.append(math.dist(kn.fk(g, *q)[:3], p))
    return np.array(errs)


def run() -> dict:
    g = kn.Geometry.load()
    X, Y = sample_workspace(g)
    fig, ax = new_fig(5.2, 5.2)
    ax.scatter(X, Y, s=0.3, alpha=0.4, label="reachable TCP (default soft limits)")
    th = np.linspace(0, 2 * np.pi, 400)
    lo, hi = kn.reach(g)
    ax.plot(hi * np.cos(th), hi * np.sin(th), "k--", lw=0.7, label=f"r max = {hi:.0f} mm")
    ax.plot(lo * np.cos(th), lo * np.sin(th), "k:", lw=0.7)
    ax.add_patch(__import__("matplotlib").patches.Rectangle((g.keep_xmin, g.keep_ymin), g.keep_xmax - g.keep_xmin,
                 g.keep_ymax - g.keep_ymin, fill=False, ec="#c0504d", lw=1.2, label=f"keep-out zone if z < {g.keep_z:.0f} mm"))
    ax.plot(0, 0, "k^", label="J1")
    ax.set_aspect("equal")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("y [mm]")
    ax.set_title("Workspace (top view)")
    ax.legend(loc="lower left", fontsize=6)
    save_fig(fig, "espacio_trabajo", "CAD", "CAD geometry and default soft limits")
    fig, ax = new_fig(5.5, 3)
    zl = g.lims()[1]
    for r0 in (lo, hi):
        ax.plot([r0, r0], [g.z0 + zl[0], g.z0 + zl[1]], "k--", lw=0.7)
    ax.fill_between([lo, hi], g.z0 + zl[0], g.z0 + zl[1], alpha=0.25, label="reach (r, z)")
    ax.axhline(g.keep_z, color="#c0504d", lw=1, label="minimum z over the base")
    ax.axhline(-68, color="k", lw=1.5, label="base footprint (z = −68)")
    ax.set_xlabel("radial distance r [mm]")
    ax.set_ylabel("TCP z [mm]")
    ax.set_title("Workspace (side view)")
    ax.legend(fontsize=6)
    save_fig(fig, "espacio_trabajo_lateral", "CAD", "CAD geometry and default soft limits")
    e = roundtrip(g)
    rows = [{"n": int(len(e)), "error_max_mm": float(e.max()), "error_mean_mm": float(e.mean())}]
    save_table(rows, "fk_ik_ida_vuelta", "CAD", "FK(IK(p)) = p round trip")
    return {"roundtrip": rows[0], "r": (lo, hi)}


if __name__ == "__main__":
    print(run())
