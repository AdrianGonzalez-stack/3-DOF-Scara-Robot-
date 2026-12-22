"""Extrae del ensamblaje STEP las magnitudes cinemáticas del robot, con procedencia.

Uso:
    python -m cad_tools.extract_kinematics [--step RUTA] [--out-dir docs/cad] [--fast]

Salidas:
    docs/cad/medidas_cad.md      tabla legible (magnitud, valor, unidad, origen, método, confianza, contraste)
    docs/cad/medidas_cad.json    lo mismo en JSON (lo consumen los tests de coherencia)
    docs/cad/altura_minima_z.csv altura mínima segura del carro Z en función del azimut de J1
    pc/config/link_map.yaml      asignación pieza -> eslabón

Convenciones (ver docs/CONVENCIONES.md):
    - Origen: centro de PlatoBase sobre el eje J1, unidades mm.
    - θ1: ángulo del eslabón 1 (vector J1->J3) respecto a +X, positivo antihorario visto desde arriba.
    - θ3: ángulo del vector J3->TCP respecto al eslabón 1, positivo antihorario.
    - d2: altura del carro Z sobre su posición geométrica más baja en el CAD.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))

import link_map as lm  # noqa: E402
import step_parser as sp  # noqa: E402

# Valores conocidos (contraste obligatorio, tolerancia 0,5 mm)
KNOWN = {
    "j3_axis_x": -192.06,
    "j3_axis_y": 55.79,
    "L1": 200.0,
    "gear_center_distance": 85.0,
    "belt_center_distance": 104.9,
    "z_travel": 253.0,
    "forearm_far_point": 215.0,
    "max_envelope_radius": 415.0,
}
TOL = 0.5

# Densidades (g/cm^3) y masas de catálogo: ESTIMACIONES
PLA_DENSITY = 1.24
PLA_FILL = 0.45          # fracción efectiva de material (paredes + relleno), parámetro
STEEL_DENSITY = 7.85
CATALOG_MASS_G = {"motor_dc": 175.0, "Servomotor": 9.0}   # JGB37-520 ~175 g, SG90 9 g (ESTIMADO)
GRIPPER_STROKE_MM = 18.0    # apertura por mordaza de la pinza v2 (S_MAX en pc/cad_tools/design/pinza_v2.py)
METAL_PREFIXES = ("Columna", "Barra_150mm", "Tornillo_sin_fin", "Rod_22x8mm", "RodAxial", "acoplador")


class Measure:
    def __init__(self):
        self.rows: list[dict] = []

    def add(self, key, name, value, unit, source, method, confidence, known=None, note=""):
        row = {"key": key, "magnitud": name, "valor": float(value) if value is not None else None,
               "unidad": unit, "origen": source, "metodo": method, "confianza": confidence,
               "conocido": known, "nota": note}
        if known is not None and value is not None:
            row["discrepancia"] = float(value) - known
            row["coincide"] = abs(float(value) - known) <= TOL
        self.rows.append(row)
        return value

    def get(self, key):
        for r in self.rows:
            if r["key"] == key:
                return r["valor"]
        raise KeyError(key)


# ---------------------------------------------------------------------------
# Utilidades geométricas
# ---------------------------------------------------------------------------

def _z_axis_cylinders(cyls, rmin=0.0, rmax=1e9):
    out = []
    for c in cyls:
        ax = np.asarray(c["axis"], dtype=float)
        if abs(abs(ax[2]) - 1.0) < 1e-3 and rmin <= c["radius"] <= rmax:
            out.append(c)
    return out


def _axis_xy(cyls) -> np.ndarray:
    """Centro XY (mediana) de un conjunto de cilindros de eje vertical."""
    pts = np.array([c["origin"][:2] for c in cyls])
    return np.median(pts, axis=0)


def vertical_clearance(moving: np.ndarray, fixed: np.ndarray, cell: float = 0.6, down: bool = True):
    """Distancia que puede desplazarse `moving` en vertical (abajo si down) hasta tocar `fixed`.

    Rasteriza en celdas XY de lado `cell`: para cada punto móvil busca, en su celda,
    el punto fijo más cercano en la dirección del movimiento. Devuelve
    (holgura, índice móvil, índice fijo) o (inf, -1, -1) si no hay obstáculo.
    """
    if len(moving) == 0 or len(fixed) == 0:
        return math.inf, -1, -1
    m = moving.copy()
    f = fixed.copy()
    if not down:
        m[:, 2] *= -1
        f[:, 2] *= -1
    km = np.floor(m[:, :2] / cell).astype(np.int64)
    kf = np.floor(f[:, :2] / cell).astype(np.int64)
    allk = np.vstack([km, kf])
    _, inv = np.unique(allk, axis=0, return_inverse=True)
    inv = inv.ravel()
    cm, cf = inv[: len(m)], inv[len(m):]
    span = 1e4
    keyf = cf.astype(float) * span + (f[:, 2] + 5000.0)
    order = np.argsort(keyf)
    keyf_s = keyf[order]
    keym = cm.astype(float) * span + (m[:, 2] + 5000.0)
    pos = np.searchsorted(keyf_s, keym, side="right") - 1
    valid = pos >= 0
    idx_f = order[np.clip(pos, 0, None)]
    valid &= cf[idx_f] == cm
    gap = m[:, 2] - f[idx_f, 2]
    valid &= gap > 0.05          # ignora contactos/interferencias ya presentes (ajustes a presión)
    if not valid.any():
        return math.inf, -1, -1
    g = np.where(valid, gap, np.inf)
    i = int(np.argmin(g))
    return float(g[i]), i, int(idx_f[i])


CLOUD_CACHE = ROOT / "pc" / "sim" / "assets" / "clouds.npz"


def load_or_build_clouds(step_path: Path, parts, spacing: float) -> dict:
    """Nubes de puntos de superficie por instancia (mm), cacheadas por fecha+tamaño del STEP."""
    import occ_assembly as oa
    st = step_path.stat()
    key = f"{step_path.name}|{int(st.st_mtime)}|{st.st_size}|{spacing}"
    if CLOUD_CACHE.exists():
        data = np.load(CLOUD_CACHE, allow_pickle=False)
        if "__key__" in data and str(data["__key__"]) == key:
            return {k.replace("|", "/"): data[k].astype(float) for k in data.files if k != "__key__"}
    clouds = {}
    for p in parts:
        nn, tt = oa.mesh_arrays(p.shape, 0.3)
        clouds[p.path] = oa.sample_surface(nn, tt, spacing)
    CLOUD_CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CLOUD_CACHE, __key__=np.array(key),
                        **{k.replace("/", "|"): v.astype(np.float32) for k, v in clouds.items()})
    return clouds


def rot_z(points: np.ndarray, ang: float, cx=0.0, cy=0.0) -> np.ndarray:
    c, s = math.cos(ang), math.sin(ang)
    out = points.copy()
    x, y = points[:, 0] - cx, points[:, 1] - cy
    out[:, 0] = cx + c * x - s * y
    out[:, 1] = cy + s * x + c * y
    return out


# ---------------------------------------------------------------------------
# Extracción principal
# ---------------------------------------------------------------------------

def extract(step_path: Path, out_dir: Path, link_map_path: Path, fast: bool = False) -> dict:
    import occ_assembly as oa
    t0 = time.time()
    M = Measure()
    step = sp.StepFile(step_path)
    parts = oa.load_parts(step_path)
    names = [p.path for p in parts]
    lmap = lm.build_link_map(names)
    group_of = {p: v["group"] for p, v in lmap["parts"].items()}

    def leaf(p):
        return p.path.split("/")[-1]

    def find(prefix):
        return [p for p in parts if leaf(p).startswith(prefix)]

    cyl_cache = {}

    def cyls(part):
        if part.path not in cyl_cache:
            cyl_cache[part.path] = oa.cylinder_faces(part.shape)
        return cyl_cache[part.path]

    M.add("length_unit", "Unidad de longitud del STEP", step.length_unit_mm, "mm/unidad", step_path.name,
          "SI_UNIT(.MILLI.,.METRE.) en la cabecera de unidades", "alta")

    # --- Eje J1 -------------------------------------------------------------
    corona = find("PlatoSuperior_Base_0")[0]
    cz = _z_axis_cylinders(cyls(corona), rmin=10)
    j1 = _axis_xy(cz) if cz else np.zeros(2)
    M.add("j1_axis_x", "Eje J1, x", j1[0], "mm", "PlatoSuperior_Base_0 (corona)", "mediana de centros de caras cilíndricas verticales r>10 mm", "alta", 0.0)
    M.add("j1_axis_y", "Eje J1, y", j1[1], "mm", "PlatoSuperior_Base_0 (corona)", "ídem", "alta", 0.0)

    # --- Eje J3 -------------------------------------------------------------
    barra = find("Barra_150mm")[0]
    bz = _z_axis_cylinders(cyls(barra), rmax=10)
    j3 = _axis_xy(bz)
    shaft_r = float(np.median([c["radius"] for c in bz]))
    M.add("j3_axis_x", "Eje J3, x", j3[0], "mm", "Barra_150mm (eje de J3)", "centro de las caras cilíndricas del eje", "alta", KNOWN["j3_axis_x"])
    M.add("j3_axis_y", "Eje J3, y", j3[1], "mm", "Barra_150mm (eje de J3)", "ídem", "alta", KNOWN["j3_axis_y"])
    M.add("j3_shaft_d", "Diámetro del eje de J3", 2 * shaft_r, "mm", "Barra_150mm", "radio de la cara cilíndrica", "alta")
    L1 = float(np.hypot(*(j3 - j1)))
    M.add("L1", "L1 (distancia J1-J3 en XY)", L1, "mm", "ejes J1 y J3", "distancia en el plano XY", "alta", KNOWN["L1"])

    # --- Husillo y guías de J2 ----------------------------------------------
    screw = find("Tornillo_sin_fin")[0]
    sz = _z_axis_cylinders(cyls(screw), rmax=6)
    sxy = _axis_xy(sz)
    sbb = oa.bbox(screw.shape)
    M.add("screw_d", "Diámetro del husillo de Z", 2 * max(c["radius"] for c in sz), "mm", "Tornillo_sin_fin", "radio máx. de caras cilíndricas", "alta", 8.0)
    M.add("screw_length", "Longitud del husillo", sbb[5] - sbb[2], "mm", "Tornillo_sin_fin", "extensión en Z de la caja envolvente", "alta", 400.0)
    M.add("screw_offset", "Excentricidad husillo - eje J1", float(np.hypot(*(sxy - j1))), "mm", "Tornillo_sin_fin", "distancia XY al eje J1",
          "alta", note="el husillo no es coaxial con J1 (eje de salida excéntrico del JGB37)")
    cols = find("Columna")
    radii, cl = [], []
    for c in cols:
        cc = [x for x in cyls(c) if abs(abs(x["axis"][2]) - 1) < 1e-3]
        if cc:
            radii.append(float(np.hypot(*(np.array(cc[0]["origin"][:2]) - j1))))
            cl.append(oa.bbox(c.shape)[5] - oa.bbox(c.shape)[2])
            rod_d = 2 * max(x["radius"] for x in cc)
    M.add("guide_radius", "Radio de las 4 varillas guía", float(np.mean(radii)), "mm", "Columna x4", "distancia XY media al eje J1", "alta", 50.0)
    M.add("guide_d", "Diámetro de las varillas guía", rod_d, "mm", "Columna", "radio de la cara cilíndrica", "alta", 12.0)
    M.add("guide_length", "Longitud de las varillas guía", float(np.mean(cl)), "mm", "Columna", "extensión en Z", "alta")

    # --- Engranaje de J1 -----------------------------------------------------
    pin = find("Pinion_Base")[0]
    pz = _z_axis_cylinders(cyls(pin), rmax=15)
    pxy = _axis_xy(pz) if pz else np.array(oa.bbox(pin.shape)[:2])
    a = float(np.hypot(*(pxy - j1)))
    M.add("gear_center_distance", "Distancia entre centros piñón-corona (J1)", a, "mm", "Pinion_Base / PlatoSuperior_Base_0", "distancia XY entre ejes", "alta", KNOWN["gear_center_distance"])
    pb, cb = oa.bbox(pin.shape), oa.bbox(corona.shape)
    r_tip_p = max(pb[3] - pxy[0], pxy[0] - pb[0])
    r_tip_c = (cb[3] - cb[0]) / 2
    best = None
    for m in (0.5, 0.8, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0):
        z1, z2 = 2 * r_tip_p / m - 2, 2 * r_tip_c / m - 2
        err = abs(z1 - round(z1)) + abs(z2 - round(z2)) + abs(m * (round(z1) + round(z2)) / 2 - a)
        if best is None or err < best[0]:
            best = (err, m, round(z1), round(z2))
    _, mod, zp, zc = best
    M.add("gear_module", "Módulo del engranaje de J1", mod, "mm", "radios de cabeza de piñón y corona", "módulo que da nº de dientes enteros y a = m(z1+z2)/2", "media", 2.0)
    M.add("gear_teeth_pinion", "Dientes del piñón de J1", zp, "-", "Pinion_Base", "z = 2·r_cabeza/m − 2", "media", 21)
    M.add("gear_teeth_crown", "Dientes de la corona de J1", zc, "-", "PlatoSuperior_Base_0", "z = 2·r_cabeza/m − 2", "media", 64)
    M.add("j1_transmission_ratio", "Relación de transmisión de J1 (corona/piñón)", zc / zp, "-", "dientes", "z_corona / z_piñón", "media", 64 / 21)

    # --- Correa de J3 --------------------------------------------------------
    p16, p44 = find("Polea_16mm")[0], find("Polea44mm")[0]
    def pulley(p):
        cc = _z_axis_cylinders(cyls(p))
        rmax = max(c["radius"] for c in cc)
        return _axis_xy([c for c in cc if c["radius"] < rmax * 0.6] or cc), 2 * rmax
    c16, d16 = pulley(p16)
    c44, d44 = pulley(p44)
    M.add("belt_center_distance", "Distancia entre centros de poleas (J3)", float(np.hypot(*(c44 - c16))), "mm", "Polea_16mm / Polea44mm", "distancia XY entre ejes", "alta", KNOWN["belt_center_distance"])
    M.add("pulley_small_d", "Diámetro polea motriz J3", d16, "mm", "Polea_16mm", "radio máx. de caras cilíndricas", "alta", 16.0)
    M.add("pulley_big_d", "Diámetro polea conducida J3", d44, "mm", "Polea44mm", "ídem", "alta", 44.0)
    M.add("j3_transmission_ratio", "Relación de transmisión de J3", d44 / d16, "-", "diámetros de polea", "d_conducida / d_motriz (si el nº de dientes es proporcional)", "media", 44 / 16)
    M.add("pulley44_vs_j3", "Desalineación polea 44 - eje J3", float(np.hypot(*(c44 - j3))), "mm", "Polea44mm", "distancia XY de su eje al eje J3", "alta", 0.0)

    # --- Antebrazo y TCP -----------------------------------------------------
    fa = find("antebrazo")[0]
    n, t = oa.mesh_arrays(fa.shape, 0.05)
    pts = oa.sample_surface(n, t, 0.5)
    d = np.hypot(pts[:, 0] - j3[0], pts[:, 1] - j3[1])
    far = float(d.max())
    M.add("forearm_far_point", "Punto del antebrazo más alejado del eje J3", far, "mm", "antebrazo (malla 0,05 mm)", "máx. distancia XY al eje J3 de la superficie teselada", "alta", KNOWN["forearm_far_point"])

    pp = find("Pinion_Pinza")
    racks = find("Cremallera_Pinza")
    rlim = (0.0, 10.0)
    if not pp and find("Pinon_v2"):            # pinza v2: TCP = eje del piñón a la altura de la punta de las mordazas
        # caras cilíndricas coaxiales con el piñón: taladro Ø10 (v2.1) o paso Ø6, anillo r 4,5 y cubo del bolsillo (v2.2)
        pp, racks, rlim = find("Pinon_v2"), find("Mordaza_v2"), (2.9, 5.1)
    if pp and racks:
        ppz = _z_axis_cylinders(cyls(pp[0]), rmin=rlim[0], rmax=rlim[1])
        tcp_xy = _axis_xy(ppz) if ppz else np.array(oa.bbox(pp[0].shape)[:2])
        tcp_z = min(oa.bbox(r.shape)[2] for r in racks)
        conf_tcp, note_tcp = "media", "TCP = eje del piñón de la pinza (centro entre cremalleras) a la altura de la punta de los dedos"
    else:
        tcp_xy = j3 + (np.array([far, 0.0]))
        tcp_z = oa.bbox(fa.shape)[2]
        conf_tcp, note_tcp = "baja", "sin pinza en el CAD: TCP en el extremo del antebrazo"
    L3 = float(np.hypot(*(tcp_xy - j3)))
    M.add("tcp_x_cad", "TCP en la pose del CAD, x", tcp_xy[0], "mm", "Pinion_Pinza", "centro de su eje", conf_tcp, note=note_tcp)
    M.add("tcp_y_cad", "TCP en la pose del CAD, y", tcp_xy[1], "mm", "Pinion_Pinza", "centro de su eje", conf_tcp)
    M.add("tcp_z_cad", "TCP en la pose del CAD, z (punta de dedos)", tcp_z, "mm", "Cremallera_Pinza x2", "z mín. de las cremalleras", conf_tcp)
    M.add("L3", "L3 (distancia J3-TCP en XY)", L3, "mm", "eje J3 / TCP", "distancia en el plano XY", conf_tcp, 215.0,
          note="el valor conocido 215 es el extremo del antebrazo; el TCP real (centro de la pinza) está más cerca")
    if racks:
        rack_mid = np.mean([np.array(oa.bbox(r.shape)[:2]) + np.array(oa.bbox(r.shape)[3:5]) for r in racks], axis=0) / 2
        M.add("tcp_vs_rack_mid", "TCP vs centro de las cremalleras (XY)", float(np.hypot(*(rack_mid - tcp_xy))), "mm", "Cremallera_Pinza", "comprobación", "media")

    # --- Pose articular de exportación ---------------------------------------
    th1 = math.atan2(j3[1] - j1[1], j3[0] - j1[0])
    th3 = math.atan2(tcp_xy[1] - j3[1], tcp_xy[0] - j3[0]) - th1
    th3 = (th3 + math.pi) % (2 * math.pi) - math.pi
    M.add("theta1_cad", "θ1 en la pose del CAD", math.degrees(th1), "deg", "ejes J1/J3", "atan2 del vector J1->J3", "alta")
    M.add("theta3_cad", "θ3 en la pose del CAD", math.degrees(th3), "deg", "eje J3 / TCP", "ángulo del vector J3->TCP menos θ1", conf_tcp)

    # --- Recorrido de Z por colisión -----------------------------------------
    spacing = 1.2 if fast else 0.7
    clouds = load_or_build_clouds(step_path, parts, spacing)
    passthrough = ("Columna", "Tornillo_sin_fin")
    moving = [p.path for p in parts if group_of[p.path] in ("j2", "j3", "gripper")]
    obst = [p.path for p in parts if group_of[p.path] in ("base", "j1") and not leaf(p).startswith(passthrough)]
    mov_pts = np.vstack([clouds[k] for k in moving])
    mov_src = np.concatenate([[k] * len(clouds[k]) for k in moving])
    obs_pts = np.vstack([clouds[k] for k in obst])
    obs_src = np.concatenate([[k] * len(clouds[k]) for k in obst])
    down, i, j = vertical_clearance(mov_pts, obs_pts, down=True)
    pair_down = (mov_src[i].split("/")[-1], obs_src[j].split("/")[-1]) if i >= 0 else ("-", "-")
    up, i, j = vertical_clearance(mov_pts, obs_pts, down=False)
    pair_up = (mov_src[i].split("/")[-1], obs_src[j].split("/")[-1]) if i >= 0 else ("-", "-")
    M.add("z_clear_down", "Holgura del carro Z hacia abajo (pose CAD)", down, "mm", f"{pair_down[0]} contra {pair_down[1]}", "rasterizado XY 0,6 mm de nubes de superficie", "media")
    M.add("z_clear_up", "Holgura del carro Z hacia arriba (pose CAD)", up, "mm", f"{pair_up[0]} contra {pair_up[1]}", "ídem", "media")
    travel = down + up
    M.add("z_travel", "Carrera geométrica de Z", travel, "mm", "carro (codo+antebrazo+pinza) entre topes", "holgura abajo + holgura arriba", "media", KNOWN["z_travel"],
          note="tope mecánico; los finales de carrera actúan antes (TODO(HW))")
    M.add("d2_cad", "d2 en la pose del CAD", down, "mm", "carro Z", "altura sobre la posición geométrica más baja", "media")
    M.add("tcp_z_at_d2_0", "z del TCP con d2 = 0", tcp_z - down, "mm", "TCP / carro Z", "z_TCP(CAD) − d2(CAD)", conf_tcp)
    codo_bb = oa.bbox(find("Codo")[0].shape)
    M.add("codo_z_at_d2_0", "z inferior del codo con d2 = 0", codo_bb[2] - down, "mm", "Codo", "z mín. − d2(CAD)", "media")

    # --- Altura mínima segura según azimut (motor del codo vs base fija) -----
    j1_rot = [p.path for p in parts if group_of[p.path] == "j1" and not leaf(p).startswith(passthrough)]
    base_pts = np.vstack([clouds[p.path] for p in parts if group_of[p.path] == "base"])
    rows = []
    for deg in range(-180, 180, 5 if not fast else 15):
        ang = math.radians(deg)
        mv = rot_z(mov_pts, ang, j1[0], j1[1])
        rot_obs = rot_z(np.vstack([clouds[k] for k in j1_rot]), ang, j1[0], j1[1])
        gb, ib, jb = vertical_clearance(mv, base_pts, down=True)
        gr, _, _ = vertical_clearance(mv, rot_obs, down=True)
        limit = min(gb, gr)
        rows.append({"dtheta1_deg": deg, "theta1_deg": math.degrees(th1) + deg,
                     "holgura_base_mm": gb, "holgura_j1_mm": gr,
                     "d2_min_seguro_mm": max(0.0, down - limit),
                     "pieza_movil": mov_src[ib].split("/")[-1] if ib >= 0 else "-"})
    worst = max(rows, key=lambda r: r["d2_min_seguro_mm"])
    M.add("d2_min_safe", "d2 mínimo seguro (peor azimut de J1)", worst["d2_min_seguro_mm"], "mm",
          f"{worst['pieza_movil']} a θ1 = {worst['theta1_deg']:.0f}°", "barrido de θ1 cada 5° con el carro bajando hasta tocar", "media",
          note="sin margen; añadir margen en el límite blando de Z")

    # --- Rango geométrico de θ3 (antebrazo+pinza contra columnas y codo) -------
    from scipy.spatial import cKDTree
    j3_moving = [p.path for p in parts if group_of[p.path] in ("j3", "gripper")
                 and not leaf(p).startswith(("Barra_150mm", "Polea44mm", "FinalCarrera#1", "FinalCarrera#2", "Torn_", "Tuer_", "Aran_"))]
    j3_pts = np.vstack([clouds[k] for k in j3_moving])
    j3_src = np.concatenate([[k] * len(clouds[k]) for k in j3_moving])
    far_mask = np.hypot(j3_pts[:, 0] - j3[0], j3_pts[:, 1] - j3[1]) > 40.0   # fuera de la zona del cojinete
    j3_pts, j3_src = j3_pts[far_mask][::2], j3_src[far_mask][::2]
    # Los finales de J3 (FinalCarrera#1/#2) apoyan sus palancas en el antebrazo por diseño:
    # son los sensores del recorrido, no obstáculos.
    # La correa es flexible y su holgura se comprueba aparte (design/tensor_j3_v2.py --validate): no fija el rango de θ3.
    struct = [p.path for p in parts if group_of[p.path] in ("j1", "j2")
              and not leaf(p).startswith(("FinalCarrera#1", "FinalCarrera#2", "Correa_J3", "Torn_", "Tuer_", "Aran_"))]
    st_pts = np.vstack([clouds[k] for k in struct])
    tree = cKDTree(st_pts)
    sweep3 = []
    for deg in range(-180, 181, 2):
        rp = rot_z(j3_pts, math.radians(deg), j3[0], j3[1])
        dist, _ = tree.query(rp, k=1, distance_upper_bound=20.0, workers=-1)
        k = int(np.argmin(dist))
        sweep3.append({"dtheta3_deg": deg, "theta3_deg": math.degrees(th3) + deg,
                       "dist_min_mm": float(min(dist[k], 20.0)), "pieza": j3_src[k].split("/")[-1]})
    contact = 1.0
    hi = next((r for r in sweep3 if r["dtheta3_deg"] > 0 and r["dist_min_mm"] < contact), None)
    lo = next((r for r in reversed(sweep3) if r["dtheta3_deg"] < 0 and r["dist_min_mm"] < contact), None)
    th3_max = (hi["theta3_deg"] - 2) if hi else math.degrees(th3) + 180
    th3_min = (lo["theta3_deg"] + 2) if lo else math.degrees(th3) - 180
    M.add("theta3_geom_max", "θ3 máximo sin colisión (CAD)", th3_max, "deg",
          f"{hi['pieza']} toca la estructura" if hi else "sin contacto", "barrido de θ3 cada 2° (KD-tree, contacto < 1 mm)", "media",
          note="los finales de J3 deben actuar antes")
    M.add("theta3_geom_min", "θ3 mínimo sin colisión (CAD)", th3_min, "deg",
          f"{lo['pieza']} toca la estructura" if lo else "sin contacto", "ídem", "media")

    # --- Zona prohibida sobre la base fija ---------------------------------------
    grip_pts = np.vstack([clouds[p.path] for p in parts if group_of[p.path] == "gripper"])
    grip_r = float(np.max(np.hypot(grip_pts[:, 0] - tcp_xy[0], grip_pts[:, 1] - tcp_xy[1])))
    # pinza v2: el CAD está cerrado; con la pinza abierta las mordazas y cremalleras se separan GRIPPER_STROKE_MM cada una
    # a lo largo de la línea que une las dos mordazas
    racks_v2 = [p for p in parts if leaf(p).startswith("Cremallera_v2")]
    if racks_v2:
        q = clouds[racks_v2[0].path][:, :2]
        _, _, vt = np.linalg.svd(q - q.mean(axis=0), full_matrices=False)
        u = vt[0]                                  # eje largo de la cremallera = dirección de apertura
        for p in parts:
            if leaf(p).startswith(("Mordaza_v2", "Cremallera_v2")):
                q = clouds[p.path][:, :2]
                sgn = 1.0 if (q.mean(axis=0) - tcp_xy) @ u > 0 else -1.0
                q = q + sgn * GRIPPER_STROKE_MM * u
                grip_r = max(grip_r, float(np.max(np.hypot(q[:, 0] - tcp_xy[0], q[:, 1] - tcp_xy[1]))))
    base_all = np.vstack([clouds[p.path] for p in parts if group_of[p.path] == "base"])
    bx0, by0 = base_all[:, 0].min(), base_all[:, 1].min()
    bx1, by1 = base_all[:, 0].max(), base_all[:, 1].max()
    btop = float(base_all[:, 2].max())
    margin = 10.0
    M.add("gripper_radius", "Radio de la pinza alrededor del TCP (XY), abierta", grip_r, "mm", "pinza", "máx. distancia XY de su superficie al TCP (mordazas a fondo de carrera)", "media")
    M.add("base_top_z", "z máxima de la base fija", btop, "mm", "grupo base", "máx. z de la nube de superficie", "alta")
    M.add("keep_xmin", "Zona prohibida: x mín.", bx0 - grip_r, "mm", "huella de la base + radio de la pinza", "caja XY inflada", "media")
    M.add("keep_xmax", "Zona prohibida: x máx.", bx1 + grip_r, "mm", "ídem", "ídem", "media")
    M.add("keep_ymin", "Zona prohibida: y mín.", by0 - grip_r, "mm", "ídem", "ídem", "media")
    M.add("keep_ymax", "Zona prohibida: y máx.", by1 + grip_r, "mm", "ídem", "ídem", "media")
    M.add("keep_z", "Zona prohibida: z mínima del TCP sobre la base", btop + margin, "mm", "base_top_z + 10 mm de margen",
          "el TCP es el punto más bajo de la pinza", "media")

    # --- Alcance ---------------------------------------------------------------
    M.add("reach_tcp_max", "Alcance máximo del TCP (L1+L3)", L1 + L3, "mm", "L1, L3", "suma", conf_tcp)
    M.add("reach_tcp_min", "Alcance mínimo del TCP |L1−L3|", abs(L1 - L3), "mm", "L1, L3", "diferencia", conf_tcp)
    M.add("max_envelope_radius", "Radio máximo de la envolvente (L1 + punto lejano antebrazo)", L1 + far, "mm", "L1, antebrazo", "suma", "alta", KNOWN["max_envelope_radius"])

    # --- Masas ESTIMADAS ---------------------------------------------------------
    masses = estimate_masses(parts, group_of, j1, j3)
    for k, v in masses.items():
        M.add(k, v["name"], v["value"], v["unit"], "volúmenes del CAD", v["method"], "baja", note="ESTIMADO")

    result = {"step": str(step_path.relative_to(ROOT)) if step_path.is_relative_to(ROOT) else str(step_path),
              "fecha": time.strftime("%Y-%m-%d %H:%M"), "rows": M.rows, "azimuth_sweep": rows, "theta3_sweep": sweep3,
              "link_map_ambiguous": lmap["ambiguous"], "elapsed_s": round(time.time() - t0, 1)}
    write_outputs(result, out_dir)
    joints = {
        "J1": {"tipo": "rotacion", "eje": [0, 0, 1], "punto": [float(j1[0]), float(j1[1]), 0.0], "mueve": ["j1", "j2", "j3", "gripper"]},
        "J2": {"tipo": "prismatico", "eje": [0, 0, 1], "mueve": ["j2", "j3", "gripper"]},
        "J3": {"tipo": "rotacion", "eje": [0, 0, 1], "punto": [float(j3[0]), float(j3[1]), 0.0], "mueve": ["j3", "gripper"]},
        "pose_cad": {"theta1_deg": math.degrees(th1), "d2_mm": down, "theta3_deg": math.degrees(th3)},
    }
    lm.write_yaml(lmap, link_map_path, joints)
    return result


def estimate_masses(parts, group_of, j1, j3) -> dict:
    """Masas e inercias ESTIMADAS: PLA con relleno efectivo, acero para varillas/rodamientos, catálogo para motores."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    per = []
    for p in parts:
        leafname = p.path.split("/")[-1]
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(p.shape, props)
        vol = props.Mass()  # mm^3
        com = props.CentreOfMass()
        com = np.array([com.X(), com.Y(), com.Z()])
        inert = props.MatrixOfInertia()  # por unidad de densidad, respecto al CDM, mm^5
        izz_unit = inert.Value(3, 3)
        base = leafname.split("#")[0].strip()
        if base in CATALOG_MASS_G:
            m = CATALOG_MASS_G[base] / 1000.0
            izz = m * (izz_unit / vol) * 1e-6 if vol > 0 else 0.0
        else:
            dens = STEEL_DENSITY if base.startswith(METAL_PREFIXES) else PLA_DENSITY * PLA_FILL
            m = vol * 1e-3 * dens / 1000.0            # kg
            izz = izz_unit * dens * 1e-3 / 1000.0 * 1e-6   # kg·m^2
        per.append((p.path, group_of[p.path], m, com, izz))

    def group_mass(gs):
        return sum(m for _, g, m, _, _ in per if g in gs)

    def inertia_about(gs, axis_xy):
        tot = 0.0
        for _, g, m, com, izz in per:
            if g in gs:
                r2 = ((com[0] - axis_xy[0]) ** 2 + (com[1] - axis_xy[1]) ** 2) * 1e-6
                tot += izz + m * r2
        return tot

    return {
        "mass_z_carriage": {"name": "Masa transportada por Z (carro+antebrazo+pinza)", "value": group_mass(("j2", "j3", "gripper")),
                            "unit": "kg", "method": f"PLA {PLA_DENSITY} g/cm3 x relleno {PLA_FILL}, acero {STEEL_DENSITY}, motores de catálogo"},
        "mass_j3_link": {"name": "Masa del antebrazo + pinza", "value": group_mass(("j3", "gripper")), "unit": "kg", "method": "ídem"},
        "inertia_j1": {"name": "Inercia respecto a J1 (todo lo que gira con J1, pose CAD)", "value": inertia_about(("j1", "j2", "j3", "gripper"), j1),
                       "unit": "kg·m²", "method": "Izz en el CDM + Steiner"},
        "inertia_j3": {"name": "Inercia respecto a J3 (antebrazo + pinza)", "value": inertia_about(("j3", "gripper"), j3),
                       "unit": "kg·m²", "method": "Izz en el CDM + Steiner"},
    }


def write_outputs(result: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "medidas_cad.json", "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, ensure_ascii=False, default=float)
    with open(out_dir / "altura_minima_z.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(result["azimuth_sweep"][0].keys()))
        w.writeheader()
        for r in result["azimuth_sweep"]:
            w.writerow(r)
    lines = [
        "# Medidas extraídas del CAD",
        "",
        f"Generado por `pc/cad_tools/extract_kinematics.py` el {result['fecha']} a partir de `{result['step']}`.",
        "No editar a mano: volver a ejecutar `scripts/extract_cad.ps1`.",
        "",
        "Confianza: **alta** = medida directa de una cara/eje; **media** = deducida (supuestos razonables);",
        "**baja** = estimación (masas) o asignación dudosa. Contraste con los valores conocidos con tolerancia 0,5 mm.",
        "",
        "| Clave | Magnitud | Valor | Unidad | Origen | Método | Confianza | Conocido | Contraste |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in result["rows"]:
        v = r["valor"]
        vs = "-" if v is None else (f"{v:.6g}" if abs(v) < 1e-2 or abs(v) >= 1e4 else f"{v:.3f}")
        known = "-" if r["conocido"] is None else f"{r['conocido']:.4g}"
        if r["conocido"] is None:
            check = r["nota"] or ""
        else:
            check = ("✔ " if r.get("coincide") else "✘ ") + f"Δ = {r['discrepancia']:+.2f}"
            if r["nota"]:
                check += f" ({r['nota']})"
        lines.append(f"| `{r['key']}` | {r['magnitud']} | {vs} | {r['unidad']} | {r['origen']} | {r['metodo']} | {r['confianza']} | {known} | {check} |")
    lines += ["", "## Altura mínima segura de Z según el azimut de J1", "",
              "Ver `altura_minima_z.csv` (barrido de θ1; d2 mínimo para que el carro no toque la base fija ni la corona).", ""]
    if result["link_map_ambiguous"]:
        lines += ["## Piezas con asignación de eslabón dudosa", ""] + [f"- `{p}`" for p in result["link_map_ambiguous"]] + [""]
    (out_dir / "medidas_cad.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=ROOT / "docs" / "cad")
    ap.add_argument("--link-map", type=Path, default=ROOT / "pc" / "config" / "link_map.yaml")
    ap.add_argument("--fast", action="store_true", help="muestreo más grueso (pruebas)")
    a = ap.parse_args(argv)
    step = a.step
    if step is None:
        try:
            step = sp.reference_assembly(ROOT / "cad")
        except FileNotFoundError:
            print("No hay STEP de ensamblaje en cad/: exporta el ensamblaje (Solid Edge: Guardar como -> STEP)")
            return 2
    res = extract(step, a.out_dir, a.link_map, fast=a.fast)
    for r in res["rows"]:
        flag = "" if r["conocido"] is None else ("  OK" if r.get("coincide") else "  DISCREPA")
        print(f"{r['key']:28s} {r['valor']!s:>22.22} {r['unidad']:8s}{flag}")
    print(f"tiempo {res['elapsed_s']} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
