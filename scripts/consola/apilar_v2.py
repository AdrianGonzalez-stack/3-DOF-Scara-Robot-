r"""MAPA v2 (docs/mapa_mesa_v2) — copia de apilar.py con los puntos de la propuesta v2. apilar.py (v1) no se toca.

    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\apilar_v2.py COM12 [--plan] [--speed 100] [--fino 50] [--orden 3,2,1] [--cierre 64]

--cierre N: cierra la pinza a N grados (goma EVA) sin cambiar la flash; la v1 sigue usando el «close» de siempre.
            Por defecto 64 (estimado con la goma, sin medir); «--cierre flash» usa el close de la flash.

Puntos v2: postura NOMINAL calculada (L1 = 200, L3 = 184,98), SIN ENSEÑAR en el robot. Antes de la demo, comprobar
cada punto con la pinza encima del pedestal (--plan, luego movej a mano) y corregir aquí si hace falta.
Diferencias con v1: puntos PICK/PILE, y los ángulos de pinza abierta/cerrada se leen del robot (`get grip`) para
que la apertura lenta empiece en el «close» que haya en la flash (p. ej. tras poner la goma EVA).
Cogidas R1, R2, R3 y pila PILA del mapa v2; orden 3,2,1 = R3, R2, R1 (el del LEEME del mapa).

Cómo se mueve (lo más rápido posible con los tres motores a la vez):
- Entre puntos, un solo `movej` de los tres ejes a la vez, al 100 %, directo al punto intermedio que hay justo encima
  del destino. No sube a una altura de paso común: Z es el eje lento (4 mm/s) y cada milímetro de Z cuesta 0,25 s.
- Solo son verticales (Z solo, con J1 y J3 ya parados y asentados) los tramos en que la pinza o el cubo están
  encajados en algo: bajar sobre el cubo, despegarlo del soporte, posarlo y sacar los dedos. Los últimos
  milímetros antes de coger o de posar van a velocidad reducida (--fino).
- Al soltar en la pila la pinza abre despacio (pasos de 3 grados, ~1 s en total) para no mover los cubos.
- Orden 3, 2, 1: la cogida 3 es la más alejada; así el cubo que se lleva nunca pasa por encima de otro cubo.

Puntos: con puerto, se leen del robot (v2_r1..3, v2_pila, `p list`): corregirlos desde la consola (Puntos → «Guardar
aquí», pinza a la altura de coger) cambia a la vez este script y los programas apilar_v2* de la placa. --nominal usa
los del script.
--plan solo imprime la secuencia y las comprobaciones, sin mover nada (con puerto, solo lee los puntos y lo cierra).
Ante `err`, fallo o calado manda `stop` y termina. Registro en datos/raw/<fecha>_pruebas/apilar_<hora>.log.
"""
import datetime
import math
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ---------------------------------------------------------------- puntos y alturas
PICK = {1: (197.46, 72.78), 2: (197.57, 45.31), 3: (190.78, 30.72)}   # cogidas v2 (R1, R2, R3), NOMINALES
PILE = (153.62, -96.05)                                                # dejada v2 (PILA), NOMINAL
Z_GRIP = 25.0        # Z de la pinza con el cubo apoyado en su soporte (nominal)
PICK_Z = {1: Z_GRIP, 2: Z_GRIP, 3: Z_GRIP}   # Z de coger de cada punto (la del punto guardado en la placa)
PILE_Z = Z_GRIP                               # Z de dejar el primer cubo en la pila
# Al conectar se leen del robot los puntos v2_r1, v2_r2, v2_r3 y v2_pila (`p list`) y sustituyen a los de arriba:
# si se corrige un punto desde la consola (Puntos → «Guardar aquí» con la pinza a la altura de coger), este script y
# los programas apilar_v2* de la placa usan el mismo valor. --nominal usa los de arriba sin leer el robot.
ROBOT_POINTS = {"v2_r1": 1, "v2_r2": 2, "v2_r3": 3}
CUBE = 25.0          # arista del cubo (pc/cad_tools/utillaje.py)
TIP_ABOVE = 10.0     # la punta de los dedos queda 10 mm por encima de la cara de abajo del cubo cogido
PICK_APP = 23.0      # encima de la cogida con la pinza abierta: las puntas libran el cubo por 8 mm
LIFT = 8.0           # despegue vertical del soporte (las guías miden 2 mm)
PILE_APP = 12.0      # encima de la pila con el cubo cogido
RETREAT = 26.0      # salida vertical tras soltar: las puntas libran el cubo recién puesto por 11 mm
FINE = 6.0           # últimos milímetros a velocidad reducida
GRIP_OPEN, GRIP_CLOSE = 92.0, 59.0   # por defecto; al conectar se leen del robot (get grip)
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
NOMINAL = "--nominal" in args
if NOMINAL:
    args.remove("--nominal")
SPEED = int(opt("--speed", "100"))
FINO = int(opt("--fino", "50"))
ORDER = [int(x) for x in opt("--orden", "3,2,1").split(",")]
# Ángulo de cierre con la goma EVA SIN tocar la flash (manda «grip N»). Por defecto 64°, ESTIMADO el 15/12 sin medir
# (contacto sin goma 64° + 2–3 mm de goma a 0,472 mm/° → contacto ≈ 69° → cierre ≈ 64°); «--cierre flash» usa el close
# de la flash (59°, el de la v1 sin goma: con goma forzaría el servo).
CIERRE = opt("--cierre", "64")
if CIERRE == "flash":
    CIERRE = None


def build():
    """Lista de pasos: ("movej", j1, z, j3, v) · ("z", z, v) · ("grip", "open"|"close") · ("nota", texto)."""
    st = [("grip", "open")]
    for n, k in enumerate(ORDER):
        a1, a3 = PICK[k]
        zk = PICK_Z[k]
        zrel = PILE_Z + n * CUBE                      # Z al soltar el cubo n de la pila
        st += [("nota", f"cubo {n + 1}: cogida {k} -> pila, nivel {n + 1} (Z {zrel:g})"),
               ("movej", a1, zk + PICK_APP, a3, SPEED),              # encima de la cogida, pinza abierta
               ("z", zk + FINE, SPEED),
               ("z", zk, FINO),                                      # aproximación final
               ("grip", "close"),
               ("z", zk + LIFT, SPEED),                              # despegue vertical
               ("movej", PILE[0], zrel + PILE_APP, PILE[1], SPEED),  # encima de la pila, tres ejes a la vez
               ("z", zrel, FINO),                                    # aproximación final
               ("grip", "release"),                                  # abre despacio para no tirar la pila
               ("z", zrel + RETREAT, SPEED)]                         # salida vertical
    st += [("movej",) + (PARK[0], max(PARK[1], PILE_Z + (len(ORDER) - 1) * CUBE + RETREAT), PARK[2]) + (SPEED,)]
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
            # alturas sobre el soporte nominal (Z_GRIP): un punto guardado más alto sube su soporte lo mismo
            obstacles = [(fk(*PICK[q]), PICK_Z[q] - Z_GRIP + CUBE, f"cubo de la cogida {q}") for q in resting]
            if pile_n:
                obstacles.append((fk(*PILE), PILE_Z - Z_GRIP + pile_n * CUBE, "pila"))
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


def leer_puntos_robot(port):
    """Lee v2_r1..3 y v2_pila del robot (`p list`) y sustituye PICK/PILE/PICK_Z/PILE_Z. Cierra el puerto al acabar."""
    global PILE, PILE_Z
    import serial
    sp = serial.Serial()
    sp.port, sp.baudrate, sp.timeout, sp.dtr, sp.rts = port, 115200, 0.05, False, False
    sp.open()
    try:
        time.sleep(0.3)
        sp.reset_input_buffer()
        got, raw = [], b""
        for c in ("stream off", "p list"):
            sp.write((c + "\n").encode("utf-8"))
            end = time.time() + 2.0
            got = []
            while time.time() < end:
                raw += sp.read(4096)
                while b"\n" in raw:
                    ln, raw = raw.split(b"\n", 1)
                    ln = ln.decode("utf-8", "replace").strip()
                    if ln and not ln.startswith(("D,", "evt")):
                        got.append(ln)
                if any(g.startswith(("ok", "err")) for g in got):
                    break
    finally:
        sp.close()
    leidos = {}
    for g in got:                                     # «# v2_r1,197.460,25.000,72.780,»
        m = re.match(r"#\s*(v2_\w+),([-\d.]+),([-\d.]+),([-\d.]+)", g)
        if m:
            leidos[m.group(1)] = tuple(float(m.group(i)) for i in (2, 3, 4))
    falta = [n for n in list(ROBOT_POINTS) + ["v2_pila"] if n not in leidos]
    if falta:
        sys.exit(f"*** faltan en el robot los puntos {falta}: cargarlos con subir_programas_v2.py (o usar --nominal)")
    for n, (j1, z, j3) in leidos.items():
        if n in ROBOT_POINTS or n == "v2_pila":
            if not (Z_GRIP - 10 <= z <= Z_GRIP + 10):
                sys.exit(f"*** el punto {n} tiene Z = {z:g} mm: hay que guardarlo con la pinza a la altura de coger "
                         f"(unos {Z_GRIP:g} mm), no encima")
    print("Puntos leídos del robot (nominal entre paréntesis):")
    for n, k in ROBOT_POINTS.items():
        j1, z, j3 = leidos[n]
        print(f"  {n}: J1 {j1:.2f} ({PICK[k][0]:.2f}) · Z {z:.2f} ({PICK_Z[k]:.2f}) · J3 {j3:.2f} ({PICK[k][1]:.2f})")
        PICK[k], PICK_Z[k] = (j1, j3), z
    j1, z, j3 = leidos["v2_pila"]
    print(f"  v2_pila: J1 {j1:.2f} ({PILE[0]:.2f}) · Z {z:.2f} ({PILE_Z:.2f}) · J3 {j3:.2f} ({PILE[1]:.2f})")
    PILE, PILE_Z = (j1, j3), z


if args and not NOMINAL:
    leer_puntos_robot(args[0])
elif not NOMINAL:
    print("(sin puerto: puntos NOMINALES del script; con «COM12 --plan» se comprueban los del robot)")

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
                       f"apilar_v2_{datetime.datetime.now():%H%M}.log")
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
    for g in cmd("get grip", 1.5):                  # líneas «# open=92  (...)» y «# close=59  (...)»
        m = re.match(r"#\s*(open|close)=([-\d.]+)", g)
        if m and m.group(1) == "open":
            GRIP_OPEN = float(m.group(2))
        elif m:
            GRIP_CLOSE = float(m.group(2))
    if CIERRE is not None:
        GRIP_CLOSE = float(CIERRE)
    out("###", f"pinza: open {GRIP_OPEN:g}, close {GRIP_CLOSE:g} ({'--cierre' if CIERRE else 'flash'})")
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
            cmd(f"grip {GRIP_CLOSE:g}" if step[1] == "close" and CIERRE is not None else f"grip {step[1]}")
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
