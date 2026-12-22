"""Puntos (CSV) y programas .rbt: formato y validación local."""

import pytest

from tests.helpers import ROOT
from robotctl import points as pts
from robotctl import programs as progs


def test_valid_names():
    assert pts.valid_name("c1") and pts.valid_name("A_b_9") and pts.valid_name("x" * 15)
    for bad in ("", "x" * 16, "a-b", "a b", "ñ"):
        assert not pts.valid_name(bad)


def test_csv_roundtrip():
    p = [pts.Point("c1", 40, 20, 60), pts.Point("pila", -60.123, 20.5, 40, grip=30.0)]
    back = pts.parse_csv(pts.to_csv(p))
    assert [(q.name, q.q(), q.grip) for q in back] == [("c1", (40, 20, 60), None), ("pila", (-60.123, 20.5, 40), 30.0)]


def test_repo_points_file_parses():
    p = pts.load(ROOT / "firmware" / "data" / "points.csv")
    assert {"c1", "c2", "c3", "pila", "park"} <= {q.name for q in p}


@pytest.mark.parametrize("text", ["c1,1,2\n", "mal-nombre,1,2,3\n"])
def test_csv_errors(text):
    with pytest.raises(ValueError):
        pts.parse_csv(text)


def test_put_command():
    assert pts.Point("a", 1, 2, 3).put_command() == "p put a 1.000 2.000 3.000"
    assert pts.Point("a", 1, 2, 3, 45).put_command() == "p put a 1.000 2.000 3.000 45.0"


def test_save_load(tmp_path):
    f = tmp_path / "sub" / "p.csv"
    pts.save([pts.Point("z", 0, 0, 0)], f)
    assert pts.load(f)[0].name == "z"


@pytest.mark.parametrize("name", ["demo_stack", "home_and_park"])
def test_repo_programs_valid(name):
    text = (ROOT / "firmware" / "data" / "programs" / f"{name}.rbt").read_text(encoding="utf-8")
    assert progs.check_syntax(text) == []


@pytest.mark.parametrize("text,fragment", [
    ("loop 3\nmovej 0 0 0\n", "loop sin endloop"),
    ("endloop\n", "endloop sin loop"),
    ("loop 0\nendloop\n", "loop N"),
    ("loop x\nendloop\n", "loop N"),
    ("wait\n", "wait <ms>"),
    ("wait 1.5\n", "wait <ms>"),
    ("call\n", "call <programa>"),
    ("loop 1\n" * 5 + "endloop\n" * 5, "anidados"),
    ("movej " + "1 " * 80 + "\n", "120 caracteres"),
    ("// c\n" * 700, "bytes"),
])
def test_syntax_errors(text, fragment):
    errs = progs.check_syntax(text)
    assert any(fragment in e for e in errs), errs


def test_comments_ignored():
    assert progs.check_syntax("// a\n; b\n# c\n#\n\nping\n") == []


class _FakeLink:
    def __init__(self):
        self.sent = []

    def request(self, cmd, timeout=None, check=True):
        self.sent.append(("req", cmd))
        return type("R", (), {"data": {"bytes": 3}, "info": ["a,1.000,2.000,3.000,"]})()

    def send_raw(self, line):
        self.sent.append(("raw", line))


def test_put_sends_body_and_dot():
    lk = _FakeLink()
    assert progs.put(lk, "p1", "ping\nwait 10\n") == {"bytes": 3}
    assert lk.sent == [("req", "prog put p1"), ("raw", "ping"), ("raw", "wait 10"), ("req", ".")]


def test_put_rejects_before_sending():
    lk = _FakeLink()
    with pytest.raises(ValueError):
        progs.put(lk, "mal nombre", "ping")
    with pytest.raises(ValueError):
        progs.put(lk, "p", "loop 2\n")
    assert lk.sent == []


def test_points_pull_push():
    lk = _FakeLink()
    assert [p.name for p in pts.pull(lk)] == ["a"]
    assert pts.push(lk, [pts.Point("b", 1, 2, 3)]) == 1
    assert lk.sent[-1] == ("req", "p put b 1.000 2.000 3.000")
