"""RobotLink contra los simuladores por TCP (Python y, si está compilado, el SIL del firmware)."""

import threading

import pytest

from robotctl import points as pts
from robotctl import programs as progs
from robotctl import protocol as P
from robotctl.link import RobotLink


def test_ping_and_banner(link):
    assert link.request("ping").text == "pong"
    r = link.request("ver")
    assert "fw" in r.data


def test_error_raises(link):
    with pytest.raises(P.RobotError) as e:
        link.request("comando_que_no_existe")
    assert e.value.code == "UNKNOWN_CMD"
    assert not link.request("comando_que_no_existe", check=False).ok


def test_line_too_long_rejected_locally(link):
    with pytest.raises(ValueError):
        link.request("ping " + "x" * 200)


def test_concurrent_requests_are_matched_by_id(link):
    out, errs = [], []

    def worker():
        try:
            for _ in range(10):
                out.append(link.request("ping").text)
        except Exception as e:  # noqa: BLE001
            errs.append(e)

    th = [threading.Thread(target=worker) for _ in range(4)]
    for t in th:
        t.start()
    for t in th:
        t.join()
    assert not errs and out == ["pong"] * 40


def test_info_lines_attached(link):
    r = link.request("status")
    assert r.data["state"] in ("DISABLED", "ENABLED", "READY")
    assert any(i.startswith("j1 ") for i in r.info)


def test_home_move_and_events(link):
    link.request("en")
    link.drain_events()
    link.request("home all")
    link.wait_event("homeall_done", timeout=60)
    link.drain_events()
    link.request("movej 180 60 40")
    link.wait_event("move_done", source="robot", timeout=30)
    pos = link.request("pos").data
    assert (pos["j1"], pos["j2"], pos["j3"]) == pytest.approx((180, 60, 40), abs=1.0)


def test_telemetry_stream(link):
    rows = []
    link.on_telemetry.append(rows.append)
    link.request("stream 20")
    link.wait_idle(timeout=5)
    import time
    time.sleep(0.5)
    link.request("stream off")
    assert rows and set(P.TELEMETRY_COLS) <= set(rows[-1])


def test_points_and_programs(link):
    link.request("en")
    st = link.request("status").data
    if st.get("homed") != "1,1,1":
        link.drain_events()
        link.request("home all")
        link.wait_event("homeall_done", timeout=60)
    pts.push(link, [pts.Point("tA", 170, 80, 40)])
    assert "tA" in {p.name for p in pts.pull(link)}
    progs.put(link, "tprog", "speed 100\np go tA\nwait 50\np go park\n")
    ev = progs.run(link, "tprog", timeout=60)
    assert ev.name == "done"


def test_second_channel_cannot_move(sim, link):
    link.request("en")
    with RobotLink(sim.url, timeout=5.0) as other:
        r = other.request("movej 0 50 30", check=False)
        assert not r.ok and r.code == "NOT_CONTROLLER"
        assert other.request("ping").ok   # lectura sí
        other.request("estop")            # la parada de emergencia la acepta cualquier canal
    assert link.request("status").data["state"] == "ESTOP"
    link.request("clear")
