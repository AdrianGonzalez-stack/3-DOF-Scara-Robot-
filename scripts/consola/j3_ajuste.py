"""Lanza pruebas de la app t17_j3_ajuste y resume el error de seguimiento de J3.

    pc\\.venv\\Scripts\\python.exe scripts\\consola\\j3_ajuste.py COM12 [--tag nombre] "k 0.0378 0.0486 0.00116 0.0123" "w 45 4 6"

- Las órdenes "ref", "w ..." y "m ..." esperan a la línea FIN de la app; "ref" responde "si" sola.
- Cada llamada añade su registro completo (con las muestras S,) a datos/raw/<fecha>_pruebas/j3_ajuste/<tag>.log
  y también a datos/raw/consola/sesion.log (sin las muestras).
- De las muestras calcula, para las ondas: el retardo que mejor explica el error y lo que queda al quitarlo.
- No reinicia la placa (no toca DTR/RTS).
"""
import datetime
import os
import sys
import time

import numpy as np
import serial

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
args = sys.argv[1:]
tag = "sesion"
if "--tag" in args:
    i = args.index("--tag")
    tag = args[i + 1]
    del args[i:i + 2]
port, cmds = args[0], args[1:]
d = os.path.join(ROOT, "datos", "raw", f"{datetime.date.today():%Y-%m-%d}_pruebas", "j3_ajuste")
os.makedirs(d, exist_ok=True)
full = open(os.path.join(d, tag + ".log"), "a", encoding="utf-8", buffering=1)
ses = open(os.path.join(ROOT, "datos", "raw", "consola", "sesion.log"), "a", encoding="utf-8", buffering=1)


def out(kind, text, show=True):
    line = f"{datetime.datetime.now():%H:%M:%S} {kind} {text}"
    full.write(line + "\n")
    if not text.startswith("S,"):
        ses.write(line + "\n")
        if show:
            print(line)


s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = port, 115200, 0.05, False, False
s.open()
time.sleep(0.2)
s.reset_input_buffer()
buf = b""


def listen(sec, until_fin=False):
    """Devuelve (líneas, muestras). Con until_fin espera a FIN (máx. sec)."""
    global buf
    end = time.time() + sec
    lines, samples = [], []
    while time.time() < end:
        buf += s.read(4096)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", "replace").rstrip("\r")
            if not line.strip():
                continue
            if line.startswith("S,"):
                out("<<<", line, show=False)
                try:
                    samples.append([float(x) for x in line.split(",")[1:5]])
                except ValueError:
                    pass
                continue
            if line.strip() == "FIN":
                out("<<<", line, show=False)
                return lines, samples, True
            out("<<<", line)
            lines.append(line)
    return lines, samples, not until_fin


def analyse(samples):
    a = np.array(samples)
    if len(a) < 60:
        return
    t, ref, pos, duty = a[:, 0] / 1000.0, a[:, 1], a[:, 2], a[:, 3]
    full_env = np.abs(ref).max()
    # tramo central (sin la entrada ni el apagado)
    m = (t > t[0] + 0.25 * (t[-1] - t[0])) & (t < t[0] + 0.70 * (t[-1] - t[0]))
    if m.sum() < 30 or full_env < 1:
        return
    best = None
    for tau in np.arange(0.0, 0.401, 0.005):
        e = pos[m] - np.interp(t[m] - tau, t, ref)
        r = float(np.sqrt(np.mean(e ** 2)))
        if best is None or r < best[1]:
            best = (tau, r, float(np.abs(e).max()))
    ea = ref - pos
    k = int(np.abs(ea).argmax())
    print(f"   error máximo de todo el registro: {ea[k]:+.2f}° en t = {t[k] - t[0]:.2f} s de {t[-1] - t[0]:.1f} (ref {ref[k]:+.1f}°, pos {pos[k]:+.1f}°, PWM {duty[k]:+.2f})")
    e0 = ref[m] - pos[m]
    print(f"   análisis: retardo {best[0] * 1000:.0f} ms explica el error; sin él quedan {best[1]:.2f}° rms y {best[2]:.2f}° máx. "
          f"(con él: {np.sqrt(np.mean(e0 ** 2)):.2f}° rms, {np.abs(e0).max():.2f}° máx.); "
          f"amplitud real/pedida {(pos[m].max() - pos[m].min()) / max(ref[m].max() - ref[m].min(), 1e-6):.3f}; "
          f"PWM medio |{np.abs(duty[m]).mean():.2f}|")


ok_all = True
for c in cmds:
    if c.startswith("@"):
        listen(float(c[1:]))
        continue
    s.write((c + "\n").encode("utf-8"))
    out(">>>", c)
    head = c.split()[0]
    if head == "ref":
        listen(1.0)
        s.write(b"si\n")
        out(">>>", "si")
        _, _, fin = listen(60, until_fin=True)
        ok_all &= fin
    elif head in ("w", "m", "t"):
        _, smp, fin = listen(90, until_fin=True)
        ok_all &= fin
        if head == "w":
            analyse(smp)
    else:
        listen(0.6)
s.close()
sys.exit(0 if ok_all else 2)
