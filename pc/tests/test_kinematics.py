"""Cinemática del PC (robotctl.kinematics) contra los casos compartidos con el firmware."""

import json
import math
import random

import pytest

from tests.helpers import DATA
from robotctl import kinematics as kn

CASES = json.loads((DATA / "kinematics_cases.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def g():
    c = CASES["geometry"]
    k = c["keep"]
    return kn.Geometry(L1=c["L1"], L3=c["L3"], z0=c["z0"], keep_xmin=k[0], keep_xmax=k[1], keep_ymin=k[2],
                       keep_ymax=k[3], keep_z=k[4], singular_deg=c["singular_deg"],
                       limits={"j1": [-360, 360], "j2": [-1000, 1000], "j3": [-180, 180]})


def test_cases_match_geometry_yaml(geo):
    c = CASES["geometry"]
    assert (geo.L1, geo.L3, geo.z0) == pytest.approx((c["L1"], c["L3"], c["z0"]), abs=1e-6)


@pytest.mark.parametrize("case", CASES["fk"], ids=lambda c: str(c["q"]))
def test_fk(g, case):
    x, y, z, phi = kn.fk(g, *case["q"])
    assert (x, y, z) == pytest.approx(case["p"], abs=1e-6)
    assert math.isclose(math.cos(math.radians(phi - case["phi"])), 1.0, abs_tol=1e-9)


@pytest.mark.parametrize("case", CASES["ik"], ids=lambda c: "%.0f,%.0f,%.0f" % tuple(c["p"]))
def test_ik_both(g, case):
    sols = kn.ik_both(g, *case["p"])
    assert len(sols) == 2
    for got, want in zip(sols, (case["q_pos"], case["q_neg"])):
        assert got[1] == pytest.approx(want[1], abs=1e-6)
        assert got[2] == pytest.approx(want[2], abs=1e-6)
        assert kn.wrap_deg(got[0] - want[0]) == pytest.approx(0.0, abs=1e-6)


def test_unreachable(g):
    for p in ([CASES["unreachable"]] if isinstance(CASES["unreachable"][0], (int, float)) else CASES["unreachable"]):
        assert kn.ik_both(g, *p) == []
        assert kn.ik(g, *p)[0] == kn.UNREACHABLE


def test_singular(g):
    s = CASES["singular"]
    q = s if isinstance(s[0], (int, float)) else s[0]
    assert kn.is_singular(g, q[2])
    assert kn.inverse_velocity(g, q, (1, 0, 0))[0] == kn.SINGULAR


def test_roundtrip_random(g):
    rnd = random.Random(1)
    for _ in range(500):
        q = (rnd.uniform(-180, 180), rnd.uniform(0, 240), rnd.uniform(5, 175) * rnd.choice((1, -1)))
        x, y, z, _ = kn.fk(g, *q)
        if kn.in_keepout(g, x, y, z):
            continue
        st, sol = kn.ik(g, x, y, z, elbow="+" if q[2] >= 0 else "-")
        assert st == kn.OK and sol[2] == pytest.approx(q[2], abs=1e-6)
        assert kn.fk(g, *sol)[:3] == pytest.approx((x, y, z), abs=1e-6)


def test_wrap_deg():
    assert kn.wrap_deg(190) == pytest.approx(-170)
    assert kn.wrap_deg(-180) == 180.0
    assert kn.wrap_deg(540) == 180.0
    assert kn.wrap_deg(-190) == pytest.approx(170)


def test_jacobian_det_matches_numeric(g):
    q = (30.0, 50.0, 70.0)
    J = kn.jacobian(g, *q)
    det = J[0][0] * J[1][2] - J[0][2] * J[1][0]
    # det en mm²/rad² equivale a L1·L3·sin θ3
    assert det == pytest.approx(kn.jacobian_det(g, q[2]), rel=1e-9)


def test_inverse_velocity_consistent(g):
    q = (20.0, 30.0, 60.0)
    st, w = kn.inverse_velocity(g, q, (10.0, -5.0, 2.0))
    assert st == kn.OK
    h = 1e-6
    q2 = tuple(a + b * h for a, b in zip(q, w))
    p0, p1 = kn.fk(g, *q)[:3], kn.fk(g, *q2)[:3]
    v = [(b - a) / h for a, b in zip(p0, p1)]
    assert v == pytest.approx([10.0, -5.0, 2.0], rel=1e-4, abs=1e-4)


def test_keepout(geo):
    # Sobre la base con el TCP bajo: prohibido; alto: permitido
    assert kn.in_keepout(geo, 50, 0, geo.keep_z - 1)
    assert not kn.in_keepout(geo, 50, 0, geo.keep_z + 1)
    assert kn.ik(geo, 200, 0, geo.keep_z - 5)[0] == kn.KEEP_OUT


def test_ik_respects_joint_limits(geo):
    # Con los límites por defecto (j1 ±88), un punto detrás del robot no tiene solución válida
    st, _ = kn.ik(geo, -300, 0, 100)
    assert st != kn.OK


def test_ik_auto_picks_closest(g):
    x, y, z, _ = kn.fk(g, 10, 50, 60)
    st, q = kn.ik(g, x, y, z, current=(10, 50, 60))
    assert st == kn.OK and q[2] > 0
    x, y, z, _ = kn.fk(g, 10, 50, -60)
    st, q = kn.ik(g, x, y, z, current=(10, 50, -60))
    assert st == kn.OK and q[2] < 0
