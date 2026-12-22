"""Análisis de líneas del protocolo (robotctl.protocol)."""

import pytest

from robotctl import protocol as P


def test_ok_with_id_and_kv():
    r = P.parse_response("#12 ok j1=10.500 j2=-3 state=READY name=\"a b\"")
    assert r.id == 12 and r.ok
    assert r.data == {"j1": 10.5, "j2": -3.0, "state": "READY", "name": "a b"}


def test_ok_without_id():
    r = P.parse_response("ok pong")
    assert r.id is None and r.ok and r.text == "pong" and r.data == {}


def test_err_code_and_text():
    r = P.parse_response("#3 err OUT_OF_RANGE j2 fuera de [12, 241.6]")
    assert not r.ok and r.code == "OUT_OF_RANGE" and r.text == "j2 fuera de [12, 241.6]"
    with pytest.raises(P.RobotError) as e:
        r.raise_for_error("movej 0 0 0")
    assert e.value.code == "OUT_OF_RANGE" and e.value.command == "movej 0 0 0"


@pytest.mark.parametrize("line", ["", "okay", "# info", "evt robot state READY", "D,1,2", "error X"])
def test_not_a_response(line):
    assert P.parse_response(line) is None


def test_event():
    ev = P.parse_event("evt j1 home_done off=-90.000 shift=0.0000")
    assert ev.source == "j1" and ev.name == "home_done"
    assert ev.kv == {"off": -90.0, "shift": 0.0}
    assert P.parse_event("evt robot") is None
    assert P.parse_event("ok") is None


def test_telemetry():
    line = "D,1500,1.000,2.000,3.000,1.1,2.1,3.1,0.1,-0.2,0.0,384.98,0.00,-40.60,READY"
    t = P.parse_telemetry(line)
    assert t["t_ms"] == 1500 and t["q3"] == 3.0 and t["u2"] == -0.2 and t["state"] == "READY"
    assert P.parse_telemetry("D,1,2,3") is None
    assert P.parse_telemetry("ok") is None


@pytest.mark.parametrize("line,kind", [
    ("D,1,2", "telemetry"), ("evt prog done 3 0", "event"), ("# hola", "info"), ("#", "info"),
    ("#4 ok", "response"), ("err BAD_ARG", "response"), ("basura", "other"),
])
def test_classify(line, kind):
    assert P.classify(line) == kind


def test_error_codes_are_documented():
    # Todos los códigos tienen descripción y son identificadores en mayúsculas
    for code, text in P.ERROR_CODES.items():
        assert code.isupper() and text
