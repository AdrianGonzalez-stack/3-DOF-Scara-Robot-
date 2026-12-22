"""Envía órdenes a la placa (apps de prueba t00..t11 o firmware) y lo registra todo.

Uso (desde la raíz del proyecto):
    pc\\.venv\\Scripts\\python.exe scripts\\consola\\send.py COM3 "p j1" "si" "@1.5"

- Cada orden se envía con \\n y espera 1 s a la respuesta.
- "@1.5" no envía nada: escucha 1,5 s más.
- Las líneas E, (listado en vivo de t02) se resumen en una.
- Todo queda en datos/raw/consola/sesion.log (lo muestra en directo scripts/consola/visor.ps1).
- Con --log <archivo> se guarda ADEMÁS en ese archivo (una prueba por archivo, p. ej.
  datos/raw/2026-11-15_J1/t08_j1_itae.log): es lo que lee pc/analysis/build_results.py (docs/RUNBOOK_MEDIDAS.md).
  Las líneas de datos (S,  H,  TRAMO,  E,) se guardan completas en ese archivo.
- Abre el puerto sin tocar DTR/RTS: no reinicia la placa.
"""
import datetime
import os
import sys
import time

import serial

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG = os.path.join(ROOT, "datos", "raw", "consola", "sesion.log")

args = sys.argv[1:]
extra_log = None
if "--log" in args:
    i = args.index("--log")
    extra_log = args[i + 1]
    del args[i:i + 2]
port = args[0]
cmds = args[1:]
os.makedirs(os.path.dirname(LOG), exist_ok=True)
log = open(LOG, "a", encoding="utf-8", buffering=1)
logs = [log]
if extra_log:
    extra_log = extra_log if os.path.isabs(extra_log) else os.path.join(ROOT, extra_log)
    os.makedirs(os.path.dirname(extra_log), exist_ok=True)
    logs.append(open(extra_log, "a", encoding="utf-8", buffering=1))


def out(kind, text, only_extra=False):
    line = f"{datetime.datetime.now():%H:%M:%S} {kind} {text}"
    for i, fh in enumerate(logs):
        if only_extra and i == 0:
            continue
        fh.write(line + "\n")
    if not only_extra:
        print(line)


s = serial.Serial()
s.port = port
s.baudrate = 115200
s.timeout = 0.05
s.dtr = False
s.rts = False
s.open()
time.sleep(0.3)
s.reset_input_buffer()
buf = b""


def listen(sec):
    global buf
    end = time.time() + sec
    n_e, last_e = 0, None
    while time.time() < end:
        buf += s.read(4096)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", "replace").rstrip("\r")
            if not line.strip():
                continue
            if line.startswith("E,"):
                n_e, last_e = n_e + 1, line
                if extra_log:
                    out("<<<", line, only_extra=True)   # el archivo de la prueba guarda todas las líneas E,
                continue
            out("<<<", line)
    if n_e:
        out("<<<", f"({n_e} líneas E, última: {last_e})")


for c in cmds:
    if c.startswith("@"):
        listen(float(c[1:]))
        continue
    s.write((c + "\n").encode("utf-8"))
    out(">>>", c)
    listen(1.0)
s.close()
