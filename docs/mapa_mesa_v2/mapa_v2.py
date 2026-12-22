r"""Mapa de mesa v2 (PROPUESTA): búsqueda de las tres cogidas y la pila que más mueven J1 y J3, modelo de
tiempos del apilado y hoja A2 a escala 1:1.

    pc\.venv\Scripts\python.exe -X utf8 docs\mapa_mesa_v2\mapa_v2.py            # escribe en docs\mapa_mesa_v2\
    pc\.venv\Scripts\python.exe -X utf8 docs\mapa_mesa_v2\mapa_v2.py --out <carpeta> --raiz <raíz del proyecto>

No modifica nada de lo existente: importa pc/analysis/mapa_mesa.py (dibujo, páginas y mosaicos) y cambia sus
parámetros en memoria; lee las constantes de scripts/consola/apilar.py sin ejecutarlo y el registro de la pasada
de las 22:06 para validar el modelo de tiempos. No abre el puerto serie.

Todo lo que sale de aquí es una PROPUESTA calculada: los puntos guardados en el robot, las marcas de la mesa y
los resultados medidos corresponden a la disposición A4/B5/C6/F3.
"""
from __future__ import annotations

import argparse
import ast
import csv
import datetime
import itertools
import json
import math
import re
import shutil
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve()
ap = argparse.ArgumentParser()
ap.add_argument("--raiz", type=Path, default=None)
ap.add_argument("--out", type=Path, default=None)
ap.add_argument("--paso", type=float, default=5.0, help="rejilla de búsqueda [mm]")
ARGS = ap.parse_args()
ROOT = ARGS.raiz or next((p for p in AQUI.parents if (p / "pc" / "analysis" / "mapa_mesa.py").exists()), None)
if ROOT is None:
    sys.exit("no encuentro la raíz del proyecto: usa --raiz")
OUT = ARGS.out or ROOT / "docs" / "mapa_mesa_v2"
sys.path.insert(0, str(ROOT / "pc"))

from analysis import mapa_mesa as M  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Circle, Polygon as MplPolygon, Rectangle  # noqa: E402

# ------------------------------------------------------------------------------------------------ datos
L1, L3 = 200.0, 184.98
LIM = {"j1": (150.6, 200.7), "j2": (12.0, 246.6), "j3": (-110.4, 76.9)}      # límites blandos MEDIDOS
MARGEN = 3.0                                                                  # margen en J1 y J3 [°]
Q3_MIN = 30.0                                                                 # lejos de la singularidad
VMAX = (40.0, 4.0, 49.0)                                                      # docs/CALIBRACION.md
AMAX = (300.0, 20.0, 490.0)
PARK = (180.0, 70.0, 0.0)
PHI0 = M.PHI0
# Alturas, todas en «Z de pinza» (lo que se manda a J2; la punta de los dedos está a 32,4 + Z de la mesa)
PED_TOP = 15.0          # cara de apoyo del pedestal: la punta coge 10 mm por encima de la base del cubo (Z 25)
GUIA = 2.0              # guías del pedestal de recogida
CUBE = 25.0
BODY = 36.0             # el cuerpo de la pinza pasa 36 mm por encima de la punta (utillaje.Par.pinza_cuerpo)
R_BODY = 61.6           # radio del cuerpo de la pinza
R_CUBO = 45.0           # radio de «estar encima» de un cubo (criterio de apilar.py)
CODO_SOBRE_PUNTA = 77.0     # cara inferior del eslabón 1 sobre la punta (clouds.npz: Codo zmin 223,4 − TCP 146,4)
ANTEBRAZO_SOBRE_PUNTA = 95.0  # ídem antebrazo (241,4 − 146,4)
CLEAR = 4.0             # altura libre mínima (criterio de apilar.py)
R_PIE = 24.0            # pie del pedestal inscrito en Ø48
SEP = R_BODY + CUBE * math.sqrt(2) / 2 + 5.0   # 84,3: el cuerpo de la pinza no pisa el cubo vecino
T_CMD = 0.062           # respuesta de la placa a cada orden (registro de las 22:06)
T_GRIP = 0.686          # «grip open/close» más la espera de 0,6 s
T_REL = 1.469           # apertura lenta (11 pasos) más la espera de 0,4 s

try:
    from cad_tools import utillaje as U
    PIE, CAB = U._ped_secciones()
    OCHO = U.ocho
except Exception:  # noqa: BLE001
    PIE, CAB = (21.5, 21.5, 10.665, 10.665), (13.5, 14.5, 12.0, 13.0)

    def OCHO(ax, ay, cx, cy):
        return [(ax, -cy), (ax, cy), (cx, ay), (-cx, ay), (-ax, cy), (-ax, -cy), (-cx, -ay), (cx, -ay)]


def consts_apilar():
    """Constantes de scripts/consola/apilar.py leídas del código fuente (sin ejecutarlo)."""
    out = {}
    tree = ast.parse((ROOT / "scripts" / "consola" / "apilar.py").read_text(encoding="utf-8"))
    for n in tree.body:
        if isinstance(n, ast.Assign):
            try:
                val = ast.literal_eval(n.value)
            except Exception:  # noqa: BLE001
                continue
            for t in n.targets:
                if isinstance(t, ast.Name):
                    out[t.id] = val
                elif isinstance(t, ast.Tuple) and isinstance(val, tuple):
                    for tt, vv in zip(t.elts, val):
                        out[tt.id] = vv
    return out


AP = consts_apilar()
PAR0 = dict(Z_GRIP=AP["Z_GRIP"], PICK_APP=AP["PICK_APP"], LIFT=AP["LIFT"], PILE_APP=AP["PILE_APP"],
            RETREAT=AP["RETREAT"], FINE=AP["FINE"], FINO=50, SPEED=100)
PAR_CORTO = dict(PAR0, PICK_APP=19.0, LIFT=6.0, PILE_APP=6.0, RETREAT=19.0, FINE=4.0)


def es(v, n=1):
    return f"{v:.{n}f}".replace(".", ",")


# ------------------------------------------------------------------------------------------------ cinemática
def fk(q1, q3):
    a, b = math.radians(q1), math.radians(q1 + q3)
    return L1 * math.cos(a) + L3 * math.cos(b), L1 * math.sin(a) + L3 * math.sin(b)


def ik(x, y, codo):
    c = (x * x + y * y - L1 * L1 - L3 * L3) / (2 * L1 * L3)
    if abs(c) > 1:
        return None
    q3 = math.degrees(math.acos(c)) * (1 if codo == "+" else -1)
    q1 = math.degrees(math.atan2(y, x) - math.atan2(L3 * math.sin(math.radians(q3)), L1 + L3 * math.cos(math.radians(q3))))
    return q1 % 360.0, q3


def punto(x, y, codo, nombre=""):
    q1, q3 = ik(x, y, codo)
    psi = (q1 + q3 + PHI0) % 180.0
    return dict(name=nombre, x=float(x), y=float(y), elbow=codo, q1=q1, q3=q3, psi=psi, yaw=M.wrap90(q1 + q3 + PHI0))


def punto_q(q1, q3, nombre=""):
    x, y = fk(q1, q3)
    return dict(name=nombre, x=x, y=y, elbow="+" if q3 > 0 else "-", q1=q1, q3=q3, psi=(q1 + q3 + PHI0) % 180.0,
                yaw=M.wrap90(q1 + q3 + PHI0))


# ------------------------------------------------------------------------------------------------ tiempos
def perfil(d, speed=100):
    """Planificador del firmware (Trajectory.cpp, startJoint): un perfil trapezoidal común en s ∈ [0, 1].
    Devuelve (T, V) con V la velocidad de crucero de s [1/s]; el eje i va a |d_i|·V."""
    k = speed / 100.0
    vl = al = 1e12
    for i in range(3):
        ad = abs(d[i])
        if ad > 1e-9:
            vl, al = min(vl, VMAX[i] * k / ad), min(al, AMAX[i] * k / ad)
    if vl > 1e11:
        return 0.0, 0.0
    if vl * vl / al >= 1.0:
        ta = math.sqrt(1.0 / al)
        return 2 * ta, al * ta
    return 1.0 / vl + vl / al, vl


def z_en(t, speed=100):
    """Milímetros de Z que caben en un tiempo t (perfil trapezoidal)."""
    v, a = VMAX[1] * speed / 100.0, AMAX[1] * speed / 100.0
    return v * (t - v / a) if t >= 2 * v / a else a * (t / 2) ** 2


class Escena:
    """Disposición: tres cogidas (en el orden en que se cogen), pila y altura extra de cada pedestal de cogida."""

    def __init__(self, cogidas, pila, extra=(0.0, 0.0, 0.0)):
        self.cog, self.pila, self.extra = list(cogidas), pila, list(extra)


def secuencia(esc, par, modo="actual"):
    """Pasos del apilado y simulación. modo «actual»: igual que apilar.py. modo «hibrido»: en cada traslado
    que Z alarga, Z hace sola la parte que no cabe y el `movej` dura lo que piden J1/J3 (va antes del traslado
    al subir y después al bajar). Devuelve (pasos, resumen)."""
    st, cur = [], list(PARK)
    resting = {i: True for i in range(3)}
    pile_n, holding = 0, False
    fallos, libres = [], []

    def obst():
        o = []
        for i, p in enumerate(esc.cog):
            top = PED_TOP + esc.extra[i] + (CUBE if resting[i] else GUIA)
            o.append(((p["x"], p["y"]), top, f"cogida {p['name']}" + (" (cubo)" if resting[i] else " (pedestal)")))
        o.append(((esc.pila["x"], esc.pila["y"]), PED_TOP + pile_n * CUBE, "pila"))
        return o

    def libre(a, b):
        """Altura libre mínima del movej a -> b sobre cubos, pedestales y pila."""
        peor = (1e9, "")
        low = -10.0 if holding else 0.0
        for i in range(121):
            u = i / 120.0
            q = [a[j] + u * (b[j] - a[j]) for j in range(3)]
            x, y = fk(q[0], q[2])
            for (ox, oy), top, name in obst():
                d = math.hypot(x - ox, y - oy)
                c = None
                if d < R_CUBO:
                    c = q[1] + low - top
                elif d < R_BODY + CUBE * math.sqrt(2) / 2:
                    c = q[1] + BODY - top
                if c is not None and c < peor[0]:
                    peor = (c, name)
        return peor

    def add(kind, tgt, speed, fase):
        nonlocal cur
        d = [tgt[j] - cur[j] for j in range(3)]
        T, V = perfil(d, speed)
        txy, _ = perfil([d[0], 0.0, d[2]], speed)
        tz, _ = perfil([0.0, d[1], 0.0], speed)
        for n, v in zip(("j1", "j2", "j3"), tgt):
            if not (LIM[n][0] - 1e-6 <= v <= LIM[n][1] + 1e-6):
                fallos.append(f"{n} = {v:.2f} fuera de límites")
        if kind == "movej":
            c = libre(cur, tgt)
            if c[0] < 1e8:
                libres.append((c[0], c[1], fase))
            if c[0] < CLEAR - 1e-6:
                fallos.append(f"altura libre {c[0]:.1f} mm sobre {c[1]} ({fase})")
        st.append(dict(kind=kind, a=list(cur), b=list(tgt), speed=speed, T=T, V=V, txy=txy, tz=tz, fase=fase, d=d))
        cur = list(tgt)

    def traslado(q1, z, q3, fase):
        tgt = [q1, z, q3]
        if modo == "actual":
            return add("movej", tgt, par["SPEED"], fase)
        d = [tgt[j] - cur[j] for j in range(3)]
        txy, _ = perfil([d[0], 0.0, d[2]], par["SPEED"])
        cabe = z_en(txy, par["SPEED"])
        if abs(d[1]) <= cabe + 1e-9:
            if libre(cur, tgt)[0] >= CLEAR:
                return add("movej", tgt, par["SPEED"], fase)
            cabe = abs(d[1])
        sg = 1.0 if d[1] > 0 else -1.0
        for f in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0):
            dz = min(cabe * f, abs(d[1]))
            if sg > 0:      # subir: primero Z sola, luego el traslado acabando de subir
                a = [cur[0], z - dz, cur[2]]
                ok = libre(a, tgt)[0] >= CLEAR
            else:           # bajar: primero el traslado empezando a bajar, luego Z sola
                a = [q1, cur[1] - dz, q3]
                ok = libre(cur, a)[0] >= CLEAR
            if ok or f == 0.0:
                break
        if sg > 0:
            if abs(a[1] - cur[1]) > 1e-9:
                add("z", a, par["SPEED"], fase)
            add("movej", tgt, par["SPEED"], fase)
        else:
            add("movej", a, par["SPEED"], fase)
            if abs(z - a[1]) > 1e-9:
                add("z", tgt, par["SPEED"], fase)

    def zmov(z, speed, fase):
        add("z", [cur[0], z, cur[2]], speed, fase)

    st.append(dict(kind="grip", T=T_GRIP, fase="inicio"))
    for n, p in enumerate(esc.cog):
        zg = par["Z_GRIP"] + esc.extra[n]
        zrel = par["Z_GRIP"] + n * CUBE
        traslado(p["q1"], zg + par["PICK_APP"], p["q3"], "ir")
        zmov(zg + par["FINE"], par["SPEED"], "bajar")
        zmov(zg, par["FINO"], "bajar")
        holding, resting[n] = True, False
        st.append(dict(kind="grip", T=T_GRIP, fase="coger"))
        zmov(zg + par["LIFT"], par["SPEED"], "transportar")   # en modo híbrido se funde con la subida previa al traslado
        traslado(esc.pila["q1"], zrel + par["PILE_APP"], esc.pila["q3"], "transportar")
        zmov(zrel, par["FINO"], "posar")
        holding, pile_n = False, pile_n + 1
        st.append(dict(kind="grip", T=T_REL, fase="posar"))
        zmov(zrel + par["RETREAT"], par["SPEED"], "retirar")
    traslado(PARK[0], max(PARK[1], cur[1]), PARK[2], "reposo")

    if modo != "actual":    # fundir tramos de Z consecutivos a la misma velocidad
        out = []
        for s in st:
            if out and s["kind"] == "z" and out[-1]["kind"] == "z" and out[-1]["speed"] == s["speed"] \
                    and (s["b"][1] - s["a"][1]) * (out[-1]["b"][1] - out[-1]["a"][1]) > 0:
                prev = out[-1]
                prev["b"] = s["b"]
                prev["d"] = [prev["b"][j] - prev["a"][j] for j in range(3)]
                prev["T"], prev["V"] = perfil(prev["d"], prev["speed"])
                prev["tz"] = prev["T"]
                continue
            out.append(s)
        st = out

    # tiempos
    speed = None
    r = dict(total=0.0, z_sola=0.0, movej_z=0.0, movej_xy=0.0, pinza=0.0, ordenes=0.0, z_mueve=0.0, j13_mueve=0.0,
             mm_z=0.0, fases={}, fallos=fallos, libres=libres, n_ordenes=0)
    v1 = v3 = 0.0
    for s in st:
        t = s["T"]
        if s["kind"] == "grip":
            r["pinza"] += t
        else:
            ov = T_CMD + (T_CMD if s["speed"] != speed else 0.0)
            speed = s["speed"]
            r["ordenes"] += ov
            r["n_ordenes"] += 1
            r["mm_z"] += abs(s["d"][1])
            if s["kind"] == "z":
                r["z_sola"] += t
            elif s["tz"] > s["txy"] + 1e-9:
                r["movej_z"] += t
            else:
                r["movej_xy"] += t
            if abs(s["d"][1]) > 1e-9:
                r["z_mueve"] += t
            if s["kind"] == "movej":
                r["j13_mueve"] += t
                v1, v3 = max(v1, abs(s["d"][0]) * s["V"]), max(v3, abs(s["d"][2]) * s["V"])
            t += ov
        r["total"] += t
        r["fases"][s["fase"]] = r["fases"].get(s["fase"], 0.0) + t
    r["v1"], r["v3"] = v1, v3
    return st, r


def traslados(st):
    """Un renglón por `movej`: recorridos, duración y velocidad de crucero de J1 y J3."""
    out = []
    for s in st:
        if s["kind"] == "movej":
            out.append(dict(fase=s["fase"], dj1=abs(s["d"][0]), dj3=abs(s["d"][2]), dz=s["d"][1], T=s["T"],
                            v1=abs(s["d"][0]) * s["V"], v3=abs(s["d"][2]) * s["V"],
                            dxy=math.hypot(fk(s["a"][0], s["a"][2])[0] - fk(s["b"][0], s["b"][2])[0],
                                           fk(s["a"][0], s["a"][2])[1] - fk(s["b"][0], s["b"][2])[1]),
                            limita="Z" if s["tz"] > s["txy"] + 1e-9 else ("J1" if abs(s["d"][0]) / VMAX[0] > abs(s["d"][2]) / VMAX[2] else "J3")))
    return out


# ------------------------------------------------------------------------------------------------ validación
def validar_modelo():
    log = ROOT / "datos" / "raw" / "2026-12-13_pruebas" / "apilar_2206.log"
    num = json.loads((ROOT / "docs" / "imagenes_2026-12-13" / "graficas" / "numeros_apilado.json").read_text(encoding="utf-8"))
    actual = Escena([punto_q(*AP["PICK"][k], f"{k}") for k in (3, 2, 1)], punto_q(*AP["PILE"], "pila"))
    st, r = secuencia(actual, PAR0, "actual")
    res = dict(total_modelo=r["total"], total_medido=num["compare"]["stream_span_s_100"], r=r, st=st, esc=actual)
    mod_t = [s["T"] for s in st if s["kind"] != "grip"]
    if log.exists():
        txt = log.read_text(encoding="utf-8", errors="replace")
        med_t = [float(x) for x in re.findall(r"<<< ok t=([\d.]+)", txt)]
        res["n_mov"] = (len(mod_t), len(med_t))
        if len(mod_t) == len(med_t):
            res["err_mov"] = max(abs(a - b) for a, b in zip(mod_t, med_t))
    ph = num["phases_100"]
    med = {k: sum(p[k] for p in ph) for k in ("go", "lower", "grip", "carry", "place", "retreat")}
    nom = dict(go="ir", lower="bajar", grip="coger", carry="transportar", place="posar", retreat="retirar")
    res["fases"] = [(nom[k], med[k], r["fases"].get(nom[k], 0.0)) for k in med]
    res["medido_speed"] = num["speed"]
    return res


# ------------------------------------------------------------------------------------------------ búsqueda
J1R = (LIM["j1"][0] + MARGEN, LIM["j1"][1] - MARGEN)
J3R = (LIM["j3"][0] + MARGEN, LIM["j3"][1] - MARGEN)
N1, N3, ND = J1R[1] - J1R[0], J3R[1] - J3R[0], 500.0     # normalización de la nota
W1, W3, WD = 0.4, 0.4, 0.2


def candidatos(paso, home=True, q3min=Q3_MIN):
    g = M.K.Geometry.load()
    hx, hy = fk(M.HOME_SAFE[0], M.HOME_SAFE[1])
    out = []
    xs = np.arange(-math.floor((M.V1 - 5 - R_PIE) / paso) * paso, -80 + 1e-9, paso)
    ys = np.arange(-math.floor((M.U1 - 5 - R_PIE) / paso) * paso, math.floor((M.U1 - 5 - R_PIE) / paso) * paso + 1e-9, paso)
    for x in xs:
        for y in ys:
            if M.K.in_keepout(g, x, y, -1e6):
                continue
            if home and math.hypot(x - hx, y - hy) < M.GRIPPER_R + R_PIE + 3:
                continue
            for codo in "+-":
                q = ik(x, y, codo)
                if q is None:
                    continue
                q1, q3 = q
                if J1R[0] <= q1 <= J1R[1] and J3R[0] <= q3 <= J3R[1] and abs(q3) >= q3min:
                    out.append(punto(x, y, codo))
    return out


def nota_par(a, b):
    return (W1 * abs(a["q1"] - b["q1"]) / N1 + W3 * abs(a["q3"] - b["q3"]) / N3
            + WD * math.hypot(a["x"] - b["x"], a["y"] - b["y"]) / ND)


def nota(cog, pila):
    return sum(nota_par(c, pila) for c in cog) / 3.0


def buscar(cands, sep=SEP):
    """Para cada pila candidata, el mejor trío de cogidas (separadas ≥ sep entre sí y de la pila)."""
    n = len(cands)
    X = np.array([[c["x"], c["y"]] for c in cands])
    Q1 = np.array([c["q1"] for c in cands])
    Q3 = np.array([c["q3"] for c in cands])
    D = np.hypot(X[:, None, 0] - X[None, :, 0], X[:, None, 1] - X[None, :, 1])
    res = []
    for p in range(n):
        s = W1 * np.abs(Q1 - Q1[p]) / N1 + W3 * np.abs(Q3 - Q3[p]) / N3 + WD * D[p] / ND
        idx = [i for i in np.argsort(-s) if D[p, i] >= sep]
        best = (-1.0, None)
        for ia, a in enumerate(idx):
            if 3 * s[a] <= best[0]:
                break
            for ib in range(ia + 1, len(idx)):
                b = idx[ib]
                if s[a] + 2 * s[b] <= best[0]:
                    break
                if D[a, b] < sep:
                    continue
                for ic in range(ib + 1, len(idx)):
                    c = idx[ic]
                    tot = s[a] + s[b] + s[c]
                    if tot <= best[0]:
                        break
                    if D[a, c] >= sep and D[b, c] >= sep:
                        best = (tot, (a, b, c))
                        break
        if best[1]:
            res.append((best[0] / 3.0, p, best[1]))
    res.sort(key=lambda t: -t[0])
    return res


def mejor_orden(cog, pila):
    """Orden de cogida con el que el programa ACTUAL (sin tocar alturas) pasa las comprobaciones; el más rápido."""
    best = None
    for perm in itertools.permutations(range(3)):
        esc = Escena([cog[i] for i in perm], pila)
        _, r = secuencia(esc, PAR0, "actual")
        if not r["fallos"] and (best is None or r["total"] < best[0]):
            best = (r["total"], perm)
    return best


def familia(cog, pila):
    return pila["elbow"] + "|" + "".join(sorted(c["elbow"] for c in cog))


def elegir(cands, res, n_fam=3, tope=10 ** 9):
    """Recorre las pilas de mejor a peor nota y se queda con la primera disposición válida de cada familia de codos."""
    fam = {}
    for sc, p, tri in res[:tope]:
        cog, pila = [cands[i] for i in tri], cands[p]
        f = familia(cog, pila)
        if f in fam:
            continue
        o = mejor_orden(cog, pila)
        if o is None:
            continue
        fam[f] = dict(nota=sc, cog=[dict(cog[i]) for i in o[1]], pila=dict(pila), t=o[0])
        if len(fam) >= n_fam:
            break
    return sorted(fam.items(), key=lambda kv: -kv[1]["nota"])


# ------------------------------------------------------------------------------------------------ mapa
class MapaV2(M.Mapa):
    def __init__(self, puntos, actuales):
        super().__init__(CUBE, 50.0, LIM["j1"], LIM["j3"])
        g = self.g
        keep = M.box(g.keep_xmin, g.keep_ymin, g.keep_xmax, g.keep_ymax)
        self.zone = {"+": M.branch(g, *J1R, Q3_MIN, J3R[1]).difference(keep),
                     "-": M.branch(g, *J1R, J3R[0], -Q3_MIN).difference(keep)}
        self.slots = puntos
        self.actuales = actuales

    def _example_points(self):
        return []

    def draw_templates(self, ax):
        return

    def draw(self, ax, view, detail=True, only_inside=False):
        super().draw(ax, view, detail=detail, only_inside=only_inside)
        t = dict(clip_on=True, zorder=6)
        for s in self.actuales:                      # disposición actual, en gris, como referencia
            psi = math.radians(s["psi"])
            ex, ey = (math.cos(psi), math.sin(psi)), (-math.sin(psi), math.cos(psi))
            h = self.cubo / 2
            pts = [M.uv(s["x"] + a * ex[0] + b * ey[0], s["y"] + a * ex[1] + b * ey[1]) for a, b in ((-h, -h), (h, -h), (h, h), (-h, h))]
            ax.add_patch(MplPolygon(pts, closed=True, fill=False, ec="#9a9a9a", lw=0.6, ls=(0, (3, 2)), zorder=3))
            ax.text(s["y"], -s["x"], s["name"], fontsize=6, color="#8a8a8a", ha="center", va="center", **t)
        for s in self.slots:
            col = M.A["azul"] if s["elbow"] == "+" else M.A["naranja"]
            psi = math.radians(s["psi"])
            c, sn = math.cos(psi), math.sin(psi)
            for sec, lw, ls in ((PIE, 0.9, "-"), (CAB, 0.5, (0, (2, 1.5)))):
                pts = [M.uv(s["x"] + a * c - b * sn, s["y"] + a * sn + b * c) for a, b in OCHO(*sec)]
                ax.add_patch(MplPolygon(pts, closed=True, fill=False, ec=col, lw=lw, ls=ls, zorder=3))
            ax.add_patch(Circle(M.uv(s["x"], s["y"]), R_PIE, fill=False, ec=col, lw=0.3, ls=(0, (1, 2)), zorder=3))
            for k in range(4):                      # marcas de centrado del pie, sobre los ejes del mapa
                a = k * math.pi / 2
                ax.plot([s["y"] + 26 * math.cos(a), s["y"] + 31 * math.cos(a)], [-s["x"] + 26 * math.sin(a), -s["x"] + 31 * math.sin(a)],
                        color=col, lw=0.6, zorder=4)
            arriba = s["x"] > -130
            ax.text(s["y"], -s["x"] + (33 if arriba else -33),
                    f"{s['rotulo']}\nJ1 {es(s['q1'], 2)}° · J3 {'+' if s['q3'] > 0 else ''}{es(s['q3'], 2)}°\ngiro del cubo {'+' if s['yaw'] > 0 else ''}{es(s['yaw'])}°",
                    fontsize=5.4, color="#222222", ha="center", va="bottom" if arriba else "top", linespacing=1.35,
                    bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.8), **t)

    def legend(self, ax):
        t = dict(clip_on=True, zorder=7, bbox=dict(fc="white", ec="none", alpha=0.9, pad=1.2))
        hoy = datetime.date.today().strftime("%d/%m/%Y")
        u, v = M.U0 + 26, 52.0
        ax.text(u, v, "MAPA DE MESA v2 · robot SCARA R-P-R · PROPUESTA", fontsize=12, weight="bold", ha="left", va="top", **t)
        ax.text(u, v - 9, "Escala 1:1 · imprimir al 100 % (sin «ajustar a la página») · comprobar las dos reglas de 100 mm",
                fontsize=6.6, ha="left", va="top", **t)
        steps = [
            "PROPUESTA SIN PROBAR: el robot tiene guardados y marcados en la mesa A4, B5, C6 y F3 (en gris).",
            "1. Fija la hoja a la mesa con la base del robot en su rectángulo (esquinas rojas).",
            "2. Pedestales: el pie (octógono de trazo continuo, inscrito en el círculo de Ø48) va centrado en la cruz,",
            "   girado como está dibujado; el octógono de trazos es la cabeza y el cuadrado, el cubo con su giro.",
            "3. Los lados gruesos del cubo son las caras que cogen las mordazas; los rectángulos grises, los dedos abiertos.",
            "4. Orden de cogida: R3, R2, R1 (el mismo «--orden 3,2,1» del programa). Azul = codo +; naranja = codo −.",
            "5. Antes de usarla: llevar el robot a cada punto (J1, J3 de la etiqueta), comprobar que cae en su cruz y",
            "   hacer una pasada de prueba despacio. Posturas: puntos.csv. Criterio y tiempos: LEEME.md.",
        ]
        ax.text(u, v - 17, "\n".join(steps), fontsize=5.9, ha="left", va="top", linespacing=1.45, **t)
        info = [
            "Cinemática nominal (L1 = 200, L3 = 184,98 mm) con los LÍMITES MEDIDOS del robot.",
            f"J1: {es(LIM['j1'][0])}°…{es(LIM['j1'][1])}° · J3: {es(LIM['j3'][0])}°…+{es(LIM['j3'][1])}° (línea de trazos) · puntos con {MARGEN:g}° de margen y |J3| ≥ {Q3_MIN:g}°.",
            "Marco {0}: origen en el eje de J1; −X hacia arriba; +Y a la derecha. J1 sin calibrar en absoluto:",
            "los puntos reales se enseñan con el robot sobre las cruces.",
            f"Cubo de {self.cubo:g} mm · mordazas a {es(PHI0, 2)}° del antebrazo · HOME: círculo del mapa original.",
            f"docs/mapa_mesa_v2/mapa_v2.py · {hoy}",
        ]
        ax.text(M.U1 - 10, 52, "\n".join(info), fontsize=5.9, ha="right", va="top", linespacing=1.45, **t)
        for (ua, va, du, dv) in REGLAS:
            ax.plot([ua, ua + 100 * du], [va, va + 100 * dv], color="black", lw=0.8, zorder=7)
            for k in range(0, 101, 10):
                Lr = 3.0 if k % 50 else 5.0
                ax.plot([ua + k * du, ua + k * du + Lr * dv], [va + k * dv, va + k * dv + Lr * du], color="black", lw=0.6, zorder=7)
            if du:
                ax.text(ua + 50, va - 2, "100 mm", fontsize=6, ha="center", va="top", **t)
            else:
                ax.text(ua - 2, va + 50, "100 mm", fontsize=6, ha="right", va="center", rotation=90, **t)


REGLAS = ((M.U1 - 125, -14.0, 1, 0), (M.U0 + 13, -20.0, 0, 1))


def comprobar_pdf(path):
    """Tamaño de página y longitud de las reglas de 100 mm leídos del PDF (independiente de matplotlib)."""
    from pypdf import PdfReader
    pg = PdfReader(str(path)).pages[0]
    w, h = float(pg.mediabox.width) * 25.4 / 72, float(pg.mediabox.height) * 25.4 / 72
    data = pg.get_contents().get_data().decode("latin-1")
    seg = re.findall(r"(-?[\d.]+) (-?[\d.]+) m\s+(-?[\d.]+) (-?[\d.]+) l\s", data)
    reglas = []
    for (ua, va, du, dv) in REGLAS:
        x0, y0 = (ua - M.U0) * 72 / 25.4, (va - M.V0) * 72 / 25.4
        for s in seg:
            a, b, c, d = map(float, s)
            if abs(a - x0) < 0.3 and abs(b - y0) < 0.3 and math.hypot(c - a, d - b) > 200:
                reglas.append(math.hypot(c - a, d - b) * 25.4 / 72)
                break
    return w, h, reglas


# ------------------------------------------------------------------------------------------------ figuras
C_ACT, C_NEW = "#6b7280", "#1f5fa8"
C_T = {"z_sola": "#1f5fa8", "movej_z": "#2a9d8f", "movej_xy": "#c05a00", "pinza": "#8a8a8a"}


def planta(ax, esc, titulo, col):
    ax.set_aspect("equal")
    ax.set_xlim(M.U0, M.U1)
    ax.set_ylim(M.V0, M.V1)
    ax.axis("off")
    ax.add_patch(Rectangle((M.U0, M.V0), M.SHEET_W, M.SHEET_H, fill=False, ec="#999999", lw=0.6))
    bx0, bx1, by0, by1 = M.BASE
    ax.add_patch(Rectangle((by0, -bx1), by1 - by0, bx1 - bx0, fc="#eeeeee", ec="black", lw=1.0))
    ax.text(0, 12, "base", fontsize=7, ha="center", color="#555555")
    q1s = [p["q1"] for p in esc.cog + [esc.pila]]
    for q1 in np.linspace(min(q1s), max(q1s), 40):   # abanico de J1 barrido
        ex, ey = L1 * math.cos(math.radians(q1)), L1 * math.sin(math.radians(q1))
        ax.plot([0, ey], [0, -ex], color=col, lw=0.5, alpha=0.18)
    seq = [dict(q1=PARK[0], q3=PARK[2])]
    for p in esc.cog:
        seq += [p, esc.pila]
    for a, b in zip(seq[:-1], seq[1:]):              # trayectoria de la punta en cada movej (lineal en articulares)
        xy = [fk(a["q1"] + u * (b["q1"] - a["q1"]), a["q3"] + u * (b["q3"] - a["q3"])) for u in np.linspace(0, 1, 60)]
        ax.plot([p[1] for p in xy], [-p[0] for p in xy], color=col, lw=1.2, alpha=0.75)
    for p in esc.cog + [esc.pila]:
        ex, ey = L1 * math.cos(math.radians(p["q1"])), L1 * math.sin(math.radians(p["q1"]))
        ax.plot([0, ey, p["y"]], [0, -ex, -p["x"]], color="#333333", lw=1.6, solid_capstyle="round", alpha=0.8)
        ax.plot([ey], [-ex], marker="o", ms=4, color="#333333")
        ax.add_patch(Circle((p["y"], -p["x"]), R_PIE, fc="white", ec=col, lw=1.4, zorder=5))
        ax.text(p["y"], -p["x"], p["name"], fontsize=7, weight="bold", ha="center", va="center", zorder=6, color="#111111")
    ax.plot([0], [0], marker="o", ms=6, color="black")
    ax.set_title(titulo, fontsize=10, loc="left", color="#111111")


def figura_comparativa(path, actual, nueva, st_a, st_n):
    fig = plt.figure(figsize=(13.5, 9.6), dpi=130)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.45, 1.0], hspace=0.16, wspace=0.08, left=0.05, right=0.985, top=0.93, bottom=0.07)
    ta, tn = traslados(st_a), traslados(st_n)
    s1a, s3a = sum(t["dj1"] for t in ta), sum(t["dj3"] for t in ta)
    s1n, s3n = sum(t["dj1"] for t in tn), sum(t["dj3"] for t in tn)
    planta(fig.add_subplot(gs[0, 0]), actual, f"Actual (A4, B5, C6 → F3): J1 recorre {s1a:.0f}° y J3 {s3a:.0f}° en toda la tarea".replace(".", ","), C_ACT)
    planta(fig.add_subplot(gs[0, 1]), nueva, f"Propuesta (R3, R2, R1 → PILA): J1 recorre {s1n:.0f}° y J3 {s3n:.0f}°".replace(".", ","), C_NEW)
    etiquetas = ["reposo\n→ 1.ª", "1.ª\n→ pila", "pila\n→ 2.ª", "2.ª\n→ pila", "pila\n→ 3.ª", "3.ª\n→ pila", "pila\n→ reposo"]
    for k, (key, nom, tope) in enumerate((("dj1", "Recorrido de J1 por traslado [°]", LIM["j1"][1] - LIM["j1"][0]),
                                          ("dj3", "Recorrido de J3 por traslado [°]", LIM["j3"][1] - LIM["j3"][0]))):
        ax = fig.add_subplot(gs[1, k])
        x = np.arange(7)
        va, vn = [t[key] for t in ta], [t[key] for t in tn]
        ax.bar(x - 0.19, va, 0.36, color=C_ACT, label="actual")
        ax.bar(x + 0.19, vn, 0.36, color=C_NEW, label="propuesta")
        for xi, (a, b) in enumerate(zip(va, vn)):
            ax.text(xi - 0.19, a + tope * 0.012, f"{a:.0f}", ha="center", va="bottom", fontsize=7.5, color="#333333")
            ax.text(xi + 0.19, b + tope * 0.012, f"{b:.0f}", ha="center", va="bottom", fontsize=7.5, color="#333333")
        ax.axhline(tope, color="#999999", lw=0.8, ls=(0, (4, 3)))
        ax.text(6.45, tope * 0.985, f"carrera entre límites blandos: {tope:.1f}°".replace(".", ","), fontsize=7.5, color="#555555", ha="right", va="top")
        ax.set_xticks(x)
        ax.set_xticklabels(etiquetas, fontsize=8)
        ax.set_ylim(0, tope * 1.08)
        ax.set_title(nom, fontsize=10, loc="left", color="#111111")
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_color("#999999")
        ax.spines["bottom"].set_color("#999999")
        ax.tick_params(colors="#444444", length=0)
        ax.yaxis.grid(True, color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
        if k == 0:
            ax.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=2)
    fig.suptitle("Disposición actual frente a la propuesta (cálculo; la propuesta no está probada en el robot)", fontsize=11.5, x=0.05, ha="left")
    fig.savefig(path)
    plt.close(fig)


def figura_tiempos(path, filas):
    """filas: (rótulo, resumen). Barras apiladas horizontales por tipo de tiempo."""
    fig, ax = plt.subplots(figsize=(13.5, 0.52 * len(filas) + 1.6), dpi=130)
    fig.subplots_adjust(left=0.44, right=0.965, top=0.86, bottom=0.12)
    nombres = {"z_sola": "Z sola (tramos verticales)", "movej_z": "traslado alargado por Z", "movej_xy": "traslado a ritmo de J1/J3",
               "pinza": "pinza y órdenes"}
    y = np.arange(len(filas))[::-1]
    left = np.zeros(len(filas))
    for key in ("z_sola", "movej_z", "movej_xy", "pinza"):
        v = np.array([r[key] + (r["ordenes"] if key == "pinza" else 0.0) for _, r in filas])
        ax.barh(y, v, left=left, height=0.62, color=C_T[key], edgecolor="white", linewidth=1.5, label=nombres[key])
        left += v
    for yi, (_, r) in zip(y, filas):
        ax.text(r["total"] + 1.0, yi, f"{r['total']:.0f} s", va="center", fontsize=8.5, color="#222222")
    ax.set_yticks(y)
    ax.set_yticklabels([f[0] for f in filas], fontsize=8.5)
    ax.set_xlabel("tiempo estimado de la tarea [s]", fontsize=9, color="#444444")
    ax.set_xlim(0, max(r["total"] for _, r in filas) * 1.08)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color("#999999")
    ax.tick_params(colors="#444444", length=0)
    ax.xaxis.grid(True, color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8.5, ncol=4, loc="lower left", bbox_to_anchor=(-0.78, 1.01))
    fig.savefig(path)
    plt.close(fig)


# ------------------------------------------------------------------------------------------------ principal
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    val = validar_modelo()
    actual = val["esc"]
    for p, nm in zip(actual.cog, ("C6", "B5", "A4")):
        p["name"] = nm
    actual.pila["name"] = "F3"
    print(f"modelo: {val['total_modelo']:.1f} s frente a {val['total_medido']} s medidos; movimientos {val.get('n_mov')}, "
          f"error máximo por movimiento {val.get('err_mov', float('nan')):.3f} s")

    # --- búsqueda
    cands = candidatos(ARGS.paso)
    res = buscar(cands)
    fams = elegir(cands, res)
    print(f"candidatos: {len(cands)} · pilas con trío válido: {len(res)}")
    for f, d in fams:
        print(f"  familia {f}: nota {d['nota']:.3f}  pila ({d['pila']['x']:.0f},{d['pila']['y']:.0f})  cogidas "
              + " ".join(f"({c['x']:.0f},{c['y']:.0f}){c['elbow']}" for c in d["cog"]) + f"  t {d['t']:.1f}")
    sens = {}
    for nombre, kw_c, sep in (("separación entre pedestales de 50 mm en vez de 84", {}, 50.0),
                              ("sin excluir el círculo HOME", {"home": False}, SEP),
                              ("J3 a 15° o más de la postura estirada, en vez de 30°", {"q3min": 15.0}, SEP)):
        cc = candidatos(ARGS.paso, **kw_c)
        rr = buscar(cc, sep)
        sens[nombre] = rr[0][0] if rr else float("nan")
    # empate (menos de 0,01 de nota): se prefiere la familia de la disposición ya enseñada (pila con codo −, cogidas con codo +)
    best = next((d for f, d in fams if f == "-|+++" and d["nota"] >= fams[0][1]["nota"] - 0.01), fams[0][1])
    n_best = [d for _, d in fams].index(best) + 1
    nombres = ("R3", "R2", "R1")
    for c, nm in zip(best["cog"], nombres):
        c["name"] = nm
    best["pila"]["name"] = "PILA"
    nueva = Escena(best["cog"], best["pila"])
    # ángulos redondeados a 2 decimales, como se escribirían en apilar.py; comprobación con cinemática directa
    fk_err = []
    for p in nueva.cog + [nueva.pila]:
        x, y = fk(round(p["q1"], 2), round(p["q3"], 2))
        fk_err.append((p["name"], math.hypot(x - p["x"], y - p["y"])))

    # --- escenarios de tiempo
    def esc_var(esc, extra):
        return Escena(esc.cog, esc.pila, extra)

    ESC = (0.0, 25.0, 50.0)
    casos = [("programa actual", PAR0, "actual", False),
             ("A · traslados a velocidad plena de J1/J3 (Z aparte)", PAR0, "hibrido", False),
             ("B · aproximaciones cortas", PAR_CORTO, "actual", False),
             ("A + B", PAR_CORTO, "hibrido", False),
             ("C · pedestales escalonados 0/25/50 (imprimir)", PAR0, "actual", True),
             ("A + B + C", PAR_CORTO, "hibrido", True)]
    tabla = {}
    for nom_l, esc in (("actual", actual), ("propuesta", nueva)):
        for nom, par, modo, escal in casos:
            e = esc_var(esc, ESC) if escal else esc
            st, r = secuencia(e, par, modo)
            tabla[(nom_l, nom)] = (st, r)
    # variante «Z constante pura»: traslado horizontal y Z entera aparte (para cuantificar lo que cuesta)
    def z_cte(esc):
        tot = 0.0
        st, r = secuencia(esc, PAR0, "actual")
        for s in st:
            if s["kind"] == "movej" and abs(s["d"][1]) > 1e-9:
                tot += s["txy"] + s["tz"] + T_CMD - s["T"]
        return r["total"] + tot
    zc = {"actual": z_cte(actual), "propuesta": z_cte(nueva)}

    st_a, r_a = tabla[("actual", "programa actual")]
    st_n, r_n = tabla[("propuesta", "programa actual")]
    ta, tn = traslados(st_a), traslados(st_n)

    # --- mapa
    puntos = []
    for p in nueva.cog + [nueva.pila]:
        d = dict(p)
        d["rotulo"] = "pila (los tres cubos)" if p["name"] == "PILA" else f"cogida {p['name'][1]} · se coge la {4 - int(p['name'][1])}.ª"
        puntos.append(d)
    m = MapaV2(puntos, actual.cog + [actual.pila])
    full = (M.U0, M.U1, M.V0, M.V1)
    with PdfPages(OUT / "Mapa_mesa_A2.pdf") as pdf:
        M.page(pdf, m, (M.SHEET_W, M.SHEET_H), full)
    n3 = M.tiles(OUT / "Mapa_mesa_A3_mosaico.pdf", m, (420.0, 297.0))
    n4 = M.tiles(OUT / "Mapa_mesa_A4_mosaico.pdf", m, (210.0, 297.0))
    fig = plt.figure(figsize=(M.SHEET_W / 25.4, M.SHEET_H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    m.draw(ax, full)
    m.legend(ax)
    ax.set_xlim(M.U0, M.U1)
    ax.set_ylim(M.V0, M.V1)
    fig.savefig(OUT / "Mapa_mesa_vista.png", dpi=110)
    plt.close(fig)
    w, h, reglas = comprobar_pdf(OUT / "Mapa_mesa_A2.pdf")
    print(f"PDF A2: {w:.2f} x {h:.2f} mm; reglas {reglas}")

    with open(OUT / "puntos.csv", "w", newline="", encoding="utf-8") as f:
        f.write("# Mapa de mesa v2: PROPUESTA calculada, sin probar en el robot. Postura nominal (L1 = 200, L3 = 184,98).\n")
        f.write("# giro_cubo_deg: giro del cubo respecto de los ejes del mapa (antihorario visto desde arriba).\n")
        f.write("# orden: orden en que se coge. Las filas «actual» son los puntos enseñados el 13/12 (apilar.py).\n")
        wr = csv.writer(f)
        wr.writerow(["disposicion", "punto", "orden", "x_mm", "y_mm", "codo", "j1_deg", "j3_deg", "giro_cubo_deg"])
        for nom_l, esc in (("propuesta", nueva), ("actual", actual)):
            for i, p in enumerate(esc.cog + [esc.pila]):
                wr.writerow([nom_l, p["name"], i + 1 if i < 3 else "", f"{p['x']:.1f}", f"{p['y']:.1f}", p["elbow"],
                             f"{p['q1']:.2f}", f"{p['q3']:.2f}", f"{p['yaw']:.1f}"])
    with open(OUT / "casillas.csv", "w", newline="", encoding="utf-8") as f:      # mismo formato que docs/mapa_mesa/casillas.csv
        f.write("# Casillas del mapa de mesa v2 (PROPUESTA sin probar). Postura NOMINAL (enseñar el punto real en el robot).\n")
        f.write("# giro_cubo_deg: giro del cubo respecto de los ejes del mapa (antihorario visto desde arriba).\n")
        wr = csv.writer(f)
        wr.writerow(["casilla", "x_mm", "y_mm", "codo", "q1_deg", "q3_deg", "giro_cubo_deg"])
        for p in nueva.cog[::-1] + [nueva.pila]:
            wr.writerow([p["name"], f"{p['x']:.0f}", f"{p['y']:.0f}", p["elbow"], f"{p['q1']:.2f}", f"{p['q3']:.2f}", f"{p['yaw']:.1f}"])

    figura_comparativa(OUT / "comparativa_actual_nueva.png", actual, nueva, st_a, st_n)
    filas = [(f"{nom_l} · {nom}" + (" [no pasa la comprobación]" if tabla[(nom_l, nom)][1]["fallos"] else ""), tabla[(nom_l, nom)][1])
             for nom_l in ("actual", "propuesta") for nom, *_ in casos]
    figura_tiempos(OUT / "tiempos_palancas.png", filas)

    # --- LEEME
    def fila_p(p):
        return f"| {p['name']} | {es(p['x'], 0)} | {es(p['y'], 0)} | {p['elbow']} | {es(p['q1'], 2)} | {es(p['q3'], 2)} | {es(p['yaw'])} |"

    def rec(t):
        return sum(x["dj1"] for x in t), sum(x["dj3"] for x in t), sum(x["dxy"] for x in t)

    def rango(esc, k):
        v = [p[k] for p in esc.cog + [esc.pila]]
        return max(v) - min(v)

    L = []
    A = L.append
    A("# Mapa de mesa v2: propuesta de disposición para que se vean moverse J1 y J3\n")
    A("**Esto es una propuesta calculada, no una disposición probada.** Los puntos y el programa guardados en el robot, las marcas "
      "de la mesa y todos los resultados medidos (pasada de 118,8 s) corresponden a A4, B5, C6 y F3. Para usar este mapa en la demo "
      "hay que volver a llevar el robot a los puntos, colocar los soportes y hacer una pasada de prueba (lista al final).\n")
    A(f"Generado por `mapa_v2.py` (copia en esta carpeta) el {datetime.date.today():%d/%m/%Y}. No modifica `docs/mapa_mesa/` ni ningún otro archivo.\n")
    A("## Disposición elegida\n")
    A("| punto | x [mm] | y [mm] | codo | J1 [°] | J3 [°] | giro del cubo [°] |\n|---|---|---|---|---|---|---|")
    for p in nueva.cog[::-1] + [nueva.pila]:
        A(fila_p(p))
    A("")
    A("Se coge en el orden R3, R2, R1 (el `--orden 3,2,1` que ya usa `apilar.py`). Las tres cogidas llegan a la pila con la pinza en la "
      f"misma orientación, así que los tres cubos quedan alineados entre sí; la pila queda girada {es(nueva.pila['yaw'])}° respecto de los ejes del mapa. "
      "Cada cubo se coloca en su pedestal con el giro dibujado (columna «giro del cubo»), igual que en el mapa original.\n")
    A("Disposición actual, con la misma cinemática:\n")
    A("| punto | x [mm] | y [mm] | codo | J1 [°] | J3 [°] | giro del cubo [°] |\n|---|---|---|---|---|---|---|")
    for p in actual.cog[::-1] + [actual.pila]:
        A(fila_p(p))
    A("")
    A("## Criterio de puntuación\n")
    A(f"Búsqueda exhaustiva sobre una rejilla de {ARGS.paso:g} mm con los dos signos de codo: {len(cands)} posturas admisibles; para cada "
      f"pila candidata se busca el mejor trío de cogidas ({len(res)} pilas con trío válido).\n")
    A(f"Nota de una disposición = media, sobre las tres cogidas, de `{es(W1)}·|ΔJ1|/{es(N1)}° + {es(W3)}·|ΔJ3|/{es(N3)}° + {es(WD)}·d/{ND:g} mm`, donde Δ es la "
      "diferencia entre la cogida y la pila (cada cubo recorre ese tramo dos veces: ida con la pinza vacía y vuelta con el cubo) y `d` la distancia en planta. "
      "Los divisores son la carrera útil de cada eje con el margen.\n")
    A("Restricciones duras:\n")
    A(f"- Límites blandos medidos (J1 {es(LIM['j1'][0])}–{es(LIM['j1'][1])}°, J3 {es(LIM['j3'][0])}…+{es(LIM['j3'][1])}°) con {MARGEN:g}° de margen: J1 en "
      f"{es(J1R[0])}–{es(J1R[1])}°, J3 en {es(J3R[0])}…+{es(J3R[1])}°; |J3| ≥ {Q3_MIN:g}° (singularidad).")
    A("- Pie del pedestal (círculo de Ø48) entero dentro de la hoja A2 con 5 mm de borde, con la base donde está en el mapa original; "
      "fuera de la zona prohibida para el TCP a baja altura (base más radio de la pinza), del círculo HOME y de los cajetines (x ≤ −80).")
    A(f"- Pedestales separados ≥ {es(SEP)} mm entre sí y de la pila (radio del cuerpo de la pinza 61,6 + media diagonal del cubo 17,7 + 5): "
      "el cuerpo de la pinza nunca queda encima de un vecino, lo que además deja sitio para los pedestales escalonados.")
    A(f"- El programa actual, sin tocar alturas, pasa la comprobación de `apilar.py` (≥ {CLEAR:g} mm libres sobre cubos, pedestales y pila en cada `movej`, "
      "con el cubo llevado, las puntas de los dedos y el cuerpo de la pinza) con algún orden de cogida; se elige el orden más rápido.")
    A(f"- Brazo: la cara inferior del eslabón 1 y del antebrazo quedan {CODO_SOBRE_PUNTA:g} y {ANTEBRAZO_SOBRE_PUNTA:g} mm por encima de la punta de los dedos "
      "(nubes de puntos del CAD). Con Z ≥ 25 pasan a ≥ 102 mm (en «Z de pinza»), por encima de la pila de tres cubos (90) y del cubo más alto de los "
      "pedestales escalonados (90): el antebrazo puede barrer sobre cualquier soporte.\n")
    A("Pasar de codo + a codo − atraviesa J3 = 0 dentro de un `movej` (interpolación articular, sin cinemática inversa): es lo que ya hace el "
      "programa actual entre las cogidas y F3.\n")
    A("## Las mejores disposiciones\n")
    A("La mejor de cada familia de codos (pila | cogidas), con el orden de cogida ya comprobado:\n")
    A("| # | codos pila / cogidas | nota | pila (x; y) | cogidas en orden (x; y) | ΣJ1 [°] | ΣJ3 [°] | t programa actual [s] |\n|---|---|---|---|---|---|---|---|")
    for i, (f, d) in enumerate(fams[:3]):
        e = Escena(d["cog"], d["pila"])
        s_, r_ = secuencia(e, PAR0, "actual")
        j1, j3, _ = rec(traslados(s_))
        A(f"| {i + 1} | {f.replace('|', ' / ')} | {es(d['nota'], 3)} | ({d['pila']['x']:.0f}; {d['pila']['y']:.0f}) | "
          + ", ".join(f"({c['x']:.0f}; {c['y']:.0f})" for c in d["cog"]) + f" | {es(j1, 0)} | {es(j3, 0)} | {es(r_['total'])} |")
    A(f"| – | actual (- / +++) | {es(nota(actual.cog, actual.pila), 3)} | (−200; 200) | C6, B5, A4 | {es(rec(ta)[0], 0)} | {es(rec(ta)[1], 0)} | {es(r_a['total'])} |")
    A("")
    A("ΣJ1 y ΣJ3 son el recorrido total de cada eje en la tarea (siete traslados, del reposo al reposo). Las dos primeras son casi simétricas y su diferencia de nota (menos de 0,01) no es significativa; "
      f"se elige la n.º {n_best} porque deja las cogidas en el lado −Y con codo + y la pila en el lado +Y con codo −, como la disposición ya enseñada. "
      "Si para la demo conviene más el otro lado de la mesa, la otra vale igual (habría que regenerar el mapa con ella).\n")
    A("Cuánto pesa cada restricción (mejor nota alcanzable si se relaja, sin comprobar el orden de cogida):\n")
    A("| restricción relajada | mejor nota |\n|---|---|")
    A(f"| ninguna (búsqueda entregada) | {es(res[0][0], 3)} |")
    for k, v in sens.items():
        A(f"| {k} | {es(v, 3)} |")
    A("")
    A("## Recorridos por traslado\n")
    A("| traslado | ΔJ1 actual [°] | ΔJ1 nueva [°] | ΔJ3 actual [°] | ΔJ3 nueva [°] | punta actual [mm] | punta nueva [mm] |\n|---|---|---|---|---|---|---|")
    et = ["reposo → 1.ª cogida", "1.ª cogida → pila", "pila → 2.ª cogida", "2.ª cogida → pila", "pila → 3.ª cogida", "3.ª cogida → pila", "pila → reposo"]
    for e_, a, b in zip(et, ta, tn):
        A(f"| {e_} | {es(a['dj1'])} | {es(b['dj1'])} | {es(a['dj3'])} | {es(b['dj3'])} | {es(a['dxy'], 0)} | {es(b['dxy'], 0)} |")
    A(f"| **total** | **{es(rec(ta)[0])}** | **{es(rec(tn)[0])}** | **{es(rec(ta)[1])}** | **{es(rec(tn)[1])}** | **{es(rec(ta)[2], 0)}** | **{es(rec(tn)[2], 0)}** |")
    A("")
    A(f"Ventana de J1 usada por los cuatro puntos: {es(rango(actual, 'q1'))}° ahora, {es(rango(nueva, 'q1'))}° en la propuesta, de {es(LIM['j1'][1] - LIM['j1'][0])}° entre límites "
      f"({es(N1)}° con el margen). Ventana de J3: {es(rango(actual, 'q3'))}° ahora, {es(rango(nueva, 'q3'))}° en la propuesta, de {es(LIM['j3'][1] - LIM['j3'][0])}°.\n")
    A("Figura: `comparativa_actual_nueva.png`.\n")
    A("## J2 manda en el tiempo: lo que las posiciones no arreglan\n")
    A("Modelo de tiempos: el mismo perfil trapezoidal sincronizado del firmware (`Trajectory.cpp`: un `movej` dura lo que su eje más lento), "
      "velocidades y aceleraciones de `docs/CALIBRACION.md` (J1 40 °/s y 300 °/s², Z 4 mm/s y 20 mm/s², J3 49 °/s y 490 °/s²), más 0,062 s por orden, "
      "0,69 s por cierre de pinza y 1,47 s por la apertura lenta.\n")
    A("Validación contra la pasada de las 22:06 (100 %):\n")
    A("| | medido [s] | modelo [s] |\n|---|---|---|")
    for nm, a, b in val["fases"]:
        A(f"| {nm} (3 cubos) | {es(a)} | {es(b)} |")
    A(f"| registro completo | {es(val['total_medido'])} | {es(val['total_modelo'])} |")
    A("")
    if "err_mov" in val:
        A(f"Las {val['n_mov'][0]} duraciones de movimiento que anuncia el firmware (`ok t=`) coinciden con las del modelo con un error máximo de {es(val['err_mov'], 3)} s. "
          f"El modelo da a J1 una velocidad máxima de {es(r_a['v1'], 2)} °/s (referencia medida: {es(val['medido_speed']['j1']['peak_abs_reference_speed'], 2)} °/s).\n")
    A("Reparto del tiempo con el programa actual (sin cambiar nada más que los puntos):\n")
    A("| | actual [s] | propuesta [s] |\n|---|---|---|")
    for k, nm in (("z_sola", "Z sola: bajar, despegar, posar, retirar"), ("movej_z", "traslados alargados por Z (J1/J3 frenados)"),
                  ("movej_xy", "traslados al ritmo de J1/J3")):
        A(f"| {nm} | {es(r_a[k])} | {es(r_n[k])} |")
    A(f"| pinza y órdenes | {es(r_a['pinza'] + r_a['ordenes'])} | {es(r_n['pinza'] + r_n['ordenes'])} |")
    A(f"| **total** | **{es(r_a['total'])}** | **{es(r_n['total'])}** |")
    A(f"| tiempo con Z en movimiento | {es(r_a['z_mueve'])} ({es(100 * r_a['z_mueve'] / r_a['total'], 0)} %) | {es(r_n['z_mueve'])} ({es(100 * r_n['z_mueve'] / r_n['total'], 0)} %) |")
    A(f"| recorrido de Z [mm] | {es(r_a['mm_z'], 0)} | {es(r_n['mm_z'], 0)} |")
    A(f"| velocidad máxima de J1 [°/s] (de 40) | {es(r_a['v1'])} | {es(r_n['v1'])} |")
    A(f"| velocidad máxima de J3 [°/s] (de 49) | {es(r_a['v3'])} | {es(r_n['v3'])} |")
    A("")
    A("Es decir: mover los puntos cambia lo que se ve, no lo que se tarda. Z recorre los mismos milímetros (los tres cubos hay que subirlos 0, 25 y 50 mm "
      "y la pinza tiene que volver a bajar), y ese recorrido a 4 mm/s es casi todo el tiempo. Además, en los traslados que Z alarga, `movej` reparte el giro de "
      "J1 y J3 en toda la duración de Z y los brazos se ven ir despacio.\n")
    A("Traslados del programa actual en cada disposición (duración, eje que la fija y velocidad de crucero de J1/J3):\n")
    A("| traslado | actual: T [s] | manda | J1 [°/s] | J3 [°/s] | propuesta: T [s] | manda | J1 [°/s] | J3 [°/s] |\n|---|---|---|---|---|---|---|---|---|")
    for e_, a, b in zip(et, ta, tn):
        A(f"| {e_} | {es(a['T'])} | {a['limita']} | {es(a['v1'])} | {es(a['v3'])} | {es(b['T'])} | {b['limita']} | {es(b['v1'])} | {es(b['v3'])} |")
    A("")
    A("## Palancas que sí tocan el tiempo de Z o la velocidad visible (sin cambiar el firmware)\n")
    A("Ninguna está aplicada ni probada: son cambios de `scripts/consola/apilar.py` (o piezas nuevas) que habría que hacer y ensayar.\n")
    def vel(st, k):
        """Intervalo de velocidades de crucero en los `movej` entre cogidas y pila (sin el reposo)."""
        v = [t[k] for t in traslados(st) if t['fase'] in ('ir', 'transportar')][1:]
        return es(min(v), 0) if max(v) - min(v) < 0.5 else f"{es(min(v), 0)}–{es(max(v), 0)}"

    A("| caso | actual [s] | propuesta [s] | Z sola + traslados alargados por Z, propuesta [s] | J1 en los traslados, propuesta [°/s] | J3 en los traslados, propuesta [°/s] |\n|---|---|---|---|---|---|")
    for nom, *_ in casos:
        a, b = tabla[("actual", nom)][1], tabla[("propuesta", nom)][1]
        fa = " (no pasa la comprobación)" if a["fallos"] else ""
        fb = " (no pasa la comprobación)" if b["fallos"] else ""
        A(f"| {nom} | {es(a['total'])}{fa} | {es(b['total'])}{fb} | {es(b['z_sola'] + b['movej_z'])} | {vel(tabla[('propuesta', nom)][0], 'v1')} | {vel(tabla[('propuesta', nom)][0], 'v3')} |")
    A(f"| (referencia) traslado entero a Z constante y Z entera aparte | {es(zc['actual'])} | {es(zc['propuesta'])} | | | |")
    A("")
    b0 = tabla[("propuesta", "programa actual")][1]["total"]

    def ah(nom):
        d = b0 - tabla[("propuesta", nom)][1]["total"]
        return ("+" if d < 0 else "") + es(abs(d)) if d < 0 else es(d)
    A(f"- **A · Traslados a velocidad plena, Z aparte** ({ah(casos[1][0])} s respecto del programa actual: no ahorra, cambia lo que se ve: los `movej` entre cogidas y pila pasan de J1 a "
      f"{vel(st_n, 'v1')} °/s y J3 a {vel(st_n, 'v3')} °/s, a J1 a {vel(tabla[('propuesta', casos[1][0])][0], 'v1')} °/s y J3 a {vel(tabla[('propuesta', casos[1][0])][0], 'v3')} °/s). En cada traslado que Z alarga, Z hace sola "
      "la parte que no cabe en el tiempo que necesitan J1/J3: al subir, antes del traslado (junto con el despegue); al bajar, después (junto con la bajada sobre "
      "el cubo). El `movej` dura entonces lo que piden J1/J3 y al menos uno de los dos va a su velocidad máxima. Si en vez de eso se hace el traslado entero a Z "
      "constante y toda la Z aparte, se pierde tiempo (fila de referencia). Cambio: en `build()`, partir cada `movej` en `(\"z\", …)` + `(\"movej\", …)` según el signo "
      "de ΔZ; la cantidad de Z que acompaña al traslado es `4·(t_xy − 0,2)` mm. La comprobación de alturas ya incluida en este script limita esa parte cuando el "
      "cubo llegaría bajo a la pila.")
    A("  J1 no pasa de unos 15 °/s de sus 40 porque en estos traslados manda J3: recorre 110–170° (2,3–3,5 s a 49 °/s) mientras J1 hace sus 40° "
      "en ese mismo tiempo. Es el precio de pedir a la vez mucho recorrido de J3 (el cruce por la postura estirada) y de J1; J1 solo iría a 40 °/s en traslados con "
      "ΔJ3 por debajo de unos 54°, que no cruzan de codo.")
    A(f"- **B · Aproximaciones cortas, junto con A** (ahorro de A + B: {ah(casos[3][0])} s). B sola, con los `movej` de ahora, no pasa la comprobación: "
      "el traslado sale de la pila o llega a ella con Z todavía cambiando y quedan menos de 4 mm; con A el planificador de este script deja para el traslado "
      "solo la Z que respeta los 4 mm. PICK_APP 23 → 19 (las puntas libran el cubo por 4 mm en vez de 8), LIFT 8 → 6 (guías de 2 mm + 4), "
      "PILE_APP 12 → 6 (el tramo al 50 % sobre la pila pasa de 12 a 6 mm), RETREAT 26 → 19 (las puntas libran el cubo puesto por 4 mm en vez de 11), FINE 6 → 4. "
      "Son 4 mm de holgura vertical frente a un error de Z medido de 0,4 mm; lo que hay que vigilar en la prueba es el error en planta al llegar (J3 llegó a 1,5° "
      "en movimiento).")
    A(f"- **C · Pedestales de cogida escalonados 0/25/50 mm** (ahorro {ah(casos[4][0])} s por sí sola; exige imprimir dos pedestales de recogida más altos, 72,4 y 97,4 mm). "
      "R3 en el pedestal actual, R2 en uno 25 mm más alto y R1 en uno 50 mm más alto: cada cubo se coge a la altura a la que se deja y desaparecen las subidas de "
      "25 y 50 mm con el cubo y las bajadas de vuelta. Cambio en `apilar.py`: Z de cogida `Z_GRIP + n·CUBE` para el n-ésimo cubo. En `utillaje.py` la altura del "
      "pedestal sale de `Par.H` (habría que parametrizarla por pieza). La separación de 84 mm entre pedestales de esta disposición ya deja que la pinza baje a R3 "
      "y R2 sin tocar los cubos más altos; "
      "con A4/B5/C6 (a 71 mm) A + B + C no pasa la comprobación.")
    A(f"- **Altura de tránsito**. El programa no usa una altura de paso común y esta disposición no la necesita: con el orden R3, R2, R1 ningún traslado pasa "
      f"a menos de {R_CUBO:g} mm en planta de un cubo en espera por debajo de {CLEAR:g} mm libres. Alturas libres mínimas del programa actual con la propuesta: "
      + "; ".join(f"{es(c)} mm sobre {n} ({f})" for c, n, f in sorted(r_n["libres"])[:3]) + ".")
    A(f"- **Todo junto (A + B + C)**: {es(tabla[('propuesta', 'A + B + C')][1]['total'])} s estimados frente a los 118,8 s medidos.\n")
    A("Lo que no cambia con nada de esto: Z va a 4 mm/s con el ciclo de trabajo al límite (0,95), así que cada milímetro vertical cuesta 0,25 s. "
      "Figura: `tiempos_palancas.png`.\n")
    A("## Archivos\n")
    A("| archivo | contenido |\n|---|---|")
    A("| `Mapa_mesa_A2.pdf` | hoja A2 apaisada a escala 1:1 |")
    A(f"| `Mapa_mesa_A3_mosaico.pdf`, `Mapa_mesa_A4_mosaico.pdf` | la misma hoja en {n3[0]} × {n3[1]} A3 y {n4[0]} × {n4[1]} A4 para pegar |")
    A("| `Mapa_mesa_vista.png` | vista previa |")
    A("| `puntos.csv`, `casillas.csv` | puntos elegidos (y los actuales) con x, y, codo, J1, J3 y giro del cubo |")
    A("| `comparativa_actual_nueva.png` | planta con los barridos y barras de recorrido de J1/J3 por traslado |")
    A("| `tiempos_palancas.png` | reparto del tiempo estimado en cada caso |")
    A("| `mapa_v2.py` | script que regenera todo |")
    A("")
    A("## Comprobaciones hechas\n")
    A(f"- Página del PDF A2: {es(w, 2)} × {es(h, 2)} mm (A2 apaisado: 594 × 420).")
    if len(reglas) == 2:
        A(f"- Reglas de 100 mm leídas del contenido del PDF: {es(reglas[0], 3)} mm (horizontal) y {es(reglas[1], 3)} mm (vertical).")
    A("- Cinemática directa con los ángulos redondeados a dos decimales: " + ", ".join(f"{n} a {es(e, 3)} mm de su cruz" for n, e in fk_err) + ".")
    A("- Al imprimir: al 100 %, sin «ajustar a la página», y medir las dos reglas con una regla de verdad.\n")
    A("## Lo que hay que hacer con el robot encendido\n")
    A("1. Fijar la hoja con la base en su rectángulo (esquinas rojas) y comprobar las reglas de 100 mm.")
    A("2. `home all` y, con Z alta, llevar el robot a cada punto con `movej <J1> <Z> <J3>` de la tabla; comprobar que la pinza cae sobre su cruz. "
      "El cero de J1 no está calibrado en absoluto y se movió 1,15° entre homings: si la punta no cae en la cruz, manda la posición real del robot; "
      "marcar la mesa donde cae, como se hizo el 13/12.")
    A(f"3. Comprobar los extremos antes de nada: cogidas con J3 hasta {es(max(p['q3'] for p in nueva.cog + [nueva.pila]), 1)}° y pila con J3 {es(nueva.pila['q3'], 1)}°, "
      f"J1 entre {es(min(p['q1'] for p in nueva.cog + [nueva.pila]), 1)}° y {es(max(p['q1'] for p in nueva.cog + [nueva.pila]), 1)}° (límites medidos: J1 {es(LIM['j1'][0])}–{es(LIM['j1'][1])}°, "
      f"J3 {es(LIM['j3'][0])}…+{es(LIM['j3'][1])}°). Si algún punto no llega, es el margen de {MARGEN:g}° el que hay que revisar.")
    A("4. Colocar los pedestales en las cruces con su giro y bajar despacio sobre un cubo en cada cogida y en la pila para confirmar Z = 25 y el giro.")
    A("5. Cambiar `PICK` y `PILE` en una copia de `apilar.py`, ejecutar `--plan` y después una pasada al 60 % con una mano en el `stop`.")
    A("6. Solo si esa pasada sale bien, ensayar las palancas de una en una (primero A, después B).")
    A("7. Las marcas y los puntos actuales (A4, B5, C6, F3) no se tocan hasta que la propuesta funcione: son los de los resultados del informe.\n")
    A("## Dudas abiertas\n")
    A("- El círculo HOME se ha respetado como en el mapa original; si el homing de Z ya no baja ahí, deja de ser una restricción (ver tabla de restricciones).")
    A("- La altura del antebrazo y del eslabón 1 sobre la punta sale del CAD, no de una medida.")
    A("- El cruce de J3 por 0° con el cubo cogido lleva la punta a 385 mm del eje: la mesa tiene que estar libre hasta ahí (cabe en la hoja).")
    (OUT / "LEEME.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    if AQUI.parent.resolve() != OUT.resolve():
        shutil.copy2(AQUI, OUT / "mapa_v2.py")
    print("salida:", OUT)
    for nom_l in ("actual", "propuesta"):
        for nom, *_ in casos:
            r = tabla[(nom_l, nom)][1]
            print(f"  {nom_l:9s} {nom:55s} {r['total']:6.1f} s  Zsola {r['z_sola']:5.1f} mjZ {r['movej_z']:5.1f} mjXY {r['movej_xy']:5.1f} "
                  f"v1 {r['v1']:4.1f} v3 {r['v3']:4.1f} mmZ {r['mm_z']:.0f} {'FALLOS: ' + '; '.join(r['fallos'][:3]) if r['fallos'] else ''}")
    print("  z cte pura:", zc)
    for n, e in fk_err:
        print(f"  FK {n}: {e:.4f} mm")


if __name__ == "__main__":
    main()
