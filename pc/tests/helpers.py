"""Rutas y utilidades compartidas por las pruebas."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PC = ROOT / "pc"
DATA = Path(__file__).resolve().parent / "data"
if str(PC) not in sys.path:
    sys.path.insert(0, str(PC))


def run_until(robot, pred, seconds: float = 60.0) -> bool:
    """Avanza el simulador hasta que pred() sea cierto o pase el tiempo simulado."""
    end = robot.t + seconds
    while robot.t < end:
        robot.tick()
        if pred():
            return True
    return False


def homed_robot(robot):
    assert robot.execute("en", "usb") == "ok"
    assert robot.execute("home all", "usb") == "ok"
    assert run_until(robot, lambda: robot.state == "READY", 120.0), robot.state
    return robot
