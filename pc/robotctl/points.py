"""Puntos con nombre: formato CSV compatible con firmware/data/points.csv y sincronización."""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from pathlib import Path

NAME_RE = re.compile(r"^[A-Za-z0-9_]{1,15}$")


@dataclass
class Point:
    name: str
    j1: float
    j2: float
    j3: float
    grip: float | None = None

    def q(self) -> tuple[float, float, float]:
        return (self.j1, self.j2, self.j3)

    def put_command(self) -> str:
        g = f" {self.grip:.1f}" if self.grip is not None else ""
        return f"p put {self.name} {self.j1:.3f} {self.j2:.3f} {self.j3:.3f}{g}"


def valid_name(name: str) -> bool:
    return bool(NAME_RE.match(name))


def parse_csv(text: str) -> list[Point]:
    pts = []
    for row in csv.reader(io.StringIO(text)):
        if not row or row[0].strip().startswith("#") or not row[0].strip():
            continue
        if len(row) < 4:
            raise ValueError(f"línea incompleta: {row}")
        name = row[0].strip()
        if not valid_name(name):
            raise ValueError(f"nombre no válido: {name}")
        grip = float(row[4]) if len(row) > 4 and row[4].strip() else None
        pts.append(Point(name, float(row[1]), float(row[2]), float(row[3]), grip))
    return pts


def to_csv(points: list[Point]) -> str:
    out = ["# nombre,j1_deg,j2_mm,j3_deg,pinza_deg"]
    for p in points:
        g = f"{p.grip:.1f}" if p.grip is not None else ""
        out.append(f"{p.name},{p.j1:.3f},{p.j2:.3f},{p.j3:.3f},{g}")
    return "\n".join(out) + "\n"


def load(path: str | Path) -> list[Point]:
    return parse_csv(Path(path).read_text(encoding="utf-8"))


def save(points: list[Point], path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(to_csv(points), encoding="utf-8")


def pull(link) -> list[Point]:
    """Lee los puntos del robot (p list)."""
    resp = link.request("p list")
    return parse_csv("\n".join(resp.info))


def push(link, points: list[Point]) -> int:
    for p in points:
        link.request(p.put_command())
    return len(points)
