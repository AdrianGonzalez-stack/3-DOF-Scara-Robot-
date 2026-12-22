r"""Carga en el robot los puntos y el programa del MAPA v2 SIN tocar los de la v1 (respaldo).

    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\subir_programas_v2.py COM12            # mira y carga
    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\subir_programas_v2.py COM12 --mirar    # solo mira qué hay

No mueve el robot: solo escribe en su memoria (`p put`, `prog put`). Cerrar antes la consola (ocupa el puerto).
- v1 (subir_programas.py): puntos cogida1..3, pila, reposo · programa «apilar».
- v2 (este):               puntos v2_r1, v2_r2, v2_r3, v2_pila  · programas «apilar_v2» (cierre 64°, goma EVA)
                           y las variantes «apilar_v2_c62» / «apilar_v2_c66» (cierre 62° / 66°).
Nombres distintos: la v1 sigue en el robot y se lanza igual que antes (`prog run apilar`); la v2 con `prog run apilar_v2`.
Si falta la v1 en el robot, el script lo dice: se recarga con subir_programas.py.

Los programas v2 van a los PUNTOS GUARDADOS (`p go v2_r3 23`...), no a números: para corregir un punto basta con
llevar el robot al sitio (pinza a la altura de coger, Z 25) y, en la consola, Puntos → nombre v2_r3 → «Guardar aquí».
Por eso este script NO sobrescribe los puntos v2 que ya están en el robot (pueden estar corregidos): solo pone los que
faltan. `--puntos` fuerza volver a los NOMINALES de abajo (docs/mapa_mesa_v2, sin enseñar).
`--rbt <carpeta>` solo escribe los .rbt (para «Subir .rbt» desde la consola), sin abrir el puerto.
"""
import sys
import time

import serial

# (J1 [°], Z [mm], J3 [°]) — mapa v2, postura nominal
POINTS = {
    "v2_r1": (197.46, 25, 72.78),
    "v2_r2": (197.57, 25, 45.31),
    "v2_r3": (190.78, 25, 30.72),
    "v2_pila": (153.62, 25, -96.05),
}
PILE = POINTS["v2_pila"]

# Cierre de la pinza con la goma EVA (1–1,5 mm por mordaza), ESTIMADO el 15/12 sin medir: sin goma el contacto era 64°
# y el cierre 59°; la goma quita 2–3 mm de hueco (0,472 mm/°) → contacto ≈ 68–70° → cierre = contacto − 5…6 ≈ 64°.
# No usa «grip close» (59° de la flash, para la v1): con goma serían ~10° más allá del contacto y el servo forzaría.
# Se cargan tres variantes para elegir desde la consola (Programas): apilar_v2 (64°), apilar_v2_c62 y apilar_v2_c66.
CIERRES = {"apilar_v2": 64, "apilar_v2_c62": 62, "apilar_v2_c66": 66}


def cubo(punto, nivel, cierre):
    """Coge el cubo del punto guardado `punto` y lo deja en la pila, `nivel` cubos por encima del punto v2_pila.

    Usa los PUNTOS GUARDADOS EN LA PLACA (`p go <punto> <dz>` = movej al punto con Z + dz): si se corrige un punto
    desde la consola (Puntos → «Guardar aquí» con el mismo nombre), el programa lo usa sin volver a subirlo.
    Los puntos se guardan a la altura de coger/dejar (pinza en el cubo apoyado: Z 25 en los nominales).
    Con los puntos nominales hace exactamente lo mismo que la versión anterior (movej/move j2 con números)."""
    zp = nivel * 25                     # altura del cubo n en la pila sobre el punto v2_pila (arista 25 mm)
    return [
        "speed 100",
        f"p go {punto} 23",             # encima de la cogida, tres ejes a la vez (Z 48 con el punto a 25)
        f"p go {punto} 6",
        "speed 50",
        f"p go {punto} 0",              # aproximación final
        f"grip {cierre:g}",
        "wait 600",
        "speed 100",
        f"p go {punto} 8",              # despegue vertical
        f"p go v2_pila {zp + 12:g}",    # encima de la pila, tres ejes a la vez
        "speed 50",
        f"p go v2_pila {zp:g}",         # posar
        "grip 70", "wait 200", "grip 80", "wait 200", "grip open", "wait 500",   # abrir despacio
        "speed 100",
        f"p go v2_pila {zp + 26:g}",    # sacar los dedos
    ]


PROGRAMS = {
    # orden R3, R2, R1 (el del LEEME del mapa v2 y de apilar_v2.py --orden 3,2,1)
    nombre: ["grip open", "wait 500"] + cubo("v2_r3", 0, c) + cubo("v2_r2", 1, c) + cubo("v2_r1", 2, c)
            + ["movej 180 101 0"]
    for nombre, c in CIERRES.items()
}
V1_POINTS = ("cogida1", "cogida2", "cogida3", "pila", "reposo")
V1_PROG = "apilar"

MIRAR = "--mirar" in sys.argv
FORZAR_PUNTOS = "--puntos" in sys.argv
argv = sys.argv[1:]
if "--rbt" in argv:                     # solo escribe los .rbt, sin robot
    import os
    carpeta = argv[argv.index("--rbt") + 1]
    os.makedirs(carpeta, exist_ok=True)
    for name, text in PROGRAMS.items():
        with open(os.path.join(carpeta, name + ".rbt"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(text) + "\n")
        print(f"escrito {os.path.join(carpeta, name + '.rbt')} ({len(text)} líneas)")
    sys.exit(0)
args = [a for a in argv if not a.startswith("--")]

s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = args[0], 115200, 0.05, False, False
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


def names(lines):
    """Primer campo de cada línea «# nombre ...» (p list / prog list)."""
    out = set()
    for g in lines:
        if g.startswith("#"):
            w = g[1:].strip().replace(",", " ").split()
            if w:
                out.add(w[0].split("/")[-1].removesuffix(".rbt"))   # prog list da «apilar.rbt 812»
    return out


def estado():
    pts = names(cmd("p list", 2.0))
    prg = names(cmd("prog list", 2.0))
    print("\n--- Estado en el robot ---")
    print(f"v1: puntos {'OK' if all(p in pts for p in V1_POINTS) else 'FALTAN ' + str([p for p in V1_POINTS if p not in pts])}"
          f" · programa «{V1_PROG}» {'OK' if V1_PROG in prg else 'NO ESTÁ (cargar con subir_programas.py)'}")
    print(f"v2: puntos {'OK' if all(p in pts for p in POINTS) else 'FALTAN ' + str([p for p in POINTS if p not in pts])}"
          f" · programas " + ", ".join(f"«{n}» {'OK' if n in prg else 'NO ESTÁ'}" for n in PROGRAMS))
    return pts, prg


bad = 0
cmd("stream off")
pts_robot, _ = estado()
if not MIRAR:
    print("\n--- Cargando v2 (la v1 no se toca) ---")
    for name, q in POINTS.items():
        if name in pts_robot and not FORZAR_PUNTOS:
            print(f">>> {name} ya está en el robot: no se toca (puede estar corregido; --puntos para volver al nominal)")
            continue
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
    estado()
s.close()
sys.exit(1 if bad else 0)
