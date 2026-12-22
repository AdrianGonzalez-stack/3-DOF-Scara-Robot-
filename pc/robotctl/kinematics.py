"""Cinemática del SCARA R-P-R, idéntica a firmware/src/Kinematics.cpp.

Lee la geometría de pc/config/geometry.yaml. Interfaz en grados y mm.
Derivación y matrices: docs/KINEMATICS.md (pc/analysis/kinematics_derivation.py).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parents[1] / "config" / "geometry.yaml"

OK, UNREACHABLE, SINGULAR, OUT_OF_RANGE, KEEP_OUT = "OK", "UNREACHABLE", "SINGULAR", "OUT_OF_RANGE", "KEEP_OUT"


@dataclass
class Geometry:
    L1: float = 200.0
    L3: float = 185.0
    z0: float = 0.0
    keep_xmin: float = 0.0
    keep_xmax: float = 0.0
    keep_ymin: float = 0.0
    keep_ymax: float = 0.0
    keep_z: float = -1e9
    singular_deg: float = 3.0
    limits: dict = field(default_factory=lambda: {"j1": [-180.0, 180.0], "j2": [0.0, 1000.0], "j3": [-180.0, 180.0]})

    @classmethod
    def load(cls, path: str | Path = CONFIG) -> "Geometry":
        d = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return cls(L1=d["L1"], L3=d["L3"], z0=d["z0"], keep_xmin=d["keep_xmin"], keep_xmax=d["keep_xmax"],
                   keep_ymin=d["keep_ymin"], keep_ymax=d["keep_ymax"], keep_z=d["keep_z"],
                   singular_deg=d.get("singular_deg", 3.0),
                   limits={k: list(v) for k, v in d.get("joint_limits", {}).items()})

    def lims(self):
        return [self.limits.get("j1", [-180, 180]), self.limits.get("j2", [0, 1000]), self.limits.get("j3", [-180, 180])]


def wrap_deg(a: float) -> float:
    a = math.fmod(a + 180.0, 360.0)
    if a < 0:
        a += 360.0
    a -= 180.0
    return 180.0 if a == -180.0 else a


def fk(g: Geometry, q1: float, d2: float, q3: float) -> tuple[float, float, float, float]:
    """(θ1, d2, θ3) -> (x, y, z, φ)."""
    t1 = math.radians(q1)
    t13 = math.radians(q1 + q3)
    x = g.L1 * math.cos(t1) + g.L3 * math.cos(t13)
    y = g.L1 * math.sin(t1) + g.L3 * math.sin(t13)
    return x, y, g.z0 + d2, wrap_deg(q1 + q3)


def jacobian(g: Geometry, q1: float, d2: float, q3: float):
    t1 = math.radians(q1)
    t13 = math.radians(q1 + q3)
    s1, c1, s13, c13 = math.sin(t1), math.cos(t1), math.sin(t13), math.cos(t13)
    return [[-g.L1 * s1 - g.L3 * s13, 0.0, -g.L3 * s13],
            [g.L1 * c1 + g.L3 * c13, 0.0, g.L3 * c13],
            [0.0, 1.0, 0.0]]


def jacobian_det(g: Geometry, q3: float) -> float:
    return g.L1 * g.L3 * math.sin(math.radians(q3))


def is_singular(g: Geometry, q3: float) -> bool:
    return abs(math.sin(math.radians(q3))) < math.sin(math.radians(g.singular_deg))


def reach(g: Geometry) -> tuple[float, float]:
    return abs(g.L1 - g.L3), g.L1 + g.L3


def ik_both(g: Geometry, x: float, y: float, z: float):
    """Las dos soluciones [(θ1, d2, θ3) con θ3 >= 0, (θ1, d2, θ3) con θ3 < 0] o [] si no alcanza."""
    r2 = x * x + y * y
    c3 = (r2 - g.L1 ** 2 - g.L3 ** 2) / (2 * g.L1 * g.L3)
    if c3 > 1 + 1e-12 or c3 < -1 - 1e-12:
        return []
    c3 = max(-1.0, min(1.0, c3))
    s3 = math.sqrt(1 - c3 * c3)
    base = math.atan2(y, x)
    out = []
    for s in (s3, -s3):
        t3 = math.atan2(s, c3)
        t1 = base - math.atan2(g.L3 * s, g.L1 + g.L3 * c3)
        out.append((wrap_deg(math.degrees(t1)), z - g.z0, math.degrees(t3)))
    return out


def in_keepout(g: Geometry, x: float, y: float, z: float) -> bool:
    return g.keep_xmin < x < g.keep_xmax and g.keep_ymin < y < g.keep_ymax and z < g.keep_z


def check_joints(g: Geometry, q, limits=None) -> str:
    lims = limits if limits is not None else g.lims()
    for v, (lo, hi) in zip(q, lims):
        if v < lo - 1e-9 or v > hi + 1e-9:
            return OUT_OF_RANGE
    if is_singular(g, q[2]):
        return SINGULAR
    x, y, z, _ = fk(g, *q)
    if in_keepout(g, x, y, z):
        return KEEP_OUT
    return OK


def ik(g: Geometry, x: float, y: float, z: float, elbow: str = "auto", current=None, limits=None):
    """IK con selección de codo ('+', '-', 'auto'). Devuelve (estado, (θ1, d2, θ3) o None)."""
    sols = ik_both(g, x, y, z)
    if not sols:
        return UNREACHABLE, None
    if in_keepout(g, x, y, z):
        return KEEP_OUT, None
    lims = limits if limits is not None else g.lims()
    fixed = []
    for q1, d2, q3 in sols:
        if q1 < lims[0][0]:
            q1 += 360.0
        if q1 > lims[0][1]:
            q1 -= 360.0
        fixed.append((q1, d2, q3))
    st = [check_joints(g, s, lims) for s in fixed]
    if elbow == "+":
        return st[0], fixed[0]
    if elbow == "-":
        return st[1], fixed[1]
    cur = current or (0.0, 0.0, 0.0)
    ok = [i for i in (0, 1) if st[i] == OK]
    if len(ok) == 2:
        d = [abs(fixed[i][0] - cur[0]) + abs(fixed[i][2] - cur[2]) for i in (0, 1)]
        i = 0 if d[0] <= d[1] else 1
        return OK, fixed[i]
    if len(ok) == 1:
        return OK, fixed[ok[0]]
    return (SINGULAR if SINGULAR in st else st[0]), fixed[0]


def inverse_velocity(g: Geometry, q, v):
    """Velocidad cartesiana (mm/s) -> articular (deg/s, mm/s, deg/s)."""
    if is_singular(g, q[2]):
        return SINGULAR, None
    J = jacobian(g, *q)
    a, b, c, d = J[0][0], J[0][2], J[1][0], J[1][2]
    det = a * d - b * c
    if abs(det) < 1e-9:
        return SINGULAR, None
    w1 = (d * v[0] - b * v[1]) / det
    w3 = (-c * v[0] + a * v[1]) / det
    return OK, (math.degrees(w1), v[2], math.degrees(w3))
