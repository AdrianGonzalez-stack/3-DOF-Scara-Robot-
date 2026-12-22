"""Ensayo de seguimiento de J1 con el firmware completo: rampas de lado a lado registradas con `stream`.

    python scripts/consola/j1_ajuste.py COM12 <tag> [kp ki kd kv ka kf] [--vmax v] [--amax a]

- Las ganancias se ponen en RAM (no hace `save`). Sin ganancias, usa las que tenga la placa.
- Requiere los tres ejes referenciados y habilitados. Recorrido: 180 -> 152 -> 199 -> 152 -> 199 -> 180.
- Guarda las muestras (t_s, ref, pos, duty) en datos/raw/<fecha>_pruebas/j1_ajuste/<tag>.csv e imprime el resumen.
"""
import datetime
import os
import sys
import time

import serial

sys.stdout.reconfigure(errors="replace")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
args = sys.argv[1:]
opt = {}
for name in ("--vmax", "--amax"):
    if name in args:
        i = args.index(name)
        opt[name[2:]] = args[i + 1]
        del args[i:i + 2]
port, tag, gains = args[0], args[1], args[2:]
d = os.path.join(ROOT, "datos", "raw", f"{datetime.date.today():%Y-%m-%d}_pruebas", "j1_ajuste")
os.makedirs(d, exist_ok=True)

s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = port, 115200, 0.02, False, False
s.open()
time.sleep(0.3)
s.reset_input_buffer()
buf = b""
rows = []


def listen(sec, until=None):
    global buf
    got = []
    end = time.time() + sec
    while time.time() < end:
        buf += s.read(4096)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", "replace").strip()
            if line.startswith("D,"):
                f = line.split(",")
                try:
                    rows.append((float(f[1]) / 1000, float(f[2]), float(f[5]), float(f[8])))
                except (ValueError, IndexError):
                    pass
            elif line:
                got.append(line)
                if "err" in line or "stall" in line or "fault" in line:
                    print("   <<<", line)
                if until and until in line:
                    return got
    return got


def send(cmd, sec=0.4, until=None):
    s.write((cmd + "\n").encode())
    return listen(sec, until)


send("stream off")
for name, val in zip(("kp", "ki", "kd", "kv", "ka", "kf"), gains):
    send(f"set j1 {name} {val}", 0.25)
for name, val in opt.items():
    send(f"set j1 {name} {val}", 0.25)
send("en")
send("move j1 180", 4, "robot move_done")
rows.clear()
send("stream 20", 0.3)
marks = []
try:
    for dest in (152, 199, 152, 199, 180):
        t0 = rows[-1][0] if rows else 0.0
        got = send(f"move j1 {dest}", 5, "robot move_done")
        if any("err" in g for g in got):
            break
        listen(0.6)
        marks.append((t0, dest))
finally:
    send("stream off")
    s.close()

t00 = rows[0][0]
with open(os.path.join(d, tag + ".csv"), "w", encoding="utf-8") as fh:
    fh.write("# " + " ".join(gains) + " " + str(opt) + "\nt_s,ref,pos,duty\n")
    for t, r, p, u in rows:
        fh.write(f"{t - t00:.3f},{r:.3f},{p:.3f},{u:.3f}\n")

moving = [abs(r - p) for i, (t, r, p, u) in enumerate(rows) if i and abs(r - rows[i - 1][1]) > 1e-4]
rest = []        # error al final de cada parada
over = 0.0       # sobrepaso respecto al destino
for k, (t0, dest) in enumerate(marks):
    t1 = marks[k + 1][0] if k + 1 < len(marks) else rows[-1][0] + 1
    seg = [(t, r, p) for t, r, p, u in rows if t0 < t <= t1]
    if not seg:
        continue
    rest.append(abs(seg[-1][1] - seg[-1][2]))
    start = seg[0][2]
    sign = 1 if dest > start else -1
    over = max(over, max(sign * (p - dest) for _, _, p in seg))
rms = (sum(e * e for e in moving) / max(1, len(moving))) ** 0.5
print(f"{tag}: err_max={max(moving):.2f}  err_rms={rms:.2f}  sobrepaso={max(0.0, over):.2f}  "
      f"err_parada_max={max(rest):.2f}  duty_max={max(abs(u) for *_, u in rows):.2f}  muestras={len(rows)}")
