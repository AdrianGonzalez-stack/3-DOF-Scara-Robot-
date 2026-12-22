"""Ensamblaje final del robot SCARA (diseño definitivo) y catálogo de marcas para los planos.

    python ensamblaje_final.py            # escribe cad/Ensamblaje_Final_v3/ (no sobrescribe)

14/12/2026: accionador J1 v3, carcasa de la pinza v2.3, tapa v2.4 y calzos de realce de 5 mm (marca 92).

Parte de cad/As_Base_STEP.stp (pose del CAD: θ1 = 163,80°, d2 = 186,97 mm, θ3 = 51,01°) y:
  - quita la pinza anterior (Caja_Servo, Pinion_Pinza, 2 × Cremallera_Pinza, tapa_pinza);
  - añade la pinza v2.1 (pc/cad_tools/design/pinza_v2.py, carcasa con el paso del cable corregido el 08/11) con el
    piñón v2.2 (pinon_pinza_v2_2.py) y el brazo en cruz del SG90 encajado en él; al servo del CAD se le quita su
    brazo modelado (estaba en la orientación antigua);
  - añade la tapa de la base en dos mitades (las de cad/Tapa_Base/Impresion_P1S), el Accionador_J1 de faldón
    (cad/Tapa_Base/Accionador_J1.stp, rediseñado en Solid Edge el 08/11/2026) y los 2 finales de carrera de J1 en sus
    peanas (tapa_base.py);
  - añade el tensor de J3 v2 (pc/cad_tools/design/tensor_j3_v2.py), sus 2 rodamientos y la correa;
  - añade la tornillería sobre los agujeros reales (pc/cad_tools/design/tornilleria.py).
El servo SG90 del CAD se conserva. Todas las piezas quedan en coordenadas del ensamblaje (origen en el eje J1).
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "design"))
sys.path.insert(1, str(HERE.parent))
sys.path.insert(2, str(HERE.parents[2] / "_obsoletos" / "pc" / "cad_tools" / "design"))   # generadores archivados el 13/12

import cadquery as cq  # noqa: E402

import cadutil as cu  # noqa: E402

ROOT = cu.ROOT
OUT = ROOT / "cad" / "Ensamblaje_Final_v3"      # 14/12/2026: accionador v3, pinza v2.3/v2.4, calzos (el del 09/11 queda en Ensamblaje_Final)
OLD_GRIPPER = ("tapa_pinza#1", "Cremallera_Pinza#1", "Cremallera_Pinza#2", "Pinion_Pinza#1", "Caja_Servo#1")

# Subconjuntos (los grupos de pc/config/link_map.yaml: base + J1 / J2 (carro Z) / J3 / pinza)
SUB = {1: "Base y articulación J1", 2: "Columna y eje Z", 3: "Codo, antebrazo y J3", 4: "Pinza v2"}
IMP = "Impresa 3D (FDM)"
COM = "Comercial"


@dataclass
class Item:
    marca: int
    nombre: str              # designación en los planos
    tipo: str                # Impresa 3D / Comercial
    sub: int
    material: str
    fuente: str              # archivo de origen
    instancias: list = field(default_factory=list)   # nombres en el ensamblaje
    nota: str = ""


ITEMS = [
    Item(1, "Base", IMP, 1, "PLA/PETG", "cad/Part/Base.par", ["Base#1"]),
    Item(2, "Tapa de la base, mitad A", IMP, 1, "PLA/PETG", "cad/Tapa_Base/Impresion_P1S/Tapa_Base_mitad_A.stp", ["Tapa_Base_mitad_A"]),
    Item(3, "Tapa de la base, mitad B", IMP, 1, "PLA/PETG", "cad/Tapa_Base/Impresion_P1S/Tapa_Base_mitad_B.stp", ["Tapa_Base_mitad_B"]),
    Item(4, "Plato base (fijo)", IMP, 1, "PLA/PETG", "cad/Part/PlatoBase.par", ["PlatoBase#1"]),
    Item(5, "Plato inferior (gira con J1)", IMP, 1, "PLA/PETG", "cad/Part/PlatoInferior_Base.par", ["PlatoInferior_Base#1"]),
    Item(6, "Corona J1, z = 64", IMP, 1, "PLA/PETG", "cad/Part/PlatoSuperior_Base_0.par", ["PlatoSuperior_Base_0#1"]),
    Item(7, "Piñón J1, z = 21", IMP, 1, "PLA/PETG", "cad/Part/Pinion_Base.par", ["Pinion_Base#1"]),
    Item(8, "Accionador de finales J1 (faldón) v3", IMP, 1, "PLA/PETG", "cad/Accionador_J1/v3/Imprimir/Accionador_J1_v3.stp", ["Accionador_J1"]),
    Item(92, "Calzo de realce de la base, 5 mm", IMP, 1, "PETG", "cad/Utillaje/Imprimir/Utillaje_calzo_realce_imprimir.stp",
         ["Calzo_1", "Calzo_2", "Calzo_3", "Calzo_4"], "uno en cada esquina; sube la base 5 mm"),
    Item(9, "Rodamiento axial 104 × 80", COM, 1, "Acero", "cad/Part/PiezasExternas/RodAxial_104x80mm.par", ["RodAxial_104x80mm#1", "RodAxial_104x80mm#2"]),
    Item(10, "Motorreductor JGB37-520 12 V con encoder", COM, 1, "—", "cad/Part/PiezasExternas/motor_dc.par", ["motor_dc#3", "motor_dc#1", "motor_dc#2"],
         "J1, Z y J3"),
    Item(11, "Escuadra del motor JGB37-520", COM, 1, "Acero (chapa ≈ 1,4 mm)", "cad/Part/PiezasExternas/SoporteMotor.par",
         ["SoporteMotor#3", "SoporteMotor#1", "SoporteMotor#2"], "se suministra con el motor"),
    Item(12, "Módulo final de carrera", COM, 1, "—", "cad/Part/PiezasExternas/FinalCarrera.par",
         ["FinalCarrera_J1_inicio", "FinalCarrera_J1_fin", "FinalCarrera#3", "FinalCarrera#4", "FinalCarrera#1", "FinalCarrera#2"], "J1 ×2, Z ×2, J3 ×2"),
    Item(13, "Varilla lisa Ø12 × 400", COM, 2, "Acero", "cad/Part/PiezasExternas/Columna.par", ["Columna#1", "Columna#2", "Columna#3", "Columna#4"]),
    Item(14, "Husillo TR8 × 400 con tuerca", COM, 2, "Acero / latón", "cad/Part/PiezasExternas/Tornillo_sin_fin.par", ["Tornillo_sin_fin#1"]),
    Item(15, "Acoplamiento motor–husillo", COM, 2, "Aluminio", "cad/Part/PiezasExternas/acoplador.par", ["acoplador#1"]),
    Item(16, "Placa superior de columnas", IMP, 2, "PLA/PETG", "cad/Part/LimiteSuperoior.par", ["LimiteSuperoior#1"]),
    Item(17, "Soporte del final de Z superior", IMP, 2, "PLA/PETG", "cad/Part/fin_carrera_soporte_superior.par", ["fin_carrera_soporte_superior#1"]),
    Item(18, "Rodamiento 22 × 8 × 7 (608)", COM, 2, "Acero", "cad/Part/PiezasExternas/Rod_22x8mm.par",
         ["Rod_22x8mm#3", "Rod_22x8mm#1", "Rod_22x8mm#2", "Rod_22x8mm#4", "Rod_22x8mm#5"], "husillo ×1, eje J3 ×2, tensor J3 ×2"),
    Item(19, "Codo (carro Z)", IMP, 3, "PLA/PETG", "cad/Part/Codo.par", ["Codo#1"]),
    Item(20, "Tapa superior del codo", IMP, 3, "PLA/PETG", "cad/Part/Codo_superior.par", ["Codo_superior#1"]),
    Item(21, "Cubierta del codo", IMP, 3, "PLA/PETG", "cad/Part/Cobertura_Codo.par", ["Cobertura_Codo#1"]),
    Item(22, "Antebrazo", IMP, 3, "PLA/PETG", "cad/Part/antebrazo .par", ["antebrazo#1"]),
    Item(23, "Polea dentada 16 (motriz J3)", COM, 3, "Aluminio", "cad/Part/PiezasExternas/Polea_16mm.par", ["Polea_16mm#1"]),
    Item(24, "Polea dentada 44 (conducida J3)", COM, 3, "Aluminio", "cad/Part/PiezasExternas/Polea44mm.par", ["Polea44mm#1"]),
    Item(25, "Rodamiento axial 42 × 25", COM, 3, "Acero", "cad/Part/PiezasExternas/RodAxial_42x25mm.par", ["RodAxial_42x25mm#1", "RodAxial_42x25mm#2"]),
    Item(26, "Eje J3, barra 150 mm", COM, 3, "Acero", "cad/Part/PiezasExternas/Barra_150mm.par", ["Barra_150mm#1"]),
    Item(27, "Correa GT2 cerrada, 6 mm, 300 mm (J3)", COM, 3, "Caucho / fibra", "pc/cad_tools/design/tensor_j3_v2.py", ["Correa_J3"],
         "banda lisa en el CAD; 150 dientes TODO(HW)"),
    Item(28, "Carcasa de la pinza v2.3", IMP, 4, "PETG", "cad/Pinza/Rediseno_v2_3/Imprimir/Pinza_v2_3_Carcasa_imprimir.stp", ["Pinza_Carcasa"]),
    Item(29, "Tapa de la pinza v2.4", IMP, 4, "PETG", "cad/Pinza/Rediseno_v2_4/Imprimir/Pinza_v2_4_Tapa_imprimir.stp", ["Pinza_Tapa"]),
    Item(30, "Piñón de la pinza v2.2, m 1,5 z 18", IMP, 4, "PETG", "cad/Pinza/Rediseno_v2_2/Imprimir/Pinza_v2_2_Pinon_imprimir.stp", ["Pinza_Pinon"],
         "holgura del bolsillo según la galga (Variantes_holgura/)"),
    Item(31, "Cremallera de la pinza", IMP, 4, "PETG", "cad/Pinza/Rediseno_v2_1/Imprimir/Pinza_v2_Cremallera_imprimir.stp",
         ["Pinza_Cremallera_1", "Pinza_Cremallera_2"]),
    Item(32, "Mordaza", IMP, 4, "PETG", "cad/Pinza/Rediseno_v2_1/Imprimir/Pinza_v2_Mordaza_imprimir.stp", ["Pinza_Mordaza_1", "Pinza_Mordaza_2"]),
    Item(33, "Servo SG90", COM, 4, "—", "cad/Pinza/Servomotor.par", ["Servomotor#1"], "con 2 tornillos de oreja y 3 brazos"),
    Item(90, "Brazo en cruz del SG90", COM, 4, "Plástico", "incluido con el servo (modelo: pinon_pinza_v2_2.py)", ["Pinza_Brazo_SG90"],
         "encajado a presión en el piñón, sin tornillo"),
    Item(91, "Suplemento del brazo del servo (0,4 … 2,4)", IMP, 4, "PETG", "cad/Pinza/Rediseno_v2_2/Imprimir/Pinza_v2_2_Suplementos_imprimir.stp", [],
         "solo si hace falta: espesor = D − 7,63 (docs/cad/pinza_v2.md § 9.6)"),
    Item(44, "Soporte superior del tensor J3", IMP, 3, "PETG", "cad/Tensor_J3_v2/Imprimir/Tensor_J3_v2_Soporte_superior_imprimir.stp", ["Tensor_Soporte_superior"]),
    Item(45, "Soporte inferior del tensor J3", IMP, 3, "PETG", "cad/Tensor_J3_v2/Imprimir/Tensor_J3_v2_Soporte_inferior_imprimir.stp", ["Tensor_Soporte_inferior"]),
    Item(46, "Buje del rodillo tensor", IMP, 3, "PETG", "cad/Tensor_J3_v2/Imprimir/Tensor_J3_v2_Buje_imprimir.stp", ["Tensor_Buje_O", "Tensor_Buje_I"]),
    Item(47, "Anillo del rodillo tensor", IMP, 3, "PETG", "cad/Tensor_J3_v2/Imprimir/Tensor_J3_v2_Anillo_imprimir.stp", ["Tensor_Anillo_O", "Tensor_Anillo_I"]),
]
# Tornillería normalizada: modelada y contada por tornilleria.py; build() rellena esta lista
NORMALIZADOS = []
_OLD_NORMALIZADOS = [
    (34, "Tornillo avellanado ISO 10642 M6 × 20", 4, 1, "tapa → base"),
    (35, "Tuerca ISO 4032 M6", 4, 1, "alojamientos de la base"),
    (36, "Tornillo ISO 4762 M3 × 10", 4, 1, "módulos de final J1 → peanas (PCB 1,6)"),
    (37, "Tornillo ISO 4762 M3 × 30", 1, 1, "cierre del accionador"),
    (38, "Tornillo ISO 4762 M3 × 10", 2, 1, "pestañas de unión de las mitades de la tapa"),
    (39, "Tuerca ISO 4032 M3", 7, 1, "tapa 4, accionador 1, pestañas 2"),
    (40, "Tornillo ISO 4762 M3 × 10", 12, 4, "antebrazo 6, tapa pinza 4, mordazas 2"),
    (41, "Tuerca ISO 4032 M3", 12, 4, "cautivas: anillo 6, salientes 4, cremalleras 2"),
    (42, "Brida de nailon (ancho ≤ 3,6)", 2, 1, "cables de los finales J1"),
    (43, "Tornillería M3/M4/M5 del resto del robot", 1, 0, "lote; cantidades TODO(contar en el montaje)"),
    (48, "Tornillo ISO 4762 M4 × 15", 4, 3, "soportes del tensor → Codo y Codo_superior"),
    (49, "Tornillo ISO 4762 M4 × 30", 2, 3, "ejes de los rodillos del tensor"),
    (50, "Tuerca ISO 4032 M4", 6, 3, "4 cautivas en las patas, 2 en los ejes"),
    (51, "Arandela ISO 7089 M4", 4, 3, "ejes de los rodillos del tensor"),
]


def lid_halves():
    """Las mitades de cad/Tapa_Base/Impresion_P1S, que son la referencia de fabricación (la A lleva el taladro Ø15
    para cables que añadió el equipo), llevadas a su sitio en el ensamblaje. Los archivos de impresión solo están
    trasladados: la traslación sale de comparar sus cajas con las de la división geométrica de Tapa_Base.stp."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    def lo(s):
        b = Bnd_Box()
        BRepBndLib.AddOptimal_s(s.wrapped, b, False, False)
        return b.Get()[:3]

    out = []
    for geo, name in zip(_lid_halves_geometric(), ("Tapa_Base_mitad_A", "Tapa_Base_mitad_B")):
        pr = cq.importers.importStep(str(ROOT / f"cad/Tapa_Base/Impresion_P1S/{name}.stp")).val()
        d = [a - b for a, b in zip(lo(geo), lo(pr))]
        out.append(pr.translate(cq.Vector(*d)))
    return tuple(out)


def _lid_halves_geometric():
    """Corte por y = 0 de cad/Tapa_Base/Tapa_Base.stp con lengüetas y pestañas en A (como se generaron los de impresión)."""
    z0, z_web, z_top, clr = 12.0, 14.0, 16.0, 0.25
    tongues, tabs = [(118.5, 8.0, 6.0), (165.0, 8.0, 6.0)], [(131.0, 12.0, 10.0), (148.0, 12.0, 10.0)]
    lid = cq.importers.importStep(str(ROOT / "cad/Tapa_Base/Tapa_Base.stp"))
    big = 400.0
    a = lid.intersect(cq.Workplane("XY").box(big, big / 2, 100, centered=(True, False, True)))
    b = lid.intersect(cq.Workplane("XY").box(big, big / 2, 100, centered=(True, False, True)).translate((0, -big / 2, 0)))

    def blk(x0, w, y0, d, za, zb):
        return cq.Workplane("XY").box(w, d, zb - za, centered=False).translate((x0, y0 - d, za))

    for x0, w, d in tongues + tabs:
        a = a.union(blk(x0, w, 0.0, d, z0, z_web))
        b = b.cut(blk(x0 - clr, w + 2 * clr, 0.0, d + clr, z0 - 1, z_web + clr))
    for x0, w, d in tabs:
        h = cq.Workplane("XY").workplane(offset=z0 - 1).center(x0 + w / 2, -d / 2).circle(1.7).extrude(z_top - z0 + 2)
        a, b = a.cut(h), b.cut(h)
    return a.val(), b.val()


def build() -> tuple[dict, list]:
    import pinon_pinza_v2_2 as p22
    import pinza_v2
    import tapa_base
    import tensor_j3_v2
    old = cu.parts()
    shapes = {k: cq.Shape.cast(v.shape) for k, v in old.items() if k not in OLD_GRIPPER}
    parts, _ = pinza_v2.build_all()
    parts["Pinon"] = p22.build_pinion()                                    # piñón v2.2 (08/11/2026)
    # 13/12/2026: carcasa v2.3 (cámara r 22,5 sin boca) y tapa v2.4 (rebaje para el piñón), de sus generadores
    import pinza_carcasa_v2_3 as c3
    import pinza_tapa_v2_4 as t4
    parts["Carcasa"] = parts["Carcasa"].cut(c3.camara_nueva())
    parts["Tapa"] = pinza_v2.L(pinza_v2.build_cover().cut(t4.rebaje()))
    for k, wp in parts.items():
        shapes[f"Pinza_{k}"] = pinza_v2.to_world(wp).val()
    # servo sin el brazo modelado en el CAD (orientación antigua) + brazo real encajado en el bolsillo del piñón v2.2
    servo_l = pinza_v2.to_local(old["Servomotor#1"].shape)
    body = servo_l.intersect(pinza_v2.box(-40, 40, -40, 40, p22.Z_SERVO_BOTTOM + 0.01, 260))
    shapes["Servomotor#1"] = pinza_v2.to_world(body).val()
    shapes["Pinza_Brazo_SG90"] = pinza_v2.to_world(p22.horn_model(p22.Z_POCKET_FLOOR)).val()
    a, b = lid_halves()
    shapes["Tapa_Base_mitad_A"], shapes["Tapa_Base_mitad_B"] = a, b
    shapes["Accionador_J1"] = cq.importers.importStep(str(ROOT / "cad/Accionador_J1/v3/Imprimir/Accionador_J1_v3.stp")).val()   # v3, 13/12/2026
    import utillaje as ut                                                  # calzos de realce (13/12/2026): mesa en z = −68 − 5
    for i, (x, y, g) in enumerate(ut.esquinas_base(), 1):
        shapes[f"Calzo_{i}"] = ut.mover(ut.calzo(), x, y, -68.0 - ut.P.realce, g)
    for name, _a, sh in tapa_base.switch_instances():
        shapes[f"FinalCarrera_J1_{'inicio' if 'ini' in name.lower() or 'home' in name.lower() else 'fin'}"] = cq.Shape.cast(sh)
    tensor, _ = tensor_j3_v2.build_all()
    for k, wp in tensor.items():
        shapes[f"Tensor_{k}"] = wp.val()
    shapes["Rod_22x8mm#4"] = tensor_j3_v2.build_bearing(tensor_j3_v2.ROLLER_O).val()
    shapes["Rod_22x8mm#5"] = tensor_j3_v2.build_bearing(tensor_j3_v2.ROLLER_I).val()
    shapes["Correa_J3"] = tensor_j3_v2.build_belt().val()
    import link_map
    import tornilleria
    group = lambda n: link_map.classify("x/" + (n if "#" in n else n + "#1"))["group"]
    fast, log = tornilleria.build(shapes, group)
    shapes.update(fast)
    SUBG = {"base": 1, "j1": 2, "j2": 3, "j3": 3, "gripper": 4}
    used = {it.marca for it in ITEMS}
    rows, marks = {}, iter(m for m in range(34, 200) if m not in used)
    for desc, grp, use in log:
        r = rows.setdefault((SUBG[grp], desc), [0, []])
        r[0] += 1
        if use not in r[1]:
            r[1].append(use)
    NORMALIZADOS.clear()
    for (sub, desc), (q, uses) in sorted(rows.items()):
        NORMALIZADOS.append((next(marks), desc.replace("ISO4762", "Tornillo ISO 4762").replace("ISO10642", "Tornillo avellanado ISO 10642").replace("ISO4032", "Tuerca ISO 4032").replace("ISO7089", "Arandela ISO 7089").replace("x", " × "), q, sub, "; ".join(uses)))
    NORMALIZADOS.append((next(marks), "Brida de nailon (ancho ≤ 3,6)", 2, 1, "cables de los finales J1"))
    NORMALIZADOS.append((next(marks), "Tornillo autorroscante del SG90 (2 × 8)", 2, 4, "orejas del servo → repisa de la carcasa (vienen con el servo)"))
    return shapes, ITEMS


# Nombre de producto en el STEP de cada pieza nueva (las del CAD original conservan el suyo). El lector
# (occ_assembly.load_parts) numera por nombre entre hermanos: Columna#1..#4, FinalCarrera#1..#6, etc.
STEP_NAME = {"Tapa_Base_mitad_A": "Tapa_Base_mitad_A", "Tapa_Base_mitad_B": "Tapa_Base_mitad_B", "Accionador_J1": "Accionador_J1",
             "FinalCarrera_J1_inicio": "FinalCarrera", "FinalCarrera_J1_fin": "FinalCarrera",
             "Pinza_Carcasa": "Carcasa_v2", "Pinza_Tapa": "Tapa_pinza_v2", "Pinza_Pinon": "Pinon_v2",
             "Pinza_Cremallera_1": "Cremallera_v2", "Pinza_Cremallera_2": "Cremallera_v2",
             "Pinza_Mordaza_1": "Mordaza_v2", "Pinza_Mordaza_2": "Mordaza_v2", "Servomotor#1": "Servomotor",
             "Pinza_Brazo_SG90": "Brazo_SG90", "Calzo_1": "Calzo_realce", "Calzo_2": "Calzo_realce",
             "Calzo_3": "Calzo_realce", "Calzo_4": "Calzo_realce"}
TOP, GRIPPER_SUB = "SCARA_final", "pinza_v2"


def write_step(shapes: dict, path: Path) -> dict:
    """STEP AP214 con XCAF: piezas en coordenadas del ensamblaje (posición identidad), con la estructura del CAD
    original (todo colgando de SCARA_final y la pinza en el subconjunto pinza_v2). Devuelve clave -> ruta."""
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_AsIs
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFDoc import XCAFDoc_DocumentTool

    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

    def named(label, name):
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(name))
        return label

    top = named(st.NewShape(), TOP)
    sub = named(st.NewShape(), GRIPPER_SUB)
    gripper = [k for k in shapes if k.startswith("Pinza_")] + ["Servomotor#1"]
    order = [k for k in shapes if k not in gripper]           # CAD original en su orden, después tapa, accionador y finales J1
    counts, paths = {}, {}
    for keys, parent, prefix in ((order, top, TOP), (gripper, sub, f"{TOP}/{GRIPPER_SUB}#1")):
        for k in keys:
            name = STEP_NAME.get(k, k.rsplit("#", 1)[0])
            lab = named(st.AddShape(shapes[k].wrapped, False), name)
            st.AddComponent(parent, lab, TopLoc_Location())
            counts[(prefix, name)] = counts.get((prefix, name), 0) + 1
            paths[k] = f"{prefix}/{name}#{counts[(prefix, name)]}"
    st.AddComponent(top, sub, TopLoc_Location())
    st.UpdateAssemblies()
    w = STEPCAFControl_Writer()
    w.SetNameMode(True)
    w.Transfer(doc, STEPControl_AsIs)
    if w.Write(str(path)) != IFSelect_RetDone:
        raise RuntimeError(f"no se pudo escribir {path}")
    return paths


def check_lid(a, b) -> dict:
    """Coincidencia de cada mitad colocada con la división geométrica (la A difiere en el taladro de cables)."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
    out = {}
    for sh, geo, f in ((a, _lid_halves_geometric()[0], "Tapa_Base_mitad_A"), (b, _lid_halves_geometric()[1], "Tapa_Base_mitad_B")):
        c = BRepAlgoAPI_Common(sh.wrapped, geo.wrapped)
        c.Build()
        out[f] = {"vol_mm3": round(sh.Volume(), 1), "vol_division_geometrica_mm3": round(geo.Volume(), 1),
                  "comun_mm3": round(cq.Shape.cast(c.Shape()).Volume(), 1)}
    return out


def main() -> int:
    if OUT.exists() and any(OUT.iterdir()):
        raise SystemExit(f"{OUT} ya tiene archivos: no se sobrescribe")
    OUT.mkdir(parents=True, exist_ok=True)
    shapes, items = build()
    names = {n for it in items for n in it.instancias}
    missing = sorted(names - set(shapes))
    extra = sorted(k for k in set(shapes) - names if not k.startswith(("Torn_", "Tuer_", "Aran_")))
    if missing or extra:
        raise SystemExit(f"catálogo y ensamblaje no cuadran: faltan {missing}, sobran {extra}")
    paths = write_step(shapes, OUT / "SCARA_ensamblaje_final.stp")
    cat = {"pose": {"theta1_deg": 163.801, "d2_mm": 186.967, "theta3_deg": 51.008}, "subconjuntos": SUB, "rutas_step": paths,
           "items": [asdict(it) | {"cantidad": len(it.instancias) or 1,
                                   "volumen_cm3": round(shapes[it.instancias[0]].Volume() / 1000, 2) if it.instancias else None}
                     for it in items],
           "normalizados": [{"marca": m, "nombre": n, "cantidad": q, "sub": s, "uso": u} for m, n, q, s, u in NORMALIZADOS],
           "comprobacion_tapa": check_lid(shapes["Tapa_Base_mitad_A"], shapes["Tapa_Base_mitad_B"])}
    (OUT / "catalogo.json").write_text(json.dumps(cat, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"instancias": len(shapes), "items": len(items), "tapa": cat["comprobacion_tapa"]}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
