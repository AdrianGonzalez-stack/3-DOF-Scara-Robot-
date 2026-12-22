"""Métricas de la respuesta al escalón: subida 10-90 %, sobreoscilación, establecimiento 2 %,
error estacionario, IAE, ISE e ITAE.

Entrada: CSV con columnas t_ms,ref,pos[,duty] (salida de t08 'S,...' sin la 'S', o de
`python -m robotctl tune`). Uso:  python -m analysis.step_metrics fichero.csv [--source REAL]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.style import new_fig, save_fig  # noqa: E402


def metrics(t, ref, y, y0: float | None = None) -> dict:
    t = np.asarray(t, float)
    ref = np.asarray(ref, float)
    y = np.asarray(y, float)
    y0 = y[0] if y0 is None else y0
    r = ref[-1]
    amp = r - y0
    if abs(amp) < 1e-12:
        raise ValueError("escalón de amplitud nula")
    yn = (y - y0) / amp                      # respuesta normalizada 0 -> 1
    i10 = np.argmax(yn >= 0.1)
    i90 = np.argmax(yn >= 0.9)
    rise = float(t[i90] - t[i10]) if yn.max() >= 0.9 else float("nan")
    overshoot = max(0.0, float(yn.max() - 1.0) * 100.0)
    band = np.abs(yn - 1.0) > 0.02
    settle = float(t[np.where(band)[0][-1] + 1] - t[0]) if band.any() and np.where(band)[0][-1] + 1 < len(t) else (
        float("nan") if band.any() else 0.0)
    e = r - y
    dt = np.diff(t, prepend=t[0])
    ts = t - t[0]
    return {"amplitud": float(amp), "t_subida_s": rise, "sobreoscilacion_pct": overshoot, "t_establec_2pct_s": settle,
            "error_estacionario": float(abs(e[-max(1, len(e) // 20):].mean())),
            "IAE": float(np.sum(np.abs(e) * dt)), "ISE": float(np.sum(e * e * dt)), "ITAE": float(np.sum(ts * np.abs(e) * dt))}


def load_step_csv(path: str | Path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s[0].isalpha() and not s.startswith("S,"):
            continue
        if s.startswith("S,"):
            s = s[2:]
        try:
            rows.append([float(v) for v in s.split(",")[:4]])
        except ValueError:
            continue
    a = np.array(rows)
    t = a[:, 0] / 1000.0
    return t, a[:, 1], a[:, 2], (a[:, 3] if a.shape[1] > 3 else None)


def metrics_from_csv(path: str | Path) -> dict:
    t, ref, y, _ = load_step_csv(path)
    return metrics(t, ref, y)


def plot_step(t, ref, y, duty=None, title="", name="escalon", source="SIMULATION", unit="") -> Path:
    fig, axs = new_fig(6, 4.2 if duty is not None else 3.2, 2 if duty is not None else 1, 1, sharex=True)
    ax = axs[0] if duty is not None else axs
    ax.plot(t, ref, "--", label="reference")
    ax.plot(t, y, label="position")
    ax.set_ylabel(f"position [{unit}]" if unit else "position")
    ax.set_title(title)
    ax.legend()
    if duty is not None:
        axs[1].plot(t, duty, color="#c0504d")
        axs[1].set_ylabel("PWM (duty)")
        axs[1].set_xlabel("time [s]")
    else:
        ax.set_xlabel("time [s]")
    return save_fig(fig, name, source)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv")
    ap.add_argument("--source", default="REAL")
    ap.add_argument("--name", default=None)
    a = ap.parse_args(argv)
    t, ref, y, duty = load_step_csv(a.csv)
    m = metrics(t, ref, y)
    for k, v in m.items():
        print(f"{k:22s} {v:.4g}")
    print(plot_step(t - t[0], ref, y, duty, title=Path(a.csv).stem, name=a.name or f"escalon_{Path(a.csv).stem}", source=a.source))
    return 0


if __name__ == "__main__":
    sys.exit(main())
