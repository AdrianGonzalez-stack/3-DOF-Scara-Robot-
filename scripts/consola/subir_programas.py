r"""Guarda en el robot los puntos enseñados y los programas, para que salgan en la consola (pestañas Puntos y Programas).

    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\subir_programas.py COM12

No mueve el robot: solo escribe en su memoria (`p put`, `prog put`). Cerrar antes la consola (ocupa el puerto).
Los programas repiten lo que hacen scripts\consola\apilar.py y movel_demo.py, pero ejecutados por el propio robot.
"""
import sys
import time

import serial

POINTS = {
    "cogida1": (186.39, 25, 67.53),
    "cogida2": (178.40, 25, 58.84),
    "cogida3": (177.70, 25, 38.03),
    "pila": (175.69, 25, -85.52),
    "reposo": (180, 125, 0),
}


def cubo(j1, j3, zrel):
    """Coge un cubo en (j1, j3) y lo deja en la pila a la altura zrel (misma secuencia que apilar.py)."""
    return [
        "speed 100",
        f"movej {j1:g} 48 {j3:g}",      # encima de la cogida, tres ejes a la vez
        "move j2 31",
        "speed 50",
        "move j2 25",                   # aproximación final
        "grip close",
        "wait 600",
        "speed 100",
        "move j2 33",                   # despegue vertical
        f"movej 175.69 {zrel + 12:g} -85.52",
        "speed 50",
        f"move j2 {zrel:g}",            # posar
        "grip 70", "wait 200", "grip 80", "wait 200", "grip open", "wait 500",   # abrir despacio
        "speed 100",
        f"move j2 {zrel + 26:g}",       # sacar los dedos
    ]


PROGRAMS = {
    "apilar": ["grip open", "wait 500"] + cubo(177.70, 38.03, 25) + cubo(178.40, 58.84, 50) + cubo(186.39, 67.53, 75)
              + ["movej 180 101 0"],
    "recta": ["speed 100", "grip open", "movej 165.06 101 6", "wait 500",
              "movel -222.1 -248.7 60.403", "wait 500", "movel -376 80.3 60.403", "wait 500",
              "movej 199.5 101 60.05", "wait 500", "movej 165.06 101 6", "wait 500", "movej 180 101 0"],
    "pinza": ["grip close", "wait 800", "grip open", "wait 800", "grip close", "wait 800", "grip open", "wait 800",
              "grip close", "wait 800", "grip open"],
}

s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = sys.argv[1], 115200, 0.05, False, False
s.open()
time.sleep(0.3)
s.reset_input_buffer()


def cmd(c, wait=1.5, show=True):
    s.write((c + "\n").encode("utf-8"))
    end = time.time() + wait
    buf = b""
    got = []
    while time.time() < end:
        buf += s.read(4096)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", "replace").strip()
            if line and not line.startswith("D,"):
                got.append(line)
        if any(g.startswith("ok") or g.startswith("err") for g in got):
            break
    if show:
        print(">>>", c, "|", " · ".join(got))
    return got


bad = 0
cmd("stream off")
for name, q in POINTS.items():
    r = cmd(f"p put {name} {q[0]:g} {q[1]:g} {q[2]:g}")
    bad += not any(g.startswith("ok") for g in r)
for name, text in PROGRAMS.items():
    size = sum(len(x) + 1 for x in text)
    r = cmd(f"prog put {name}")
    if not any("ready" in g for g in r):
        bad += 1
        continue
    for ln in text:
        s.write((ln + "\n").encode("utf-8"))
        time.sleep(0.03)
    r = cmd(".", 3.0)
    print(f"    {name}: {len(text)} líneas, {size} bytes")
    bad += not any(g.startswith("ok") for g in r)
cmd("p list")
cmd("prog list")
s.close()
sys.exit(1 if bad else 0)
