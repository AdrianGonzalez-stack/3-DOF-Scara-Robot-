"""Genera pc/config/geometry.yaml a partir de docs/cad/medidas_cad.json.

Cada constante lleva un comentario con su procedencia (clave de medidas_cad.md).
Lo que no está en el CAD se marca TODO(HW). El test de coherencia comprueba que
geometry.yaml == medidas_cad y que firmware/include/geometry.h == geometry.yaml.

Uso:  python pc/cad_tools/export_geometry.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEDIDAS = ROOT / "docs" / "cad" / "medidas_cad.json"
OUT = ROOT / "pc" / "config" / "geometry.yaml"

# clave yaml -> (clave en medidas_cad, decimales, comentario)
FROM_CAD = [
    ("L1", "L1", 3, "mm, distancia J1-J3 en XY"),
    ("L3", "L3", 3, "mm, distancia J3-TCP en XY (TCP = centro de la pinza)"),
    ("z0", "tcp_z_at_d2_0", 3, "mm, z del TCP (punta de dedos) con d2 = 0"),
    ("z_travel", "z_travel", 3, "mm, carrera geométrica de Z entre topes"),
    ("d2_min_safe", "d2_min_safe", 3, "mm, por debajo choca el motor del codo con el de J1 (θ1 ≈ -16..24°)"),
    ("theta3_min", "theta3_geom_min", 3, "deg, θ3 mínimo sin colisión"),
    ("theta3_max", "theta3_geom_max", 3, "deg, θ3 máximo sin colisión"),
    ("keep_xmin", "keep_xmin", 3, "mm, zona prohibida sobre la base"),
    ("keep_xmax", "keep_xmax", 3, "mm"),
    ("keep_ymin", "keep_ymin", 3, "mm"),
    ("keep_ymax", "keep_ymax", 3, "mm"),
    ("keep_z", "keep_z", 3, "mm, z mínima del TCP dentro de la zona prohibida"),
    ("gripper_radius", "gripper_radius", 3, "mm, radio de la pinza alrededor del TCP"),
    ("j1_ratio", "j1_transmission_ratio", 6, "corona 64 : piñón 21"),
    ("j3_ratio", "j3_transmission_ratio", 6, "polea 44 : 16"),
    ("theta1_cad", "theta1_cad", 3, "deg, pose de exportación del STEP"),
    ("d2_cad", "d2_cad", 3, "mm, pose de exportación del STEP"),
    ("theta3_cad", "theta3_cad", 3, "deg, pose de exportación del STEP"),
    ("tcp_x_cad", "tcp_x_cad", 3, "mm, TCP en la pose del CAD"),
    ("tcp_y_cad", "tcp_y_cad", 3, "mm"),
    ("tcp_z_cad", "tcp_z_cad", 3, "mm"),
    ("j3_axis_x_cad", "j3_axis_x", 3, "mm, eje J3 en la pose del CAD"),
    ("j3_axis_y_cad", "j3_axis_y", 3, "mm"),
    ("forearm_far_point", "forearm_far_point", 3, "mm, radio de la envolvente del antebrazo desde J3"),
]


def load_medidas(path: Path = MEDIDAS) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {r["key"]: r for r in data["rows"]}


HW_FILE = ROOT / "pc" / "config" / "hw_medidas.yaml"
HW_DEFAULTS = {"encoder_cpr": (44.0, "PENDING:t07", "cuentas x4 por vuelta del motor"),
               "gearbox_ratio": (30.0, "PENDING:t07", "reducción del JGB37-520 (EJEMPLO); la da cal"),
               "screw_lead": (8.0, "PENDING:t07", "avance del husillo mm/vuelta (TR8x8 = 8, TR8x2 = 2)")}


def hw_values() -> dict:
    """Hardware values not in the CAD: pc/config/hw_medidas.yaml (edited by hand after t07), else the EXAMPLE ones."""
    out = dict(HW_DEFAULTS)
    if HW_FILE.exists():
        import yaml
        data = yaml.safe_load(HW_FILE.read_text(encoding="utf-8")) or {}
        for k in out:
            if k in data:
                d = data[k]
                out[k] = (float(d["valor"]), str(d.get("estado", "")), str(d.get("nota", out[k][2])))
    return out


def build_yaml(rows: dict) -> str:
    hw = hw_values()
    lines = [
        "# Geometría del robot (mm, grados). GENERADO por pc/cad_tools/export_geometry.py",
        "# desde docs/cad/medidas_cad.json (extraído de cad/As_Base_STEP.stp). No editar a mano.",
        "# Convenciones: docs/CONVENCIONES.md · DH: docs/KINEMATICS.md",
        "",
    ]
    for key, src, dec, comment in FROM_CAD:
        r = rows[src]
        lines.append(f"{key}: {r['valor']:.{dec}f}  # [{src}] {comment} (confianza {r['confianza']})")
    lines += [
        "",
        "# No están en el CAD: pc/config/hw_medidas.yaml (ver docs/RUNBOOK_MEDIDAS.md y docs/PENDIENTES_HW.md)",
        *[f"{k}: {v:.1f}".ljust(25) + f"# {st} {nota}" for k, (v, st, nota) in hw.items()],
        "singular_deg: 3.0        # umbral de singularidad en θ3",
        "",
        "# Finales de J1 en la tapa de la base (cad/Tapa_Base, D17): θ1 de conmutación con los finales",
        "# centrados (docs/cad/tapa_base/resultados.json); límites blandos a 4° de cada uno",
        "j1_sw_home: 153.6       # deg, \"J1 inicio\" (GPIO 23) = homeoff",
        "j1_sw_end: 196.7        # deg, \"J1 fin\" (GPIO 22)",
        "j1_sw_margin: 4.0",
        "",
        "# Límites articulares por defecto del firmware (EJEMPLO hasta calibrar con cal)",
        "joint_limits:",
        "  j1: [157.6, 192.7]    # ventana entre los finales de la tapa con 4° de margen (TODO(HW): t06)",
        "  j2: [12.0, 241.6]      # d2_min_safe + margen .. z_travel - 5",
        "  j3: [-116.5, 115.0]    # dentro de [theta3_min, theta3_max]",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    rows = load_medidas()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_yaml(rows), encoding="utf-8")
    print(f"escrito {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
