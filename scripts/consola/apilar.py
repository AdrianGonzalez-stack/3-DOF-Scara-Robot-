r"""Trayectoria completa de apilado: coge los cubos de las tres cogidas y los apila en la dejada.

    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\apilar.py COM12 [--plan] [--speed 100] [--fino 50] [--orden 3,2,1]

Puntos enseñados el 13/12/2026 (J1 [°], J3 [°]); la pinza coge con Z = 25 mm y el cubo mide 25 mm (CAD del utillaje).

Cómo se mueve (lo más rápido posible con los tres motores a la vez):
- Entre puntos, un solo `movej` de los tres ejes a la vez, al 100 %, directo al punto intermedio que hay justo encima
  del destino. No sube a una altura de paso común: Z es el eje lento (4 mm/s) y cada milímetro de Z cuesta 0,25 s.
- Solo son verticales (Z solo, con J1 y J3 ya parados y asentados) los tramos en que la pinza o el cubo están
  encajados en algo: bajar sobre el cubo, despegarlo del soporte, posarlo y sacar los dedos. Los últimos
  milímetros antes de coger o de posar van a velocidad reducida (--fino).
- Al soltar en la pila la pinza abre despacio (pasos de 3 grados, ~1 s en total) para no mover los cubos.
- Orden 3, 2, 1: la cogida 3 es la más alejada; así el cubo que se lleva nunca pasa por encima de otro cubo.

--plan solo imprime la secuencia y las comprobaciones, sin abrir el puerto.
Ante `err`, fallo o calado manda `stop` y termina. Registro en datos/raw/<fecha>_pruebas/apilar_<hora>.log.
"""
import datetime
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------------------------------------------------------------- puntos y alturas
PICK = {1: (186.39, 67.53), 2: (178.40, 58.84), 3: (177.70, 38.03)}   # cogidas (casillas A4, B5, C6)
PILE = (175.69, -85.52)                                                # dejada (casilla F3)
Z_GRIP = 25.0        # Z de la pinza con el cubo apoyado en su soporte
CUBE = 25.0          # arista del cubo (pc/cad_tools/utillaje.py)
TIP_ABOVE = 10.0     # la punta de los dedos queda 10 mm por encima de la cara de abajo del cubo cogido
PICK_APP = 23.0      # encima de la cogida con la pinza abierta: las puntas libran el cubo por 8 mm
LIFT = 8.0           # despegue vertical del soporte (las guías miden 2 mm)
PILE_APP = 12.0      # encima de la pila con el cubo cogido
RETREAT = 26.0      # salida vertical tras soltar: las puntas libran el cubo recién puesto por 11 mm
FINE = 6.0           # últimos milímetros a velocidad reducida
GRIP_OPEN, GRIP_CLOSE = 92.0, 59.0   # grados del servo (flash del robot)
RELEASE_STEP_S = 0.03                 # pausa entre pasos de 3 grados al soltar (más la respuesta de la placa, ~0,06 s)
PARK = (180.0, 70.0, 0.0)
L1, L3 = 200.0, 184.98
LIM = {"j1": (150.6, 200.7), "j2": (12.0, 246.6), "j3": (-110.4, 76.9)}

args = sys.argv[1:]


def opt(name, default):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


PLAN = "--plan" in args
if PLAN:
    args.remove("--plan")
SPEED = int(opt("--speed", "100"))
FINO = int(opt("--fino", "50"))
ORDER = [int(x) for x in opt("--orden", "3,2,1").split(",")]


def build():
    """Lista de pasos: ("movej", j1, z, j3, v) · ("z", z, v) · ("grip", "open"|"close") · ("nota", texto)."""
    st = [("grip", "open")]
    for n, k in enumerate(ORDER):
        a1, a3 = PICK[k]
        zrel = Z_GRIP + n * CUBE                      # Z al soltar el cubo n de la pila
        st += [("nota", f"cubo {n + 1}: cogida {k} -> pila, nivel {n + 1} (Z {zrel:g})"),
               ("movej", a1, Z_GRIP + PICK_APP, a3, SPEED),          # encima de la cogida, pinza abierta
               ("z", Z_GRIP + FINE, SPEED),
               ("z", Z_GRIP, FINO),                                  # aproximación final
               ("grip", "close"),
               ("z", Z_GRIP + LIFT, SPEED),                          # despegue vertical
               ("movej", PILE[0], zrel + PILE_APP, PILE[1], SPEED),  # encima de la pila, tres ejes a la vez
               ("z", zrel, FINO),                                    # aproximación final
               ("grip", "release"),                                  # abre despacio para no tirar la pila
               ("z", zrel + RETREAT, SPEED)]                         # salida vertical
    st += [("movej",) + (PARK[0], max(PARK[1], Z_GRIP + (len(ORDER) - 1) * CUBE + RETREAT), PARK[2]) + (SPEED,)]
    return st


def fk(j1, j3):
    a, b = math.radians(j1), math.radians(j1 + j3)
    return L1 * math.cos(a) + L3 * math.cos(b), L1 * math.sin(a) + L3 * math.sin(b)


def check(st):
    """Límites articulares y altura libre sobre los cubos que siguen en sus soportes y sobre la pila."""
    ok = True
    cur = [PARK[0], PARK[1], PARK[2]]
    resting = set(ORDER)       # cogidas que todavía tienen cubo
    pile_n = 0
    holding = False
    t_total = 0.0
    for s in st:
        if s[0] == "grip":
            if s[1] == "close":
                holding = True
                k = min(resting, key=lambda q: abs(PICK[q][0] - cur[0]) + abs(PICK[q][1] - cur[2]))
                resting.discard(k)
            elif holding:
                holding = False
                pile_n += 1
            t_total += 0.7
            continue
        if s[0] == "nota":
            continue
        tgt = [s[1], s[2], s[3]] if s[0] == "movej" else [cur[0], s[1], cur[2]]
        v = s[-1] / 100.0
        for name, val in zip(("j1", "j2", "j3"), tgt):
            if not (LIM[name][0] - 1e-6 <= val <= LIM[name][1] + 1e-6):
                print(f"  [FALLO] {name} = {val} fuera de límites en {s}")
                ok = False
        t_total += max(abs(tgt[0] - cur[0]) / (40 * v), abs(tgt[1] - cur[1]) / (4.0 * v), abs(tgt[2] - cur[2]) / (49 * v)) + 0.6
        if s[0] == "movej":
            # lo más bajo que viaja: cara inferior del cubo cogido o punta de los dedos (altura en "Z de pinza")
            low = -(Z_GRIP) if holding else -(Z_GRIP) + TIP_ABOVE
            obstacles = [(fk(*PICK[q]), CUBE, f"cubo de la cogida {q}") for q in resting]
            if pile_n:
                obstacles.append((fk(*PILE), pile_n * CUBE, "pila"))
            worst = None
            for i in range(201):
                u = i / 200.0
                q = [cur[j] + u * (tgt[j] - cur[j]) for j in range(3)]
                x, y = fk(q[0], q[2])
                for (ox, oy), top, name in obstacles:
                    d = math.hypot(x - ox, y - oy)
                    if d < 45.0:        # cubo (diagonal 35) o dedos pasando por encima
                        clear = (q[1] + low) - top
                        if worst is None or clear < worst[0]:
                            worst = (clear, name)
            if worst and worst[0] < 4.0:
                print(f"  [FALLO] altura libre {worst[0]:.1f} mm sobre {worst[1]} en {s}")
                ok = False
            elif worst:
                print(f"  ok: pasa {worst[0]:.1f} mm por encima de {worst[1]} en movej a {tgt}")
        cur = tgt
    print(f"  tiempo estimado: {t_total:.0f} s")
    return ok


steps = build()
print("Secuencia:")
for s in steps:
    print("  ", s)
if not check(steps):
    print("*** la secuencia no pasa las comprobaciones: no se ejecuta")
    sys.exit(2)
if PLAN:
    sys.exit(0)

# ---------------------------------------------------------------- ejecución
import serial  # noqa: E402

PORT = args[0]
logpath = os.path.join(ROOT, "datos", "raw", f"{datetime.date.today().isoformat()}_pruebas",
                       f"apilar_{datetime.datetime.now():%H%M}.log")
os.makedirs(os.path.dirname(logpath), exist_ok=True)
log = open(logpath, "w", encoding="utf-8", buffering=1)
s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = PORT, 115200, 0.05, False, False
s.open()
time.sleep(0.3)
s.reset_input_buffer()
buf = b""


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


def motion(c, timeout=90.0):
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


code = 0
t0 = time.time()
try:
    cmd("stream off")
    st = cmd("status", 1.5)
    if not any("homed=1,1,1" in g for g in st):
        raise Abort("robot sin referenciar: hacer antes home all")
    cmd("en")
    cmd("stream 20")
    speed = None
    for step in steps:
        if step[0] == "nota":
            out("###", step[1])
            continue
        if step[0] == "grip":
            if step[1] == "release":
                # apertura lenta (a la mitad de la velocidad del servo): de cerrada a abierta en pasos de 3 grados
                a = GRIP_CLOSE
                while a < GRIP_OPEN:
                    a = min(a + 3.0, GRIP_OPEN)
                    cmd(f"grip {a:g}", 0.3)
                    time.sleep(RELEASE_STEP_S)
                lines(0.4)
                continue
            cmd(f"grip {step[1]}")
            lines(0.6)
            continue
        if step[-1] != speed:
            speed = step[-1]
            cmd(f"speed {speed}")
        if step[0] == "movej":
            motion(f"movej {step[1]:g} {step[2]:g} {step[3]:g}")
        else:
            motion(f"move j2 {step[1]:g}")
    cmd("stream off")
    cmd("speed 100")
    cmd("status", 1.5)
    out("###", f"hecho en {time.time() - t0:.1f} s")
except Abort as e:
    code = 1
    print(f"\n*** ABORTADO: {e}")
    log.write(f"# ABORTADO: {e}\n")
    s.write(b"stop\n")
    time.sleep(0.5)
    s.write(b"stream off\nspeed 100\n")
except KeyboardInterrupt:
    code = 1
    s.write(b"stop\nstream off\nspeed 100\n")
finally:
    time.sleep(0.3)
    s.close()
    log.close()
sys.exit(code)
