"""Common code of the data plots of 13/12/2026 (style copied from informe/report_v2/make_figures.py).

Only reads datos/raw/2026-12-13_pruebas/. Writes PNG files in docs/imagenes_2026-12-13/graficas/{en,es}/.
Nothing here talks to the robot.
"""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[4]             # repository root
for _p in Path(__file__).resolve().parents:          # when run from inside the project, use that copy of the project
    if (_p / "datos" / "raw" / "2026-12-13_pruebas").is_dir():
        ROOT = _p
        break
D13 = ROOT / "datos" / "raw" / "2026-12-13_pruebas"
OUT = ROOT / "docs" / "imagenes_2026-12-13" / "graficas"

BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
INK, MUTED, GRID = "#1a1a1a", "#555555", "#e3e3e3"
L1, L3 = 200.0, 184.98          # link lengths used by the firmware kinematics [mm]

BASE = {
    "font.family": "DejaVu Sans", "axes.titleweight": "bold",
    "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.6, "lines.linewidth": 1.5, "legend.frameon": False, "savefig.dpi": 300,
    "figure.dpi": 100, "axes.titlelocation": "left",
}
# report (English): the sizes of make_figures.py. Slides (Spanish): 16:9 canvas, larger type.
SIZES = {
    "en": {"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8, "xtick.labelsize": 7.5,
           "ytick.labelsize": 7.5, "legend.fontsize": 7.5},
    "es": {"font.size": 11.5, "axes.titlesize": 12.5, "axes.labelsize": 11.5, "xtick.labelsize": 10.5,
           "ytick.labelsize": 10.5, "legend.fontsize": 10.5, "lines.linewidth": 1.9, "savefig.dpi": 200},
}
LANG = "en"


def set_lang(lang):
    global LANG
    LANG = lang
    plt.rcParams.update(matplotlib.rcParamsDefault)
    plt.rcParams.update(BASE)
    plt.rcParams.update(SIZES[lang])


def T(en, es):
    return en if LANG == "en" else es


def num(x, nd=1):
    """Number as text; decimal comma in Spanish."""
    s = f"{x:.{nd}f}"
    return s if LANG == "en" else s.replace(".", ",")


def small():
    """Size of the small notes inside the plots."""
    return 6.8 if LANG == "en" else 9.5


def figsize(h_en, w_en=6.9):
    """Report: w x h inches. Slides: 16:9 canvas of 10 x 5.625 in."""
    return (w_en, h_en) if LANG == "en" else (10.0, 5.625)


def save(fig, name, source):
    """Saves the figure; the Spanish (slide) version carries the source log as a footer."""
    if LANG == "es":
        fig.text(0.995, 0.004, f"Fuente: {source} (13/12/2026)", ha="right", va="bottom", fontsize=8, color=MUTED)
    d = OUT / LANG
    d.mkdir(parents=True, exist_ok=True)
    fig.savefig(d / f"{name}.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print("fig", LANG, name)


def tsec(stamp):
    h, m, s = stamp.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


class Log:
    """One console log: telemetry rows plus the orders (>>>), notes (###) and events (<<< evt) in file order.

    Every order / note / event is given the firmware time (t_ms) of the first valid telemetry row that follows
    it in the file, so the split of the run into phases uses the clock of the robot, not the one of the PC
    (the PC stamps come in bursts of ~60 ms).  Rows that do not parse (serial garbage) are dropped and counted.
    """

    def __init__(self, name):
        self.name = name
        rows, ev, self.bad = [], [], 0
        for ln in open(D13 / name, encoding="utf-8", errors="replace").read().splitlines():
            m = re.match(r"(\S+) (>>>|<<<|###) ?(.*)$", ln)
            if not m:
                continue
            ts, kind, text = m.groups()
            if kind == "<<<" and text.startswith("D,"):
                p = text.split(",")
                try:
                    if len(p) != 15 or p[14] not in ("READY", "MOVING", "HOMING", "IDLE", "FAULT", "HOLD"):
                        raise ValueError
                    rows.append([float(x) for x in p[1:14]] + [1.0 if p[14] == "MOVING" else 0.0])
                except ValueError:
                    self.bad += 1
                continue
            if kind == "<<<" and not text.startswith("evt"):
                if "\ufffd" in text:
                    self.bad += 1
                continue
            ev.append((len(rows), ts, kind, text.strip()))
        a = np.array(rows)
        self.t0_ms = a[0, 0]
        self.t = (a[:, 0] - a[0, 0]) / 1000.0
        self.q, self.r, self.u, self.xyz, self.moving = a[:, 1:4], a[:, 4:7], a[:, 7:10], a[:, 10:13], a[:, 13]
        dt = np.diff(a[:, 0])
        self.gaps = int(np.sum(dt > 30))           # places where one or more 20 ms samples are missing
        self.nonmono = int(np.sum(dt <= 0))
        n = len(rows)
        self.ev = [{"i": min(i, n - 1), "t": float(self.t[min(i, n - 1)]), "pc": tsec(ts), "kind": kind, "text": text}
                   for i, ts, kind, text in ev]

    def orders(self, prefix=""):
        return [e for e in self.ev if e["kind"] == ">>>" and e["text"].startswith(prefix)]

    def notes(self, prefix=""):
        return [e for e in self.ev if e["kind"] == "###" and e["text"].startswith(prefix)]


def fk(q1_deg, q3_deg):
    a, b = np.radians(q1_deg), np.radians(q1_deg + q3_deg)
    return L1 * np.cos(a) + L3 * np.cos(b), L1 * np.sin(a) + L3 * np.sin(b)


# ---------------------------------------------------------------- stacking run split into cubes and phases
PHASES = ("go", "lower", "grip", "carry", "place", "retreat")


def phase_names():
    return {"go": T("go to pick", "ir a la cogida"), "lower": T("lower", "bajar"), "grip": T("grip", "coger"),
            "carry": T("carry", "transportar"), "place": T("place", "posar"), "retreat": T("retreat", "retirar")}


def stacking_phases(log):
    """Cubes of scripts/consola/apilar.py, split by the orders sent:

    go      note `### cubo n`            -> order `move j2 31`   (joint move over the pick point, Z 48)
    lower   order `move j2 31`           -> order `grip close`   (Z 48 -> 31 at run speed, 31 -> 25 at 50 %)
    grip    order `grip close`           -> order `move j2 33`   (servo closes, fixed wait)
    carry   order `move j2 33`           -> order `move j2 <level>` after the second movej (lift + joint move)
    place   that order                   -> order `move j2 <level+26>` (lower at 50 % and open the gripper)
    retreat that order                   -> next `### cubo` (or the final `movej 180 101 0`)
    """
    marks = log.notes("cubo ")
    final = [e for e in log.orders("movej 180 ")][-1]
    cubes = []
    for k, mk in enumerate(marks):
        nxt = marks[k + 1] if k + 1 < len(marks) else final
        end, i_end = nxt["t"], nxt["i"]
        od = [e for e in log.ev[log.ev.index(mk) + 1:log.ev.index(nxt)] if e["kind"] == ">>>"]
        mv = [e for e in od if e["text"].startswith(("movej", "move j2"))]
        gc = [e for e in od if e["text"] == "grip close"][0]
        assert [e["text"].split()[0] for e in mv] == ["movej", "move", "move", "move", "movej", "move", "move"], mv
        go0, low0, grip0, carry0, place0, ret0 = mk["t"], mv[1]["t"], gc["t"], mv[3]["t"], mv[5]["t"], mv[6]["t"]
        rel = [e for e in od if e["text"].startswith("grip ") and e["t"] >= place0 and e is not gc][0]
        b = [go0, low0, grip0, carry0, place0, ret0, end]
        cubes.append({"n": int(re.match(r"cubo (\d)", mk["text"]).group(1)), "note": mk["text"], "t0": go0, "t1": end,
                      "bounds": b, "dur": {p: b[j + 1] - b[j] for j, p in enumerate(PHASES)},
                      "t_close": grip0, "t_release": rel["t"], "i0": mk["i"], "i1": i_end})
    return cubes, final
