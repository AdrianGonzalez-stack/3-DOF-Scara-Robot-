r"""Demostración de movimiento lineal (movel), como extra: un triángulo sobre la zona de las cogidas.

    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\movel_demo.py COM12 [--z 101] [--speed 100] [--vueltas 1]

- Va (articular) al primer vértice, encima de la cogida 3, y recorre el triángulo dos veces:
  1) con `movel`: la punta de la pinza va en línea recta entre vértices (los tres ejes se coordinan);
  2) con `movej`: mismos vértices, pero cada articulación va por su cuenta y la punta traza arcos.
- Con --recta, en vez del triángulo hace la recta más larga posible (363 mm, de (-376, 80) a (-222, -249)), ida y vuelta.
- No cambia Z (se queda a la altura --z de la articulación, por defecto 101 mm): la pinza pasa por encima de los soportes.
- Guarda el registro y una gráfica XY de los dos recorridos en datos/raw/<fecha>_pruebas/movel_demo_<hora>.{log,png}.
- Ante `err`, fallo o calado manda `stop` y termina.

Vértices (x, y en mm, en el sistema de la base): cogida 3 (-350, -100), cogida 1 (-250, -200) y (-345, -160).
El lado cogida 3 -> cogida 1 pasa justo por encima de la cogida 2 (-300, -150).
"""
import datetime
import os
import sys
import time

import serial

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
args = sys.argv[1:]


def opt(name, default):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


ZJ = float(opt("--z", "101"))
SPEED = int(opt("--speed", "100"))
LAPS = int(opt("--vueltas", "1"))
RECTA = "--recta" in args
if RECTA:
    args.remove("--recta")
PORT = args[0]
Z0 = -40.597                       # z del TCP con d2 = 0 (geom z0)
ZT = ZJ + Z0                       # z cartesiana del TCP
# vértices: (x, y) y la postura articular equivalente (J1, J3) con el codo +
VERT = [((-350.0, -100.0), (177.70, 38.03)),
        ((-250.0, -200.0), (186.39, 67.53)),
        ((-345.0, -160.0), (196.28, 17.91))]

if RECTA:
    # la recta más larga que cabe con el codo + dentro de los límites (363 mm): ida y vuelta
    VERT = [((-376.0, 80.3), (165.06, 6.00)),
            ((-222.1, -248.7), (199.50, 60.05))]

stamp = f"{datetime.datetime.now():%H%M}"
base = os.path.join(ROOT, "datos", "raw", f"{datetime.date.today().isoformat()}_pruebas", f"movel_demo_{stamp}")
os.makedirs(os.path.dirname(base), exist_ok=True)
log = open(base + ".log", "w", encoding="utf-8", buffering=1)
s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = PORT, 115200, 0.05, False, False
s.open()
time.sleep(0.3)
s.reset_input_buffer()
buf = b""
label = None
track = {"movel": [], "movej": []}       # (x, y) de la punta en cada recorrido


class Abort(Exception):
    pass


def out(kind, text, show=True):
    line = f"{datetime.datetime.now():%H:%M:%S.%f}"[:-3] + f" {kind} {text}"
    log.write(line + "\n")
    if show:
        print(line, flush=True)


def lines(sec):
    global buf
    res = []
    end = time.time() + sec
    while time.time() < end:
        buf += s.read(4096)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                continue
            if line.startswith("D,"):
                out("<<<", line, show=False)
                if label:
                    p = line.split(",")
                    try:
                        track[label].append((float(p[11]), float(p[12])))
                    except (ValueError, IndexError):
                        pass
                continue
            out("<<<", line)
            low = line.lower()
            if low.startswith("err") or (low.startswith("evt") and any(k in low for k in ("fault", "stall", "fail", "estop", "follow"))):
                raise Abort(line)
            res.append(line)
        if res:
            return res
    return res


def cmd(c, wait=1.0):
    s.write((c + "\n").encode("utf-8"))
    out(">>>", c)
    end = time.time() + wait
    got = []
    while time.time() < end:
        got += lines(0.1)
        if any(g.startswith("ok") for g in got):
            break
    return got


def motion(c, timeout=60.0):
    s.write((c + "\n").encode("utf-8"))
    out(">>>", c)
    end = time.time() + 2.0
    moving = got_ok = False
    while time.time() < end and not moving:
        for g in lines(0.05):
            got_ok = got_ok or g.startswith("ok")
            moving = moving or "state MOVING" in g
    if not moving:
        if got_ok:
            return
        raise Abort(f"sin respuesta a '{c}'")
    end = time.time() + timeout
    while time.time() < end:
        for g in lines(0.05):
            if "state READY" in g:
                return
    raise Abort(f"tiempo agotado en '{c}'")


def plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5.2, 4.6))
    vx = [v[0][0] for v in VERT] + [VERT[0][0][0]]
    vy = [v[0][1] for v in VERT] + [VERT[0][0][1]]
    ax.plot(vx, vy, ":", color="#1a1a1a", lw=0.9, label="recta ideal entre vértices")
    for name, col in (("movel", "#257de0"), ("movej", "#f47230")):
        if track[name]:
            ax.plot([p[0] for p in track[name]], [p[1] for p in track[name]], "-", color=col, lw=1.6,
                    label=f"{name} (punta medida)")
    ax.plot(vx[:-1], vy[:-1], "o", color="#1a1a1a", ms=4)
    ax.set(xlabel="x [mm]", ylabel="y [mm]", title=("Recta de 363 mm" if RECTA else "Triángulo") + " con movel y con movej (punta de la pinza)")
    ax.set_aspect("equal")
    ax.grid(color="#e3e3e3")
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0), fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(base + ".png", dpi=130)
    print("gráfica:", base + ".png")


code = 0
try:
    cmd("stream off")
    st = cmd("status", 1.5)
    if not any("homed=1,1,1" in g for g in st):
        raise Abort("robot sin referenciar: hacer antes home all")
    cmd("en")
    cmd(f"speed {SPEED}")
    (x0, y0), (a1, a3) = VERT[0]
    motion(f"movej {a1:g} {ZJ:g} {a3:g}")
    lines(0.5)
    cmd("stream 20")
    order = VERT[1:] + VERT[:1]
    out("###", "recorrido 1: movel (rectas)")
    label = "movel"
    for _ in range(LAPS):
        for (x, y), _j in order:
            motion(f"movel {x:g} {y:g} {ZT:.3f}")
            lines(0.4)
    label = None
    lines(0.8)
    out("###", "recorrido 2: movej (mismos vértices, arcos)")
    label = "movej"
    for _ in range(LAPS):
        for _xy, (b1, b3) in order:
            motion(f"movej {b1:g} {ZJ:g} {b3:g}")
            lines(0.4)
    label = None
    cmd("stream off")
    motion(f"movej 180 {ZJ:g} 0")
    cmd("status", 1.5)
except Abort as e:
    code = 1
    print(f"\n*** ABORTADO: {e}")
    log.write(f"# ABORTADO: {e}\n")
    s.write(b"stop\n")
    time.sleep(0.5)
    s.write(b"stream off\n")
except KeyboardInterrupt:
    code = 1
    s.write(b"stop\nstream off\n")
finally:
    time.sleep(0.3)
    s.close()
    log.close()
    try:
        plot()
    except Exception as e:      # la gráfica no debe tapar el resultado de la prueba
        print("sin gráfica:", e)
sys.exit(code)
