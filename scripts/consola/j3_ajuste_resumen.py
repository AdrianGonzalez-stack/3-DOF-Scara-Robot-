"""Recalcula, a partir de las muestras S, de un registro de j3_ajuste.py, el error de cada prueba (comprobación
independiente del resumen R, que calcula la placa).

    pc\\.venv\\Scripts\\python.exe scripts\\consola\\j3_ajuste_resumen.py datos\\raw\\<fecha>_pruebas\\j3_ajuste\\06_velocidades.log
"""
import re
import sys

import numpy as np

tests, cur, z = [], None, 0
for line in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"\S+ (>>>|<<<) (.*)", line.rstrip("\n"))
    if not m:
        continue
    kind, text = m.groups()
    if kind == ">>>":
        if text.startswith("z "):
            z = int(float(text.split()[1]))
        if text.split()[0] in ("w", "m", "t"):
            cur = {"cmd": text, "z": z, "s": [], "r": ""}
            tests.append(cur)
    elif cur is not None:
        if text.startswith("S,"):
            try:
                cur["s"].append([float(x) for x in text.split(",")[1:5]])
            except ValueError:
                pass
        elif text.startswith("R,") and not cur["r"]:
            cur["r"] = text
        elif "ABORT" in text or "fault" in text:
            cur["r"] += " !! " + text

print(f"{'prueba':<18}{'Z':>2}{'v_ref_máx':>10}{'err_máx':>9}{'err_rms':>9}{'err_máx_central':>17}{'PWM_máx':>9}{'satura%':>9}  placa")
for t in tests:
    a = np.array(t["s"])
    if len(a) < 30:
        print(f"{t['cmd']:<18}{t['z']:>2}  sin muestras  {t['r'][:60]}")
        continue
    tt, ref, pos, duty = a[:, 0] / 1000, a[:, 1], a[:, 2], a[:, 3]
    e = ref - pos
    v = np.abs(np.gradient(ref, tt))
    c = (tt > tt[0] + 0.3 * (tt[-1] - tt[0])) & (tt < tt[0] + 0.65 * (tt[-1] - tt[0])) if t["cmd"][0] == "w" else np.ones(len(a), bool)
    rm = re.search(r"err_max=([\d.]+)", t["r"])
    bad = " ABORTADO" if ("ABORT" in t["r"] or "!!" in t["r"]) else ""
    print(f"{t['cmd']:<18}{t['z']:>2}{np.percentile(v, 99):>10.1f}{np.abs(e).max():>9.2f}{np.sqrt(np.mean(e[c] ** 2)):>9.2f}"
          f"{np.abs(e[c]).max():>17.2f}{np.abs(duty).max():>9.2f}{100 * np.mean(np.abs(duty) >= 0.945):>9.0f}  {rm.group(1) if rm else '-'}{bad}")
