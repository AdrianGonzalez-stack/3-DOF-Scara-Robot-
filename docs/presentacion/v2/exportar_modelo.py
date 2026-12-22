"""Mallas por pieza del robot para la presentación v2 -> v2/assets/robot_parts.json

Adaptación de docs/presentacion/export_parts.py (que no se toca ni se ejecuta) con el estado del CAD a 13/12/2026:
  - ensamblaje: cad/Ensamblaje_Final/SCARA_ensamblaje_final.stp (09/11)
  - Accionador_J1  -> cad/Accionador_J1/v3/Imprimir/Accionador_J1_v3.stp (ya está en la pose del CAD)
  - Carcasa_v2#1   -> cad/Pinza/Rediseno_v2_3/Imprimir/Pinza_v2_3_Carcasa_imprimir.stp, llevada a la pose del robot con
                      la transformación rígida de la v2.1 (impresión -> pose), como hizo el agente de CAD (lib.py)
  - utillaje de la tarea (pedestales de recogida en A4, B5, C6 y de pila en F3), grupo "task": solo se ve si la
    estación lo pide (show: { task: 1 })

Solo LEE del proyecto (cad/, pc/config, pc/cad_tools, docs/mapa_mesa); escribe únicamente en v2/assets/.

    C:\\...\\pc\\.venv\\Scripts\\python.exe -X utf8 docs\\presentacion\\v2\\exportar_modelo.py

Formato: {"meta": {...}, "parts": [{"name","group","n_v","n_i","u32","v","i"}]}
  v: Int16 little-endian base64 (décimas de mm, coordenadas del ensamblaje en la pose del CAD); i: Uint16/Uint32 base64
"""
import base64
import csv
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np  # noqa: E402
import yaml  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "pc"))
sys.path.insert(0, str(ROOT / "pc" / "cad_tools"))

import cadquery as cq  # noqa: E402
import occ_assembly as oa  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform  # noqa: E402
from OCP.gp import gp_Trsf  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

OUT = HERE / "assets"
OUT.mkdir(exist_ok=True)
TOL = float(sys.argv[1]) if len(sys.argv) > 1 else 0.8
STEP = ROOT / "cad" / "Ensamblaje_Final" / "SCARA_ensamblaje_final.stp"
ACC_V3 = "cad/Accionador_J1/v3/Imprimir/Accionador_J1_v3.stp"
CARC_V23 = "cad/Pinza/Rediseno_v2_3/Imprimir/Pinza_v2_3_Carcasa_imprimir.stp"
CARC_V21_PRINT = "cad/Pinza/Rediseno_v2_1/Imprimir/Pinza_v2_Carcasa_imprimir.stp"
CARC_V21_POSE = "cad/Pinza/Rediseno_v2_1/Ensamblaje/Pinza_v2_Carcasa_pose_robot.stp"
PHI0_PINZA = 94.85          # ángulo de cierre de las mordazas respecto del antebrazo (pc/cad_tools/utillaje.py)
Z_MESA = -73.0              # base a z = -68 y 5 mm de realce de los calzos
PICKS, PILE = ("A4", "B5", "C6"), "F3"   # HECHOS.md, corrección 3

lm = yaml.safe_load((ROOT / "pc" / "config" / "link_map.yaml").read_text(encoding="utf-8"))
g = yaml.safe_load((ROOT / "pc" / "config" / "geometry.yaml").read_text(encoding="utf-8"))


def step(rel):
    return cq.importers.importStep(str(ROOT / rel)).val().wrapped


def trsf(R, t):
    tr = gp_Trsf()
    tr.SetValues(R[0, 0], R[0, 1], R[0, 2], t[0], R[1, 0], R[1, 1], R[1, 2], t[1], R[2, 0], R[2, 1], R[2, 2], t[2])
    return tr


def rz(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def carcasa_v23_en_pose():
    """Ajuste rígido impresión -> pose con los vértices de la v2.1 (idéntica por fuera) y aplicado a la v2.3."""
    a = np.unique(np.array(oa.vertices(step(CARC_V21_PRINT))).round(4), axis=0)
    b = np.unique(np.array(oa.vertices(step(CARC_V21_POSE))).round(4), axis=0)
    tree = cKDTree(b)
    flip = np.diag([1.0, -1.0, -1.0])
    best = None
    for ang in range(0, 360, 5):
        R = rz(ang) @ flip
        t = b.mean(0) - R @ a.mean(0)
        for _ in range(60):
            d, i = tree.query(a @ R.T + t)
            k = d <= np.quantile(d, 0.9)
            ca, cb = a[k].mean(0), b[i[k]].mean(0)
            U, _, Vt = np.linalg.svd((a[k] - ca).T @ (b[i[k]] - cb))
            R = (U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt).T
            t = cb - R @ ca
        sc = np.quantile(tree.query(a @ R.T + t)[0], 0.9)
        if best is None or sc < best[0]:
            best = (sc, R, t)
    res, R, t = best
    print("carcasa v2.3: residuo p90 del ajuste rígido = %.4f mm" % res)
    assert res < 0.05, res
    return BRepBuilderAPI_Transform(step(CARC_V23), trsf(R, t), True).Shape(), float(res)


def pack(name, group, shape, tol=TOL):
    nodes, tris = oa.mesh_arrays(shape, tol)
    nodes = np.asarray(nodes)
    q = np.round(nodes * 10).astype(np.int16)
    tri = np.asarray(tris).astype(np.uint32).ravel()
    big = len(nodes) > 65535
    idx = tri.astype(np.uint32 if big else np.uint16)
    return {"name": name, "group": group, "n_v": int(len(nodes)), "n_i": int(len(idx)), "u32": big,
            "v": base64.b64encode(q.astype("<i2").tobytes()).decode(),
            "i": base64.b64encode(idx.astype("<u4" if big else "<u2").tobytes()).decode()}


# Nombres que usan las diapositivas (resaltados y rótulos); los mismos que en la presentación de noviembre
RENAME = {"Tapa_Base_mitad_A#1": "Tapa_Base", "Tapa_Base_mitad_B#1": "Tapa_Base_B", "Accionador_J1#1": "Accionador_J1",
          "FinalCarrera#5": "FinalJ1_HOME", "FinalCarrera#6": "FinalJ1_FIN"}
FINE = {"Tapa_Base": 0.5, "Tapa_Base_B": 0.5, "Accionador_J1": 0.3, "FinalJ1_HOME": 0.3, "FinalJ1_FIN": 0.3, "Carcasa_v2#1": 0.4}

carc, res_carc = carcasa_v23_en_pose()
acc = step(ACC_V3)
SWAP = {"Accionador_J1": acc, "Carcasa_v2#1": carc}

out, done = [], set()
print("STEP:", STEP)
for p in oa.load_parts(STEP):
    leaf = p.path.split("/")[-1]
    grp = lm["piezas"].get(p.path, {}).get("group", "base")
    name = RENAME.get(leaf, leaf)
    shape = p.shape
    if name in SWAP:
        b0, b1 = oa.bbox(shape), oa.bbox(SWAP[name])
        print(f"SUSTITUIDA {name}: bbox antes " + " ".join(f"{v:.1f}" for v in b0) + " | ahora " + " ".join(f"{v:.1f}" for v in b1))
        assert max(abs(x - y) for x, y in zip(b0, b1)) < 25, "la pieza nueva no cae donde la antigua"
        shape = SWAP[name]
        done.add(name)
    out.append(pack(name, grp, shape, FINE.get(name, TOL)))
assert done == set(SWAP), done

# ---- utillaje de la tarea (grupo "task", fijo en la mesa)
casillas = {r["casilla"]: r for r in csv.DictReader(
    l for l in open(ROOT / "docs" / "mapa_mesa" / "casillas.csv", encoding="utf-8") if not l.startswith("#"))}
ped_rec = step("cad/Utillaje/Imprimir/Utillaje_pedestal_recogida_imprimir.stp")
ped_pil = step("cad/Utillaje/Imprimir/Utillaje_pedestal_pila_imprimir.stp")
h_rec = oa.bbox(ped_rec)[5] - 2.0        # superficie de apoyo: las guías suben 2 mm (r3_tooling_task.py del agente de CAD)
h_pil = oa.bbox(ped_pil)[5]
task = {"z_mesa": Z_MESA, "h_rec": round(h_rec, 2), "h_pil": round(h_pil, 2), "cube": 25.0, "picks": [], "pile": None}
for k, n in enumerate(PICKS + (PILE,)):
    c = casillas[n]
    x, y = float(c["x_mm"]), float(c["y_mm"])
    psi = (float(c["q1_deg"]) + float(c["q3_deg"]) + PHI0_PINZA) % 180.0
    sh = BRepBuilderAPI_Transform(ped_pil if n == PILE else ped_rec, trsf(rz(psi), (x, y, Z_MESA)), True).Shape()
    out.append(pack(("Pedestal_pila" if n == PILE else "Pedestal_recogida") + "_" + n, "task", sh, 0.5))
    e = {"sq": n, "x": x, "y": y, "psi": round(psi, 2), "q1": float(c["q1_deg"]), "q3": float(c["q3_deg"])}
    if n == PILE:
        task["pile"] = e
    else:
        task["picks"].append(e)

meta = {"q_cad": [g["theta1_cad"], g["d2_cad"], g["theta3_cad"]], "j3_cad": [g["j3_axis_x_cad"], g["j3_axis_y_cad"]],
        "L1": g["L1"], "L3": g["L3"], "z0": g["z0"], "units": "0.1 mm int16", "step": STEP.name, "tol_mm": TOL,
        "swapped": {"Accionador_J1": ACC_V3, "Carcasa_v2#1": CARC_V23}, "fit_residual_mm": round(res_carc, 4),
        "task": task, "exported": "2026-12-14"}
path = OUT / "robot_parts.json"
path.write_text(json.dumps({"meta": meta, "parts": out}, separators=(",", ":")), encoding="utf-8")
(OUT / "robot_parts_nombres.txt").write_text(
    "\n".join(f"{o['name']}\t{o['group']}\t{o['n_v']}" for o in out) + "\n", encoding="utf-8")
print(path, round(path.stat().st_size / 1e6, 2), "MB;", len(out), "piezas;", sum(o["n_v"] for o in out), "vértices")
print("task:", json.dumps(task))
