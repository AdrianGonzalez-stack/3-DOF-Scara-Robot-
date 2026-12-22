"""Slide versions (16:9, English, large type) of figures used in the annex slides.

    speed_pwm.png       <- fig_speed_pwm of make_figures.py        (fig/speed_pwm.png)              MEASURED
    j3_speeds.png       <- fig_j3_speeds                           (fig/annex_j3_speeds.png)        MEASURED
    j1_feedforward.png  <- fig_j1_before_after                     (fig/annex_j1_feedforward.png)   MEASURED
    j1_pid.png          <- fig_j1_pid                              (fig/annex_j1_pid.png)           MEASURED
    sim_pid_j1.png      <- pc/analysis/identify_pid.py             (fig/sim_pid_j1.png)             SIMULATION
    sim_vs_measured_j1.png   simulated step against measured step of J1, normalised (G7)           SIMULATION + MEASURED
    budget_groups.png        purchased-parts cost per group (G1)                                   BILL OF MATERIALS

    pc\\.venv\\Scripts\\python.exe -X utf8 -B docs\\presentacion\\v2\\assets\\graficas\\scripts\\s_anexos.py

make_figures.py is NOT imported: its parsers are copied here unchanged.  Same logs, same samples and same axis
limits as the report figures; nothing is filtered or smoothed.  The recomputed numbers are checked against
informe/report_v2/fig/figure_data.json and the script stops if any differs.

The simulated curves are recomputed with closed_loop() of pc/analysis/identify_pid.py (pure computation; nothing
is written) with the gains of informe/tablas/pid_comparacion.csv, and checked against the stored curves of
informe/tablas/pid_curvas_j1.json.  The plant is the EARLIER model of pc/config/plant.yaml (1:30 gearbox).
"""
import csv
import json
import re
import sys

import numpy as np

import slide_comun as sc
from slide_comun import c, plt

sys.path.insert(0, str(sc.ROOT / "pc"))
from analysis import identify_pid as IP  # noqa: E402  (changes matplotlib settings on import: restored below)
from sim.plant import load_plant  # noqa: E402

c.set_lang("es")                                  # slide style again

BLUE, ORANGE, AQUA, VIOLET, INK, MUTED = c.BLUE, c.ORANGE, c.AQUA, c.VIOLET, c.INK, c.MUTED
D13 = c.D13
D08 = sc.ROOT / "datos" / "raw" / "2026-12-08_pruebas"
J3_FIX = 80.93 / 99.0
Z_CPU = 1485.0
J1_WINDOW_DEG = 58.1
REF = json.loads((sc.ROOT / "informe" / "report_v2" / "fig" / "figure_data.json").read_text(encoding="utf-8"))
FIGSIZE = (10.0, 5.625)
SMALL = 9.5
MS = 7.5


def check(what, got, want):
    assert np.allclose(np.asarray(got, float), np.asarray(want, float), atol=1e-9), f"{what}: {got} != {want}"
    print("ok", what)


def save(fig, name, footer):
    fig.text(0.995, 0.004, sc.limpia(footer), ha="right", va="bottom", fontsize=8, color=MUTED)
    fig.savefig(sc.OUT / f"{name}.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print("fig", name)


# ---------------------------------------------------------------- parsers (copied from make_figures.py)
def lines(path):
    return open(path, encoding="utf-8", errors="replace").read().splitlines()


def tsec(stamp):
    h, m, s = stamp.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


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


def moving(d, axis, tol):
    r = d["r"][:, axis]
    ch = np.where(np.abs(np.diff(r)) > tol)[0]
    i0, i1 = max(ch[0] - 10, 0), min(ch[-1] + 60, len(r) - 1)
    return slice(i0, i1)


def z_speeds():
    pts = []
    for ln in lines(D13 / "z_velocidades.log"):
        m = re.search(r"### R,pwm=([\d.]+),sube=(-?\d+),baja=(-?\d+)", ln)
        if m:
            pts.append((float(m.group(1)), abs(int(m.group(2))) / Z_CPU, abs(int(m.group(3))) / Z_CPU))
    return np.array(pts)


def j1_speeds():
    out, start = [], None
    for ln in lines(D13 / "j1_finales.log")[:270] + lines(D13 / "j1_velocidades.log"):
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
            if counts > 5000:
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


def fit(v, pwm):
    kv, kf = np.polyfit(v, pwm, 1)
    return float(kv), float(kf)


# ---------------------------------------------------------------- speed against PWM duty (open loop)
def fig_speed_pwm():
    fig, ax = plt.subplots(1, 3, figsize=FIGSIZE)
    z = z_speeds()
    ax[0].plot(z[:, 0], z[:, 1], "o-", color=BLUE, ms=MS, label="up")
    ax[0].plot(z[:, 0], z[:, 2], "s--", color=ORANGE, ms=MS, label="down")
    ax[0].set(title="J2 (Z)", xlabel="PWM duty", ylabel="speed [mm/s]", xlim=(0, 1), ylim=(0, 5))
    ax[0].legend(loc="upper left")
    check("z_speed up", z[:, 1].round(2), REF["z_speed"]["up_mm_s"])
    check("z_speed down", z[:, 2].round(2), REF["z_speed"]["down_mm_s"])

    j1 = j1_speeds()
    for d, mk, col, lab in (("max", "o-", BLUE, "towards end switch"), ("min", "s--", ORANGE, "towards home switch")):
        duties = sorted({p for p, dd, _ in j1 if dd == d})
        pts = [(p, float(np.mean([v for pp, dd, v in j1 if dd == d and pp == p]))) for p in duties]   # mean of repeats
        ax[1].plot([p for p, _ in pts], [v for _, v in pts], mk, color=col, ms=MS, label=lab)
    allp = np.array([(p, v) for p, _, v in j1])
    kv1, kf1 = fit(allp[:, 1], allp[:, 0])
    ax[1].set(title="J1 (base)", xlabel="PWM duty", ylabel="speed [deg/s]", xlim=(0, 1), ylim=(0, 60))
    ax[1].legend(loc="upper left")
    check("j1_speed fit", [round(kv1, 4), round(kf1, 3)], [REF["j1_speed"]["fit"]["kv"], REF["j1_speed"]["fit"]["kf"]])
    check("j1_speed points", [round(v, 1) for _, _, v in j1], [p[2] for p in REF["j1_speed"]["points"]])

    j3 = j3_open_loop()
    pos = sorted((p, v) for p, v in j3 if p > 0)
    neg = sorted((-p, v) for p, v in j3 if p < 0)
    ax[2].plot([p for p, _ in pos], [v for _, v in pos], "o-", color=BLUE, ms=MS, label="counter-clockwise")
    ax[2].plot([p for p, _ in neg], [v for _, v in neg], "s--", color=ORANGE, ms=MS, label="clockwise")
    ax[2].set(title="J3 (elbow)", xlabel="PWM duty", ylabel="peak speed [deg/s]", xlim=(0, 1), ylim=(0, 70))
    ax[2].legend(loc="upper left")
    check("j3_speed points", [round(v, 1) for _, v in j3], [p[1] for p in REF["j3_speed"]["points_real_deg_s"]])
    fig.tight_layout(w_pad=1.4)
    save(fig, "speed_pwm", "Source: z_velocidades.log, j1_finales.log, j1_velocidades.log (13/12/2026); "
                           "j3_dinamica_095.log (08/12/2026)  ·  MEASURED, open loop")


# ---------------------------------------------------------------- J3: error and duty against peak speed
def fig_j3_speeds():
    rows = []
    for t in t17_tests(D13 / "j3_ajuste" / "06_velocidades.log"):
        if t["cmd"].startswith("w 45") and len(t["s"]) > 50:
            e = t["ref"] - t["pos"]
            v = float(np.abs(np.gradient(t["ref"], t["t"])).max())
            rows.append((v, float(np.abs(e).max()), float(np.abs(t["duty"]).max())))
    rows = np.array(sorted(rows))
    check("j3_speeds", rows.round(2), REF["j3_speeds"])
    fig, ax = plt.subplots(1, 2, figsize=FIGSIZE)
    ax[0].plot(rows[:, 0], rows[:, 1], "o", color=BLUE, ms=MS + 1)
    ax[0].set(xlabel="peak reference speed [deg/s]", ylabel="max tracking error [deg]", ylim=(0, 1.0), title="J3: error against speed")
    ax[1].plot(rows[:, 0], rows[:, 2], "s", color=ORANGE, ms=MS + 1)
    ax[1].axhline(0.95, color=MUTED, lw=0.9, ls=":")
    ax[1].text(rows[0, 0], 0.96, "duty limit 0.95", fontsize=SMALL, color=MUTED, va="bottom")
    ax[1].set(xlabel="peak reference speed [deg/s]", ylabel="max PWM duty", ylim=(0, 1.05), title="J3: duty needed")
    fig.tight_layout(w_pad=1.4)
    save(fig, "j3_speeds", "Source: j3_ajuste/06_velocidades.log, sine tests `w 45 …` (13/12/2026)  ·  MEASURED")


# ---------------------------------------------------------------- J1 ramps: feedforward before / after
def fig_j1_feedforward():
    fig, ax = plt.subplots(2, 1, figsize=FIGSIZE, sharex=False)
    files = (("j1_lazo_cerrado.log", "$k_v$ = 0.019, $k_f$ = 0.02, $k_a$ = 0"),
             ("j1_lazo_cerrado_kv0.022.log", "$k_v$ = 0.022, $k_f$ = 0.02, $k_a$ = 0.0015"))
    for a, (f, lab) in zip(ax, files):
        j = stream(D13 / f)
        s = moving(j, 0, 1e-4)
        t = j["t"][s] - j["t"][s][0]
        e = j["r"][s, 0] - j["q"][s, 0]
        a.plot(t, e, color=ORANGE, lw=1.5, label="tracking error")
        a.plot(t, j["u"][s, 0], color=AQUA, lw=1.4, ls="--", label="PWM duty")
        a.axhline(0, color=MUTED, lw=0.6)
        a.set(title=f"J1 ramps between 152° and 199° at 40 °/s: {lab}", ylabel="error [deg] · duty", ylim=(-3.2, 3.2))
        a.text(0.99, 0.05, f"max |e| = {np.abs(e).max():.2f}°", transform=a.transAxes, ha="right", fontsize=11.5)
        check(f"j1_ff {f}", round(float(np.abs(e).max()), 3), REF["j1_ff"][f])
    ax[0].legend(loc="upper right", ncol=2)
    ax[1].set_xlabel("time [s]")
    fig.tight_layout(h_pad=0.8)
    save(fig, "j1_feedforward", "Source: j1_lazo_cerrado.log, j1_lazo_cerrado_kv0.022.log (13/12/2026)  ·  MEASURED")


# ---------------------------------------------------------------- J1 ramps: simulation gains against tuned gains
def fig_j1_pid():
    d = D13 / "j1_ajuste"
    cases = (("z230_sim.csv", "simulation gains 0.0612 / 0.0419 / 0.00379"), ("z230_kp12.csv", "tuned gains 0.12 / 0.01 / 0.008"))
    fig, ax = plt.subplots(2, 1, figsize=FIGSIZE)
    for a, (f, lab) in zip(ax, cases):
        m = np.loadtxt(d / f, delimiter=",", skiprows=2)
        t, e, u = m[:, 0], m[:, 1] - m[:, 2], m[:, 3]
        mv = np.abs(np.gradient(m[:, 1], t)) > 0.5
        a.plot(t, e, color=ORANGE, lw=1.5, label="tracking error")
        a.plot(t, u, color=AQUA, lw=1.4, ls="--", label="PWM duty")
        a.axhline(0, color=MUTED, lw=0.6)
        a.set(title=f"J1 ramps between 152° and 199° at 40 °/s: {lab}", ylabel="error [deg] · duty", ylim=(-1.6, 1.6))
        a.text(0.99, 0.05, f"max |e| = {np.abs(e[mv]).max():.2f}°", transform=a.transAxes, ha="right", fontsize=11.5)
        check(f"j1_pid {f}", round(float(np.abs(e[mv]).max()), 2), REF["j1_pid"][f]["max_err_deg"])
    ax[0].legend(loc="upper right", ncol=2)
    ax[1].set_xlabel("time [s]")
    fig.tight_layout(h_pad=0.8)
    save(fig, "j1_pid", "Source: j1_ajuste/z230_sim.csv, j1_ajuste/z230_kp12.csv (13/12/2026)  ·  MEASURED")


# ---------------------------------------------------------------- simulation: 10 deg step of J1, four tunings
def sim_curves():
    """{method: (label, gains, t, y)} recomputed with the plant model; checked against the stored curves."""
    p = load_plant()["axes"]["j1"]
    assert p.gear_ratio == 30.0, "pc/config/plant.yaml is no longer the earlier model (1:30)"
    rows = {r["method"]: r for r in csv.DictReader(open(sc.ROOT / "informe" / "tablas" / "pid_comparacion.csv", encoding="utf-8"))
            if r["axis"] == "j1"}
    stored = {x["metodo"]: x for x in json.loads((sc.ROOT / "informe" / "tablas" / "pid_curvas_j1.json").read_text(encoding="utf-8"))["curves"]}
    out = {}
    for mid, label in IP.METHODS:
        if mid not in IP.COMPARED:
            continue
        g = {k: float(rows[mid][k]) for k in ("kp", "ki", "kd")}
        t, y, _ = IP.closed_loop(p, g, "j1")
        dif = float(np.abs(np.interp(stored[mid]["t"], t, y) - np.array(stored[mid]["y"])).max())
        assert dif < 2e-3, (mid, dif)
        print(f"ok sim {mid}: max difference with pid_curvas_j1.json {dif:.4f} deg")
        out[mid] = (label, g, t, y)
    return out


def watermark(fig):
    fig.text(0.5, 0.5, "SIMULATION", fontsize=64, color="#c0504d", alpha=0.13, ha="center", va="center", rotation=22,
             weight="bold", zorder=0)


def fig_sim_pid_j1(sim):
    fig, ax = plt.subplots(figsize=FIGSIZE)
    for mid, col in zip(IP.COMPARED, ("#1f4e79", "#c0504d", "#4f8a3a", "#8064a2")):       # colours of the report figure
        label, g, t, y = sim[mid]
        ax.plot(t, y, color=col, label=label, lw=3.2 if mid == "itae" else 1.9)
    ax.axhline(10, color=INK, lw=0.9, ls=":")
    ax.set(xlabel="time [s]", ylabel="position [deg]", title="J1: 10 deg step, four PID tunings  (simulation, earlier model: 1:30 gearbox)")
    ax.legend(loc="lower right")
    watermark(fig)
    fig.tight_layout()
    save(fig, "sim_pid_j1", "Source: plant model of pc/config/plant.yaml (estimated; earlier 1:30 gearbox), "
                            "pc/analysis/identify_pid.py  ·  SIMULATION")


# ---------------------------------------------------------------- G7: simulated step against measured step (J1, same gains)
def fig_sim_vs_measured(sim):
    label, g, t, y = sim["itae"]
    s = rel_steps(D13 / "escalones" / "j1_sim.log", 0)[0]                # first 8 deg step, gains from the simulation
    tm = s[:, 0] - s[0, 0]
    amp = s[-1, 2] - s[0, 1]                                             # commanded amplitude: final reference - first position
    ym = (s[:, 1] - s[0, 1]) / amp
    fig, ax = plt.subplots(figsize=FIGSIZE)
    ax.plot(t, y / 10.0, "--", color=VIOLET, lw=2.4,
            label=f"simulation, earlier model (10° step, {g['kp']:.5f} / {g['ki']:.5f} / {g['kd']:.5f})")
    ax.plot(tm, ym, "-", color=BLUE, lw=2.4, label="robot, same gains rounded (8° step, 0.0612 / 0.0419 / 0.00379)")
    ax.axhline(1.0, color=INK, lw=0.9, ls=":")
    ax.set(xlabel="time [s]", ylabel="position / step amplitude", xlim=(0, 5), ylim=(0, 1.2),
           title="J1 step: simulation against the robot, same gains ($K_p$ / $K_i$ / $K_d$)")
    ax.legend(loc="lower right")
    over = (ym.max() - 1) * 100
    print(f"measured: amplitude {amp:.2f} deg, overshoot {over:.1f} % (figure_data: {REF['j1_z_step']['j1_sim.log'][0]['overshoot_pct']})")
    check("j1_sim overshoot", round(max(0.0, float(over)), 1), REF["j1_z_step"]["j1_sim.log"][0]["overshoot_pct"])
    fig.tight_layout()
    save(fig, "sim_vs_measured_j1", "Source: simulation, plant model of pc/config/plant.yaml (earlier 1:30 gearbox, ends at 2 s); "
                                    "robot, escalones/j1_sim.log (13/12/2026)  ·  SIMULATION + MEASURED")


# ---------------------------------------------------------------- G1: cost of the purchased parts per group
def fig_budget():
    tex = (sc.ROOT / "informe" / "report_v2" / "generated" / "tab_bom_summary.tex").read_text(encoding="utf-8")
    groups, total = [], None
    for ln in tex.splitlines():
        p = [x.strip() for x in ln.rstrip("\\ ").split("&")]
        if len(p) != 3 or p[0] == "Group":
            continue
        val = float(re.sub(r"[^\d.]", "", p[2]))
        if "Total" in p[0]:
            total = val
        else:
            groups.append((p[0], val))
    assert total is not None and abs(sum(v for _, v in groups) - total) < 0.005, (groups, total)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    y = np.arange(len(groups))[::-1]
    ax.barh(y, [v for _, v in groups], height=0.6, color=BLUE)
    for yi, (_, v) in zip(y, groups):
        ax.text(v + 1.0, yi, f"{v:.2f} €", va="center", fontsize=12, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([g for g, _ in groups], fontsize=12)
    ax.set(xlabel="cost [€]", xlim=(0, 90), title=f"Purchased parts by group: {total:.2f} € in total")
    ax.text(0.98, 0.04, "assignment window 150–180 €", transform=ax.transAxes, ha="right", va="bottom", fontsize=12, color=MUTED)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    save(fig, "budget_groups", "Source: informe/report_v2/generated/tab_bom_summary.tex (bill of materials of the report)  ·  "
                               "PURCHASE PRICES, not a measurement")


fig_speed_pwm()
fig_j3_speeds()
fig_j1_feedforward()
fig_j1_pid()
SIM = sim_curves()
fig_sim_pid_j1(SIM)
fig_sim_vs_measured(SIM)
fig_budget()
