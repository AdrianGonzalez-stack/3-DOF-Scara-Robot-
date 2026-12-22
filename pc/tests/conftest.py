"""Fixtures comunes. Ninguna prueba abre puertos serie reales: solo simuladores por TCP local."""

from __future__ import annotations

import shutil

import pytest

from tests.helpers import ROOT

from robotctl import kinematics as kn  # noqa: E402
from robotctl.link import RobotLink  # noqa: E402
from sim import sil  # noqa: E402
from sim.fake_robot import FakeRobot  # noqa: E402


@pytest.fixture(scope="session")
def geo() -> kn.Geometry:
    return kn.Geometry.load()


@pytest.fixture
def robot(tmp_path) -> FakeRobot:
    """Simulador Python en el mismo proceso (tiempo simulado, determinista)."""
    shutil.copytree(ROOT / "firmware" / "data", tmp_path / "data")
    return FakeRobot(data_dir=tmp_path / "data")


def _kinds():
    kinds = ["fake"]
    if sil.sil_available():
        kinds.append("sil")
    return kinds


@pytest.fixture(scope="module", params=_kinds())
def sim(request):
    """Simulador como subproceso TCP: 'fake' (Python) y 'sil' (firmware compilado) si está compilado."""
    with sil.SimProcess(request.param, speed=20.0) as s:
        yield s


@pytest.fixture
def link(sim):
    with RobotLink(sim.url, timeout=5.0) as lk:
        yield lk
