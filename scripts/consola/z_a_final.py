"""Lleva Z (J2) hasta un final de carrera con el firmware completo, en lazo abierto y con rampa de PWM.

Uso (desde la raíz):  pc\\.venv\\Scripts\\python.exe scripts\\consola\\z_a_final.py COM12 arriba|abajo [pwm_max]

- Renueva `pwm j2 <duty> 2000` cada 1,2 s (la orden caduca sola a los 2 s: si este programa muere, Z se para).
- Rampa de 0,45 al máximo en pasos de 0,1. `maxduty` de J2 se sube a 0,95 solo en RAM (no hace `save`).
- Para cuando el firmware rechaza la orden por final pulsado (err LIMIT), o ante cualquier fallo, calado o tiempo.
- Todo queda en datos/raw/consola/sesion.log y en el archivo de --log si se da.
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
port, sentido = args[0], args[1]
dmax = float(args[2]) if len(args) > 2 else 0.95
sign = {"arriba": 1, "abajo": -1}[sentido]
logs = [open(os.path.join(ROOT, "datos", "raw", "consola", "sesion.log"), "a", encoding="utf-8", buffering=1)]
if extra:
    os.makedirs(os.path.dirname(extra), exist_ok=True)
    logs.append(open(extra, "a", encoding="utf-8", buffering=1))


def out(kind, text):
    line = f"{datetime.datetime.now():%H:%M:%S} {kind} {text}"
    for fh in logs:
        fh.write(line + "\n")
    print(line, flush=True)


s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = port, 115200, 0.05, False, False
s.open()
time.sleep(0.3)
s.reset_input_buffer()
buf = b""


def listen(sec):
    """Devuelve las líneas recibidas en `sec` segundos."""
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


def send(cmd, sec=0.6):
    s.write((cmd + "\n").encode())
    out(">>>", cmd)
    return listen(sec)


def enc():
    for line in send("enc"):
        if "j2=" in line:
            return int(line.split("j2=")[1].split()[0])
    return None


send("clear")
send("en j2")
send("set j2 maxduty 0.95")
c0 = enc()
out("###", f"Z hacia {sentido}; cuentas de J2 al empezar: {c0}")
duty, t0, motivo = (float(args[3]) if len(args) > 3 else 0.45), time.time(), "tiempo máximo (150 s)"
try:
    while time.time() - t0 < 150:
        lines = send(f"pwm j2 {sign * min(duty, dmax):.2f} 2000", 1.2)
        text = " ".join(lines)
        if "err LIMIT" in text or "limit_max" in text or "limit_min" in text:
            motivo = "final de carrera"
            break
        if "err" in text or "stall" in text or "fault" in text or "FAULT" in text or "estop" in text:
            motivo = "fallo: " + text[:160]
            break
        duty += 0.1
finally:
    send("stop")
    time.sleep(0.3)
    c1 = enc()
    send("lim", 0.8)
    send("dis j2")
    out("###", f"FIN por {motivo}. Cuentas de J2: {c0} -> {c1} (recorrido {None if None in (c0, c1) else c1 - c0}) en {time.time() - t0:.0f} s")
    s.close()
