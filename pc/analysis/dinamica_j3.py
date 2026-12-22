"""Figura y métricas de un registro de t14_j3_dinamica.

Uso:  python dinamica_j3.py REGISTRO.log SALIDA.png
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, GREY, INK, MUTED, GRID = "#2a78d6", "#9a9994", "#0b0b0b", "#52514e", "#e6e5e0"


def parse(path):
    samples, opens, ramps = {}, [], []
    for line in open(path, encoding="utf-8", errors="replace"):
        p = line.strip().split(",")
        try:
            if p[0] == "S" and len(p) == 6:
                samples.setdefault(int(p[1]), []).append((float(p[2]) / 1000, float(p[3]), float(p[4]), float(p[5])))
            elif p[0] == "R" and p[1] in ("lazo_abierto", "rampa"):
                kv = {k: v for k, v in (f.split("=") for f in p[2:] if "=" in f)}
                (opens if p[1] == "lazo_abierto" else ramps).append({k: float(v) for k, v in kv.items()})
        except (ValueError, IndexError):
            pass
    return samples, opens, ramps


def metrics(rows, goal):
    """Aceleración media entre el 10 % y el 90 % de la punta y asentamiento tras llegar la referencia."""
    vel = [(rows[i][0], abs(rows[i][2] - rows[i - 5][2]) / (rows[i][0] - rows[i - 5][0])) for i in range(5, len(rows))]
    peak = max(v for _, v in vel)
    t10 = next(t for t, v in vel if v >= 0.1 * peak)
    t90 = next(t for t, v in vel if v >= 0.9 * peak)
    acc = 0.8 * peak / max(t90 - t10, 0.02)
    arrive = next((t for t, ref, _, _ in rows if abs(ref - goal) < 0.01), rows[-1][0])
    outside = [t for t, _, pos, _ in rows if abs(pos - goal) > 0.5 and t > arrive]
    return peak, acc, (max(outside) - arrive) if outside else 0.0


def main(log, out):
    samples, opens, ramps = parse(log)
    # Un caso por pareja (vmax, amax) con feedforward: el tramo de ida (-60 -> +60)
    cases = []
    for r in ramps:
        if r["kv"] > 0 and not any(c["vmax"] == r["vmax"] and c["amax"] == r["amax"] for c in cases):
            cases.append(r)
    plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                         "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK})
    fig = plt.figure(figsize=(15, 11), facecolor="#fcfcfb")
    gs = fig.add_gridspec(4, len(cases), height_ratios=[1.2, 1.3, 1, 1], hspace=0.45, wspace=0.08)

    def style(ax, title=None):
        ax.set_facecolor("#fcfcfb")
        ax.grid(color=GRID, linewidth=0.8)
        ax.spines[["top", "right"]].set_visible(False)
        if title:
            ax.set_title(title, loc="left", fontsize=11, color=INK)

    top = fig.add_subplot(gs[0, :])
    style(top, "Velocidad punta en lazo abierto según el PWM (°/s, media de los dos sentidos)")
    duty = sorted({abs(o["pwm"]) for o in opens})
    speed = [sum(o["vpunta"] for o in opens if abs(o["pwm"]) == d) / 2 for d in duty]
    top.plot(duty, speed, color=BLUE, linewidth=2, marker="o", markersize=8)
    for d, v in zip(duty, speed):
        top.annotate(f"{v:.0f} °/s", (d, v), textcoords="offset points", xytext=(0, 9), ha="center", color=INK)
    top.set_ylim(0, max(speed) * 1.25)
    top.set_xticks(duty)
    top.set_xlabel("PWM")

    first = {}
    print("vmax  amax | vpunta  acel.media | err.max  sobreosc.  asienta tras la rampa")
    for col, c in enumerate(cases):
        rows = samples[int(c["tramo"])]
        peak, acc, settle = metrics(rows, 60.0)
        print(f"{c['vmax']:4.0f} {c['amax']:5.0f} | {c['vpunta']:6.1f} {acc:9.0f}   | {c['err_max']:7.2f} {c['sobre']:9.2f}"
              f"  {settle:6.2f} s")
        t = [r[0] for r in rows]
        axes = [fig.add_subplot(gs[row, col], sharey=first.get(row)) for row in (1, 2, 3)]
        for row, ax in zip((1, 2, 3), axes):
            first.setdefault(row, ax)
            style(ax)
            ax.set_xlim(0, 8)
            if col:
                ax.tick_params(labelleft=False)
        axes[0].set_title(f"{c['vmax']:.0f} °/s · {c['amax']:.0f} °/s²", loc="left", fontsize=11)
        axes[0].plot(t, [r[1] for r in rows], color=GREY, linewidth=2, linestyle="--", label="referencia")
        axes[0].plot(t, [r[2] for r in rows], color=BLUE, linewidth=2, label="medida")
        axes[1].plot(t, [r[1] - r[2] for r in rows], color=BLUE, linewidth=2)
        axes[1].set_title(f"máx. {c['err_max']:.1f}°", loc="right", fontsize=9, color=MUTED)
        axes[2].plot(t, [r[3] for r in rows], color=BLUE, linewidth=2)
        axes[2].set_xlabel("tiempo (s)")
        if col == 0:
            axes[0].set_ylabel("posición (°)")
            axes[1].set_ylabel("error ref − medida (°)")
            axes[2].set_ylabel("PWM")
            axes[0].legend(frameon=False, loc="lower right")
    fig.suptitle("J3: velocidad máxima y rampas de −60° a +60° (kp 0,055 · ki 0,02 · kd 0,004 · kv 0,0123). "
                 "Grados provisionales (234° entre finales)", x=0.125, ha="left", fontsize=13)
    fig.savefig(out, dpi=110, bbox_inches="tight", facecolor=fig.get_facecolor())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
