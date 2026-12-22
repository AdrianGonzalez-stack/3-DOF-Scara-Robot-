"""Simulador Python en el mismo proceso: máquina de estados, seguridad, movimientos y programas."""

import numpy as np
import pytest

from tests.helpers import homed_robot, run_until
from robotctl import kinematics as kn


def test_boot_state(robot):
    assert robot.state == "DISABLED"
    assert robot.execute("ping", "usb") == "ok pong"
    assert robot.execute("nada", "usb").startswith("err UNKNOWN_CMD")
    assert robot.execute("movej a b c", "usb") == "err BAD_ARG"


def test_motion_needs_enable_and_home(robot):
    assert robot.execute("movej 0 50 30", "usb") == "err DISABLED"
    assert robot.execute("en", "usb") == "ok"
    assert robot.execute("movej 0 50 30", "usb") == "err NOT_HOMED"
    assert robot.execute("movel 300 0 100", "usb") == "err NOT_HOMED"


def test_home_all_sequence(robot):
    homed_robot(robot)
    ev = [e.split(" ", 1)[1] for e in robot.log]       # "<ms> evt <fuente> <nombre> ..."
    order = [e.split()[1] for e in ev if "home_done" in e]
    assert order == ["j1", "j3", "j2"]   # J1, J3, postura segura y Z al final
    assert any("homeall_done" in e for e in ev)
    q = robot.q()
    assert q[0] == pytest.approx(robot.gcfg["homesafe"], abs=1.0)
    assert q[2] == pytest.approx(robot.gcfg["homesafe3"], abs=1.0)


def test_movej_reaches_target(robot):
    homed_robot(robot)
    assert robot.execute("movej 175 60 40", "usb").startswith("ok t=")
    assert run_until(robot, lambda: robot.state == "READY" and not robot.busy(), 60)
    assert robot.q() == pytest.approx([175, 60, 40], abs=0.6)


def test_movel_straight_line(robot):
    homed_robot(robot)
    robot.execute("movej 175 100 60", "usb")
    run_until(robot, lambda: not robot.busy(), 60)
    p0 = kn.fk(robot.geo, *robot.qref())[:3]   # movel parte de la referencia, no de la posición medida
    p1 = (p0[0] - 40, p0[1] + 30, p0[2] + 10)
    assert robot.execute(f"movel {p1[0]:.2f} {p1[1]:.2f} {p1[2]:.2f}", "usb").startswith("ok")
    dev = 0.0
    while robot.busy():
        robot.tick()
        p = kn.fk(robot.geo, *robot.qref())[:3]
        # distancia de la referencia a la recta p0-p1
        a, b, c = map(np.array, (p0, p1, p))
        u = (b - a) / np.linalg.norm(b - a)
        dev = max(dev, float(np.linalg.norm((c - a) - np.dot(c - a, u) * u)))
    assert dev < 0.5
    assert kn.fk(robot.geo, *robot.q())[:3] == pytest.approx(p1, abs=1.5)


@pytest.mark.parametrize("cmd,err", [
    ("movej 0 500 0", "OUT_OF_RANGE"),
    ("movej 120 50 0", "OUT_OF_RANGE"),
    ("movel -1000 0 100", "UNREACHABLE"),
    ("speed 0", "BAD_ARG"),
])
def test_rejections(robot, cmd, err):
    homed_robot(robot)
    assert robot.execute(cmd, "usb").startswith(f"err {err}")


def test_keepout_rejected(robot):
    homed_robot(robot)
    g = robot.geo
    # Con J1 en la ventana de la tapa (D17) solo se llega a la huella de la base por la franja y ≈ ±176
    st, q = kn.ik(g, -126, -175, 80)   # sobre la base (x > keep_xmin), dentro de los límites articulares
    assert st == kn.OK
    robot.execute(f"movej {q[0]:.3f} {q[1]:.3f} {q[2]:.3f}", "usb")
    run_until(robot, lambda: not robot.busy(), 60)
    assert robot.execute(f"movel -126 -175 {g.keep_z - 20:.1f}", "usb") == "err KEEP_OUT"
    assert robot.execute(f"movel -126 -175 {g.keep_z + 10:.1f}", "usb").startswith("ok")


def test_estop_and_clear(robot):
    homed_robot(robot)
    robot.execute("movej 185 80 50", "usb")
    robot.tick()
    assert robot.execute("estop", "bt") == "ok"   # cualquier canal puede parar
    robot.tick()
    assert robot.state == "ESTOP"
    assert robot.execute("en", "usb") == "err ESTOP"
    assert robot.execute("movej 0 50 30", "usb") == "err ESTOP"
    assert robot.execute("clear", "usb") == "ok"
    assert robot.state != "ESTOP"


def test_single_controller(robot):
    assert robot.execute("en", "usb") == "ok"
    assert robot.execute("en", "bt").startswith("err NOT_CONTROLLER")
    assert robot.execute("status", "bt").startswith("# ")   # lectura libre
    assert robot.execute("release", "usb") == "ok"
    assert robot.execute("en", "bt") == "ok"


def test_controller_released_after_idle(robot):
    robot.execute("en", "usb")
    run_until(robot, lambda: robot.owner is None, 10)
    assert robot.owner is None


def test_stop_decelerates(robot):
    homed_robot(robot)
    robot.execute("movej 158 200 -80", "usb")
    run_until(robot, lambda: False, 1.0)
    robot.execute("stop", "usb")
    assert run_until(robot, lambda: not robot.busy(), 10)
    assert robot.q()[0] > 158 + 5   # no llegó al objetivo


def test_jog_timeout(robot):
    robot.execute("en", "usb")
    assert robot.execute("jog j1 0.5", "usb") == "ok"
    run_until(robot, lambda: not robot.busy(), 5)
    assert any("jog_timeout" in e for e in robot.log)


def test_points_and_program(robot):
    homed_robot(robot)
    assert robot.execute("p put t1 170 80 40", "usb") == "ok"
    assert robot.execute("p put mal-nombre 0 0 0", "usb").startswith("err BAD_ARG")
    assert robot.execute("p go nada", "usb").startswith("err NOT_FOUND")
    robot.programs["t"] = "loop 2\np go t1\nwait 100\np go park\nendloop\n"
    assert robot.execute("prog run t", "usb") == "ok"
    assert run_until(robot, lambda: robot.prog is None, 120)
    assert any("prog done" in e for e in robot.log)
    assert robot.q() == pytest.approx([175, 100, -30], abs=0.8)   # park


def test_program_error_stops(robot):
    homed_robot(robot)
    robot.programs["e"] = "movej 0 900 0\n"
    robot.execute("prog run e", "usb")
    run_until(robot, lambda: robot.prog is None, 10)
    assert any("prog error line=1 err=OUT_OF_RANGE" in e for e in robot.log)


def test_manual_commands_blocked_during_program(robot):
    homed_robot(robot)
    robot.programs["w"] = "wait 5000\n"
    robot.execute("prog run w", "usb")
    robot.tick()
    assert robot.execute("movej 0 50 30", "usb").startswith("err BUSY")
    assert robot.execute("stop", "usb") == "ok"
    assert robot.prog is None


def test_grip_limits(robot):
    robot.execute("gripcfg 10 120", "usb")
    assert robot.execute("grip 170", "usb") == "ok deg=120.0 us=1833"
    assert robot.execute("grip open", "usb").startswith("ok deg=90.0")


def test_set_get_params(robot):
    assert robot.execute("set j2 kp 0.5", "usb") == "ok kp=0.5"
    assert robot.execute("set j2 kp -1", "usb").startswith("err OUT_OF_RANGE")
    assert robot.execute("set j2 nada 1", "usb").startswith("err BAD_ARG")
    assert "set j2 kp 0.5" in robot.execute("params", "usb")


def test_telemetry_format(robot):
    from robotctl import protocol as P
    t = P.parse_telemetry(robot.telemetry())
    assert t is not None and t["state"] == "DISABLED"
