"""Readers for the REAL test data in datos/raw/ (file convention: docs/RUNBOOK_MEDIDAS.md).

Every reader accepts both the raw serial output of the test apps and the logs written by
scripts/consola/send.py (lines prefixed with "HH:MM:SS <<< ").

Convention (one test per file, one folder per session and axis: datos/raw/AAAA-MM-DD_Jx/):
  t08_<axis>_<method>.log   step response (S,t_ms,ref,pos,duty) + the "# <axis> pid kp ki kd" line; method in
                            manual | simc | zn | itae | firmware (anything else is kept as given)
  *tune*<axis>*.csv         same data from `python -m robotctl tune` (t_ms,ref,pos,duty)
  t06_<axis>*.log           homing series (H,i,shift)
  t07_<axis>*.log           calibration ("# PASS cal_<axis> cpu=... R=... encdir=...")
  t02_<axis>*.log           counts per output revolution ("# <axis>: N cuentas por vuelta del eje de salida...")
  any *.log                 Z cycle legs (TRAMO,...) from t12_z_ciclo
  t13_*.log                 Z up to the top switch (P,t_ms,cuentas=...) from t13_z_tope
  iso9283*.csv             simplified ISO 9283 (template datos/procesados/plantilla_iso9283.csv)
  medidas.yaml              hand measurements (tape, protractor, calliper, gripper, task results)
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "datos" / "raw"
AXES = ("j1", "j2", "j3")
_PREFIX = re.compile(r"^\d\d:\d\d:\d\d(?:\.\d+)?\s+(?:<<<|>>>|---)\s?")
_NUM = r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"


def lines(path: Path) -> list[str]:
    out = []
    for raw in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = _PREFIX.match(raw)
        out.append(raw[m.end():] if m else raw)
    return out


# ------------------------------------------------------------------------------------------------ step (t08/tune)
def parse_step(path: Path) -> dict | None:
    """Last step recorded in the file: {"t", "ref", "pos", "duty", "gains"}. None if there are no samples.
    A new block starts when t_ms goes back (each `s`/`r` command restarts the time base)."""
    path = Path(path)
    blocks, cur, gains_for, gains = [], [], [], None
    if path.suffix.lower() == ".csv":
        for ln in lines(path):
            parts = ln.strip().split(",")
            try:
                cur.append([float(v) for v in parts[:4]])
            except ValueError:
                continue
        blocks, gains_for = ([cur], [None]) if cur else ([], [])
    else:
        cur_gains = None
        for ln in lines(path):
            s = ln.strip()
            m = re.match(rf"^#\s*(j[123])\s+pid\s+({_NUM})\s+({_NUM})\s+({_NUM})", s)
            if m:
                gains = tuple(float(m.group(i)) for i in (2, 3, 4))
                continue
            m = re.match(rf"^S,({_NUM}),({_NUM}),({_NUM}),({_NUM})", s)
            if not m:
                continue
            row = [float(m.group(i)) for i in (1, 2, 3, 4)]
            if cur and row[0] < cur[-1][0]:          # time base restarted: a new step begins
                blocks.append(cur)
                gains_for.append(cur_gains)
                cur = []
            if not cur:
                cur_gains = gains                     # gains in force when this step started
            cur.append(row)
        if cur:
            blocks.append(cur)
            gains_for.append(cur_gains)
    if not blocks:
        return None
    a = np.array(blocks[-1])
    return {"t": (a[:, 0] - a[0, 0]) / 1000.0, "ref": a[:, 1], "pos": a[:, 2], "duty": a[:, 3],
            "gains": gains_for[-1], "file": str(path)}


def step_target(step: dict) -> tuple[float, float]:
    """(y0, final reference) of a recorded step; the reference of t08 `s` is a single jump."""
    return float(step["pos"][0]), float(step["ref"][-1])


# ------------------------------------------------------------------------------------------------ homing (t06)
def parse_homing(path: Path) -> list[float]:
    out = []
    for ln in lines(path):
        m = re.match(rf"^H,\d+,({_NUM})", ln.strip())
        if m:
            out.append(float(m.group(1)))
    return out


# ------------------------------------------------------------------------------------------------ Z cycle (t12)
def parse_legs(path: Path) -> list[dict]:
    out = []
    pat = re.compile(rf"^TRAMO,(\d+),(\w+),pwm=({_NUM}),ms=(\d+),cuentas=({_NUM}),media=({_NUM}) c/s,pico=({_NUM}) c/s")
    for ln in lines(path):
        m = pat.match(ln.strip())
        if m:
            out.append({"leg": int(m.group(1)), "dir": {"sube": "up", "baja": "down"}.get(m.group(2), m.group(2)),
                        "duty": float(m.group(3)), "ms": int(m.group(4)), "counts": float(m.group(5)),
                        "mean_cps": float(m.group(6)), "peak_cps": float(m.group(7)), "file": str(path)})
    return out


# ------------------------------------------------------------------------------------------------ Z to the top (t13)
def parse_z_up(path: Path) -> dict | None:
    """One upward run of t13_z_tope: {"mode": "fixed"|"ramp", "fast_counts", "t", "counts", "end": "top"|"timeout"|"?"}.
    t [s] from the start of the run, counts as climbed (positive). None if there are fewer than 5 samples."""
    mode, fast, end, t, c = None, 0.0, "?", [0.0], [0.0]
    for ln in lines(path):
        s = ln.strip()
        m = re.match(rf"^# sube hasta el final J2 arriba: PWM hasta {_NUM} durante (\d+) cuentas", s)
        if m:
            mode, fast = "ramp", float(m.group(1))
            continue
        if s.startswith("# sube a PWM"):
            mode = "fixed"
            continue
        m = re.match(rf"^P,(\d+),cuentas=({_NUM})", s)
        if m:
            t.append(int(m.group(1)) / 1000.0)
            c.append(abs(float(m.group(2))))
        elif "final J2 arriba detectado" in s:
            end = "top"
            m = re.search(rf"({_NUM}) cuentas desde el inicio", s)
            if m:      # the switch trips between two samples: same time base as the last one plus the extra counts
                last = abs(float(m.group(1)))
                rate = (c[-1] - c[-2]) / (t[-1] - t[-2]) if len(c) > 2 and c[-1] > c[-2] else 0.0
                t.append(t[-1] + ((last - c[-1]) / rate if rate else 0.0))
                c.append(last)
        elif "ABORTADO: tiempo máximo" in s:
            end = "timeout"
    if mode is None or len(t) < 6:
        return None
    return {"mode": mode, "fast_counts": fast, "end": end, "t": np.array(t), "counts": np.array(c), "file": str(path)}


# ------------------------------------------------------------------------------------------------ calibration (t07)
def parse_cal(path: Path) -> list[dict]:
    out = []
    for ln in lines(path):
        m = re.search(rf"PASS cal_(j[123]) cpu=({_NUM}) R=({_NUM}) encdir=(-?\d)", ln)
        if m:
            out.append({"axis": m.group(1), "cpu": float(m.group(2)), "gear_equiv": float(m.group(3)),
                        "encdir": int(m.group(4)), "file": str(path)})
    return out


def parse_counts_per_rev(path: Path) -> list[dict]:
    out = []
    for ln in lines(path):
        m = re.search(rf"#\s*(j[123]):\s*({_NUM}) cuentas por vuelta del eje de salida", ln)
        if m:
            out.append({"axis": m.group(1), "counts_per_output_rev": float(m.group(2)), "file": str(path)})
    return out


# ------------------------------------------------------------------------------------------------ discovery
def _axis_of(name: str) -> str | None:
    m = re.search(r"(?:^|[_\-])(j[123])(?:[_\-.]|$)", name.lower())
    return m.group(1) if m else None


def discover(raw: Path = RAW) -> dict:
    """Finds the real data. Files are processed in path order (folders AAAA-MM-DD_...), so the latest wins."""
    raw = Path(raw)
    found = {"t08": {}, "t06": {}, "t07": [], "t02": [], "t13": [], "legs": [], "iso": [], "medidas": {}}
    if not raw.exists():
        return found
    files = sorted(p for p in raw.rglob("*") if p.is_file())
    for p in files:
        name = p.name.lower()
        ax = _axis_of(name)
        if name.startswith("t08_") and ax and p.suffix.lower() in (".log", ".txt", ".csv"):
            m = re.match(r"t08_j[123]_([a-z0-9]+)", name)
            found["t08"].setdefault(ax, {})[m.group(1) if m else "step"] = p
        elif "tune" in name and ax and p.suffix.lower() == ".csv":
            found["t08"].setdefault(ax, {})["tune"] = p
        elif name.startswith("t06_") and ax:
            found["t06"].setdefault(ax, []).append(p)
        elif name.startswith("t07_"):
            found["t07"].append(p)
        elif name.startswith("t02_"):
            found["t02"].append(p)
        elif name.startswith("t13_") and p.suffix.lower() == ".log":
            found["t13"].append(p)
        elif name.startswith("iso9283") and p.suffix.lower() == ".csv":
            found["iso"].append(p)
        elif name == "medidas.yaml":
            try:
                data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            except yaml.YAMLError:
                data = {}
            _deep_update(found["medidas"], data)
        if p.suffix.lower() == ".log":
            found["legs"] += parse_legs(p)
    return found


def _deep_update(dst: dict, src: dict) -> None:
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            _deep_update(dst[k], v)
        else:
            dst[k] = v


def z_speed_by_duty(legs: list[dict]) -> list[dict]:
    """Mean Z speed in COUNTS/s per (duty, direction) from the t12 legs (no mm/s until t07 gives counts/mm)."""
    groups: dict[tuple[float, str], list[dict]] = {}
    for leg in legs:
        groups.setdefault((round(leg["duty"], 2), leg["dir"]), []).append(leg)
    out = []
    for (duty, d), gs in sorted(groups.items()):
        cps = np.array([g["mean_cps"] for g in gs])
        out.append({"duty": duty, "dir": d, "legs": len(gs), "mean_cps": float(cps.mean()),
                    "max_counts_leg": float(max(g["counts"] for g in gs)),
                    "full_stroke_s": float(max(g["counts"] for g in gs) / cps.mean())})
    return out
