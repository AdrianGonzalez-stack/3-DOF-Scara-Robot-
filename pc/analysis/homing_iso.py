"""Repetibilidad del homing y exactitud/repetibilidad de posicionamiento (ISO 9283 simplificado).

Homing: entrada = líneas 'H,<i>,<desplazamiento>' de t06 (n >= 20) o CSV i,shift.
ISO 9283 simplificado: 10 repeticiones entre 2 puntos (A y B) midiendo la posición alcanzada
en B con calibre/reloj comparador. Plantilla: datos/procesados/plantilla_iso9283.csv
  columnas: ciclo,x_med,y_med,z_med   (mm, en el sistema del robot)  + objetivo en la cabecera.
  AP = distancia entre la media medida y el objetivo (exactitud)
  RP = media(l) + 3·σ(l), l = distancia de cada medida a la media (repetibilidad)

Sin datos reales genera datos SINTÉTICOS de ejemplo (marcados) para demostrar el cálculo.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.style import ROOT, new_fig, save_fig, save_table  # noqa: E402

TEMPLATE = ROOT / "datos" / "procesados" / "plantilla_iso9283.csv"


def homing_stats(shifts) -> dict:
    s = np.asarray(shifts, float)
    return {"n": int(len(s)), "media": float(s.mean()), "desv_tipica": float(s.std(ddof=1)) if len(s) > 1 else 0.0,
            "max_abs": float(np.abs(s).max()), "rango": float(s.max() - s.min())}


def load_homing(path) -> np.ndarray:
    vals = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        parts = line.strip().split(",")
        if parts[0] == "H":
            parts = parts[1:]
        try:
            vals.append(float(parts[1]))
        except (ValueError, IndexError):
            continue
    return np.array(vals)


def iso9283(target, measured) -> dict:
    m = np.asarray(measured, float)
    mean = m.mean(axis=0)
    ap = float(np.linalg.norm(mean - np.asarray(target, float)))
    l = np.linalg.norm(m - mean, axis=1)
    rp = float(l.mean() + 3 * l.std(ddof=1)) if len(l) > 1 else 0.0
    return {"n": int(len(m)), "AP_mm": ap, "RP_mm": rp, "media_x": float(mean[0]), "media_y": float(mean[1]), "media_z": float(mean[2])}


def write_template() -> Path:
    TEMPLATE.parent.mkdir(parents=True, exist_ok=True)
    if not TEMPLATE.exists():
        TEMPLATE.write_text("# objetivo_B: x=200.0 y=250.0 z=40.0  (editar con el punto real)\n"
                            "ciclo,x_med,y_med,z_med\n" + "".join(f"{i},,,\n" for i in range(1, 11)), encoding="utf-8")
    return TEMPLATE


def run(homing_csv=None, iso_csv=None, seed=3) -> dict:
    rng = np.random.default_rng(seed)
    out = {}
    if homing_csv:
        src, data = "REAL", {"j?": load_homing(homing_csv)}
    else:
        # SYNTHETIC: made-up spread, only to exercise the script. NEVER in the report (PENDING:t06).
        src, data = "SYNTHETIC", {"j1": rng.normal(0, 0.05, 20), "j2": rng.normal(0, 0.02, 20), "j3": rng.normal(0, 0.06, 20)}
    rows = []
    fig, ax = new_fig(6, 3)
    for k, v in data.items():
        st = homing_stats(v)
        rows.append({"axis": k, **st})
        ax.plot(np.arange(1, len(v) + 1), v, "o-", ms=3, label=f"{k}: σ={st['desv_tipica']:.3f}")
    ax.set_xlabel("homing #")
    ax.set_ylabel("zero shift [deg / mm]")
    ax.set_title("Homing repeatability")
    ax.legend()
    save_fig(fig, "homing_repetibilidad", src)
    save_table(rows, "homing_repetibilidad", src, "Homing repeatability (n >= 20)")
    out["homing"] = rows
    write_template()
    if iso_csv:
        lines = [l for l in Path(iso_csv).read_text(encoding="utf-8").splitlines() if l and not l.startswith(("#", "ciclo"))]
        meas = np.array([[float(x) for x in l.split(",")[1:4]] for l in lines if l.split(",")[1]])
        head = Path(iso_csv).read_text(encoding="utf-8").splitlines()[0]
        tgt = [float(t.split("=")[1]) for t in head.split(":")[1].split()[:3]]
        src2 = "REAL"
    else:
        tgt = [200.0, 250.0, 40.0]
        meas = np.array(tgt) + np.array([0.6, -0.4, 0.2]) + rng.normal(0, 0.15, (10, 3))
        src2 = "SYNTHETIC"   # NEVER in the report (PENDING:t10)
    r = iso9283(tgt, meas)
    save_table([r], "iso9283", src2, "Positioning accuracy (AP) and repeatability (RP), simplified ISO 9283")
    fig, ax = new_fig(4, 4)
    ax.scatter(meas[:, 0] - tgt[0], meas[:, 1] - tgt[1], s=12, label="measurements")
    ax.plot(0, 0, "k+", ms=12, label="target")
    ax.set_aspect("equal")
    ax.set_xlabel("Δx [mm]")
    ax.set_ylabel("Δy [mm]")
    ax.set_title(f"ISO 9283: AP={r['AP_mm']:.2f} mm, RP={r['RP_mm']:.2f} mm")
    ax.legend()
    save_fig(fig, "iso9283", src2)
    out["iso"] = r
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--homing")
    ap.add_argument("--iso")
    a = ap.parse_args(argv)
    print(run(a.homing, a.iso))
    return 0


if __name__ == "__main__":
    sys.exit(main())
