"""Straight-line moves of 13/12/2026: movel_demo_2215.log (one 363 mm line, there and back) and
movel_demo_2213.log (triangle).  Each path is run first with `movel` and then, vertex to vertex, with `movej`.

    pc\\.venv\\Scripts\\python.exe -B g_movel.py

Figures: movel_recta, movel_triangulo (en/ and es/).  Numbers: numeros_movel.json

The tip position is the x, y of the telemetry: forward kinematics of the encoders computed by the firmware,
not an external measurement.  The deviation is the signed perpendicular distance from the tip to the ideal
straight line between the two commanded vertices (positive to the left of the direction A -> B of that side).
Every leg runs from its order to the next order, so it includes the settling at the vertex after the move.
"""
import json
import re

import numpy as np

import comun as c
from comun import plt, T, num, BLUE, ORANGE, INK, MUTED

N = {}


def segments(log, start):
    """One segment per `movel` / `movej` order sent while the stream was on: samples from that order to the next one."""
    od = [e for e in log.ev if e["kind"] == ">>>" and re.match(r"(movel|movej) ", e["text"])
          and 0 < e["i"] < len(log.t) - 1]          # i = 0: sent before the stream started; last: after `stream off`
    segs, prev = [], np.array(start, float)
    for k, e in enumerate(od):
        i0 = e["i"]
        i1 = od[k + 1]["i"] if k + 1 < len(od) else len(log.t)
        p = e["text"].split()
        kind = p[0]
        if kind == "movel":
            target = np.array([float(p[1]), float(p[2])])
        else:
            target = np.array(c.fk(float(p[1]), float(p[3])))
        segs.append({"kind": kind, "order": e["text"], "i0": i0, "i1": i1, "a": prev, "b": target})
        prev = target
    return segs


def frame(a, b):
    u = (b - a) / np.linalg.norm(b - a)
    return u, np.array([-u[1], u[0]])


def deviation(log, sg, a, b):
    """s = distance along the ideal line a -> b, d = signed perpendicular distance, for the logged tip position."""
    u, n = frame(a, b)
    rel = log.xyz[sg["i0"]:sg["i1"], :2] - a
    return rel @ u, rel @ n


def ref_deviation(log, sg, a, b):
    """Same for the path the planner asked for (forward kinematics of the joint references)."""
    x, y = c.fk(log.r[sg["i0"]:sg["i1"], 0], log.r[sg["i0"]:sg["i1"], 2])
    return (np.c_[x, y] - a) @ frame(a, b)[1]


def stats(log, sg, s, d, length):
    i = int(np.argmax(np.abs(d)))
    dr = ref_deviation(log, sg, sg["la"], sg["lb"])
    mov = log.moving[sg["i0"]:sg["i1"]] > 0
    return {"order": sg["order"], "kind": sg["kind"], "length_mm": round(float(length), 1),
            "max_abs_dev_mm": round(float(abs(d[i])), 2), "signed_dev_at_max_mm": round(float(d[i]), 2),
            "at_s_mm": round(float(s[i]), 1), "state_at_max": "MOVING" if mov[i] else "READY",
            "rms_dev_moving_mm": round(float(np.sqrt(np.mean(d[mov] ** 2))), 2) if mov.any() else None,
            "max_abs_dev_reference_mm": round(float(np.abs(dr).max()), 2),
            "moving_s": round(float(mov.sum() * 0.02), 2),
            "end_error_mm": round(float(np.linalg.norm(log.xyz[sg["i1"] - 1, :2] - sg["b"])), 2)}


def mark_max(ax, s, d):
    i = int(np.argmax(np.abs(d)))
    ax.plot(s[i], d[i], "o", mfc="white", mec=INK, ms=4.5 if c.LANG == "en" else 6.5, mew=1.0, zorder=6)
    return i


def right_title(ax, kind, m):
    ax.set_title(kind + "   ", loc="left")
    nd = 2 if m < 10 else 1
    ax.set_title(T(f"max deviation {num(m, nd)} mm", f"desviación máxima {num(m, nd)} mm"),
                 loc="right", fontweight="normal", fontsize=c.small() + 0.6, color=INK)


def path_legend(k, first_movej, sg):
    if k not in (0, first_movej):
        return None
    return (T("movel (Cartesian line)", "movel (recta cartesiana)") if sg["kind"] == "movel"
            else T("movej (joint move)", "movej (articular)"))


# ---------------------------------------------------------------- figure: single line, there and back
def fig_line():
    name = "movel_demo_2215.log"
    lg = c.Log(name)
    A, B = np.array([-376.0, 80.3]), np.array([-222.1, -248.7])
    segs = segments(lg, A)
    assert [sg["kind"] for sg in segs] == ["movel", "movel", "movej", "movej"], [sg["order"] for sg in segs]
    L = float(np.linalg.norm(B - A))
    out = []
    for sg in segs:
        sg["la"], sg["lb"] = A, B                    # same line orientation (A -> B) for the four legs
        sg["s"], sg["d"] = deviation(lg, sg, A, B)
        out.append(stats(lg, sg, sg["s"], sg["d"], L))
    N[name] = {"line_mm": round(L, 1), "A": A.tolist(), "B": B.tolist(), "legs": out,
               "movel_max_abs_dev_mm": max(o["max_abs_dev_mm"] for o in out[:2]),
               "movej_max_abs_dev_mm": max(o["max_abs_dev_mm"] for o in out[2:]),
               "rows": len(lg.t), "dropped_garbage_lines": lg.bad, "sample_gaps": lg.gaps}

    fig = plt.figure(figsize=c.figsize(3.9))
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.45])
    a = fig.add_subplot(gs[:, 0])
    a.plot([A[0], B[0]], [A[1], B[1]], "--", color=INK, lw=1.0, zorder=4, label=T("ideal straight line", "recta ideal"))
    for k, sg in enumerate(segs):
        xy = lg.xyz[sg["i0"]:sg["i1"], :2]
        a.plot(xy[:, 0], xy[:, 1], color=BLUE if sg["kind"] == "movel" else ORANGE,
               zorder=3 if sg["kind"] == "movel" else 2, label=path_legend(k, 2, sg))
    for P, lab in ((A, "A"), (B, "B")):
        a.plot(*P, "s", mfc="white", mec=INK, ms=6 if c.LANG == "en" else 8.5, mew=1.1, zorder=5)
        a.text(P[0] + 14, P[1] + (10 if lab == "A" else -10), f"{lab} ({P[0]:g}, {P[1]:g})", fontsize=c.small(),
               ha="left", va="bottom" if lab == "A" else "top", color=INK)
    a.set(xlabel="x [mm]", ylabel="y [mm]", xlim=(-420, -130), ylim=(-290, 215),
          title=T("Tool-tip path", "Trayectoria de la punta"))
    a.set_aspect("equal")
    a.legend(loc="upper right", borderaxespad=0.1, handlelength=1.6)

    for row, (kind, col) in enumerate((("movel", BLUE), ("movej", ORANGE))):
        b = fig.add_subplot(gs[row, 1])
        legs = [sg for sg in segs if sg["kind"] == kind]
        b.axhline(0, color=INK, lw=0.9, ls="--")
        for sg, ls, lab in zip(legs, ("-", (0, (4, 1.5))), ("A → B", "B → A")):
            b.plot(sg["s"], sg["d"], color=col, ls=ls, lw=1.3, label=lab)
        worst = max(legs, key=lambda g: np.abs(g["d"]).max())
        i = mark_max(b, worst["s"], worst["d"])
        m = float(np.abs(worst["d"]).max())
        right_title(b, kind, m)
        b.set(ylabel=T("deviation [mm]", "desviación [mm]"), xlim=(-8, L + 8), ylim=(-m * 1.35, m * 1.35))
        b.legend(loc="lower left" if kind == "movel" else "upper left", ncol=2, borderaxespad=0.2, handlelength=1.8,
                 columnspacing=1.2)
        if row == 0:
            b.tick_params(labelbottom=False)
        else:
            b.set_xlabel(T("distance along the line from A [mm]", "distancia a lo largo de la recta desde A [mm]"))
    fig.tight_layout(w_pad=1.2, h_pad=0.8)
    c.save(fig, "movel_recta", name)


# ---------------------------------------------------------------- figure: triangle
def fig_triangle():
    name = "movel_demo_2213.log"
    lg = c.Log(name)
    P0 = np.array([-350.0, -100.0])
    segs = segments(lg, P0)
    assert [sg["kind"] for sg in segs] == ["movel"] * 3 + ["movej"] * 3, [sg["order"] for sg in segs]
    V = [P0, segs[0]["b"], segs[1]["b"]]                      # vertices commanded with movel
    sides = [(V[0], V[1]), (V[1], V[2]), (V[2], V[0])]
    lens = [float(np.linalg.norm(q - p)) for p, q in sides]
    offs = np.concatenate([[0.0], np.cumsum(lens)])
    out = []
    for k, sg in enumerate(segs):
        la, lb = sides[k % 3]
        sg["la"], sg["lb"] = la, lb
        s, d = deviation(lg, sg, la, lb)
        sg["s"], sg["d"] = s + offs[k % 3], d
        st = stats(lg, sg, s, d, lens[k % 3])
        st["side"] = k % 3 + 1
        # the joint target of movej, as the firmware kinematics places it, against the movel vertex
        st["target_minus_vertex_mm"] = round(float(np.linalg.norm(sg["b"] - lb)), 2)
        out.append(st)
    N[name] = {"vertices": [v.tolist() for v in V], "side_lengths_mm": [round(x, 1) for x in lens], "legs": out,
               "movel_max_abs_dev_mm": max(o["max_abs_dev_mm"] for o in out[:3]),
               "movej_max_abs_dev_mm": max(o["max_abs_dev_mm"] for o in out[3:]),
               "rows": len(lg.t), "dropped_garbage_lines": lg.bad, "sample_gaps": lg.gaps}

    fig = plt.figure(figsize=c.figsize(3.5))
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.3])
    a = fig.add_subplot(gs[:, 0])
    tri = np.array(V + [V[0]])
    a.plot(tri[:, 0], tri[:, 1], "--", color=INK, lw=1.0, zorder=4, label=T("ideal straight sides", "lados rectos ideales"))
    for k, sg in enumerate(segs):
        xy = lg.xyz[sg["i0"]:sg["i1"], :2]
        a.plot(xy[:, 0], xy[:, 1], color=BLUE if sg["kind"] == "movel" else ORANGE,
               zorder=3 if sg["kind"] == "movel" else 2, label=path_legend(k, 3, sg))
    labs = (("P1", V[0], (6, 7), "left", "bottom"), ("P2", V[1], (-12, -8), "center", "top"), ("P3", V[2], (-9, 0), "right", "center"))
    for lab, P, (dx, dy), ha, va in labs:
        a.plot(*P, "s", mfc="white", mec=INK, ms=6 if c.LANG == "en" else 8.5, mew=1.1, zorder=5)
        a.text(P[0] + dx, P[1] + dy, f"{lab} ({P[0]:g}, {P[1]:g})", fontsize=c.small(), ha=ha, va=va, color=INK)
    a.set(xlabel="x [mm]", ylabel="y [mm]", xlim=(-432, -205), ylim=(-232, -28),
          title=T("Tool-tip path, triangle", "Trayectoria de la punta, triángulo"))
    a.set_aspect("equal")
    a.legend(loc="upper right", borderaxespad=0.1, handlelength=1.6)

    for row, (kind, col) in enumerate((("movel", BLUE), ("movej", ORANGE))):
        b = fig.add_subplot(gs[row, 1])
        legs = [sg for sg in segs if sg["kind"] == kind]
        b.axhline(0, color=INK, lw=0.9, ls="--")
        for sg in legs:
            b.plot(sg["s"], sg["d"], color=col, lw=1.3)
        worst = max(legs, key=lambda g: np.abs(g["d"]).max())
        mark_max(b, worst["s"], worst["d"])
        m = float(np.abs(worst["d"]).max())
        lim = m * 1.45
        b.set_ylim(-lim, lim)
        for x0 in offs:
            b.axvline(x0, color=MUTED, lw=0.6, ls=":")
        if row == 0:
            for k, lab in enumerate(("P1 → P2", "P2 → P3", "P3 → P1")):
                b.text((offs[k] + offs[k + 1]) / 2, lim * 0.97, lab, ha="center", va="top", fontsize=c.small(), color=MUTED)
        right_title(b, kind, m)
        b.set(ylabel=T("deviation [mm]", "desviación [mm]"), xlim=(-6, offs[-1] + 6))
        if row == 0:
            b.tick_params(labelbottom=False)
        else:
            b.set_xlabel(T("distance along the ideal perimeter from P1 [mm]",
                           "distancia a lo largo del perímetro ideal desde P1 [mm]"))
    fig.tight_layout(w_pad=1.2, h_pad=0.8)
    c.save(fig, "movel_triangulo", name)


for lang in ("en", "es"):
    c.set_lang(lang)
    fig_line()
    fig_triangle()
json.dump(N, open(c.OUT / "numeros_movel.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(N, ensure_ascii=False))
