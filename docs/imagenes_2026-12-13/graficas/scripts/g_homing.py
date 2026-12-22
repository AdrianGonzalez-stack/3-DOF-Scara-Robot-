"""Repeatability of the homing, 13/12/2026.

    pc\\.venv\\Scripts\\python.exe -B g_homing.py

home_all_repetibilidad.log        consecutive `home all` (Z homed on its LOWER switch)
home_j2_arriba_repetibilidad.log  consecutive `home j2` (Z homed on its UPPER switch)

The firmware reports, at the end of every homing, `evt jN home_done off=... shift=...`: `shift` is how far the new
zero falls from the zero of the previous homing (deg for J1 and J3, mm for Z).  Nothing is measured from outside.
The first `home all` of the first log is left out, as in informe/report_v2/make_figures.py: its shift refers to a
homing made before the test started.

Figure: homing_repetibilidad (en/ and es/).  Numbers: numeros_homing.json
"""
import json
import re

import numpy as np

import comun as c
from comun import plt, T, num, BLUE, ORANGE, INK, MUTED

LOW, UP = "home_all_repetibilidad.log", "home_j2_arriba_repetibilidad.log"


def shifts(name, order):
    """List of runs; every run = {axis: shift} of the home_done events that follow one `order`."""
    runs = []
    for ln in open(c.D13 / name, encoding="utf-8", errors="replace").read().splitlines():
        m = re.match(r"(\S+) (>>>|<<<) (.*)", ln)
        if not m:
            continue
        ts, kind, text = m.groups()
        if kind == ">>>" and text.strip() == order:
            runs.append({"t": c.tsec(ts)})
        elif runs:
            mm = re.search(r"evt (j\d) home_done off=(\S+) shift=(-?[\d.]+)", text)
            if mm:
                runs[-1][mm.group(1)] = float(mm.group(3))
                runs[-1]["off_" + mm.group(1)] = float(mm.group(2))
            if "homeall_done" in text:
                runs[-1]["done"] = c.tsec(ts)
    return runs


all_runs = shifts(LOW, "home all")
low = [r for r in all_runs if "done" in r][1:]
up = [r for r in shifts(UP, "home j2") if "j2" in r]
S = {"j1": [r["j1"] for r in low], "j3": [r["j3"] for r in low], "z_low": [r["j2"] for r in low], "z_up": [r["j2"] for r in up]}
N = {k: {"shifts": v, "n": len(v), "max_abs": round(max(abs(x) for x in v), 4), "std": round(float(np.std(v)), 4)}
     for k, v in S.items()}
N["logs"] = {"lower_switch": LOW, "upper_switch": UP, "home_all_runs_in_log": len(all_runs),
             "first_run_left_out": {k: all_runs[0].get(k) for k in ("j1", "j2", "j3")},
             "home_all_seconds": [round(r["done"] - r["t"], 1) for r in low]}


def lollipop(ax, x, v, col, label=None, marker="o"):
    ax.vlines(x, 0, v, color=col, lw=1.2)
    ax.plot(x, v, marker, color=col, ms=5 if c.LANG == "en" else 7.5, ls="none", label=label)


def fig():
    f, ax = plt.subplots(1, 3, figsize=c.figsize(2.6), gridspec_kw={"width_ratios": [1, 1, 1.9]})
    deg = T("deg", "°")
    for a, key, name in ((ax[0], "j1", T("J1 (base)", "J1 (base)")), (ax[1], "j3", T("J3 (elbow)", "J3 (codo)"))):
        v = np.array(S[key])
        lollipop(a, np.arange(1, len(v) + 1), v, BLUE)
        a.axhline(0, color=MUTED, lw=0.6)
        m = np.abs(v).max()
        a.set(ylim=(-0.065, 0.065), xlim=(0.4, len(v) + 0.6), xticks=range(1, len(v) + 1),
              ylabel=T(f"zero shift [{deg}]", f"desplazamiento del cero [{deg}]"), xlabel=T("homing no.", "homing n.º"))
        a.set_title(name, loc="left")
        a.text(0.97, 0.04, T(f"max |shift| {num(m, 2)} {deg}", f"|despl.| máx {num(m, 2)} {deg}"), transform=a.transAxes,
               ha="right", va="bottom", fontsize=c.small() + 0.4, color=INK)
        a.grid(axis="x", visible=False)
    a = ax[2]
    vl, vu = np.array(S["z_low"]), np.array(S["z_up"])
    w = 0.16
    lollipop(a, np.arange(1, len(vl) + 1) - w, vl, ORANGE,
             T(f"lower switch (before): max {num(np.abs(vl).max(), 2)} mm", f"final inferior (antes): máx {num(np.abs(vl).max(), 2)} mm"), "s")
    lollipop(a, np.arange(1, len(vu) + 1) + w, vu, BLUE,
             T(f"upper switch (after): max {num(np.abs(vu).max(), 2)} mm", f"final superior (después): máx {num(np.abs(vu).max(), 2)} mm"))
    a.axhline(0, color=MUTED, lw=0.6)
    n = max(len(vl), len(vu))
    a.set(ylim=(-4.2, 5.4), xlim=(0.4, n + 0.6), xticks=range(1, n + 1), ylabel=T("zero shift [mm]", "desplazamiento del cero [mm]"),
          xlabel=T("homing no.", "homing n.º"))
    a.set_title(T("J2 (Z): lower vs upper limit switch", "J2 (Z): final inferior / superior"), loc="left")
    a.legend(loc="upper left", borderaxespad=0.2, handlelength=1.0, labelspacing=0.3)
    a.grid(axis="x", visible=False)
    f.tight_layout(w_pad=1.3)
    c.save(f, "homing_repetibilidad", f"{LOW}, {UP}")


for lang in ("en", "es"):
    c.set_lang(lang)
    fig()
json.dump(N, open(c.OUT / "numeros_homing.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(N, ensure_ascii=False))
