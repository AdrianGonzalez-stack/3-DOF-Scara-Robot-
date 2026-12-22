"""Prueba de humo de la consola de enseñanza contra el simulador Python (se salta si no hay pantalla)."""

import time

import pytest

from sim import sil

tk = pytest.importorskip("tkinter")


@pytest.fixture(scope="module")
def app():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("sin pantalla para Tk")
    root.withdraw()
    from gui.teach_pendant import TeachPendant
    # Tiempo real: el jog se reenvía cada 100 ms reales y el hombre muerto es de 300 ms simulados
    with sil.SimProcess("fake", realtime=True) as s:
        a = TeachPendant(root, s.url)
        a.connect()
        yield a
        a.disconnect()
    root.destroy()


def pump(app, until, seconds=10.0):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        if until():
            return True
        time.sleep(0.02)
    return False


def test_connect_and_telemetry(app):
    assert pump(app, lambda: app.pos["j1"].get() != "—")
    assert app.state.get() in ("DISABLED", "ENABLED", "READY")


def test_points_listed(app):
    assert pump(app, lambda: "park" in app.tv.get_children())


def test_programs_listed(app):
    assert pump(app, lambda: "demo_stack" in app.lb.get(0, "end"))


def test_jog_and_release(app):
    app.cmd("en")
    pump(app, lambda: app.state.get() != "DISABLED")
    j1 = float(app.pos["j1"].get())
    app.jog_start("j1", +1)
    pump(app, lambda: False, 1.0)
    assert app.state.get() == "MANUAL"
    app.jog_end()
    assert pump(app, lambda: app.state.get() != "MANUAL", 5.0)
    assert float(app.pos["j1"].get()) > j1 + 1.0


def test_panel_un_eje(app):
    """Panel de articulaciones: bloqueado sin referenciar; tras el homing, un paso mueve solo ese eje."""
    assert pump(app, lambda: app.homed is not None)
    assert not app.rows["j1"].enabled
    app.cmd("home all")
    assert pump(app, lambda: bool(app.homed) and all(app.homed) and app.state.get() == "READY", 120)
    assert app.rows["j1"].enabled
    q1, q3 = float(app.pos["j1"].get()), float(app.pos["j3"].get())
    d = 2.0 if q1 + 2.0 <= app.rows["j1"].hi else -2.0
    app.axis_step("j1", d)
    assert pump(app, lambda: abs(float(app.pos["j1"].get()) - (q1 + d)) < 0.3, 30)
    assert abs(float(app.pos["j3"].get()) - q3) < 0.3
    app.axis_goto("j1", app.rows["j1"].hi + 50)   # fuera de límites: no se envía
    assert "fuera de límites" in app.aviso.get()


def test_estop(app):
    app.estop()
    assert pump(app, lambda: app.state.get() == "ESTOP")
    app.cmd("clear")
    assert pump(app, lambda: app.state.get() != "ESTOP")
