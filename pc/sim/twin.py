"""Gemelo 3D del robot a partir del CAD.

- CollisionModel: nubes de superficie del STEP (pc/sim/assets/clouds.npz, generadas por
  cad_tools/extract_kinematics.py) agrupadas por eslabón según pc/config/link_map.yaml.
  Coloca cada grupo para una configuración (θ1, d2, θ3) y calcula distancias mínimas entre
  grupos con árboles KD (mejor esfuerzo; resolución ~ el submuestreo, 4 mm por defecto).
- collision_map(): mapa de distancia mínima en función de (θ1, θ3, d2), propuesta de límites
  blandos de θ3 y de la altura mínima segura de Z.  -> informe/figuras/mapa_colisiones*.png
- export_meshes(): STL simplificados por eslabón (pc/sim/assets/*.stl) y pc/sim/viewer/robot_data.js
  para el visor three.js (pc/sim/viewer/index.html).

Uso:  python -m sim.twin map | meshes
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc"))
ASSETS = ROOT / "pc" / "sim" / "assets"
LINK_MAP = ROOT / "pc" / "config" / "link_map.yaml"
GEOM = ROOT / "pc" / "config" / "geometry.yaml"
VIEWER = ROOT / "pc" / "sim" / "viewer"

# Piezas en contacto por diseño con el antebrazo (palancas de los finales de J3): no son obstáculos
J3_SENSORS = ("FinalCarrera#1", "FinalCarrera#2")
# Margen de colisión por par [mm]: el antebrazo pasa por diseño a 2-5 mm del codo
PAIR_MARGIN = {"brazo-base": 2.0, "brazo-estructura": 2.0, "brazo-codo": 0.5, "carro-base": 2.0}


def voxel_down(p: np.ndarray, size: float) -> np.ndarray:
    if len(p) == 0:
        return p
    k = np.floor(p / size).astype(np.int64)
    _, idx = np.unique(k, axis=0, return_index=True)
    return p[np.sort(idx)]


def rot_z(p: np.ndarray, deg: float, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    out = p.copy()
    x, y = p[:, 0] - cx, p[:, 1] - cy
    out[:, 0] = cx + c * x - s * y
    out[:, 1] = cy + s * x + c * y
    return out


class CollisionModel:
    def __init__(self, voxel: float = 4.0):
        data = np.load(ASSETS / "clouds.npz")
        lm = yaml.safe_load(LINK_MAP.read_text(encoding="utf-8"))
        g = yaml.safe_load(GEOM.read_text(encoding="utf-8"))
        self.q_cad = (g["theta1_cad"], g["d2_cad"], g["theta3_cad"])
        self.j3_cad = (g["j3_axis_x_cad"], g["j3_axis_y_cad"])
        groups: dict[str, list] = {k: [] for k in ("base", "j1", "j2", "j3", "gripper")}
        for key in data.files:
            if key == "__key__":
                continue
            path = key.replace("|", "/")
            grp = lm["piezas"].get(path, {}).get("group", "base")
            leaf = path.split("/")[-1]
            pts = voxel_down(data[key].astype(float), voxel)
            if grp in ("j2", "j3") and leaf.startswith(J3_SENSORS):   # sensores de J3: no son obstáculos
                grp = "j3_sensors"
                groups.setdefault(grp, [])
            if grp == "j1" and leaf.startswith(("Columna", "Tornillo_sin_fin")):
                groups.setdefault("j1_guides", []).append(pts)   # el carro desliza por ellas
            groups[grp].append(pts)
        self.g = {k: (np.vstack(v) if v else np.zeros((0, 3))) for k, v in groups.items()}
        self.arm = np.vstack([self.g["j3"], self.g["gripper"]])
        r = np.hypot(self.arm[:, 0] - self.j3_cad[0], self.arm[:, 1] - self.j3_cad[1])
        self.arm_far = self.arm[r > 40.0]   # fuera del cojinete de J3 (contacto de diseño con el codo)
        self.trees = {k: cKDTree(v) for k, v in self.g.items() if len(v)}
        self.tree_base = self.trees["base"]
        self.tree_j1 = self.trees["j1"]
        self.tree_j2 = self.trees["j2"]

    # -- colocación (relativa a la pose del CAD) -----------------------------------------
    def place_arm(self, q1, d2, q3, pts=None):
        p = self.arm_far if pts is None else pts
        p = rot_z(p, q3 - self.q_cad[2], *self.j3_cad)
        p = p + np.array([0, 0, d2 - self.q_cad[1]])
        return rot_z(p, q1 - self.q_cad[0])

    def place_carriage(self, q1, d2):
        p = self.g["j2"] + np.array([0, 0, d2 - self.q_cad[1]])
        return rot_z(p, q1 - self.q_cad[0])

    def distances(self, q1, d2, q3) -> dict:
        """Distancias mínimas [mm] entre pares de grupos (cap 60 mm)."""
        out = {}
        arm = self.place_arm(q1, d2, q3)
        out["brazo-base"] = float(self.tree_base.query(arm, distance_upper_bound=60, workers=-1)[0].min())
        # brazo vs columnas/placas (giran con J1): solo importan θ3 y d2
        arm_rel = rot_z(arm, -(q1 - self.q_cad[0]))
        out["brazo-estructura"] = float(self.tree_j1.query(arm_rel, distance_upper_bound=60, workers=-1)[0].min())
        rel3 = self.place_arm(self.q_cad[0], d2, q3) - np.array([0, 0, d2 - self.q_cad[1]])
        out["brazo-codo"] = float(self.tree_j2.query(rel3, distance_upper_bound=60, workers=-1)[0].min())
        car = self.place_carriage(q1, d2)
        out["carro-base"] = float(self.tree_base.query(car, distance_upper_bound=60, workers=-1)[0].min())
        return {k: min(v, 60.0) for k, v in out.items()}

    def clearance(self, q1, d2, q3) -> float:
        """Holgura respecto al margen de cada par [mm]; < 0 = colisión."""
        return min(v - PAIR_MARGIN[k] for k, v in self.distances(q1, d2, q3).items())

    def min_distance(self, q1, d2, q3) -> float:
        return self.clearance(q1, d2, q3)

    def check_trajectory(self, qs, step: int = 1) -> dict:
        """Distancia mínima a lo largo de una trayectoria articular [(θ1, d2, θ3), ...]."""
        worst, where = 1e9, None
        for i in range(0, len(qs), max(1, step)):
            d = self.min_distance(*qs[i])
            if d < worst:
                worst, where = d, i
        return {"holgura_min_mm": worst, "index": where, "colision": worst < 0.0}


def collision_map(model: CollisionModel | None = None, quick: bool = False) -> dict:
    from analysis.style import new_fig, save_fig, save_table
    m = model or CollisionModel(voxel=6.0 if quick else 4.0)
    q1s = np.arange(-180, 181, 30 if quick else 15)
    q3s = np.arange(-120, 121, 20 if quick else 10)
    d2s = np.array([0, 10, 20, 40, 80, 160, 240]) if not quick else np.array([0, 20, 120])
    D = np.zeros((len(d2s), len(q3s), len(q1s)))
    for k, d2 in enumerate(d2s):
        for j, q3 in enumerate(q3s):
            for i, q1 in enumerate(q1s):
                D[k, j, i] = m.min_distance(q1, d2, q3)
    safe = 5.0
    # θ3 libre de colisión con la estructura a cualquier altura
    struct = np.array([[m.distances(0, d2, q3)["brazo-estructura"] for q3 in q3s] for d2 in d2s]).min(axis=0)
    ok3 = q3s[struct >= safe]
    # altura mínima segura por (θ1, θ3)
    zmin = np.full((len(q3s), len(q1s)), np.nan)
    for j in range(len(q3s)):
        for i in range(len(q1s)):
            good = np.where(D[:, j, i] >= safe)[0]
            if len(good):
                zmin[j, i] = d2s[good[0]]
    np.savez_compressed(ASSETS / "collision_map.npz", D=D, q1=q1s, q3=q3s, d2=d2s)
    fig, axs = new_fig(9, 3.2, 1, 2)
    im = axs[0].imshow(D[0], origin="lower", aspect="auto", extent=[q1s[0], q1s[-1], q3s[0], q3s[-1]], cmap="RdYlGn", vmin=0, vmax=30)
    axs[0].set_title(f"Minimum clearance [mm] at d2 = {d2s[0]:.0f} mm")
    axs[0].set_xlabel("θ1 [deg]")
    axs[0].set_ylabel("θ3 [deg]")
    fig.colorbar(im, ax=axs[0])
    im2 = axs[1].imshow(zmin, origin="lower", aspect="auto", extent=[q1s[0], q1s[-1], q3s[0], q3s[-1]], cmap="viridis")
    axs[1].set_title(f"Minimum safe d2 (clearance ≥ {safe:.0f} mm)")
    axs[1].set_xlabel("θ1 [deg]")
    fig.colorbar(im2, ax=axs[1], label="d2 [mm]")
    save_fig(fig, "mapa_colisiones", "CAD", f"CAD point clouds ({'6' if quick else '4'} mm voxels): indicative only "
             "(exact θ3 limits: geometry.h)")
    # Grid of θ3 every 10-20°: the joint limits come from the exact OCC sweep (docs/cad/medidas_cad.md), not from here
    rows = [{"metric": "theta3_free_min_deg", "value": f"{ok3.min():.0f}" if len(ok3) else "nan",
             "description": f"θ3 free of structure contact at all heights (grid step {q3s[1] - q3s[0]:.0f}°)"},
            {"metric": "theta3_free_max_deg", "value": f"{ok3.max():.0f}" if len(ok3) else "nan",
             "description": f"θ3 free of structure contact at all heights (grid step {q3s[1] - q3s[0]:.0f}°)"},
            {"metric": "d2_min_safe_worst_mm", "value": f"{np.nanmax(zmin):.0f}", "description": "minimum safe d2, worst grid cell"},
            {"metric": "collisions_at_d2_0", "value": int((D[0] < safe).sum()),
             "description": f"configurations closer than {safe:.0f} mm at d2 = 0 (out of {D[0].size})"}]
    save_table(rows, "mapa_colisiones", "CAD", "Collision map (coarse, indicative)")
    return {"theta3_ok": (float(ok3.min()), float(ok3.max())) if len(ok3) else None,
            "d2_min_safe_worst": float(np.nanmax(zmin)), "rows": rows}


def export_meshes(tol: float = 0.8) -> Path:
    """STL simplificados por eslabón + robot_data.js para el visor."""
    sys.path.insert(0, str(ROOT / "pc" / "cad_tools"))
    import occ_assembly as oa
    import step_parser as sp
    from OCP.StlAPI import StlAPI_Writer
    lm = yaml.safe_load(LINK_MAP.read_text(encoding="utf-8"))
    step = sp.reference_assembly(ROOT / "cad")
    parts = oa.load_parts(step)
    groups: dict[str, list] = {}
    for p in parts:
        groups.setdefault(lm["piezas"].get(p.path, {}).get("group", "base"), []).append(p.shape)
    ASSETS.mkdir(parents=True, exist_ok=True)
    data = {"groups": {}, "q_cad": None, "j3_cad": None}
    g = yaml.safe_load(GEOM.read_text(encoding="utf-8"))
    data["q_cad"] = [g["theta1_cad"], g["d2_cad"], g["theta3_cad"]]
    data["j3_cad"] = [g["j3_axis_x_cad"], g["j3_axis_y_cad"]]
    data["geometry"] = {k: g[k] for k in ("L1", "L3", "z0")}
    data["keep"] = {"xmin": g["keep_xmin"], "xmax": g["keep_xmax"], "ymin": g["keep_ymin"], "ymax": g["keep_ymax"],
                    "z": g["keep_z"]}
    for name, shapes in groups.items():
        comp = oa.compound(shapes)
        nodes, tris = oa.mesh_arrays(comp, tol)
        w = StlAPI_Writer()
        w.Write(comp, str(ASSETS / f"{name}.stl"))
        data["groups"][name] = {"v": np.round(nodes, 1).ravel().tolist(), "f": tris.ravel().tolist()}
    VIEWER.mkdir(parents=True, exist_ok=True)
    js = VIEWER / "robot_data.js"
    js.write_text("// GENERADO por pc/sim/twin.py (python -m sim.twin meshes)\nwindow.ROBOT_DATA = " +
                  json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
    return js


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["map", "meshes"])
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    if a.what == "map":
        r = collision_map(quick=a.quick)
        print(r["rows"])
    else:
        print(export_meshes())
    return 0


if __name__ == "__main__":
    sys.exit(main())
