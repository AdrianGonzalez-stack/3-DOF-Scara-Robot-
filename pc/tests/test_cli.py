"""Órdenes de robotctl contra el simulador (nunca contra un puerto real)."""

from robotctl import cli


def run(sim, capsys, *args):
    rc = cli.main(["--port", sim.url, *args])
    return rc, capsys.readouterr().out


def test_send(sim, capsys):
    rc, out = run(sim, capsys, "send", "ping", "pos")
    assert rc == 0 and "ok pong" in out and "j1=" in out


def test_send_error_rc(sim, capsys):
    rc, out = run(sim, capsys, "send", "no_existe")
    assert rc == 1 and "err UNKNOWN_CMD" in out


def test_latency(sim, capsys):
    rc, out = run(sim, capsys, "latency", "--n", "5")
    assert rc == 0 and "p95" in out


def test_params_pull_push(sim, capsys, tmp_path):
    f = tmp_path / "params.txt"
    rc, out = run(sim, capsys, "params", "pull", "--file", str(f))
    lines = f.read_text(encoding="utf-8").splitlines()
    assert rc == 0 and any(l.startswith("set j1 kp ") for l in lines)
    rc, out = run(sim, capsys, "params", "push", "--file", str(f))
    assert rc == 0 and f"{len(lines)} parámetros enviados" in out


def test_points_push_pull(sim, capsys, tmp_path):
    src = tmp_path / "in.csv"
    src.write_text("q1,1,20,3,\nq2,4,25,6,45\n", encoding="utf-8")
    rc, out = run(sim, capsys, "points", "push", "--file", str(src))
    assert rc == 0 and "2 puntos enviados" in out
    dst = tmp_path / "out.csv"
    rc, out = run(sim, capsys, "points", "pull", "--file", str(dst))
    text = dst.read_text(encoding="utf-8")
    assert rc == 0 and "q1," in text and "q2," in text


def test_prog_put(sim, capsys, tmp_path):
    f = tmp_path / "tcli.rbt"
    f.write_text("ping\nwait 10\n", encoding="utf-8")
    rc, out = run(sim, capsys, "prog", "put", str(f))
    assert rc == 0 and "bytes" in out
