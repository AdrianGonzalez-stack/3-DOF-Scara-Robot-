"""Protocolo de la consola del robot (ver docs/PROTOCOLO.md).

Líneas ASCII terminadas en '\\n':
  petición:   [#id ]comando args...
  respuesta:  [#id ]ok [k=v ...]   |   [#id ]err CODIGO texto
  información: "# ..."  ·  eventos: "evt <fuente> <nombre> [args]"  ·  telemetría: "D,..."
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

ERROR_CODES = {
    "DISABLED": "robot o eje deshabilitado",
    "FAULT": "fallo activo (usar clear)",
    "BUSY": "movimiento/homing/programa en curso",
    "NOT_HOMED": "falta el homing",
    "OUT_OF_RANGE": "fuera de límites",
    "UNREACHABLE": "punto fuera del espacio de trabajo",
    "SINGULAR": "singularidad (θ3 ≈ 0° o ±180°)",
    "BAD_ARG": "argumento inválido",
    "UNKNOWN_CMD": "comando desconocido",
    "NOT_CONTROLLER": "otro canal tiene el control",
    "NOT_FOUND": "punto o programa inexistente",
    "FS_ERROR": "error del sistema de ficheros",
    "ESTOP": "parada de emergencia activa (usar clear)",
    "TOO_LONG": "línea demasiado larga",
    "NOT_CALIBRATED": "eje sin calibrar",
    "KEEP_OUT": "el TCP entraría en la zona prohibida sobre la base",
    "FULL": "sin espacio",
    "SYNTAX": "error de sintaxis en un programa",
    "LIMIT": "final de carrera pulsado en ese sentido",
}

# Primera línea del banner que imprime el firmware al arrancar (Esp32App), el SIL y el simulador Python al
# conectar, y las apps de prueba (TestKit)
BANNER_PREFIXES = ("# Robot SCARA", "# Prueba de hardware")

TELEMETRY_COLS =["t_ms", "q1", "q2", "q3", "r1", "r2", "r3", "u1", "u2", "u3", "x", "y", "z", "state"]
MAX_LINE = 120

_RESP = re.compile(r"^(?:#(?P<id>\d+)\s+)?(?P<kind>ok|err)(?:\s+(?P<rest>.*))?$")
_KV = re.compile(r'(\w+)=("[^"]*"|\S+)')


class RobotError(Exception):
    """Respuesta 'err' del robot."""

    def __init__(self, code: str, text: str = "", command: str = ""):
        super().__init__(f"{code}: {text} ({command})" if command else f"{code}: {text}")
        self.code = code
        self.text = text
        self.command = command


@dataclass
class Response:
    id: int | None
    ok: bool
    code: str = ""
    text: str = ""
    data: dict = field(default_factory=dict)
    info: list = field(default_factory=list)   # líneas "# ..." recibidas antes de la respuesta
    raw: str = ""

    def raise_for_error(self, command: str = "") -> "Response":
        if not self.ok:
            raise RobotError(self.code, self.text, command)
        return self


@dataclass
class Event:
    source: str
    name: str
    args: list
    kv: dict
    raw: str


def parse_kv(text: str) -> dict:
    out = {}
    for k, v in _KV.findall(text or ""):
        v = v.strip('"')
        try:
            out[k] = float(v) if re.fullmatch(r"[-+]?\d+(\.\d*)?([eE][-+]?\d+)?", v) else v
        except ValueError:
            out[k] = v
    return out


def parse_response(line: str) -> Response | None:
    m = _RESP.match(line.strip())
    if not m:
        return None
    rid = int(m.group("id")) if m.group("id") else None
    rest = m.group("rest") or ""
    if m.group("kind") == "ok":
        return Response(rid, True, text=rest, data=parse_kv(rest), raw=line)
    code, _, text = rest.partition(" ")
    return Response(rid, False, code=code, text=text, raw=line)


def parse_event(line: str) -> Event | None:
    if not line.startswith("evt "):
        return None
    parts = line.split()
    if len(parts) < 3:
        return None
    return Event(parts[1], parts[2], parts[3:], parse_kv(" ".join(parts[3:])), line)


def parse_telemetry(line: str) -> dict | None:
    if not line.startswith("D,"):
        return None
    f = line.strip().split(",")[1:]
    if len(f) < len(TELEMETRY_COLS):
        return None
    out = {}
    for k, v in zip(TELEMETRY_COLS, f):
        out[k] = v if k == "state" else float(v)
    return out


def classify(line: str) -> str:
    """'response' | 'event' | 'telemetry' | 'info' | 'other'."""
    s = line.strip()
    if s.startswith("D,"):
        return "telemetry"
    if s.startswith("evt "):
        return "event"
    if s.startswith("# ") or s == "#":
        return "info"
    if _RESP.match(s):
        return "response"
    return "other"


def is_banner(line: str) -> bool:
    return line.strip().startswith(BANNER_PREFIXES)


def is_banner_end(line: str) -> bool:
    """Última línea del banner: «... 'help' para ver los comandos.» (firmware y simuladores) o «# ====» (TestKit)."""
    s = line.strip()
    return "'help'" in s or s.startswith("# ====")
