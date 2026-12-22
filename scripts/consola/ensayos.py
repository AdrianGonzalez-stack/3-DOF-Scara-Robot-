r"""Ensayos para las gráficas del informe, con el firmware completo (nada se guarda en la flash).

    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\ensayos.py COM12 homing <n> [archivo.log]
    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\ensayos.py COM12 step <j1|j2> <amplitud> <etiqueta> [kp ki kd] [--seg 4]
    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\ensayos.py COM12 restore

- homing: n `home all` seguidos sin reiniciar; el `shift` de cada `home_done` es la diferencia de cero respecto al
  homing anterior (repetibilidad). Registro con el mismo formato que home_all.log.
- step: escalón del PID solo. Pone en RAM kv = ka = kf = 0 y vmax/amax enormes (la referencia salta en < 0,1 s),
  hace el escalón de ida y el de vuelta registrando con `stream 10` y después hace `load` (recupera la flash).
  Guarda datos/raw/<fecha>_pruebas/escalones/<etiqueta>.log.
- restore: `load` y vuelca `params` en params_tras_ensayos.log.
- Ante `err`, fallo o calado: `stop`, `load` y termina.
"""
import datetime
import os
import sys
import time

import serial

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DAY = os.path.join(ROOT, "datos", "raw", f"{datetime.date.today().isoformat()}_pruebas")
args = sys.argv[1:]
SEG = 4.0
if "--seg" in args:
    i = args.index("--seg")
    SEG = float(args[i + 1])
    del args[i:i + 2]
PORT, MODE, rest = args[0], args[1], args[2:]

if MODE == "homez":
    logpath = os.path.join(DAY, rest[1] if len(rest) > 1 else f"home_j2_{datetime.datetime.now():%H%M}.log")
elif MODE == "homing":
    logpath = os.path.join(DAY, rest[1] if len(rest) > 1 else f"home_all_{datetime.datetime.now():%H%M}.log")
elif MODE == "step":
    logpath = os.path.join(DAY, "escalones", rest[2] + ".log")
else:
    logpath = os.path.join(DAY, "params_tras_ensayos.log")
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
            out("<<<", line, show=not line.startswith("# set"))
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


def wait_for(token, timeout):
    end = time.time() + timeout
    while time.time() < end:
        for g in lines(0.2):
            if token in g:
                return g
    raise Abort(f"tiempo agotado esperando '{token}' ({timeout:.0f} s)")


def check_limits():
    lim = cmd("lim", 1.5)
    bad = [g for g in lim if "conectado=NO" in g or "pulsado=1" in g]
    if bad or len([g for g in lim if "conectado=si" in g]) != 6:
        raise Abort("finales: " + " | ".join(bad or lim))


def homing(n):
    cmd("stream off")
    check_limits()
    cmd("en")
    for k in range(n):
        s.write(b"home all\n")
        out(">>>", "home all")
        wait_for("homeall_done", 220.0)
        lines(1.5)
        cmd("status", 1.5)
        check_limits()


def homez(n):
    """n veces: Z a 125 mm (reposo) y `home j2`. El `shift` de cada home_done es la repetibilidad."""
    cmd("stream off")
    check_limits()
    cmd("en")
    cmd("speed 100")
    for k in range(n):
        s.write(b"move j2 125\n")
        out(">>>", "move j2 125")
        wait_for("state READY", 60.0)
        lines(1.0)
        s.write(b"home j2\n")
        out(">>>", "home j2")
        wait_for("home_done", 120.0)
        wait_for("state READY", 30.0)
        lines(1.0)
        check_limits()
    s.write(b"move j2 125\n")
    out(">>>", "move j2 125")
    wait_for("state READY", 60.0)
    cmd("status", 1.5)


def step(axis, amp, gains):
    cmd("stream off")
    st = cmd("status", 1.5)
    if not any("homed=1,1,1" in g for g in st):
        raise Abort("robot sin referenciar")
    cmd("en")
    for name, val in zip(("kp", "ki", "kd"), gains):
        cmd(f"set {axis} {name} {val}", 0.5)
    for name, val in (("kv", 0), ("ka", 0), ("kf", 0), ("vmax", 1000), ("amax", 10000)):
        cmd(f"set {axis} {name} {val}", 0.5)
    cmd(f"pid {axis}", 0.8)
    cmd("speed 100")
    cmd("stream 10")
    for sign in (+1, -1):
        lines(0.5)
        cmd(f"rel {axis} {sign * amp:g}", 0.3)
        end = time.time() + SEG
        while time.time() < end:
            lines(0.1)
    cmd("stream off")


code = 0
try:
    if MODE == "homez":
        homez(int(rest[0]))
    elif MODE == "homing":
        homing(int(rest[0]))
    elif MODE == "step":
        step(rest[0], float(rest[1]), rest[3:6])
    elif MODE == "restore":
        cmd("stream off")
        cmd("load", 1.5)
        s.write(b"params\n")
        out(">>>", "params")
        end = time.time() + 3
        while time.time() < end:
            lines(0.2)
        cmd("status", 1.5)
except Abort as e:
    code = 1
    print(f"\n*** ABORTADO: {e}")
    log.write(f"# ABORTADO: {e}\n")
    s.write(b"stop\n")
    time.sleep(0.5)
    s.write(b"stream off\n")
finally:
    if MODE == "step":
        try:
            time.sleep(0.3)
            cmd("load", 1.5)
            cmd("status", 1.5)
        except Abort as e:
            print("*** al restaurar:", e)
            code = 1
    s.close()
    log.close()
sys.exit(code)
