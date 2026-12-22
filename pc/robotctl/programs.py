"""Programas .rbt: validación local, subida (prog put ... + '.') y ejecución."""

from __future__ import annotations

import re
from pathlib import Path

from .points import valid_name

MAX_TEXT = 3072


def check_syntax(text: str) -> list[str]:
    """Misma comprobación que ProgramRunner::checkSyntax (loops, wait, call)."""
    errs = []
    depth = 0
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(("//", ";", "# ")) or line == "#":
            continue
        if len(line) > 120:
            errs.append(f"línea {i}: más de 120 caracteres")
        parts = line.split()
        cmd = parts[0].lower()
        if cmd == "loop":
            if len(parts) != 2 or not parts[1].isdigit() or not (1 <= int(parts[1]) <= 10000):
                errs.append(f"línea {i}: loop N (1..10000)")
            depth += 1
            if depth > 4:
                errs.append(f"línea {i}: demasiados loops anidados")
        elif cmd == "endloop":
            depth -= 1
            if depth < 0:
                errs.append(f"línea {i}: endloop sin loop")
                depth = 0
        elif cmd == "wait":
            if len(parts) != 2 or not re.fullmatch(r"\d+", parts[1]):
                errs.append(f"línea {i}: wait <ms>")
        elif cmd == "call" and len(parts) != 2:
            errs.append(f"línea {i}: call <programa>")
    if depth != 0:
        errs.append("loop sin endloop")
    if len(text.encode()) >= MAX_TEXT:
        errs.append(f"programa de más de {MAX_TEXT} bytes")
    return errs


def put(link, name: str, text: str) -> dict:
    if not valid_name(name):
        raise ValueError("nombre: 1..15 caracteres [A-Za-z0-9_]")
    errs = check_syntax(text)
    if errs:
        raise ValueError("; ".join(errs))
    link.request(f"prog put {name}")
    for line in text.splitlines():
        link.send_raw(line)
    return link.request(".", timeout=10).data


def put_file(link, path: str | Path) -> dict:
    p = Path(path)
    return put(link, p.stem, p.read_text(encoding="utf-8"))


def run(link, name: str, wait: bool = True, timeout: float = 600.0):
    link.drain_events()
    link.request(f"prog run {name}")
    if wait:
        return link.wait_event("done", source="prog", timeout=timeout)
    return None
