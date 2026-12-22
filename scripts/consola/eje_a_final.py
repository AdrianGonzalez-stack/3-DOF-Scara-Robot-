"""Lleva un eje hasta un final de carrera con el firmware completo, en lazo abierto y a PWM fijo.

Uso (desde la raíz):  python scripts/consola/eje_a_final.py COM12 j1|j2|j3 max|min <pwm> [segundos_max] [--log archivo]

- Renueva `pwm <eje> <duty> 1000` cada 0,5 s (la orden caduca sola: si este programa muere, el eje se para).
- No cambia ningún parámetro. `max` empuja en sentido positivo y `min` en negativo.
- Para cuando salta un final (evento o err LIMIT), o ante cualquier fallo, calado o al agotar el tiempo.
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
port, eje, sentido, duty = args[0], args[1], args[2], float(args[3])
tmax = float(args[4]) if len(args) > 4 else 20.0
sign = {"max": 1, "min": -1}[sentido]
logs = [open(os.path.join(ROOT, "datos", "raw", "consola", "sesion.log"), "a", encoding="utf-8", buffering=1)]
if extra:
    os.makedirs(os.path.dirname(extra), exist_ok=True)
    logs.append(open(extra, "a", encoding="utf-8", buffering=1))


def out(kind, text):
    line = f"{datetime.datetime.now():%H:%M:%S.%f}"[:-4] + f" {kind} {text}"
    for fh in logs:
        fh.write(line + "\n")
    print(line, flush=True)


s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = port, 115200, 0.02, False, False
s.open()
time.sleep(0.3)
s.reset_input_buffer()
buf = b""


def listen(sec):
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
    return got


def send(cmd, sec=0.5):
    s.write((cmd + "\n").encode())
    out(">>>", cmd)
    return listen(sec)


def enc():
    for line in send("enc"):
        if eje + "=" in line:
            return int(line.split(eje + "=")[1].split()[0])
    return None


send("clear")
send("en " + eje)
c0 = enc()
out("###", f"{eje} hacia {sentido} a PWM {duty}; cuentas al empezar: {c0}")
t0, t1, motivo = time.time(), None, "tiempo máximo"
try:
    nxt = 0.0
    while time.time() - t0 < tmax:
        if time.time() - t0 >= nxt:
            s.write(f"pwm {eje} {sign * duty:.2f} 1000\n".encode())
            nxt += 0.5
        text = " ".join(listen(0.05))
        if "err LIMIT" in text or "limit_max" in text or "limit_min" in text:
            motivo, t1 = "final de carrera", time.time()
            break
        if "err " in text or "stall" in text or "fault" in text or "estop" in text:
            motivo, t1 = "fallo: " + text[:160], time.time()
            break
finally:
    t1 = t1 or time.time()
    send("stop")
    time.sleep(0.3)
    c1 = enc()
    send("lim", 0.8)
    send("dis " + eje)
    rec = None if None in (c0, c1) else c1 - c0
    out("###", f"FIN por {motivo}. Cuentas de {eje}: {c0} -> {c1} (recorrido {rec}) en {t1 - t0:.1f} s")
    s.close()
