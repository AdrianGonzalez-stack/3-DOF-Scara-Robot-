"""Velocidad de Z (J2) en régimen a varios PWM, subiendo y bajando, con el firmware completo (lazo abierto).

Uso (desde la raíz):  pc\\.venv\\Scripts\\python.exe scripts\\consola\\z_velocidades.py COM12 [--log archivo]

Para cada PWM: sube 5 s y baja 4 s renovando `pwm j2` cada segundo (caduca sola a los 2 s). La velocidad se mide
con `enc` entre t = 2 s y el final de cada tramo. Z debe estar referenciado y con margen (empezar hacia 40 mm).
"""
import datetime
import os
import sys
import time

import serial

sys.stdout.reconfigure(errors="replace")   # las ráfagas de basura del puerto no deben tumbar el programa

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
args = sys.argv[1:]
extra = None
if "--log" in args:
    i = args.index("--log")
    extra = os.path.join(ROOT, args[i + 1])
    del args[i:i + 2]
port = args[0]
logs = [open(os.path.join(ROOT, "datos", "raw", "consola", "sesion.log"), "a", encoding="utf-8", buffering=1)]
if extra:
    logs.append(open(extra, "a", encoding="utf-8", buffering=1))


def out(kind, text):
    line = f"{datetime.datetime.now():%H:%M:%S.%f}"[:-3] + f" {kind} {text}"
    for fh in logs:
        fh.write(line + "\n")
    print(line, flush=True)


s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = port, 115200, 0.02, False, False
s.open()
time.sleep(0.3)
s.reset_input_buffer()
buf = b""
bad = []


def lines(sec):
    global buf
    got = []
    end = time.time() + sec
    while time.time() < end:
        buf += s.read(4096)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", "replace").strip()
            if line:
                got.append(line)
                out("<<<", line)
                if any(k in line for k in ("stall", "fault", "FAULT", "limit_", "err ")):
                    bad.append(line)
    return got


def send(cmd, sec=0.15):
    s.write((cmd + "\n").encode())
    out(">>>", cmd)
    return lines(sec)


def enc():
    s.write(b"enc\n")
    end = time.time() + 1.0
    global buf
    while time.time() < end:
        buf += s.read(4096)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", "replace").strip()
            if "j2=" in line:
                return time.time(), int(line.split("j2=")[1].split()[0])
            if line:
                out("<<<", line)
    return time.time(), None


def tramo(duty, secs):
    t0 = time.time()
    a = b = None
    nxt = 0.0
    while time.time() - t0 < secs and not bad:
        if time.time() - t0 >= nxt:
            send(f"pwm j2 {duty:.2f} 2000", 0.05)
            nxt += 1.0
        if a is None and time.time() - t0 >= 2.0:
            a = enc()
        lines(0.05)
    b = enc()
    send("pwm j2 0 300", 0.6)   # freno y pausa antes de invertir
    if a is None or b[1] is None or a[1] is None:
        return None
    return (b[1] - a[1]) / (b[0] - a[0])


res = []
send("en j2", 0.5)
try:
    for d in (0.45, 0.55, 0.65, 0.8, 0.95):
        up = tramo(d, 5.0)
        if bad:
            break
        dn = tramo(-d, 4.0)
        res.append((d, up, dn))
        out("###", f"R,pwm={d:.2f},sube={up and round(up)},baja={dn and round(dn)} cuentas/s")
        if bad:
            break
finally:
    send("stop", 0.5)
    t, c = enc()
    send("status", 0.8)
    send("dis j2", 0.5)
    out("###", "FIN" + (" con aviso: " + " | ".join(bad[:3]) if bad else " sin avisos") + f"; cuentas J2 = {c}")
    for d, up, dn in res:
        out("###", f"TABLA pwm {d:.2f}: sube {abs(up) / 1485:.2f} mm/s, baja {abs(dn) / 1485:.2f} mm/s" if up and dn else f"TABLA pwm {d:.2f}: sin dato")
    s.close()
