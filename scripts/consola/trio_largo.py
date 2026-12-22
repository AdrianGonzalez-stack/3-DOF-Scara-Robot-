"""Trío largo: los tres ejes a la vez a varias velocidades, abriendo y cerrando la pinza.

Uso (desde la raíz del proyecto, con la consola cerrada):
    pc\\.venv\\Scripts\\python.exe -X utf8 scripts\\consola\\trio_largo.py COM12 [--no-home] [--zmid 125] [--speeds 30,60,100]

- Hace `home all` (salvo --no-home), lleva el robot a 180 / zmid / 0 y repite la misma vuelta de
  posturas a cada velocidad. Espera a los eventos de la placa (no usa tiempos fijos).
- Ante cualquier `err`, fallo, calado o tiempo agotado manda `stop` y termina.
- Registro completo en datos/raw/<fecha>_pruebas/trio_largo.log y resumen de errores por velocidad.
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


NO_HOME = "--no-home" in args
if NO_HOME:
    args.remove("--no-home")
ZMID = float(opt("--zmid", "125"))
SPEEDS = [int(x) for x in opt("--speeds", "30,60,100").split(",")]
LOGNAME = opt("--log", f"trio_largo_{datetime.datetime.now():%H%M}.log")   # el del informe (13/12) es trio_largo.log
PORT = args[0]

day = datetime.date.today().isoformat()
LOGPATH = os.path.join(ROOT, "datos", "raw", f"{day}_pruebas", LOGNAME)
os.makedirs(os.path.dirname(LOGPATH), exist_ok=True)
log = open(LOGPATH, "a", encoding="utf-8", buffering=1)

# Vuelta: (J1 [°], Z relativo al centro [mm], J3 [°], pinza al llegar, pinza durante el movimiento)
LAP = [
    (165, +15, -45, "close", None),
    (195, -10, 40, "open", None),
    (155, +25, -90, "close", None),
    (180, 0, 0, "open", None),
    (190, 0, -60, None, "close"),   # sin cambio de Z: se ve la velocidad de J1/J3
    (160, 0, 30, None, "open"),
    (175, -25, -80, "close", None),
    (180, 0, 0, "open", None),
]

s = serial.Serial()
s.port = PORT
s.baudrate = 115200
s.timeout = 0.05
s.dtr = False
s.rts = False
s.open()
time.sleep(0.3)
s.reset_input_buffer()
buf = b""

rows = []          # (etiqueta, q1,q2,q3,r1,r2,r3,u1,u2,u3,state)
label = "-"


class Abort(Exception):
    pass


def out(kind, text, show=True):
    line = f"{datetime.datetime.now():%H:%M:%S.%f}"[:-3] + f" {kind} {text}"
    log.write(line + "\n")
    if show:
        print(line, flush=True)


def lines(sec):
    """Devuelve las líneas recibidas durante `sec` segundos (las D, se guardan aparte)."""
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
                p = line.split(",")
                try:
                    rows.append((label,) + tuple(float(x) for x in p[2:11]) + (p[14],))
                except (ValueError, IndexError):
                    pass
                continue
            out("<<<", line)
            low = line.lower()
            if low.startswith("err") or (low.startswith("evt") and any(k in low for k in ("fault", "stall", "fail", "estop"))):
                raise Abort(line)
            res.append(line)
        if res:
            return res
    return res


def send(cmd):
    s.write((cmd + "\n").encode("utf-8"))
    out(">>>", cmd)


def cmd(c, wait=1.0):
    """Orden con respuesta inmediata (ok ...)."""
    send(c)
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
                return True
    raise Abort(f"tiempo agotado esperando '{token}' ({timeout:.0f} s)")


def motion(c, timeout=120.0, during=None):
    """Orden de movimiento: espera a que termine (state READY tras MOVING)."""
    send(c)
    end = time.time() + 2.0
    moving = False
    got_ok = False
    while time.time() < end and not moving:
        for g in lines(0.1):
            if g.startswith("ok"):
                got_ok = True
            if "state MOVING" in g:
                moving = True
    if not moving:
        if got_ok:
            return   # movimiento de longitud cero
        raise Abort(f"sin respuesta a '{c}'")
    if during:
        lines(0.6)
        cmd(f"grip {during}")
    wait_for("state READY", timeout)


def main():
    global label
    cmd("stream off")
    lim = cmd("lim", 1.5)
    bad = [g for g in lim if "conectado=NO" in g or "pulsado=1" in g]
    if bad:
        raise Abort("finales: " + " | ".join(bad))
    cmd("en")
    if not NO_HOME:
        send("home all")
        wait_for("homeall_done", 220.0)
        lines(1.0)
    cmd("speed 100")
    cmd("grip open")
    motion(f"movej 180 {ZMID:g} 0", 90.0)
    lines(1.0)
    cmd("stream 20")
    for sp in SPEEDS:
        cmd(f"speed {sp}")
        for i, (j1, dz, j3, at_end, during) in enumerate(LAP):
            label = f"{sp}"
            motion(f"movej {j1} {ZMID + dz:g} {j3}", 150.0, during)
            label = "-"
            if at_end:
                cmd(f"grip {at_end}")
                lines(0.8)
            else:
                lines(0.4)
    cmd("stream off")
    cmd("speed 100")
    cmd("grip open")
    lines(0.5)
    cmd("status", 1.5)


def summary():
    print("\nResumen (error máximo de seguimiento durante el movimiento y PWM máximo):")
    log.write("# resumen\n")
    for sp in SPEEDS:
        r = [x for x in rows if x[0] == str(sp)]
        if not r:
            continue
        e = [max(abs(x[1 + k] - x[4 + k]) for x in r) for k in range(3)]
        u = [max(abs(x[7 + k]) for x in r) for k in range(3)]
        t = len(r) * 0.02
        line = (f"  {sp:3d} %: J1 {e[0]:.2f}°  Z {e[1]:.2f} mm  J3 {e[2]:.2f}°   "
                f"PWM {u[0]:.2f}/{u[1]:.2f}/{u[2]:.2f}   {t:.0f} s en movimiento")
        print(line)
        log.write("#" + line + "\n")


code = 0
try:
    main()
except Abort as e:
    code = 1
    print(f"\n*** ABORTADO: {e}")
    log.write(f"# ABORTADO: {e}\n")
    try:
        s.write(b"stop\n")
        time.sleep(0.5)
        s.write(b"stream off\n")
        time.sleep(0.3)
        s.write(b"status\n")
        for g in lines(1.5):
            pass
    except Exception:
        pass
except KeyboardInterrupt:
    code = 1
    s.write(b"stop\nstream off\n")
finally:
    summary()
    s.close()
    log.close()
sys.exit(code)
