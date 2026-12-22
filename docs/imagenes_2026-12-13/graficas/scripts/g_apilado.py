"""Stacking runs of 13/12/2026: apilar_2206.log (100 %, the good one) and apilar_2145.log (60 %).

    pc\\.venv\\Scripts\\python.exe -B g_apilado.py

Figures: apilado_ejes, apilado_xy_fases, apilado_error, apilado_comparacion, apilado_velocidades (en/ and es/).
Tables:  apilado_tiempos.csv, apilado_tiempos.md, numeros_apilado.json
"""
import json

import numpy as np
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

import comun as c
from comun import plt, T, num, BLUE, ORANGE, AQUA, VIOLET, INK, MUTED

GOOD, SLOW = "apilar_2206.log", "apilar_2145.log"
PICKS = {1: (-250.0, -200.0), 2: (-300.0, -150.0), 3: (-350.0, -100.0)}     # pick point number -> x, y [mm]
STACK = (-200.0, 200.0)
VMAX = (40.0, 4.0, 49.0)                                                      # J1 deg/s, Z mm/s, J3 deg/s
PH_COL = {"go": BLUE, "lower": AQUA, "grip": INK, "carry": ORANGE, "place": VIOLET, "retreat": "#b5b5b5"}
CUBE_COL = {1: BLUE, 2: ORANGE, 3: AQUA}

g = c.Log(GOOD)
s = c.Log(SLOW)
cubes, final = c.stacking_phases(g)
cubes_s, final_s = c.stacking_phases(s)
N = {}


def axis_names():
    return ((T("J1 (base)", "J1 (base)"), T("deg", "°")), (T("J2 (Z, vertical)", "J2 (Z, vertical)"), "mm"),
            (T("J3 (elbow)", "J3 (codo)"), T("deg", "°")))


def cube_lines(ax):
    for cb in cubes:
        ax.axvline(cb["t0"], color=MUTED, lw=0.6, ls=":")
    ax.axvline(final["t"], color=MUTED, lw=0.6, ls=":")


def phase_strip(ax):
    names = c.phase_names()
    for cb in cubes:
        for j, p in enumerate(c.PHASES):
            a, b = cb["bounds"][j], cb["bounds"][j + 1]
            col = ORANGE if p == "grip" else ("#d4d4d4" if j % 2 == 0 else "#ececec")
            ax.axvspan(a, b, color=col, lw=0)
            if b - a > 3.0:
                ax.text((a + b) / 2, 0.5, str(j + 1), ha="center", va="center", fontsize=c.small(), color=INK)
        ax.text(cb["t0"] + 0.4, 1.12, T(f"cube {cb['n']}", f"cubo {cb['n']}"), ha="left", va="bottom",
                fontsize=c.small() + 0.6, color=INK, fontweight="bold")
    ax.text(final["t"] + 0.2, 1.12, T("home", "reposo"), ha="left", va="bottom", fontsize=c.small(), color=MUTED)
    ax.set(ylim=(0, 1), yticks=[])
    ax.grid(False)
    ax.tick_params(labelbottom=False, bottom=False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    key = "   ".join(f"{j + 1} {names[p]}" for j, p in enumerate(c.PHASES))
    return T("Phases:  ", "Fases:  ") + key + T("   (3 = orange sliver)", "   (3 = franja naranja)")


# ---------------------------------------------------------------- 1a: joints against time
def fig_axes():
    fig, ax = plt.subplots(4, 1, figsize=c.figsize(4.9), sharex=True,
                           gridspec_kw={"height_ratios": [0.22, 1, 1, 1]})
    key = phase_strip(ax[0])
    for k, (name, unit) in enumerate(axis_names()):
        a = ax[k + 1]
        for cb in cubes:
            a.axvspan(cb["t_close"], cb["t_release"], color=ORANGE, alpha=0.10, lw=0)
        a.plot(g.t, g.r[:, k], "--", color=INK, lw=1.0)
        a.plot(g.t, g.q[:, k], "-", color=BLUE)
        a.set(title=name, ylabel=T(f"position [{unit}]", f"posición [{unit}]"))
        cube_lines(a)
    ax[3].set_xlabel(T("time [s]", "tiempo [s]") + "\n" + key)
    ax[3].set_xlim(0, g.t[-1])
    h = [Line2D([], [], ls="--", color=INK, lw=1.0), Line2D([], [], color=BLUE),
         Patch(color=ORANGE, alpha=0.18, lw=0)]
    ax[1].legend(h, [T("reference", "referencia"), T("position (encoder)", "posición (encoder)"),
                     T("cube in the gripper", "cubo en la pinza")],
                 loc="lower right", bbox_to_anchor=(1.0, 1.0), ncol=3, borderaxespad=0.1, handlelength=1.8)
    fig.align_ylabels(ax[1:])
    fig.tight_layout(h_pad=0.35)
    c.save(fig, "apilado_ejes", GOOD)


# ---------------------------------------------------------------- 1b: XY path + time of every phase
def fig_xy():
    fig, ax = plt.subplots(1, 2, figsize=c.figsize(3.7), gridspec_kw={"width_ratios": [1, 1.25]})
    a = ax[0]
    x, y = g.xyz[:, 0], g.xyz[:, 1]
    i_first, i_last = cubes[0]["i0"], final["i"]
    a.plot(x[:i_first + 1], y[:i_first + 1], color=MUTED, lw=1.0)
    for cb in cubes:
        sl = slice(cb["i0"], cb["i1"] + 1)
        a.plot(x[sl], y[sl], color=CUBE_COL[cb["n"]], label=T(f"cube {cb['n']}", f"cubo {cb['n']}"))
    a.plot(x[i_last:], y[i_last:], color=MUTED, lw=1.0, ls="-", label=T("return home", "vuelta a reposo"))
    for n, (px, py) in PICKS.items():
        a.plot(px, py, "s", mfc="white", mec=INK, ms=6.5 if c.LANG == "en" else 9, mew=1.1, zorder=5)
        a.text(px + 16, py, T(f"pick {n}", f"cogida {n}") + f" ({px:.0f}, {py:.0f})", fontsize=c.small(),
               va="center", ha="left", color=INK)
    a.plot(*STACK, "*", mfc="white", mec=INK, ms=11 if c.LANG == "en" else 15, mew=1.1, zorder=5)
    a.text(STACK[0] + 14, STACK[1] + 4, T("stack", "pila") + f"\n({STACK[0]:.0f}, {STACK[1]:.0f})", fontsize=c.small(),
           va="center", ha="left", color=INK, linespacing=1.0)
    a.plot(0, 0, "^", color=INK, ms=6)
    a.text(8, -16, T("J1 axis", "eje J1"), fontsize=c.small(), ha="right", va="top")
    a.set(xlabel="x [mm]", ylabel="y [mm]", xlim=(-420, 40), ylim=(-290, 290),
          title=T("Tool-tip path, top view", "Trayectoria de la punta, en planta"))
    a.set_aspect("equal")
    a.legend(loc="upper left", bbox_to_anchor=(0.45, 0.80), handlelength=1.4, borderaxespad=0, labelspacing=0.3)

    b = ax[1]
    names = c.phase_names()
    for row, cb in enumerate(cubes):
        left = 0.0
        for p in c.PHASES:
            d = cb["dur"][p]
            b.barh(row, d, left=left, color=PH_COL[p], height=0.56, edgecolor="white", linewidth=1.0)
            if d > 2.5:
                b.text(left + d / 2, row, num(d), ha="center", va="center", fontsize=c.small(),
                       color="white" if p != "retreat" else INK)
            left += d
        b.text(left + 0.6, row, num(left) + " s", ha="left", va="center", fontsize=c.small() + 0.7, color=INK,
               fontweight="bold")
    b.set_yticks(range(len(cubes)))
    b.set_yticklabels([T(f"cube {cb['n']}", f"cubo {cb['n']}") for cb in cubes])
    b.invert_yaxis()
    b.set(xlabel=T("time [s]", "tiempo [s]"), xlim=(0, max(cb["t1"] - cb["t0"] for cb in cubes) * 1.17),
          title=T("Time of every phase", "Tiempo de cada fase"))
    b.grid(axis="y", visible=False)
    b.legend([Patch(color=PH_COL[p]) for p in c.PHASES], [names[p] for p in c.PHASES], loc="upper center",
             bbox_to_anchor=(0.5, -0.20 if c.LANG == "en" else -0.14), ncol=3, handlelength=1.0, columnspacing=1.2)
    fig.tight_layout(w_pad=1.5)
    c.save(fig, "apilado_xy_fases", GOOD)


# ---------------------------------------------------------------- 1c: tracking error of every joint
def fig_error():
    e = g.r - g.q
    mov = g.moving > 0
    N["max_err"] = {}
    fig, ax = plt.subplots(3, 1, figsize=c.figsize(3.9), sharex=True)
    for k, (name, unit) in enumerate(axis_names()):
        a = ax[k]
        for cb in cubes:
            a.axvspan(cb["t_close"], cb["t_release"], color=ORANGE, alpha=0.10, lw=0)
        a.plot(g.t, e[:, k], "-", color=ORANGE, lw=1.1)
        a.axhline(0, color=MUTED, lw=0.6)
        cube_lines(a)
        i = int(np.argmax(np.abs(e[:, k])))
        rest = np.abs(e[~mov, k])
        N["max_err"][("j1", "z", "j3")[k]] = {
            "max_abs": round(float(abs(e[i, k])), 3), "at_s": round(float(g.t[i]), 2),
            "rms_moving": round(float(np.sqrt(np.mean(e[mov, k] ** 2))), 3),
            "max_abs_state_READY": round(float(rest.max()), 3), "unit": ("deg", "mm", "deg")[k]}
        nd = 2
        txt = T(f"max |e| = {num(abs(e[i, k]), nd)} {unit} (t = {num(g.t[i])} s);  robot stopped ≤ {num(rest.max(), nd)} {unit}",
                f"|e| máx = {num(abs(e[i, k]), nd)} {unit} (t = {num(g.t[i])} s);  robot parado ≤ {num(rest.max(), nd)} {unit}")
        a.plot(g.t[i], e[i, k], "o", mfc="white", mec=INK, ms=4.5, mew=1.0, zorder=5)
        a.set(ylabel=f"error [{unit}]")
        a.set_title(name + "   ", loc="left")
        a.set_title(txt, loc="right", fontweight="normal", fontsize=c.small() + 0.6, color=INK)
        m = np.abs(e[:, k]).max() * 1.25
        a.set_ylim(-m, m)
    ax[2].set_xlabel(T("time [s]   (error = reference − encoder; shaded: cube in the gripper; dotted: start of a cube)",
                       "tiempo [s]   (error = referencia − encoder; sombreado: cubo en la pinza; punteado: inicio de cubo)"))
    ax[2].set_xlim(0, g.t[-1])
    fig.align_ylabels(ax)
    fig.tight_layout(h_pad=0.5)
    c.save(fig, "apilado_error", GOOD)


# ---------------------------------------------------------------- 2: run at 60 % against run at 100 %
def fig_compare():
    fig, ax = plt.subplots(1, 2, figsize=c.figsize(2.9), gridspec_kw={"width_ratios": [1.2, 1]})
    a = ax[0]
    t0s, t0g = cubes_s[0]["t0"], cubes[0]["t0"]
    lab_s, lab_g = T("21:45, speed 60 %", "21:45, velocidad 60 %"), T("22:06, speed 100 %", "22:06, velocidad 100 %")
    a.plot(s.t - t0s, s.q[:, 1], color=ORANGE, label=lab_s)
    a.plot(g.t - t0g, g.q[:, 1], color=BLUE, label=lab_g)
    for lg, cbs, t0, col, yy in ((g, cubes, t0g, BLUE, 111), (s, cubes_s, t0s, ORANGE, 111)):
        for cb in cbs[1:]:
            a.plot(cb["t0"] - t0, yy, "v", color=col, ms=4.5 if c.LANG == "en" else 7, clip_on=False)
    end_s, end_g = s.t[-1] - t0s, g.t[-1] - t0g
    a.set(xlabel=T("time from the start of cube 1 [s]   (▼ start of cubes 2 and 3)",
                   "tiempo desde el inicio del cubo 1 [s]   (▼ inicio de los cubos 2 y 3)"),
          ylabel=T("Z position [mm]", "posición Z [mm]"), xlim=(0, end_s * 1.01), ylim=(18, 136),
          title=T("Z axis in the two runs", "Eje Z en las dos pasadas"))
    a.legend(loc="upper left", ncol=2, borderaxespad=0.2, columnspacing=1.2, handlelength=1.5)

    b = ax[1]
    w = 0.42
    ds = [cb["t1"] - cb["t0"] for cb in cubes_s] + [final_s["t"] - cubes_s[0]["t0"]]
    dg = [cb["t1"] - cb["t0"] for cb in cubes] + [final["t"] - cubes[0]["t0"]]
    xs = np.arange(4)
    b.bar(xs - w / 2 - 0.01, ds, w, color=ORANGE, label="60 %")
    b.bar(xs + w / 2 + 0.01, dg, w, color=BLUE, label="100 %")
    for x0, v in list(zip(xs - w / 2 - 0.01, ds)) + list(zip(xs + w / 2 + 0.01, dg)):
        b.text(x0, v + 2, num(v), ha="center", va="bottom", fontsize=c.small() - 0.8, color=INK)
    b.set_xticks(xs)
    b.set_xticklabels([T("cube 1", "cubo 1"), T("cube 2", "cubo 2"), T("cube 3", "cubo 3"), T("3 cubes", "3 cubos")])
    b.set(ylabel=T("time [s]", "tiempo [s]"), ylim=(0, max(ds) * 1.14), title=T("Time per cube", "Tiempo por cubo"))
    b.grid(axis="x", visible=False)
    b.legend(loc="upper left", handlelength=1.0)
    fig.tight_layout(w_pad=1.5)
    c.save(fig, "apilado_comparacion", f"{SLOW} y {GOOD}" if c.LANG == "es" else f"{SLOW}, {GOOD}")
    N["compare"] = {"per_cube_s_60": [round(v, 1) for v in ds[:3]], "per_cube_s_100": [round(v, 1) for v in dg[:3]],
                    "three_cubes_s_60": round(ds[3], 1), "three_cubes_s_100": round(dg[3], 1),
                    "stream_span_s_60": round(float(s.t[-1]), 1), "stream_span_s_100": round(float(g.t[-1]), 1)}


# ---------------------------------------------------------------- 5: speed of every joint against its limit
def speeds():
    """Central difference of the encoder position over two samples (40 ms); no other filtering."""
    return np.gradient(g.q, g.t, axis=0), np.gradient(g.r, g.t, axis=0)


def fig_speed():
    v, vr = speeds()
    i0, i1 = cubes[0]["i0"], len(g.t) - 1
    span = g.t[i1] - g.t[i0]
    N["speed"] = {}
    fig, ax = plt.subplots(3, 1, figsize=c.figsize(4.1), sharex=True)
    for k, (name, unit) in enumerate(axis_names()):
        a = ax[k]
        u = f"{unit}/s"
        a.axhline(VMAX[k], color=INK, lw=0.9, ls="--")
        a.axhline(-VMAX[k], color=INK, lw=0.9, ls="--")
        a.plot(g.t, v[:, k], color=BLUE, lw=1.0)
        cube_lines(a)
        ref_mov = np.abs(vr[i0:i1 + 1, k]) > 1e-6
        near = np.abs(vr[i0:i1 + 1, k]) >= 0.95 * VMAX[k]
        dt = 0.02
        t_mov, t_near = float(ref_mov.sum() * dt), float(near.sum() * dt)
        N["speed"][("j1", "z", "j3")[k]] = {
            "vmax": VMAX[k], "unit": ("deg/s", "mm/s", "deg/s")[k], "moving_s": round(t_mov, 1),
            "moving_pct": round(100 * t_mov / span, 1), "at_95pct_vmax_s": round(t_near, 1),
            "at_95pct_vmax_pct": round(100 * t_near / span, 1),
            "peak_abs_encoder_speed": round(float(np.abs(v[:, k]).max()), 2),
            "peak_abs_reference_speed": round(float(np.abs(vr[:, k]).max()), 2)}
        a.set(ylabel=T(f"speed [{u}]", f"velocidad [{u}]"), ylim=(-1.38 * VMAX[k], 1.38 * VMAX[k]))
        a.set_title(name + "   ", loc="left")
        a.set_title(T(f"limit ±{VMAX[k]:g} {u};  moving {num(100 * t_mov / span, 0)} % of the run, "
                      f"at ≥ 95 % of the limit {num(100 * t_near / span, 0)} %",
                      f"límite ±{VMAX[k]:g} {u};  en movimiento el {num(100 * t_mov / span, 0)} % de la pasada, "
                      f"a ≥ 95 % del límite el {num(100 * t_near / span, 0)} %"),
                    loc="right", fontweight="normal", fontsize=c.small() + 0.6, color=INK)
    ax[2].set_xlabel(T("time [s]   (speed = encoder position differentiated over 40 ms; dashed: speed limit of the axis)",
                       "tiempo [s]   (velocidad = posición del encoder derivada en 40 ms; trazos: límite de velocidad del eje)"))
    ax[2].set_xlim(0, g.t[-1])
    fig.align_ylabels(ax)
    fig.tight_layout(h_pad=0.5)
    c.save(fig, "apilado_velocidades", GOOD)


# ---------------------------------------------------------------- tables
def tables():
    names_es = {"go": "ir a la cogida", "lower": "bajar", "grip": "coger", "carry": "transportar", "place": "posar",
                "retreat": "retirar"}
    rows = []
    for lab, lg, cbs, fin in (("22:06 (100 %)", g, cubes, final), ("21:45 (60 %)", s, cubes_s, final_s)):
        for cb in cbs:
            rows.append([lg.name, lab, f"cubo {cb['n']}"] + [round(cb["dur"][p], 2) for p in c.PHASES]
                        + [round(cb["t1"] - cb["t0"], 2)])
        tot = [round(sum(cb["dur"][p] for cb in cbs), 2) for p in c.PHASES]
        rows.append([lg.name, lab, "3 cubos"] + tot + [round(fin["t"] - cbs[0]["t0"], 2)])
        rows.append([lg.name, lab, "vuelta a reposo (movej 180 101 0)"] + [""] * 6 + [round(float(lg.t[-1]) - fin["t"], 2)])
        rows.append([lg.name, lab, "registro completo (primera a última muestra)"] + [""] * 6 + [round(float(lg.t[-1]), 2)])
    head = ["registro", "pasada", "tramo"] + [names_es[p] + " [s]" for p in c.PHASES] + ["total [s]"]
    with open(c.OUT / "apilado_tiempos.csv", "w", encoding="utf-8", newline="") as f:
        f.write(";".join(head) + "\n")
        for r in rows:
            f.write(";".join(str(x).replace(".", ",") if not isinstance(x, str) else x for x in r) + "\n")
    with open(c.OUT / "apilado_tiempos.md", "w", encoding="utf-8") as f:
        f.write("# Tiempos del apilado (13/12/2026)\n\n")
        f.write("Tiempos en segundos, medidos con el reloj del robot (columna `t_ms` de la telemetría, muestras cada 20 ms). "
                "Cada orden se sitúa en la primera muestra que la sigue en el registro, así que cada frontera tiene una "
                "incertidumbre de unos ±0,06 s.\n\n")
        f.write("Fases (por las órdenes enviadas): **ir a la cogida** = desde la marca `### cubo N` hasta la orden `move j2 31`; "
                "**bajar** = hasta `grip close` (Z 48 → 31 → 25); **coger** = hasta `move j2 33` (cierre de la pinza y espera); "
                "**transportar** = subir a 33 y `movej` hasta encima de la pila; **posar** = bajar al nivel al 50 % y abrir la pinza; "
                "**retirar** = subir 26 mm hasta la marca del cubo siguiente.\n\n")
        f.write("| " + " | ".join(head[1:]) + " |\n|" + "---|" * (len(head) - 1) + "\n")
        for r in rows:
            f.write("| " + " | ".join((f"{x:.1f}".replace(".", ",") if not isinstance(x, str) else x) for x in r[1:]) + " |\n")
        f.write(f"\nOrigen: `{GOOD}` y `{SLOW}` (datos/raw/2026-12-13_pruebas/). Generado por `scripts/g_apilado.py`.\n")
    N["phases_100"] = [{"cube": cb["n"], "total": round(cb["t1"] - cb["t0"], 2),
                        **{p: round(cb["dur"][p], 2) for p in c.PHASES}} for cb in cubes]
    N["phases_60"] = [{"cube": cb["n"], "total": round(cb["t1"] - cb["t0"], 2),
                       **{p: round(cb["dur"][p], 2) for p in c.PHASES}} for cb in cubes_s]
    # error of every joint at the instants that matter: gripper closing and gripper opening
    e = g.r - g.q
    N["err_at_grip"] = [{"cube": cb["n"],
                         "close": [round(float(x), 3) for x in e[np.searchsorted(g.t, cb["t_close"])]],
                         "release": [round(float(x), 3) for x in e[np.searchsorted(g.t, cb["t_release"])]]} for cb in cubes]
    # where the tip was when the gripper closed / opened (forward kinematics of the encoders, as logged)
    N["tip_at_grip"] = [{"cube": cb["n"], "note": cb["note"],
                         "close_xyz": [float(x) for x in g.xyz[np.searchsorted(g.t, cb["t_close"])]],
                         "release_xyz": [float(x) for x in g.xyz[np.searchsorted(g.t, cb["t_release"])]]} for cb in cubes]
    N["logs"] = {lg.name: {"rows": len(lg.t), "dropped_garbage_lines": lg.bad, "sample_gaps": lg.gaps,
                           "non_monotonic": lg.nonmono, "span_s": round(float(lg.t[-1]), 2),
                           "max_abs_duty": [round(float(x), 2) for x in np.abs(lg.u).max(axis=0)]} for lg in (g, s)}
    es = s.r - s.q
    N["max_err_60"] = [round(float(x), 3) for x in np.abs(es).max(axis=0)]


for lang in ("en", "es"):
    c.set_lang(lang)
    fig_axes()
    fig_xy()
    fig_error()
    fig_compare()
    fig_speed()
tables()
json.dump(N, open(c.OUT / "numeros_apilado.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(N, indent=1, ensure_ascii=False))
