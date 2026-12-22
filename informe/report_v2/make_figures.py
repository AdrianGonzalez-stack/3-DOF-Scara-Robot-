"""Figures of report_v2, drawn from the raw logs of the robot (read only) and from existing CAD images.

    pc\\.venv\\Scripts\\python.exe -B informe\\report_v2\\make_figures.py

Writes PNG files in informe/report_v2/fig/ and the measured numbers in fig/figure_data.json.
Nothing here talks to the robot: it only reads datos/raw/ and docs/.

Units of J3: every J3 log recorded before 13/12/2026 17:30 used the provisional scale of 80.93 counts/deg.
The real one is 99.0 counts/deg, so those angles are multiplied by J3_FIX = 80.93 / 99.0 to give real degrees.
"""
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "datos" / "raw"
D13 = RAW / "2026-12-13_pruebas"
D08 = RAW / "2026-12-08_pruebas"
OUT = Path(__file__).resolve().parent / "fig"
OUT.mkdir(exist_ok=True)

J3_FIX = 80.93 / 99.0
Z_CPU = 1485.0            # counts/mm (44 x 270 / 8)
J1_WINDOW_DEG = 58.1      # 5847 counts / 100.57 counts/deg

# colours: blue = measured position, dark grey dashed = reference, orange = second series, aqua = third
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
INK, MUTED, GRID = "#1a1a1a", "#555555", "#e3e3e3"

plt.rcParams.update({
    "font.size": 8, "font.family": "DejaVu Sans", "axes.titlesize": 8.5, "axes.titleweight": "bold",
    "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "lines.linewidth": 1.5, "legend.frameon": False, "savefig.dpi": 300,
    "figure.dpi": 100, "axes.titlelocation": "left",
})
DATA = {}


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("fig", name)


def lines(path):
    return open(path, encoding="utf-8", errors="replace").read().splitlines()


def tsec(stamp):
    h, m, s = stamp.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


# ---------------------------------------------------------------- parsers
def stream(path):
    """Rows of the firmware stream: D,t_ms,q1,q2,q3,r1,r2,r3,u1,u2,u3,... (q = position, r = reference, u = duty)."""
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


def z_speeds():
    pts = []
    for ln in lines(D13 / "z_velocidades.log"):
        m = re.search(r"### R,pwm=([\d.]+),sube=(-?\d+),baja=(-?\d+)", ln)
        if m:
            pts.append((float(m.group(1)), abs(int(m.group(2))) / Z_CPU, abs(int(m.group(3))) / Z_CPU))
    return np.array(pts)


def j1_speeds():
    """Mean speed over the switch-to-switch stroke: 58.1 deg / time from the pwm order to the limit event."""
    out, start = [], None
    for ln in lines(D13 / "j1_finales.log")[:270] + lines(D13 / "j1_velocidades.log"):   # 0.25 runs + 0.4 to 0.95 runs
        m = re.match(r"(\S+) ### j1 hacia (min|max) a PWM ([\d.]+); cuentas al empezar: (-?\d+)", ln)
        if m:
            start = (tsec(m.group(1)), m.group(2), float(m.group(3)), int(m.group(4)))
            continue
        m = re.match(r"(\S+) <<< evt j1 limit_(min|max)", ln)
        if m and start and len(start) == 4:
            start = start + (tsec(m.group(1)),)
            continue
        m = re.match(r"\S+ ### FIN por final de carrera\. Cuentas de j1: (-?\d+) -> (-?\d+)", ln)
        if m and start and len(start) == 5:
            counts = abs(int(m.group(2)) - int(m.group(1)))
            if counts > 5000:                      # full strokes only
                out.append((start[2], start[1], J1_WINDOW_DEG / (start[4] - start[0])))
            start = None
    return out


def j3_open_loop():
    pts = []
    for ln in lines(D08 / "j3_dinamica_095.log"):
        m = re.match(r"R,lazo_abierto,tramo=\d+,pwm=([+-][\d.]+),vpunta=([\d.]+)", ln)
        if m:
            pts.append((float(m.group(1)), float(m.group(2)) * J3_FIX))
    return pts


def t08_step(path):
    rows = []
    for ln in lines(path):
        p = ln.strip().split(",")
        if p[0] == "S" and len(p) >= 5:
            try:
                rows.append([float(x) for x in p[1:5]])
            except ValueError:
                pass
    a = np.array(rows)
    return a[:, 0] / 1000.0, a[:, 1] * J3_FIX, a[:, 2] * J3_FIX, a[:, 3]


def t17_tests(path):
    """Tests of the J3 tuning bench: command, summary line R and samples S,t_ms,ref,pos,duty (old degrees -> real)."""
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


def fit(v, pwm):
    kv, kf = np.polyfit(v, pwm, 1)
    return float(kv), float(kf)


# ---------------------------------------------------------------- figure: speed against PWM (open loop)
def fig_speed_pwm():
    fig, ax = plt.subplots(1, 3, figsize=(6.9, 2.25))
    z = z_speeds()
    kvu, kfu = fit(z[:, 1], z[:, 0])
    kvd, kfd = fit(z[:, 2], z[:, 0])
    ax[0].plot(z[:, 0], z[:, 1], "o-", color=BLUE, ms=4, label="up")
    ax[0].plot(z[:, 0], z[:, 2], "s--", color=ORANGE, ms=4, label="down")
    ax[0].set(title="J2 (Z)", xlabel="PWM duty", ylabel="speed [mm/s]", xlim=(0, 1), ylim=(0, 5))
    ax[0].legend(loc="upper left")
    DATA["z_speed"] = {"pwm": z[:, 0].tolist(), "up_mm_s": z[:, 1].round(2).tolist(), "down_mm_s": z[:, 2].round(2).tolist(),
                       "fit_up": {"kv": round(kvu, 4), "kf": round(kfu, 3)}, "fit_down": {"kv": round(kvd, 4), "kf": round(kfd, 3)}}

    j1 = j1_speeds()
    for d, mk, col, lab in (("max", "o-", BLUE, "towards end switch"), ("min", "s--", ORANGE, "towards home switch")):
        duties = sorted({p for p, dd, _ in j1 if dd == d})
        pts = [(p, float(np.mean([v for pp, dd, v in j1 if dd == d and pp == p]))) for p in duties]   # mean of repeats
        ax[1].plot([p for p, _ in pts], [v for _, v in pts], mk, color=col, ms=4, label=lab)
    allp = np.array([(p, v) for p, _, v in j1])
    kv1, kf1 = fit(allp[:, 1], allp[:, 0])
    ax[1].set(title="J1 (base)", xlabel="PWM duty", ylabel="speed [deg/s]", xlim=(0, 1), ylim=(0, 60))
    ax[1].legend(loc="upper left")
    DATA["j1_speed"] = {"points": [(p, d, round(v, 1)) for p, d, v in j1], "fit": {"kv": round(kv1, 4), "kf": round(kf1, 3)}}

    j3 = j3_open_loop()
    pos = sorted((p, v) for p, v in j3 if p > 0)
    neg = sorted((-p, v) for p, v in j3 if p < 0)
    ax[2].plot([p for p, _ in pos], [v for _, v in pos], "o-", color=BLUE, ms=4, label="counter-clockwise")
    ax[2].plot([p for p, _ in neg], [v for _, v in neg], "s--", color=ORANGE, ms=4, label="clockwise")
    allp = np.array([(abs(p), v) for p, v in j3])
    kv3, kf3 = fit(allp[:, 1], allp[:, 0])
    ax[2].set(title="J3 (elbow)", xlabel="PWM duty", ylabel="peak speed [deg/s]", xlim=(0, 1), ylim=(0, 70))
    ax[2].legend(loc="upper left")
    DATA["j3_speed"] = {"points_real_deg_s": [(p, round(v, 1)) for p, v in j3], "fit": {"kv": round(kv3, 4), "kf": round(kf3, 3)}}
    fig.tight_layout(w_pad=1.2)
    save(fig, "speed_pwm")


# ---------------------------------------------------------------- figure: closed-loop tracking of Z and J1
def track_panels(ax_top, ax_bot, t, ref, pos, unit, title, err_lim=None):
    ax_top.plot(t, ref, "--", color=INK, lw=1.0, label="reference")
    ax_top.plot(t, pos, "-", color=BLUE, label="position")
    ax_top.set(title=title, ylabel=f"position [{unit}]")
    ax_top.legend(loc="upper right")
    ax_top.tick_params(labelbottom=False)
    err = ref - pos
    ax_bot.plot(t, err, "-", color=ORANGE, lw=1.1)
    ax_bot.axhline(0, color=MUTED, lw=0.6)
    ax_bot.set(xlabel="time [s]", ylabel=f"error [{unit}]")
    if err_lim:
        ax_bot.set_ylim(-err_lim, err_lim)
    return err


def moving(d, axis, tol):
    """Indices from the first to the last sample in which the reference changes (plus a margin)."""
    r = d["r"][:, axis]
    ch = np.where(np.abs(np.diff(r)) > tol)[0]
    i0, i1 = max(ch[0] - 10, 0), min(ch[-1] + 60, len(r) - 1)
    return slice(i0, i1)


def fig_tracking():
    fig, ax = plt.subplots(2, 2, figsize=(6.9, 3.5), gridspec_kw={"height_ratios": [2.0, 1.0]})
    z = stream(D13 / "z_recorrido_completo_vmax4b.log")
    s = moving(z, 1, 1e-4)
    t = z["t"][s] - z["t"][s][0]
    ez = track_panels(ax[0, 0], ax[1, 0], t, z["r"][s, 1], z["q"][s, 1], "mm", "J2 (Z): 12 ↔ 246.6 mm at 4.0 mm/s", 0.5)
    r = z["r"][s, 1]
    up = np.gradient(r, t) > 0.5
    dn = np.gradient(r, t) < -0.5
    DATA["z_track"] = {"log": "z_recorrido_completo_vmax4b.log", "max_err_mm": round(float(np.abs(ez).max()), 3),
                       "max_err_up_mm": round(float(np.abs(ez[up]).max()), 3), "max_err_down_mm": round(float(np.abs(ez[dn]).max()), 3),
                       "time_up_s": round(float(t[up][-1] - t[up][0]), 1), "time_down_s": round(float(t[dn][-1] - t[dn][0]), 1),
                       "mean_duty_up": round(float(np.abs(z["u"][s, 1][up]).mean()), 2),
                       "mean_duty_down": round(float(np.abs(z["u"][s, 1][dn]).mean()), 2),
                       "final_err_mm": round(float(ez[-1]), 3)}

    j = stream(D13 / "j1_lazo_cerrado_kv0.022.log")
    s = moving(j, 0, 1e-4)
    t = j["t"][s] - j["t"][s][0]
    ej = track_panels(ax[0, 1], ax[1, 1], t, j["r"][s, 0], j["q"][s, 0], "deg", "J1 (base): 152 ↔ 199° at 40 °/s", 1.0)
    DATA["j1_track"] = {"log": "j1_lazo_cerrado_kv0.022.log", "max_err_deg": round(float(np.abs(ej).max()), 3),
                        "max_duty": round(float(np.abs(j["u"][s, 0]).max()), 2)}
    fig.align_ylabels(ax[:, 0])
    fig.align_ylabels(ax[:, 1])
    fig.tight_layout(h_pad=0.4, w_pad=1.4)
    save(fig, "tracking_z_j1")


# ---------------------------------------------------------------- figure: J3 step responses (08/12)
def step_metrics(t, ref, pos):
    amp = ref[-1] - pos[0]
    y = (pos - pos[0]) / amp
    over = max(0.0, float(y.max() - 1.0)) * 100
    outside = np.where(np.abs(y - 1) > 0.02)[0]
    settle = float(t[outside[-1] + 1]) if len(outside) and outside[-1] + 1 < len(t) else float("nan")
    return {"amp_deg": round(float(amp), 2), "overshoot_pct": round(over, 1), "settle_2pct_s": round(settle, 2),
            "final_err_deg": round(float(ref[-1] - pos[-1]), 3)}


def fig_j3_step():
    cases = [("j3_pid_01.log", "simulation gains  0.0378 / 0.0486 / 0.00116", ORANGE, "--"),
             ("j3_pid_ajuste_4.log", "intermediate  0.0378 / 0.015 / 0.003", AQUA, "-."),
             ("j3_pid_kp55_1.log", "tuned on the robot  0.055 / 0.02 / 0.004", BLUE, "-")]
    fig, ax = plt.subplots(1, 2, figsize=(6.9, 2.35), gridspec_kw={"width_ratios": [1.25, 1]})
    DATA["j3_step"] = {}
    for f, lab, col, ls in cases:
        t, ref, pos, _ = t08_step(D08 / f)
        ax[0].plot(t, pos - pos[0], ls, color=col, label=lab)
        DATA["j3_step"][f] = step_metrics(t, ref, pos)
    amp = 10 * J3_FIX
    ax[0].axhline(amp, color=INK, lw=0.9, ls=":")
    ax[0].text(2.95, amp - 0.25, "reference", ha="right", va="top", color=MUTED, fontsize=7)
    ax[0].set(title="J3: 8.2° step, three gain sets ($K_p$ / $K_i$ / $K_d$)", xlabel="time [s]", ylabel="angle [deg]",
              xlim=(0, 3), ylim=(0, 10.6))
    ax[0].legend(loc="lower right")
    for f, lab, col, ls in (("j3_pid_final_3.log", "36.8° step", BLUE, "-"), ("j3_pid_final_2.log", "73.6° step", ORANGE, "--")):
        t, ref, pos, _ = t08_step(D08 / f)
        ax[1].plot(t, np.abs(pos - pos[0]), ls, color=col, label=lab)
        DATA["j3_step"][f] = step_metrics(t, ref, pos)
    ax[1].set(title="J3: larger steps, tuned gains (duty ≤ 0.35)", xlabel="time [s]", ylabel="angle travelled [deg]", xlim=(0, 6))
    ax[1].legend(loc="lower right")
    fig.tight_layout(w_pad=1.2)
    save(fig, "j3_step")


# ---------------------------------------------------------------- figure: J3 feedforward, before / after
FF_STAGES = [("01_base.log", "w 45 5 5", 0, "PID from simulation,\n$k_v$ = 0.0123"),
             ("03_kv.log", "w 45 5 5", 1, "PID tuned,\n$k_v$ = 0.0163"),
             ("04_ff.log", "w 45 5 5", 0, "+ friction $k_f$ = 0.07"),
             ("05_fino.log", "w 45 5 5", 0, "+ acceleration $k_a$,\n$k_v$ 0.0158, $k_f$ 0.06")]


def pick(log, cmd, n):
    tests = [t for t in t17_tests(D13 / "j3_ajuste" / log) if t["cmd"] == cmd and len(t["s"]) > 50]
    return tests[n]


def fig_j3_ff():
    fig, ax = plt.subplots(1, 4, figsize=(6.9, 2.05), sharey=True)
    DATA["j3_ff"] = []
    for a, (log, cmd, n, lab) in zip(ax, FF_STAGES):
        t = pick(log, cmd, n)
        err = t["ref"] - t["pos"]
        a.plot(t["t"], err, color=ORANGE, lw=0.9)
        a.axhline(0, color=MUTED, lw=0.6)
        a.set_title(lab, fontsize=7.5, fontweight="normal")
        a.set_xlabel("time [s]")
        mx = float(np.abs(err).max())
        a.text(0.97, 0.04, f"max |e| = {mx:.1f}°", transform=a.transAxes, ha="right", va="bottom", fontsize=7.5, color=INK)
        DATA["j3_ff"].append({"log": log, "cmd": cmd, "max_err_deg": round(mx, 2), "rms_deg": round(float(np.sqrt((err ** 2).mean())), 2),
                              "peak_speed_deg_s": round(float(np.abs(np.gradient(t["ref"], t["t"])).max()), 1),
                              "amplitude_deg": round(float(np.abs(t["ref"]).max()), 1), "board_summary": t["r"][:200]})
    ax[0].set_ylabel("tracking error [deg]")
    ax[0].set_ylim(-9.5, 9.5)
    fig.tight_layout(w_pad=0.6)
    save(fig, "j3_feedforward")


# ---------------------------------------------------------------- annex D figures
def fig_z_moves():
    z = stream(D13 / "z_lazo_cerrado.log")
    s = moving(z, 1, 1e-4)
    t = z["t"][s] - z["t"][s][0]
    fig, ax = plt.subplots(3, 1, figsize=(6.3, 4.2), sharex=True, gridspec_kw={"height_ratios": [2, 1, 1]})
    e = track_panels(ax[0], ax[1], t, z["r"][s, 1], z["q"][s, 1], "mm", "J2 (Z): moves to 70, 20 and 45 mm at 3.6 mm/s", 0.4)
    ax[1].set_xlabel("")
    ax[1].tick_params(labelbottom=False)
    ax[2].plot(t, z["u"][s, 1], color=AQUA, lw=1.1)
    ax[2].set(xlabel="time [s]", ylabel="PWM duty", ylim=(-1, 1))
    DATA["z_moves"] = {"log": "z_lazo_cerrado.log", "max_err_mm": round(float(np.abs(e).max()), 3),
                       "mean_abs_err_mm": round(float(np.abs(e).mean()), 3)}
    fig.align_ylabels(ax)
    fig.tight_layout(h_pad=0.4)
    save(fig, "annex_z_moves")


def fig_j1_before_after():
    fig, ax = plt.subplots(2, 1, figsize=(6.3, 3.3), sharex=False, gridspec_kw={"height_ratios": [1, 1]})
    DATA["j1_ff"] = {}
    for a, (f, lab) in zip(ax, (("j1_lazo_cerrado.log", "$k_v$ = 0.019, $k_f$ = 0.02, $k_a$ = 0"),
                                 ("j1_lazo_cerrado_kv0.022.log", "$k_v$ = 0.022, $k_f$ = 0.02, $k_a$ = 0.0015"))):
        j = stream(D13 / f)
        s = moving(j, 0, 1e-4)
        t = j["t"][s] - j["t"][s][0]
        e = j["r"][s, 0] - j["q"][s, 0]
        a.plot(t, e, color=ORANGE, lw=1.1, label="tracking error")
        a.plot(t, j["u"][s, 0], color=AQUA, lw=1.0, ls="--", label="PWM duty")
        a.axhline(0, color=MUTED, lw=0.6)
        a.set(title=f"J1 ramps between 152° and 199° at 40 °/s: {lab}", ylabel="error [deg] · duty", ylim=(-3.2, 3.2))
        a.text(0.99, 0.05, f"max |e| = {np.abs(e).max():.2f}°", transform=a.transAxes, ha="right", fontsize=7.5)
        DATA["j1_ff"][f] = round(float(np.abs(e).max()), 3)
    ax[0].legend(loc="upper right", ncol=2)
    ax[1].set_xlabel("time [s]")
    fig.tight_layout(h_pad=0.6)
    save(fig, "annex_j1_feedforward")


def fig_j3_profile():
    tests = [t for t in t17_tests(D13 / "j3_ajuste" / "07_rampas.log") if t["cmd"].startswith("t ") and len(t["s"]) > 20]
    sel = [t for t in tests if t["cmd"] in ("t 55 60 600", "t -55 60 600", "t 0 60 600")][:3]
    fig, ax = plt.subplots(2, 3, figsize=(6.9, 3.0), gridspec_kw={"height_ratios": [2, 1]}, sharey="row")
    DATA["j3_profile"] = []
    for k, t in enumerate(sel):
        e = t["ref"] - t["pos"]
        ax[0, k].plot(t["t"], t["ref"], "--", color=INK, lw=1.0, label="reference")
        ax[0, k].plot(t["t"], t["pos"], color=BLUE, label="position")
        ax[0, k].tick_params(labelbottom=False)
        ax[1, k].plot(t["t"], e, color=ORANGE, lw=1.1)
        ax[1, k].axhline(0, color=MUTED, lw=0.6)
        ax[1, k].set_xlabel("time [s]")
        ax[0, k].set_title(f"move {k + 1}", fontsize=8)
        DATA["j3_profile"].append({"cmd": t["cmd"], "max_err_deg": round(float(np.abs(e).max()), 2),
                                   "final_err_deg": round(float(e[-1]), 2), "board": t["r"][:160]})
    ax[0, 0].set_ylabel("angle [deg]")
    ax[1, 0].set_ylabel("error [deg]")
    ax[0, 0].legend(loc="best")
    fig.tight_layout(h_pad=0.4, w_pad=0.6)
    save(fig, "annex_j3_profile")


def fig_j3_speeds():
    """Maximum error of sine references of increasing peak speed, with the final feedforward (06_velocidades.log)."""
    rows = []
    for t in t17_tests(D13 / "j3_ajuste" / "06_velocidades.log"):
        if t["cmd"].startswith("w 45") and len(t["s"]) > 50:
            e = t["ref"] - t["pos"]
            v = float(np.abs(np.gradient(t["ref"], t["t"])).max())
            rows.append((v, float(np.abs(e).max()), float(np.abs(t["duty"]).max())))
    rows = np.array(sorted(rows))
    fig, ax = plt.subplots(1, 2, figsize=(6.3, 2.2))
    ax[0].plot(rows[:, 0], rows[:, 1], "o", color=BLUE, ms=4.5)
    ax[0].set(xlabel="peak reference speed [deg/s]", ylabel="max tracking error [deg]", ylim=(0, 1.0), title="J3: error against speed")
    ax[1].plot(rows[:, 0], rows[:, 2], "s", color=ORANGE, ms=4.5)
    ax[1].axhline(0.95, color=MUTED, lw=0.8, ls=":")
    ax[1].text(rows[0, 0], 0.96, "duty limit 0.95", fontsize=7, color=MUTED, va="bottom")
    ax[1].set(xlabel="peak reference speed [deg/s]", ylabel="max PWM duty", ylim=(0, 1.05), title="J3: duty needed")
    DATA["j3_speeds"] = rows.round(2).tolist()
    fig.tight_layout(w_pad=1.2)
    save(fig, "annex_j3_speeds")


def home_all_runs(path):
    ev, runs = [], []
    for ln in lines(path):
        m = re.match(r"(\S+) (>>>|<<<) (.*)", ln)
        if not m:
            continue
        ts, kind, text = m.groups()
        if kind == ">>>" and text.strip() == "home all":
            runs.append({"start": tsec(ts), "shift": {}})
        elif runs and "home_done" in text:
            mm = re.search(r"evt (j\d) home_done off=\S+ shift=(-?[\d.]+)", text)
            if mm:
                runs[-1]["shift"][mm.group(1)] = float(mm.group(2))
        elif runs and "homeall_done" in text:
            runs[-1]["seconds"] = round(tsec(ts) - runs[-1]["start"], 1)
    return runs


def home_all_table():
    DATA["home_all"] = home_all_runs(D13 / "home_all.log")
    # Repeatability: consecutive Home All without a reset; `shift` = zero of this homing minus the previous one.
    # The first run after boot has no previous zero (shift 0), so it is left out.
    rep = D13 / "home_all_repetibilidad.log"
    if rep.exists():
        runs = [r for r in home_all_runs(rep) if "seconds" in r][1:]
        out = {"log": rep.name, "runs": len(runs), "seconds": [r["seconds"] for r in runs]}
        for ax in ("j1", "j2", "j3"):
            v = [r["shift"][ax] for r in runs if ax in r["shift"]]
            out[ax] = {"shifts": [round(x, 3) for x in v], "max_abs": round(max(abs(x) for x in v), 3),
                       "std": round(float(np.std(v)), 3)}
        DATA["home_repeat"] = out


# ---------------------------------------------------------------- figure: J1 and Z step responses (13/12, escalones/)
def rel_steps(path, axis):
    """Step tests of scripts/consola/ensayos.py: one array [t, pos, ref, duty] per `rel` command."""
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
    """Overshoot, rise time to 90 % and time to enter and stay inside `band` (the dead band of the axis)."""
    amp = ref[-1] - pos[0]
    y = (pos - pos[0]) / amp
    outside = np.where(np.abs(pos - ref[-1]) > band)[0]
    settle = float(t[outside[-1] + 1]) if len(outside) and outside[-1] + 1 < len(t) else float("nan")
    return {"amp": round(float(abs(amp)), 2), "overshoot_pct": round(max(0.0, float(y.max() - 1.0)) * 100, 1),
            "t90_s": round(float(t[np.argmax(y >= 0.9)]), 2), "settle_band_s": round(settle, 2),
            "final_err": round(float(abs(ref[-1] - pos[-1])), 3)}


def fig_j1_z_step():
    E = D13 / "escalones"
    panels = [(0, "deg", 0.2, "J1 (base): 8° step", [("j1_sim.log", "simulation gains  0.0612 / 0.0419 / 0.00379", ORANGE, "--"),
                                                    ("j1_b.log", "intermediate  0.09 / 0.015 / 0.006", AQUA, "-."),
                                                    ("j1_c.log", "tuned on the robot  0.12 / 0.01 / 0.008", BLUE, "-")]),
              (1, "mm", 0.1, "J2 (Z): 3 mm step", [("j2_sim.log", "simulation gains  0.371 / 0.919 / 0.0146", ORANGE, "--"),
                                                   ("j2_b.log", "intermediate  0.5 / 0.2 / 0.03", AQUA, "-."),
                                                   ("j2_c.log", "tuned on the robot  0.8 / 0.1 / 0.03", BLUE, "-")])]
    fig, ax = plt.subplots(1, 2, figsize=(6.9, 2.5))
    DATA["j1_z_step"] = {}
    for a, (axis, unit, band, title, cases) in zip(ax, panels):
        nominal = 8.0 if axis == 0 else 3.0
        for f, lab, col, ls in cases:
            both = rel_steps(E / f, axis)
            s = both[0]
            t = s[:, 0] - s[0, 0]
            a.plot(t, s[:, 1] - s[-1, 2] + nominal, ls, color=col, label=lab)   # measured from the target, so the curves share the reference
            DATA["j1_z_step"][f] = [step_metrics_band(x[:, 0] - x[0, 0], x[:, 2], x[:, 1], band) for x in both]
        amp = nominal
        a.axhspan(amp - band, amp + band, color=MUTED, alpha=0.12, lw=0)
        a.axhline(amp, color=INK, lw=0.9, ls=":")
        a.text(0.06, amp + band * 1.6, "reference and dead band", ha="left", va="bottom", color=MUTED, fontsize=6.5)
        a.set(title=f"{title} ($K_p$ / $K_i$ / $K_d$)", xlabel="time [s]", ylabel=f"displacement [{unit}]", xlim=(0, 4), ylim=(0, amp * 1.32))
        a.legend(loc="lower right", fontsize=6.5)
    fig.tight_layout(w_pad=1.2)
    save(fig, "j1_z_step")


# ---------------------------------------------------------------- annex figure: J1 ramps, simulation gains against tuned gains
def fig_j1_pid():
    """Ramps 152 <-> 199 deg at 40 deg/s recorded by scripts/consola/j1_ajuste.py with Z raised (CSV: t_s, ref, pos, duty)."""
    d = D13 / "j1_ajuste"
    cases = (("z230_sim.csv", "simulation gains 0.0612 / 0.0419 / 0.00379"), ("z230_kp12.csv", "tuned gains 0.12 / 0.01 / 0.008"))
    fig, ax = plt.subplots(2, 1, figsize=(6.3, 3.3))
    DATA["j1_pid"] = {}
    for a, (f, lab) in zip(ax, cases):
        m = np.loadtxt(d / f, delimiter=",", skiprows=2)
        t, e, u = m[:, 0], m[:, 1] - m[:, 2], m[:, 3]
        mv = np.abs(np.gradient(m[:, 1], t)) > 0.5
        a.plot(t, e, color=ORANGE, lw=1.1, label="tracking error")
        a.plot(t, u, color=AQUA, lw=1.0, ls="--", label="PWM duty")
        a.axhline(0, color=MUTED, lw=0.6)
        a.set(title=f"J1 ramps between 152° and 199° at 40 °/s: {lab}", ylabel="error [deg] · duty", ylim=(-1.6, 1.6))
        a.text(0.99, 0.05, f"max |e| = {np.abs(e[mv]).max():.2f}°", transform=a.transAxes, ha="right", fontsize=7.5)
        DATA["j1_pid"][f] = {"max_err_deg": round(float(np.abs(e[mv]).max()), 2), "max_duty": round(float(np.abs(u).max()), 2),
                             "rest_err_deg": round(float(np.abs(e[-5:]).mean()), 2)}
    ax[0].legend(loc="upper right", ncol=2)
    ax[1].set_xlabel("time [s]")
    fig.tight_layout(h_pad=0.6)
    save(fig, "annex_j1_pid")


# ---------------------------------------------------------------- figure: the three joints at once (13/12, trio_largo.log)
def trio_laps(path):
    """Stream rows of trio_largo.log grouped by the `speed` in force: {speed: array[t, q1..q3, r1..r3, u1..u3]} (MOVING only kept apart)."""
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


def fig_trio():
    laps = trio_laps(D13 / "trio_largo.log")
    DATA["trio"] = {"log": "trio_largo.log"}
    for sp, a in sorted(laps.items()):
        mv = a[:, 10] > 0.5
        e = np.abs(a[mv, 4:7] - a[mv, 1:4]).max(axis=0)
        u = np.abs(a[mv, 7:10]).max(axis=0)
        DATA["trio"][str(sp)] = {"max_err_j1_deg": round(float(e[0]), 2), "max_err_z_mm": round(float(e[1]), 2),
                                 "max_err_j3_deg": round(float(e[2]), 2), "max_duty": [round(float(x), 2) for x in u],
                                 "moving_s": round(float(mv.sum() * 0.02), 1)}
    a = laps[max(laps)]
    t = (a[:, 0] - a[0, 0]) / 1000.0
    fig, ax = plt.subplots(2, 3, figsize=(6.9, 3.3), gridspec_kw={"height_ratios": [2.0, 1.0]})
    for k, (name, unit, lim) in enumerate((("J1 (base)", "deg", 1.0), ("J2 (Z)", "mm", 0.6), ("J3 (elbow)", "deg", 2.6))):
        track_panels(ax[0, k], ax[1, k], t, a[:, 4 + k], a[:, 1 + k], unit, name, lim)
        ax[0, k].get_legend().remove()
    ax[0, 0].legend(loc="lower left", ncol=1)
    for k in range(3):
        fig.align_ylabels(ax[:, k])
    fig.tight_layout(h_pad=0.4, w_pad=1.0)
    save(fig, "trio")


# ---------------------------------------------------------------- annex figure: the stacking run (13/12, apilar_2206.log)
def fig_stacking():
    """Joint positions during the stacking run of 22:06 (scripts/consola/apilar.py at 100 %), with the gains stored at 21:59."""
    log = "apilar_2206.log"
    d = stream(D13 / log)
    t, q, r, u = d["t"], d["q"], d["r"], d["u"]
    marks = []                                   # start of each cube, from the "### cubo n" notes of the script
    first = None
    for ln in lines(D13 / log):
        if first is None and "<<< D," in ln:
            first = tsec(ln.split()[0])
        m = re.match(r"(\S+) ### cubo (\d)", ln)
        if m and first is not None:
            marks.append((tsec(m.group(1)) - first, int(m.group(2))))
    e = np.abs(r - q)
    DATA["stacking"] = {"log": log, "duration_s": round(float(t[-1]), 1),
                        "max_err_j1_deg": round(float(e[:, 0].max()), 2), "max_err_z_mm": round(float(e[:, 1].max()), 2),
                        "max_err_j3_deg": round(float(e[:, 2].max()), 2),
                        "max_duty": [round(float(x), 2) for x in np.abs(u).max(axis=0)],
                        "cube_starts_s": [round(x, 1) for x, _ in marks]}
    fig, ax = plt.subplots(3, 1, figsize=(6.6, 4.0), sharex=True)
    for k, (name, unit) in enumerate((("J1 (base)", "deg"), ("J2 (Z)", "mm"), ("J3 (elbow)", "deg"))):
        ax[k].plot(t, r[:, k], "--", color=INK, lw=1.0, label="reference")
        ax[k].plot(t, q[:, k], "-", color=BLUE, label="position")
        ax[k].set(title=name, ylabel=f"position [{unit}]")
        for x, _ in marks:
            ax[k].axvline(x, color=MUTED, lw=0.6, ls=":")
    top = ax[1].get_ylim()[1]
    for x, n in marks:
        ax[1].text(x + 0.8, top, f"cube {n}", fontsize=7, color=MUTED, va="top")
    ax[0].legend(loc="lower right", bbox_to_anchor=(1.0, 0.98), ncol=2, borderaxespad=0)
    ax[2].set_xlabel("time [s]")
    fig.align_ylabels(ax)
    fig.tight_layout(h_pad=0.5)
    save(fig, "annex_stacking")


# ---------------------------------------------------------------- computed figure: workspace with the measured limits
def fig_workspace():
    """TCP positions reachable inside the soft limits stored on the robot on 13/12 (CAD link lengths)."""
    L1, L3 = 200.0, 184.98
    q1 = np.radians(np.linspace(150.6, 200.7, 140))
    q3 = np.radians(np.linspace(-110.4, 76.9, 260))
    Q1, Q3 = np.meshgrid(q1, q3)
    x = L1 * np.cos(Q1) + L3 * np.cos(Q1 + Q3)
    y = L1 * np.sin(Q1) + L3 * np.sin(Q1 + Q3)
    fig, ax = plt.subplots(figsize=(3.3, 3.0))
    ax.scatter(x, y, s=0.6, color=BLUE, alpha=0.25, linewidths=0, rasterized=True)
    ax.add_patch(plt.Rectangle((-134.13, -176.63), 373.26, 353.26, fill=False, ec=ORANGE, lw=1.3, ls="--"))
    ax.text(52, 150, "keep-out zone over\nthe base (z < 37 mm)", fontsize=6.5, color=INK, ha="center", va="top")
    ax.plot(0, 0, "^", color=INK, ms=6)
    ax.text(12, -6, "J1 axis", fontsize=7, va="top")
    for ang, lab in ((150.6, "150.6°"), (200.7, "200.7°")):
        a = np.radians(ang)
        ax.plot([0, L1 * np.cos(a)], [0, L1 * np.sin(a)], color=MUTED, lw=0.8)
        ax.text(L1 * np.cos(a) * 0.55, L1 * np.sin(a) * 0.55 + (12 if ang < 180 else -12), lab, fontsize=6.5, color=MUTED, ha="center")
    ax.set(xlabel="x [mm]", ylabel="y [mm]", xlim=(-420, 260), ylim=(-340, 340))
    ax.set_aspect("equal")
    fig.tight_layout()
    save(fig, "workspace_measured")


# ---------------------------------------------------------------- diagram: power and signals as wired on 13/12 (docs/PINOUT.md)
def fig_wiring_diagram():
    # 15/12/2026: el MB102 se estropeó; la lógica (3,3 V) y el servo (5 V) vuelven a salir de la placa ESP32 (USB)
    fig, ax = plt.subplots(figsize=(6.9, 3.9))
    ax.set(xlim=(0, 100), ylim=(-1.5, 51))
    ax.axis("off")
    RED, LOG = "#b04a3a", "#1b64be"

    def box(x, y, w, h, title, sub="", ec=INK, fc="white"):
        ax.add_patch(plt.Rectangle((x, y), w, h, fc=fc, ec=ec, lw=1.2))
        ax.text(x + w / 2, y + h * (0.66 if sub else 0.5), title, ha="center", va="center", fontsize=7.5, fontweight="bold", color=INK)
        if sub:
            ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center", fontsize=6.3, color=MUTED, linespacing=1.15)

    def arrow(x0, y0, x1, y1, col, txt="", dy=1.2, ls="-", ha="center"):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color=col, lw=1.3, ls=ls))
        if txt:
            ax.text((x0 + x1) / 2, (y0 + y1) / 2 + dy, txt, fontsize=6.2, color=col, ha=ha, va="bottom")

    box(1, 42, 17, 8, "12 V supply", "motor power only", ec=RED, fc="#fbf1ef")
    box(1, 6, 17, 9, "PC", "console and\nprogramming", ec=INK)
    box(27, 6, 19, 13, "ESP32", "control task 200 Hz\npowered by USB", ec=LOG, fc="#eef3fa")
    box(60, 40, 18, 10, "TB6612 no. 1", "A: J1 · B: J2", ec=ORANGE, fc="#fdf1e8")
    box(60, 26, 18, 10, "TB6612 no. 2", "A+B in parallel: J3", ec=ORANGE, fc="#fdf1e8")
    box(85, 43.5, 14, 6.5, "J1 motor", "encoder 36/39")
    box(85, 35, 14, 6.5, "J2 motor (Z)", "encoder 4/15")
    box(85, 26.5, 14, 6.5, "J3 motor", "encoder 34/35")
    box(58, 5.5, 22, 10, "6 limit switches", "active low, 3.3 V\npins 23/22, 21/19, 18/13", ec="#2e7d32", fc="#f1f6ef")
    box(85, 6, 14, 9, "SG90 servo", "signal: GPIO 2")

    arrow(18, 47.5, 60, 47.5, RED, "12 V (VM), direct, not through the breadboard", dy=0.4)
    arrow(69, 40, 69, 36, RED)
    ax.plot([30, 30], [19, 31], color=LOG, lw=1.3)
    arrow(30, 31, 60, 31, LOG)
    ax.text(19.5, 31.6, "3.3 V (ESP32 3V3 pin): driver logic,\nencoders and limit switches", fontsize=6.2, color=LOG, ha="left", va="bottom")
    ax.plot([34, 34, 92, 92], [6, 2.5, 2.5, 3], color=LOG, lw=1.3, ls="--")
    ax.annotate("", xy=(92, 6), xytext=(92, 3), arrowprops=dict(arrowstyle="-|>", color=LOG, lw=1.3))
    ax.text(57, 3.0, "5 V from the ESP32 5V pin: servo only", fontsize=6.2, color=LOG, ha="center", va="bottom")
    arrow(18, 10.5, 27, 10.5, INK, "USB", dy=1.2)
    arrow(46, 17, 60, 42, LOG)
    ax.text(44.5, 38.5, "J1: PWM 32, IN 25/33\nJ2: PWM 14, IN 26/27", fontsize=6.2, color=LOG, ha="center", va="bottom")
    arrow(46, 14, 60, 28, LOG)
    ax.text(54.5, 16.5, "J3: PWM 16,\nIN 5/17", fontsize=6.2, color=LOG, ha="left", va="bottom")
    arrow(58, 10.5, 46, 10.5, "#2e7d32")
    arrow(78, 46.5, 85, 46.5, RED)
    arrow(78, 42.5, 85, 38.5, RED)
    arrow(78, 30, 85, 30, RED)
    ax.text(50, -0.5, "Common ground between the 12 V supply and the ESP32; STBY of both drivers tied to VCC.", fontsize=6.3, color=MUTED, ha="center")
    save(fig, "diagram_wiring")


def crop(src, name, box=None, width=None):
    im = Image.open(ROOT / src).convert("RGB")
    if box:
        w, h = im.size
        im = im.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
    if width and im.size[0] > width:
        im = im.resize((width, round(im.size[1] * width / im.size[0])), Image.LANCZOS)
    im.save(OUT / f"{name}.png", optimize=True)
    print("cad", name, im.size)


def cad_images():
    crop("docs/montaje/img/portada.png", "cad_robot", (0.17, 0.0, 0.84, 1.0), 1400)
    crop("informe/report/generated/fig/cad_lid.png", "cad_lid")
    crop("informe/report/generated/fig/cad_tensor.png", "cad_tensor")
    crop("informe/report/generated/fig/gripper_v2.png", "cad_gripper_v2")
    crop("docs/cad/accionador_j1_v3/03_pieza_v3_cambios.png", "cad_actuator_v3", (0.0, 0.17, 0.56, 0.95), 1500)
    crop("docs/cad/accionador_j1_v3/00_zonas_de_roce.png", "cad_actuator_problem", (0.50, 0.19, 1.0, 0.92), 1400)
    crop("docs/cad/pinza_v2_3/carcasa_v2_3_seccion.png", "cad_gripper_v23", (0.0, 0.17, 1.0, 0.97), 1800)
    crop("docs/cad/utillaje/02_realce_calzo.png", "cad_shim", (0.74, 0.06, 1.0, 0.72), 900)
    crop("docs/cad/utillaje/02_realce_calzo.png", "cad_shim_part", (0.0, 0.12, 0.37, 0.44), 900)
    crop("informe/figuras/diagrama_electronica.png", "diagram_electronics", None, 2200)
    crop("informe/figuras/diagrama_lazo.png", "diagram_loop", None, 2000)
    crop("informe/figuras/espacio_trabajo.png", "cad_workspace", None, 1500)
    crop("docs/mapa_mesa/Mapa_mesa_vista.png", "cad_table_map", None, 1800)
    for n in ("J2_completo", "grupo_00"):
        crop(f"docs/electronica/reconexion/{n}.png", f"wiring_{n}", None, 1600)
    for j in (1, 2, 3):
        crop(f"informe/figuras/pid_comparacion_j{j}.png", f"sim_pid_j{j}", None, 1400)
        crop(f"informe/figuras/identificacion_j{j}.png", f"sim_ident_j{j}", None, 1400)


if __name__ == "__main__":
    fig_speed_pwm()
    fig_tracking()
    fig_j3_step()
    fig_j3_ff()
    fig_z_moves()
    fig_j1_before_after()
    fig_j3_profile()
    fig_j3_speeds()
    fig_trio()
    fig_stacking()
    fig_j1_pid()
    fig_j1_z_step()
    home_all_table()
    fig_workspace()
    fig_wiring_diagram()
    cad_images()
    (OUT / "figure_data.json").write_text(json.dumps(DATA, indent=1, ensure_ascii=False), encoding="utf-8")
    print("ok")
