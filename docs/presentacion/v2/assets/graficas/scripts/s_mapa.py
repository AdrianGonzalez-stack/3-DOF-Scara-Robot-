"""English 16:9 versions of the two figures of docs/mapa_mesa_v2 (proposed table layout):

    layout_comparison.png    <- comparativa_actual_nueva.png  (figura_comparativa of mapa_v2.py)
    layout_time_levers.png   <- tiempos_palancas.png          (figura_tiempos of mapa_v2.py)

    pc\\.venv\\Scripts\\python.exe -X utf8 -B docs\\presentacion\\v2\\assets\\graficas\\scripts\\s_mapa.py

docs/mapa_mesa_v2/mapa_v2.py is loaded as a module and NOT modified; its main() is NOT called (it rewrites the
map PDFs, the CSV files, the two Spanish figures and LEEME.md).  The computation of main() is repeated here with
the functions of the module (model check, search of the layout, time cases), and the two figures are redrawn
with English labels.  The proposal found here is checked against docs/mapa_mesa_v2/puntos.csv (read only).

Everything in these two figures is COMPUTED: the proposal has not been tested on the robot.
"""
import csv
import importlib.util
import math
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = HERE.parents[5]
SRC = ROOT / "docs" / "mapa_mesa_v2" / "mapa_v2.py"

_argv = sys.argv
sys.argv = [str(SRC), "--out", tempfile.mkdtemp(prefix="mapa_slide_")]   # mapa_v2 parses the command line on import
_spec = importlib.util.spec_from_file_location("mapa_v2_ro", SRC)
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)
sys.argv = _argv

import matplotlib  # noqa: E402
import numpy as np  # noqa: E402

plt, M, Rectangle, Circle = V.plt, V.M, V.Rectangle, V.Circle
plt.rcParams.update(matplotlib.rcParamsDefault)
plt.rcParams.update({"font.family": "DejaVu Sans"})
FIGSIZE, DPI = (10.0, 5.625), 200
TAG = "COMPUTED — NOT TESTED ON THE ROBOT"
C_TAG = "#b00020"


# ---------------------------------------------------------------- computation (as in main() of mapa_v2.py)
val = V.validar_modelo()
actual = val["esc"]
for p, nm in zip(actual.cog, ("C6", "B5", "A4")):
    p["name"] = nm
actual.pila["name"] = "F3"
cands = V.candidatos(V.ARGS.paso)
res = V.buscar(cands)
fams = V.elegir(cands, res)
best = next((d for f, d in fams if f == "-|+++" and d["nota"] >= fams[0][1]["nota"] - 0.01), fams[0][1])
for c_, nm in zip(best["cog"], ("R3", "R2", "R1")):
    c_["name"] = nm
best["pila"]["name"] = "PILA"
nueva = V.Escena(best["cog"], best["pila"])

ESC = (0.0, 25.0, 50.0)
CASES = [("programa actual", "current program", V.PAR0, "actual", False),
         ("A", "A · moves at full J1/J3 speed (Z apart)", V.PAR0, "hibrido", False),
         ("B", "B · short approaches", V.PAR_CORTO, "actual", False),
         ("A + B", "A + B", V.PAR_CORTO, "hibrido", False),
         ("C", "C · stepped pick supports 0/25/50 mm (to print)", V.PAR0, "actual", True),
         ("A + B + C", "A + B + C", V.PAR_CORTO, "hibrido", True)]
tabla = {}
for lay, esc in (("current", actual), ("proposal", nueva)):
    for _, lab, par, modo, escal in CASES:
        e = V.Escena(esc.cog, esc.pila, ESC) if escal else esc
        tabla[(lay, lab)] = V.secuencia(e, par, modo)
st_a, r_a = tabla[("current", "current program")]
st_n, r_n = tabla[("proposal", "current program")]

# ---------------------------------------------------------------- checks against the published results (read only)
rows = [r for r in csv.reader(ln for ln in open(ROOT / "docs" / "mapa_mesa_v2" / "puntos.csv", encoding="utf-8")
                              if not ln.startswith("#"))][1:]
for lay, esc in (("propuesta", nueva), ("actual", actual)):
    for p in esc.cog + [esc.pila]:
        r = next(r for r in rows if r[0] == lay and r[1] == p["name"])
        got = [f"{p['x']:.1f}", f"{p['y']:.1f}", f"{p['q1']:.2f}", f"{p['q3']:.2f}"]
        assert got == [r[3], r[4], r[6], r[7]], (lay, p["name"], got, r)
print("ok points = puntos.csv")
print(f"model {val['total_modelo']:.1f} s, measured {val['total_medido']} s; current {r_a['total']:.1f} s, proposal {r_n['total']:.1f} s")
for k, v in tabla.items():
    print(f"  {k[0]:9s} {k[1]:50s} {v[1]['total']:6.1f} s  fails={bool(v[1]['fallos'])}")


def tag(fig, x=0.99, y=0.985):
    fig.text(x, y, TAG, ha="right", va="top", fontsize=10.5, weight="bold", color=C_TAG,
             bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=C_TAG, lw=1.3))


def footer(fig, text):
    fig.text(0.995, 0.006, text.replace("apilar_2206.log", "stacking log, 100 %"), ha="right", va="bottom", fontsize=8, color="#555555")


# ---------------------------------------------------------------- figure 1: plan views and travel per move
def plan(ax, esc, title, col):
    """Copy of planta() of mapa_v2.py; only the texts and their sizes change."""
    ax.set_aspect("equal")
    ax.set_xlim(M.U0, M.U1)
    ax.set_ylim(M.V0, M.V1)
    ax.axis("off")
    ax.add_patch(Rectangle((M.U0, M.V0), M.SHEET_W, M.SHEET_H, fill=False, ec="#999999", lw=0.6))
    bx0, bx1, by0, by1 = M.BASE
    ax.add_patch(Rectangle((by0, -bx1), by1 - by0, bx1 - bx0, fc="#eeeeee", ec="black", lw=1.0))
    ax.text(by1 - 8, M.V0 + 8, "base", fontsize=8.5, ha="right", va="bottom", color="#555555")
    q1s = [p["q1"] for p in esc.cog + [esc.pila]]
    for q1 in np.linspace(min(q1s), max(q1s), 40):   # J1 sweep
        ex, ey = V.L1 * math.cos(math.radians(q1)), V.L1 * math.sin(math.radians(q1))
        ax.plot([0, ey], [0, -ex], color=col, lw=0.5, alpha=0.18)
    seq = [dict(q1=V.PARK[0], q3=V.PARK[2])]
    for p in esc.cog:
        seq += [p, esc.pila]
    for a, b in zip(seq[:-1], seq[1:]):              # tip path of every movej (linear in joint space)
        xy = [V.fk(a["q1"] + u * (b["q1"] - a["q1"]), a["q3"] + u * (b["q3"] - a["q3"])) for u in np.linspace(0, 1, 60)]
        ax.plot([p[1] for p in xy], [-p[0] for p in xy], color=col, lw=1.3, alpha=0.75)
    for p in esc.cog + [esc.pila]:
        ex, ey = V.L1 * math.cos(math.radians(p["q1"])), V.L1 * math.sin(math.radians(p["q1"]))
        ax.plot([0, ey, p["y"]], [0, -ex, -p["x"]], color="#333333", lw=1.6, solid_capstyle="round", alpha=0.8)
        ax.plot([ey], [-ex], marker="o", ms=4, color="#333333")
        ax.add_patch(Circle((p["y"], -p["x"]), V.R_PIE + 6, fc="white", ec=col, lw=1.5, zorder=5))
        name = "PILE" if p["name"] == "PILA" else p["name"]
        ax.text(p["y"], -p["x"], name, fontsize=8.5 if len(name) < 3 else 6.5, weight="bold", ha="center", va="center", zorder=6, color="#111111")
    ax.plot([0], [0], marker="o", ms=6, color="black")
    ax.set_anchor("W")
    ax.set_title(title, fontsize=10.5, loc="left", color="#111111", pad=4)


def fig_comparison():
    fig = plt.figure(figsize=FIGSIZE, dpi=DPI)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.55, 1.0], hspace=0.24, wspace=0.10, left=0.05, right=0.99, top=0.865,
                          bottom=0.115)
    ta, tn = V.traslados(st_a), V.traslados(st_n)
    s1a, s3a = sum(t["dj1"] for t in ta), sum(t["dj3"] for t in ta)
    s1n, s3n = sum(t["dj1"] for t in tn), sum(t["dj3"] for t in tn)
    plan(fig.add_subplot(gs[0, 0]), actual, f"Current (A4, B5, C6 → F3): J1 travels {s1a:.0f}° and J3 {s3a:.0f}°", V.C_ACT)
    plan(fig.add_subplot(gs[0, 1]), nueva, f"Proposal (R3, R2, R1 → PILE): J1 travels {s1n:.0f}° and J3 {s3n:.0f}°", V.C_NEW)
    labels = ["rest\n→ pick 1", "pick 1\n→ pile", "pile\n→ pick 2", "pick 2\n→ pile", "pile\n→ pick 3", "pick 3\n→ pile",
              "pile\n→ rest"]
    for k, (key, name, top) in enumerate((("dj1", "J1 travel per move [°]", V.LIM["j1"][1] - V.LIM["j1"][0]),
                                          ("dj3", "J3 travel per move [°]", V.LIM["j3"][1] - V.LIM["j3"][0]))):
        ax = fig.add_subplot(gs[1, k])
        x = np.arange(7)
        va, vn = [t[key] for t in ta], [t[key] for t in tn]
        ax.bar(x - 0.2, va, 0.38, color=V.C_ACT, label="current")
        ax.bar(x + 0.2, vn, 0.38, color=V.C_NEW, label="proposed")
        for xi, (a, b) in enumerate(zip(va, vn)):
            ax.text(xi - 0.23, a + top * 0.012, f"{a:.0f}", ha="center", va="bottom", fontsize=7.5, color="#333333")
            ax.text(xi + 0.23, b + top * 0.012, f"{b:.0f}", ha="center", va="bottom", fontsize=7.5, color="#333333")
        ax.axhline(top, color="#999999", lw=0.8, ls=(0, (4, 3)))
        ax.text(6.5, top * 1.02, f"travel between software limits: {top:.1f}°", fontsize=8.5, color="#555555", ha="right",
                va="bottom")
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=8.5)
        ax.set_ylim(0, top * 1.16)
        ax.set_title(name, fontsize=10.5, loc="left", color="#111111", pad=4)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_color("#999999")
        ax.spines["bottom"].set_color("#999999")
        ax.tick_params(colors="#444444", length=0, labelsize=8.5)
        ax.yaxis.grid(True, color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
        if k == 0:
            ax.legend(frameon=False, fontsize=9, loc="lower right", ncol=2, bbox_to_anchor=(1.0, 1.0), borderaxespad=0.1)
    fig.text(0.05, 0.975, "Current layout against the proposal", fontsize=13, weight="bold", ha="left", va="top")
    fig.text(0.05, 0.925, "computed; the proposal is not tested on the robot", fontsize=9.5, color="#444444", ha="left", va="top")
    tag(fig)
    footer(fig, "Source: docs/mapa_mesa_v2/mapa_v2.py (kinematic model, nominal posture)  ·  COMPUTED, NOT TESTED")
    fig.savefig(OUT / "layout_comparison.png", dpi=DPI)
    plt.close(fig)
    print("fig layout_comparison")


# ---------------------------------------------------------------- figure 2: estimated task time, case by case
def fig_times():
    filas = [(f"{lay} · {lab}" + ("  [fails the clearance check]" if tabla[(lay, lab)][1]["fallos"] else ""), tabla[(lay, lab)][1])
             for lay in ("current", "proposal") for _, lab, *_ in CASES]
    fig, ax = plt.subplots(figsize=FIGSIZE, dpi=DPI)
    fig.subplots_adjust(left=0.475, right=0.965, top=0.80, bottom=0.125)
    names = {"z_sola": "Z alone (vertical stretches)", "movej_z": "move stretched by Z", "movej_xy": "move at J1/J3 pace",
             "pinza": "gripper and commands"}
    y = np.arange(len(filas))[::-1]
    left = np.zeros(len(filas))
    for key in ("z_sola", "movej_z", "movej_xy", "pinza"):
        v = np.array([r[key] + (r["ordenes"] if key == "pinza" else 0.0) for _, r in filas])
        ax.barh(y, v, left=left, height=0.64, color=V.C_T[key], edgecolor="white", linewidth=1.5, label=names[key])
        left += v
    for yi, (_, r) in zip(y, filas):
        ax.text(r["total"] + 1.0, yi, f"{r['total']:.0f} s", va="center", fontsize=9.5, color="#222222")
    ax.set_yticks(y)
    ax.set_yticklabels([f[0] for f in filas], fontsize=9.5)
    ax.axhline(5.5, color="#bbbbbb", lw=0.8)
    ax.set_xlabel("estimated task time [s]", fontsize=10.5, color="#444444")
    ax.set_xlim(0, max(r["total"] for _, r in filas) * 1.10)
    ax.set_ylim(-0.6, len(filas) - 0.4)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color("#999999")
    ax.tick_params(colors="#444444", length=0, labelsize=9.5)
    ax.xaxis.grid(True, color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    fig.legend(*ax.get_legend_handles_labels(), frameon=False, fontsize=9.5, ncol=4, loc="upper left",
               bbox_to_anchor=(0.04, 0.895), handlelength=1.4, columnspacing=1.6)
    fig.text(0.05, 0.975, "Estimated task time, layout and program changes", fontsize=13, weight="bold", ha="left", va="top")
    tag(fig)
    footer(fig, f"Source: docs/mapa_mesa_v2/mapa_v2.py (timing model: {val['total_modelo']:.1f} s computed against "
                f"{val['total_medido']} s measured, apilar_2206.log)  ·  COMPUTED, NOT TESTED")
    fig.savefig(OUT / "layout_time_levers.png", dpi=DPI)
    plt.close(fig)
    print("fig layout_time_levers")


fig_comparison()
fig_times()
