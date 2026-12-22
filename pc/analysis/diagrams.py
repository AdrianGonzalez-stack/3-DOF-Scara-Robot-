"""Diagrams for the report and the deck, drawn from the code (no hand-made images):

  informe/figuras/diagrama_lazo.png         closed-loop block diagram of one joint + homing + safety
  informe/figuras/diagrama_electronica.png  power and signal architecture (pins read from firmware/include/config.h)
  docs/presentacion/deck2/diagrama_lazo.svg same loop diagram as SVG for the deck

    python -m analysis.diagrams
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import matplotlib.patches as mp

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc"))

from analysis.style import new_fig, save_fig  # noqa: E402

INK, BLUE, ORANGE, GREY, RED, GREEN = "#1d2430", "#1f4e79", "#d9822b", "#8a94a6", "#c0504d", "#4f8a3a"


def config_pins() -> dict:
    text = (ROOT / "firmware" / "include" / "config.h").read_text(encoding="utf-8")
    block = text[text.index("AXIS_PINS[NUM_AXES]"):]
    rows = re.findall(r"\{\s*(\d+(?:\s*,\s*\d+){7})\s*\}", block)[:3]
    cols = ("pwm", "in1", "in2", "encA", "encB", "limMin", "limMax", "ledc")
    pins = {f"j{i + 1}": dict(zip(cols, map(int, r.split(",")))) for i, r in enumerate(rows)}
    pins["grip"] = int(re.search(r"GRIPPER_PIN\s*=\s*(\d+)", text).group(1))
    pins["hz"] = int(re.search(r"CONTROL_HZ\s*=\s*(\d+)", text).group(1))
    pins["pwm_hz"] = int(re.search(r"MOTOR_PWM_FREQ\s*=\s*(\d+)", text).group(1))
    return pins


def _box(ax, x, y, w, h, title, sub="", fc="#ffffff", ec=INK, lw=1.4, ls="-", fs=8.2):
    ax.add_patch(mp.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06", fc=fc, ec=ec, lw=lw, ls=ls))
    n = sub.count("\n") + 1 if sub else 0
    if n >= 3:   # long subtitle: title at the top, subtitle below it
        ax.text(x + w / 2, y + h - 0.25, title, ha="center", va="center", fontsize=fs, weight="bold", color=INK)
        ax.text(x + w / 2, y + (h - 0.42) / 2, sub, ha="center", va="center", fontsize=fs - 1.6, color="#444")
        return
    ax.text(x + w / 2, y + h / 2 + (0.11 + 0.07 * (n - 1) if sub else 0), title, ha="center", va="center", fontsize=fs,
            weight="bold", color=INK)
    if sub:
        ax.text(x + w / 2, y + h / 2 - 0.16 - 0.04 * (n - 1), sub, ha="center", va="center", fontsize=fs - 1.6, color="#444")


def _arrow(ax, p0, p1, color=INK, lw=1.4, ls="-", text="", tpos=0.5, toff=(0, 0.12), fs=6.8, conn="arc3"):
    ax.annotate("", xy=p1, xytext=p0, arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, ls=ls,
                                                      shrinkA=0, shrinkB=0, connectionstyle=conn))
    if text:
        x = p0[0] + (p1[0] - p0[0]) * tpos + toff[0]
        y = p0[1] + (p1[1] - p0[1]) * tpos + toff[1]
        ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=color)


def loop_diagram():
    save_fig(_draw_loop(), "diagrama_lazo", "DIAGRAM", "drawn from firmware/include/config.h and the firmware structure")
    import matplotlib.pyplot as plt
    fig = _draw_loop()
    out = ROOT / "docs" / "presentacion" / "deck2" / "diagrama_lazo.svg"
    fig.savefig(out, format="svg", transparent=True)
    plt.close(fig)
    return out


def _draw_loop():
    pins = config_pins()
    fig, ax = new_fig(9.0, 4.3)
    ax.set_xlim(0, 13.2)
    ax.set_ylim(0, 6.2)
    ax.axis("off")
    # main path
    _box(ax, 0.1, 3.6, 1.9, 1.0, "Program / teach", "points, movej, movel")
    _box(ax, 2.4, 3.6, 1.8, 1.0, "IK + trajectory", f"trapezoidal, {pins['hz']} Hz")
    ax.add_patch(mp.Circle((4.75, 4.1), 0.24, fc="#fff", ec=INK, lw=1.4))
    ax.text(4.75, 4.1, "Σ", ha="center", va="center", fontsize=10)
    ax.text(4.4, 3.82, "+", fontsize=8, ha="center")
    ax.text(4.95, 3.7, "−", fontsize=9, ha="center")
    _box(ax, 5.35, 3.6, 1.7, 1.0, "PID", "D on measurement,\nanti-windup", fc="#fdf1e6", ec=ORANGE)
    _box(ax, 7.45, 3.6, 1.6, 1.0, "PWM", f"LEDC {pins['pwm_hz'] // 1000} kHz,\nsign → IN1/IN2")
    _box(ax, 9.45, 3.6, 1.6, 1.0, "TB6612FNG", "H-bridge, 12 V")
    _box(ax, 11.4, 3.6, 1.7, 1.0, "Motor + gearbox", "+ transmission\n→ joint", fc="#eef3f8", ec=BLUE)
    _arrow(ax, (2.0, 4.1), (2.4, 4.1))
    _arrow(ax, (4.2, 4.1), (4.51, 4.1), text="q_ref", toff=(-0.05, 0.3))
    _arrow(ax, (4.99, 4.1), (5.35, 4.1), text="e", toff=(0, 0.22))
    _arrow(ax, (7.05, 4.1), (7.45, 4.1), text="u", toff=(0, 0.22))
    _arrow(ax, (9.05, 4.1), (9.45, 4.1))
    _arrow(ax, (11.05, 4.1), (11.4, 4.1))
    # feedback
    _box(ax, 9.3, 1.85, 2.1, 0.95, "Hall encoder", "quadrature ×4, PCNT", fc="#eef3f8", ec=BLUE)
    _arrow(ax, (12.25, 3.6), (11.4, 2.32), color=BLUE)
    ax.plot([9.3, 4.75], [2.32, 2.32], color=BLUE, lw=1.4)
    _arrow(ax, (4.75, 2.32), (4.75, 3.86), color=BLUE, text="q (counts / cpu)", tpos=0.4, toff=(-0.85, 0))
    # homing / limit switches
    _box(ax, 9.3, 0.25, 2.1, 0.95, "Limit switches", "2 per axis, active-low", fc="#f4f6ef", ec=GREEN)
    _box(ax, 5.6, 0.25, 2.6, 0.95, "Homing / calibration", "zero at the switch edge;\ncal: counts per unit", fc="#f4f6ef", ec=GREEN)
    _arrow(ax, (9.3, 0.72), (8.2, 0.72), color=GREEN)
    _arrow(ax, (6.9, 1.2), (6.9, 2.32), color=GREEN, text="offset", toff=(0.35, 0))
    _arrow(ax, (12.25, 3.6), (11.4, 0.72), color=GREEN, conn="arc3,rad=-0.15")
    # safety supervisor
    _box(ax, 0.1, 1.0, 3.8, 1.55, "Safety supervisor", "soft limits · keep-out zone · stall ·\nfollowing error · dead-man jog ·\nwatchdog · e-stop from any channel",
         fc="#fbeeee", ec=RED, ls="--")
    _arrow(ax, (3.9, 2.0), (6.2, 3.6), color=RED, ls="--", text="clamp / fault", tpos=0.78, toff=(0.62, -0.05))
    ax.text(6.6, 5.6, "One closed loop per joint (J1, J2, J3), same code in the ESP32 firmware and in the PC simulator",
            ha="center", fontsize=8, color="#333")
    return fig


def electronics_diagram():
    p = config_pins()
    fig, ax = new_fig(9.0, 4.6)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 6.6)
    ax.axis("off")
    _box(ax, 0.1, 4.9, 1.9, 1.1, "12 V supply", "motor power", fc="#fbeeee", ec=RED)
    _box(ax, 0.1, 2.4, 1.9, 1.1, "PC (USB)", "5 V, console,\nprogramming")
    _box(ax, 3.0, 2.0, 2.3, 1.9, "ESP32 DevKitC", "38 pins · 3.3 V logic\ncontrol task 200 Hz\nUSB + Bluetooth SPP", fc="#eef3f8", ec=BLUE)
    _box(ax, 6.6, 4.5, 2.2, 1.2, "TB6612 #1", "A: J1 · B: J2\nSTBY tied to VCC", fc="#fdf1e6", ec=ORANGE)
    _box(ax, 6.6, 2.7, 2.2, 1.2, "TB6612 #2", "A+B in parallel: J3\nSTBY tied to VCC", fc="#fdf1e6", ec=ORANGE)
    _box(ax, 10.2, 4.9, 2.6, 0.75, "J1 base motor", "JGB37-520 + encoder")
    _box(ax, 10.2, 3.95, 2.6, 0.75, "J2 Z motor", "JGB37-520 + encoder")
    _box(ax, 10.2, 2.95, 2.6, 0.75, "J3 elbow motor", "JGB37-520 + encoder")
    _box(ax, 6.6, 0.3, 2.2, 1.3, "6 limit switches", "active-low, INPUT_PULLUP\n3.3 V", fc="#f4f6ef", ec=GREEN)
    _box(ax, 10.2, 0.55, 2.6, 0.9, "SG90 gripper servo", "5 V (source under revision)")
    # power
    _arrow(ax, (2.0, 5.45), (6.6, 5.1), color=RED, lw=2.0, text="12 V (VM), not through\nthe breadboard", tpos=0.62,
           toff=(0.0, 0.32))
    ax.add_patch(mp.FancyBboxPatch((2.75, 5.12), 1.3, 0.42, boxstyle="round,pad=0.02", fc="#fff", ec=RED, ls="--", zorder=5))
    ax.text(3.4, 5.33, "e-stop (proposed)", ha="center", va="center", fontsize=6, color=RED, zorder=6)
    _arrow(ax, (7.7, 4.5), (7.7, 3.9), color=RED, lw=2.0, text="12 V", tpos=0.5, toff=(0.3, 0))
    _arrow(ax, (8.8, 5.1), (10.2, 5.27), color=RED, lw=2.0)
    _arrow(ax, (8.8, 4.8), (10.2, 4.32), color=RED, lw=2.0)
    _arrow(ax, (8.8, 3.3), (10.2, 3.32), color=RED, lw=2.0)
    _arrow(ax, (2.0, 2.95), (3.0, 2.95), lw=1.6, text="USB 5 V", toff=(0, 0.18))
    # signals
    j1, j2, j3 = p["j1"], p["j2"], p["j3"]
    _arrow(ax, (5.3, 3.6), (6.6, 5.0), color=BLUE, text=f"J1 PWM{j1['pwm']} IN{j1['in1']}/{j1['in2']}\nJ2 PWM{j2['pwm']} IN{j2['in1']}/{j2['in2']}",
           tpos=0.45, toff=(-0.45, 0.25), fs=5.8)
    _arrow(ax, (5.3, 3.2), (6.6, 3.2), color=BLUE, text=f"J3 PWM{j3['pwm']} IN{j3['in1']}/{j3['in2']}", toff=(0, 0.17), fs=5.8)
    _arrow(ax, (10.2, 3.05), (5.3, 2.35), color=BLUE, text=f"encoders A/B: {j1['encA']}/{j1['encB']} · {j2['encA']}/{j2['encB']} · {j3['encA']}/{j3['encB']} (PCNT)",
           tpos=0.5, toff=(0.0, -0.78), fs=5.8, conn="arc3,rad=-0.25")
    _arrow(ax, (6.6, 1.0), (4.6, 2.0), color=GREEN, text=f"MIN/MAX: {j1['limMin']}/{j1['limMax']} · {j2['limMin']}/{j2['limMax']} · {j3['limMin']}/{j3['limMax']}",
           tpos=0.5, toff=(-0.9, -0.15), fs=5.8)
    _arrow(ax, (5.3, 2.1), (10.2, 1.0), color=BLUE, text=f"servo PWM GPIO{p['grip']}", tpos=0.86, toff=(0.1, 0.25), fs=5.8)
    ax.text(6.5, 6.35, "Power (red) is separate from logic (blue); common ground. Source of truth for pins: config.h + docs/PINOUT.md",
            ha="center", fontsize=7.5, color="#333")
    save_fig(fig, "diagrama_electronica", "DIAGRAM", "pins read from firmware/include/config.h")


def main() -> int:
    loop_diagram()
    electronics_diagram()
    print("diagrama_lazo.png, diagrama_electronica.png, deck2/diagrama_lazo.svg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
