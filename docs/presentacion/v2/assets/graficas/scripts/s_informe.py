"""Slide versions (16:9, English, large type) of four figures of the report (informe/report_v2/make_figures.py):

    j3_feedforward   <- fig_j3_ff        (fig/j3_feedforward.png)
    tracking         <- fig_tracking     (fig/tracking_z_j1.png)
    trio             <- fig_trio         (fig/trio.png)
    j1_z_step        <- fig_j1_z_step    (fig/j1_z_step.png)

    pc\\.venv\\Scripts\\python.exe -X utf8 -B docs\\presentacion\\v2\\assets\\graficas\\scripts\\s_informe.py

make_figures.py is NOT imported (it creates folders and changes matplotlib settings on import): its parsers are
copied here unchanged.  Same logs, same tests, same samples and same axis limits as the report; nothing is
filtered or smoothed.  Only the canvas and the type size change.  The numbers recomputed here are checked
against informe/report_v2/fig/figure_data.json (read only); the script stops if any differs.
"""
import json
import re

import numpy as np

import slide_comun as sc
from slide_comun import c, plt

BLUE, ORANGE, AQUA, INK, MUTED = c.BLUE, c.ORANGE, c.AQUA, c.INK, c.MUTED
D13 = c.D13
J3_FIX = 80.93 / 99.0          # J3 logs of the tuning bench used the provisional scale (see make_figures.py)
REF = json.loads((sc.ROOT / "informe" / "report_v2" / "fig" / "figure_data.json").read_text(encoding="utf-8"))
SMALL = 9.5
FIGSIZE = (10.0, 5.625)


def check(what, got, want):
    assert abs(got - want) < 1e-9, f"{what}: {got} != figure_data.json {want}"
    print("ok", what, got)


# ---------------------------------------------------------------- parsers (copied from make_figures.py)
def lines(path):
    return open(path, encoding="utf-8", errors="replace").read().splitlines()


def stream(path):
    rows = []
    for ln in lines(path):
        m = re.search(r"<<< D,(.*)$", ln)
        if not m:
            continue
        p = m.group(1).split(",")
        try:
            rows.append([float(x) for x in p[:10]])
        except (ValueError, IndexError):
            pass
    a = np.array(rows)
    a = a[np.argsort(a[:, 0])]
    return {"t": (a[:, 0] - a[0, 0]) / 1000.0, "q": a[:, 1:4], "r": a[:, 4:7], "u": a[:, 7:10]}


def t17_tests(path):
    tests, cur = [], None
    for ln in lines(path):
        m = re.match(r"\S+ (>>>|<<<) (.*)", ln)
        if not m:
            continue
        kind, text = m.groups()
        if kind == ">>>":
            if text.split()[0] in ("w", "m", "t"):
                cur = {"cmd": text, "s": [], "r": ""}
                tests.append(cur)
        elif cur is not None:
            if text.startswith("S,"):
                try:
                    cur["s"].append([float(x) for x in text.split(",")[1:5]])
                except ValueError:
                    pass
            elif text.startswith("R,") and not cur["r"]:
                cur["r"] = text
    for t in tests:
        a = np.array(t["s"]) if t["s"] else np.zeros((0, 4))
        t["t"], t["ref"], t["pos"], t["duty"] = a[:, 0] / 1000.0, a[:, 1] * J3_FIX, a[:, 2] * J3_FIX, a[:, 3]
    return tests


def moving(d, axis, tol):
    r = d["r"][:, axis]
    ch = np.where(np.abs(np.diff(r)) > tol)[0]
    i0, i1 = max(ch[0] - 10, 0), min(ch[-1] + 60, len(r) - 1)
    return slice(i0, i1)


def rel_steps(path, axis):
    segs, cur = [], None
    for ln in lines(path):
        if ">>> rel" in ln:
            cur = []
            segs.append(cur)
            continue
        if ">>> stream off" in ln:
            cur = None
        m = re.search(r"<<< D,(.*)$", ln)
        if m and cur is not None:
            p = m.group(1).split(",")
            try:
                cur.append([float(p[0]) / 1000, float(p[1 + axis]), float(p[4 + axis]), float(p[7 + axis])])
            except (ValueError, IndexError):
                pass
    return [np.array(x) for x in segs]


def step_metrics_band(t, ref, pos, band):
    amp = ref[-1] - pos[0]
    y = (pos - pos[0]) / amp
    outside = np.where(np.abs(pos - ref[-1]) > band)[0]
    settle = float(t[outside[-1] + 1]) if len(outside) and outside[-1] + 1 < len(t) else float("nan")
    return {"amp": round(float(abs(amp)), 2), "overshoot_pct": round(max(0.0, float(y.max() - 1.0)) * 100, 1),
            "t90_s": round(float(t[np.argmax(y >= 0.9)]), 2), "settle_band_s": round(settle, 2),
            "final_err": round(float(abs(ref[-1] - pos[-1])), 3)}


def trio_laps(path):
    laps, sp = {}, None
    for ln in lines(path):
        m = re.search(r">>> speed (\d+)", ln)
        if m:
            sp = int(m.group(1))
            continue
        if ">>> stream " in ln:
            sp = None
        m = re.search(r"<<< D,(.*)$", ln)
        if not m or sp is None:
            continue
        p = m.group(1).split(",")
        try:
            laps.setdefault(sp, []).append([float(x) for x in p[:10]] + [1.0 if p[13].strip() == "MOVING" else 0.0])
        except (ValueError, IndexError):
            pass
    return {k: np.array(v) for k, v in laps.items() if len(v) > 50}


def track_panels(ax_top, ax_bot, t, ref, pos, unit, title, err_lim=None):
    ax_top.plot(t, ref, "--", color=INK, lw=1.3, label="reference")
    ax_top.plot(t, pos, "-", color=BLUE, label="position")
    ax_top.set(title=title, ylabel=f"position [{unit}]")
    ax_top.legend(loc="upper right")
    ax_top.tick_params(labelbottom=False)
    err = ref - pos
    ax_bot.plot(t, err, "-", color=ORANGE, lw=1.4)
    ax_bot.axhline(0, color=MUTED, lw=0.6)
    ax_bot.set(xlabel="time [s]", ylabel=f"error [{unit}]")
    if err_lim:
        ax_bot.set_ylim(-err_lim, err_lim)
    return err


# ---------------------------------------------------------------- J3 feedforward, the four stages
FF_STAGES = [("01_base.log", "w 45 5 5", 0, "PID from simulation,\n$k_v$ = 0.0123"),
             ("03_kv.log", "w 45 5 5", 1, "PID tuned,\n$k_v$ = 0.0163"),
             ("04_ff.log", "w 45 5 5", 0, "+ friction $k_f$ = 0.07\n"),
             ("05_fino.log", "w 45 5 5", 0, "+ acceleration $k_a$,\n$k_v$ 0.0158, $k_f$ 0.06")]


def fig_j3_ff():
    fig, ax = plt.subplots(1, 4, figsize=FIGSIZE, sharey=True)
    for k, (a, (log, cmd, n, lab)) in enumerate(zip(ax, FF_STAGES)):
        t = [x for x in t17_tests(D13 / "j3_ajuste" / log) if x["cmd"] == cmd and len(x["s"]) > 50][n]
        err = t["ref"] - t["pos"]
        a.plot(t["t"], err, color=ORANGE, lw=1.3)
        a.axhline(0, color=MUTED, lw=0.6)
        a.set_title(lab, fontsize=11.5, fontweight="normal")
        a.set_xlabel("time [s]")
        mx = float(np.abs(err).max())
        a.text(0.97, 0.03, f"max |e| = {mx:.1f}°", transform=a.transAxes, ha="right", va="bottom", fontsize=11.5,
               color=INK)
        check(f"j3_ff {log} max_err_deg", round(mx, 2), REF["j3_ff"][k]["max_err_deg"])
    ax[0].set_ylabel("J3 tracking error [deg]")
    ax[0].set_ylim(-9.5, 9.5)
    fig.tight_layout(w_pad=0.8)
    sc.save(fig, "j3_feedforward", "j3_ajuste/ " + ", ".join(s[0] for s in FF_STAGES) + "; test `w 45 5 5`")


# ---------------------------------------------------------------- tracking of Z and J1
def fig_tracking():
    fig, ax = plt.subplots(2, 2, figsize=FIGSIZE, gridspec_kw={"height_ratios": [2.0, 1.0]})
    z = stream(D13 / "z_recorrido_completo_vmax4b.log")
    s = moving(z, 1, 1e-4)
    t = z["t"][s] - z["t"][s][0]
    ez = track_panels(ax[0, 0], ax[1, 0], t, z["r"][s, 1], z["q"][s, 1], "mm", "J2 (Z): 12 ↔ 246.6 mm at 4.0 mm/s", 0.5)
    check("z_track max_err_mm", round(float(np.abs(ez).max()), 3), REF["z_track"]["max_err_mm"])
    j = stream(D13 / "j1_lazo_cerrado_kv0.022.log")
    s = moving(j, 0, 1e-4)
    t = j["t"][s] - j["t"][s][0]
    ej = track_panels(ax[0, 1], ax[1, 1], t, j["r"][s, 0], j["q"][s, 0], "deg", "J1 (base): 152 ↔ 199° at 40 °/s", 1.0)
    check("j1_track max_err_deg", round(float(np.abs(ej).max()), 3), REF["j1_track"]["max_err_deg"])
    fig.align_ylabels(ax[:, 0])
    fig.align_ylabels(ax[:, 1])
    fig.tight_layout(h_pad=0.5, w_pad=1.6)
    sc.save(fig, "tracking", "z_recorrido_completo_vmax4b.log, j1_lazo_cerrado_kv0.022.log")


# ---------------------------------------------------------------- the three joints at once
def fig_trio():
    laps = trio_laps(D13 / "trio_largo.log")
    sp = max(laps)
    a = laps[sp]
    mv = a[:, 10] > 0.5
    e = np.abs(a[mv, 4:7] - a[mv, 1:4]).max(axis=0)
    for k, key in enumerate(("max_err_j1_deg", "max_err_z_mm", "max_err_j3_deg")):
        check(f"trio speed {sp} {key}", round(float(e[k]), 2), REF["trio"][str(sp)][key])
    t = (a[:, 0] - a[0, 0]) / 1000.0
    fig, ax = plt.subplots(2, 3, figsize=FIGSIZE, gridspec_kw={"height_ratios": [2.0, 1.0]})
    for k, (name, unit, lim) in enumerate((("J1 (base)", "deg", 1.0), ("J2 (Z)", "mm", 0.6), ("J3 (elbow)", "deg", 2.6))):
        track_panels(ax[0, k], ax[1, k], t, a[:, 4 + k], a[:, 1 + k], unit, name, lim)
        ax[0, k].get_legend().remove()
    ax[0, 1].legend(loc="lower left", ncol=1)          # report: J1 panel; here in the free corner of the Z panel
    for k in range(3):
        fig.align_ylabels(ax[:, k])
    fig.tight_layout(h_pad=0.5, w_pad=1.2)
    sc.save(fig, "trio", f"trio_largo.log, lap at speed {sp} %")


# ---------------------------------------------------------------- J1 and Z steps, three gain sets
def fig_j1_z_step():
    E = D13 / "escalones"
    panels = [(0, "deg", 0.2, "J1 (base): 8° step", [("j1_sim.log", "simulation gains  0.0612 / 0.0419 / 0.00379", ORANGE, "--"),
                                                    ("j1_b.log", "intermediate  0.09 / 0.015 / 0.006", AQUA, "-."),
                                                    ("j1_c.log", "tuned on the robot  0.12 / 0.01 / 0.008", BLUE, "-")]),
              (1, "mm", 0.1, "J2 (Z): 3 mm step", [("j2_sim.log", "simulation gains  0.371 / 0.919 / 0.0146", ORANGE, "--"),
                                                   ("j2_b.log", "intermediate  0.5 / 0.2 / 0.03", AQUA, "-."),
                                                   ("j2_c.log", "tuned on the robot  0.8 / 0.1 / 0.03", BLUE, "-")])]
    fig, ax = plt.subplots(1, 2, figsize=FIGSIZE)
    for a, (axis, unit, band, title, cases) in zip(ax, panels):
        nominal = 8.0 if axis == 0 else 3.0
        for f, lab, col, ls in cases:
            both = rel_steps(E / f, axis)
            s = both[0]
            t = s[:, 0] - s[0, 0]
            a.plot(t, s[:, 1] - s[-1, 2] + nominal, ls, color=col, label=lab)   # measured from the target, as in the report
            got = [step_metrics_band(x[:, 0] - x[0, 0], x[:, 2], x[:, 1], band) for x in both]
            for key in ("overshoot_pct", "settle_band_s"):
                check(f"j1_z_step {f} {key}", got[0][key], REF["j1_z_step"][f][0][key])
        amp = nominal
        a.axhspan(amp - band, amp + band, color=MUTED, alpha=0.12, lw=0)
        a.axhline(amp, color=INK, lw=1.0, ls=":")
        a.text(3.92, amp - band * 1.5, "reference and dead band", ha="right", va="top", color=MUTED, fontsize=SMALL)   # report: above the band, left
        a.set(title=f"{title} ($K_p$ / $K_i$ / $K_d$)", xlabel="time [s]", ylabel=f"displacement [{unit}]", xlim=(0, 4),
              ylim=(0, amp * 1.32))
        a.legend(loc="lower right", fontsize=SMALL + 0.5)
    fig.tight_layout(w_pad=1.4)
    sc.save(fig, "j1_z_step", "escalones/ j1_sim.log, j1_b.log, j1_c.log, j2_sim.log, j2_b.log, j2_c.log")


fig_j3_ff()
fig_tracking()
fig_trio()
fig_j1_z_step()
