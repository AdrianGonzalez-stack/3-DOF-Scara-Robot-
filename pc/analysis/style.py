"""Common style for the report figures and tables (English: the report and the deck are in English).

- 300 dpi, sober palette.
- Every figure and table states its DATA SOURCE:
    REAL        measured on the robot (datos/raw/...)
    SIMULATION  simulated (plant model ESTIMATED, pc/config/plant.yaml)
    SYNTHETIC   made-up data used only to exercise a script (never in the report)
    CAD         computed from the CAD geometry (exact; no measurement involved)
  SIMULATION and SYNTHETIC figures carry a large visible watermark with that word.
- Each saved figure is recorded in informe/figuras/manifest.json (name -> source, note). The report/deck
  builders and pc/analysis/check_final.py read it: a figure is never REAL and SIMULATION at the same time.
"""

from __future__ import annotations

import datetime
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT / "informe" / "figuras"
TAB_DIR = ROOT / "informe" / "tablas"
MANIFEST = FIG_DIR / "manifest.json"

COLORS = ["#1f4e79", "#c0504d", "#4f8a3a", "#8064a2", "#d9822b", "#2c7fb8"]
# Old Spanish names are accepted and normalised
SOURCES = {"SIM": "SIMULATION", "SIMULATION": "SIMULATION", "SINTÉTICO": "SYNTHETIC", "SYNTHETIC": "SYNTHETIC",
           "REAL": "REAL", "CAD": "CAD", "DIAGRAM": "DIAGRAM"}
# DIAGRAM = a drawing generated from the code/configuration (block diagram, wiring): no data, no watermark
WATERMARK = {"SIMULATION": "SIMULATION", "SYNTHETIC": "SYNTHETIC", "REAL": None, "CAD": None, "DIAGRAM": None}

plt.rcParams.update({
    "figure.dpi": 100, "savefig.dpi": 300, "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "legend.fontsize": 8, "axes.grid": True, "grid.alpha": 0.3, "axes.prop_cycle": matplotlib.cycler(color=COLORS),
    "figure.constrained_layout.use": True,
})


def norm_source(source: str) -> str:
    try:
        return SOURCES[source]
    except KeyError:
        raise ValueError(f"unknown data source {source!r}; use one of {sorted(set(SOURCES.values()))}") from None


def new_fig(w: float = 6.0, h: float = 3.6, nrows: int = 1, ncols: int = 1, **kw):
    return plt.subplots(nrows, ncols, figsize=(w, h), **kw)


def _manifest_update(name: str, source: str, note: str) -> None:
    data = {}
    if MANIFEST.exists():
        try:
            data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
    data[name] = {"source": source, "note": note,
                  "generated": datetime.datetime.now().isoformat(timespec="seconds")}
    MANIFEST.write_text(json.dumps(dict(sorted(data.items())), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def save_fig(fig, name: str, source: str = "SIMULATION", note: str = "") -> Path:
    """Saves informe/figuras/<name>.png with its source label (watermark for SIMULATION/SYNTHETIC)."""
    source = norm_source(source)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    mark = WATERMARK.get(source)
    if mark:
        fig.text(0.5, 0.5, mark, fontsize=34, color="#c0504d", alpha=0.16, ha="center", va="center",
                 rotation=25, zorder=100, weight="bold")
    fig.text(0.995, 0.005, f"Source: {source}{' · ' + note if note else ''}", fontsize=6, color="#555",
             ha="right", va="bottom")
    path = FIG_DIR / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    _manifest_update(name, source, note)
    return path


def save_table(rows: list[dict], name: str, source: str = "SIMULATION", title: str = "") -> Path:
    """Saves informe/tablas/<name>.csv and .md with a `source` column / note.
    If the rows already carry a "source" key (e.g. some axes REAL and others SIMULATION), it is kept per row."""
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    if not rows:
        return TAB_DIR / f"{name}.md"
    cols = list(rows[0].keys())
    per_row = "source" in cols
    if per_row:
        for r in rows:
            r["source"] = norm_source(r["source"])
        sources = sorted({r["source"] for r in rows})
        source = sources[0] if len(sources) == 1 else "MIXED (per row: " + ", ".join(sources) + ")"
    else:
        source = norm_source(source)

    def fmt(v):
        if isinstance(v, float):
            return f"{v:.4g}"
        return str(v)

    with open(TAB_DIR / f"{name}.csv", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(",".join(cols) + ("" if per_row else ",source") + "\n")
        for r in rows:
            fh.write(",".join(fmt(r[c]) for c in cols) + ("" if per_row else f",{source}") + "\n")
    note = {"REAL": "", "CAD": " (computed from the CAD geometry)"}.get(source, " (replace with REAL data before delivery)")
    md = [f"# {title or name}", "", f"Data source: **{source}**{note}", "",
          "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        md.append("| " + " | ".join(fmt(r[c]) for c in cols) + " |")
    (TAB_DIR / f"{name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return TAB_DIR / f"{name}.md"


def read_table(name: str) -> list[dict]:
    """Reads informe/tablas/<name>.csv back as a list of dicts (strings; the caller converts)."""
    import csv
    with open(TAB_DIR / f"{name}.csv", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))
