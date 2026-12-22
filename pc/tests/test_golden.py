"""Transcripción golden (pc/tests/data/golden_transcript.txt) contra cada simulador disponible."""

import re

import pytest

from tests.helpers import DATA


def load():
    steps = []
    for n, line in enumerate((DATA / "golden_transcript.txt").read_text(encoding="utf-8").splitlines(), 1):
        if line[:2] in ("> ", "< ", "! ", "= "):
            steps.append((n, line[0], line[2:].strip()))
    return steps


def test_golden_transcript(link):
    cmd = None
    for n, kind, arg in load():
        if kind == ">":
            cmd = arg
            if arg.startswith(("movej", "p go", "home")):
                link.drain_events()
            resp = link.request(arg, timeout=10, check=False)
        elif kind == "<":
            body = resp.raw.split(" ", 1)[1] if resp.raw.startswith("#") else resp.raw
            assert re.fullmatch(arg, body.strip()), f"línea {n}: '{cmd}' -> '{body}' no casa con '{arg}'"
        elif kind == "!":
            link.wait_event(arg, timeout=60)
        elif kind == "=":
            *q, tol = map(float, arg.split())
            link.wait_idle(timeout=30)
            p = link.request("pos").data
            assert (p["j1"], p["j2"], p["j3"]) == pytest.approx(q, abs=tol), f"línea {n}"
