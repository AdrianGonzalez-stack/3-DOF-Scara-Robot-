"""Anexo de planos del robot SCARA (diseño final): genera el PDF A3 y las vistas previas PNG.

    python anexo.py                      # todo -> docs/anexo_planos/ (por lotes, cada uno en su proceso; une las páginas al final)
    python anexo.py --reanudar           # si se cortó: genera solo las hojas que faltan y une el PDF
    python anexo.py --solo 228 201       # solo esas hojas, en PNG (para revisar)

Fuente: ensamblaje final (ensamblaje_final.py) en la pose del CAD; las piezas de la pinza salen de su generador.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "design"))
sys.path.insert(1, str(HERE.parent))
sys.path.insert(2, str(HERE.parents[2] / "_obsoletos" / "pc" / "cad_tools" / "design"))   # generadores archivados el 13/12

import conjuntos as C  # noqa: E402
import dibujo as D  # noqa: E402
import ensamblaje_final as EF  # noqa: E402
import hojas as Hh  # noqa: E402

ROOT = EF.ROOT
OUT = ROOT / "docs" / "anexo_planos"
FECHA = "14/12/2026"
AUTORES = ["Adrián González", "Ainara Fernández", "María Reyes Verde", "Sergio Álvarez"]
AUTOR_CAJETIN = "A. González · A. Fernández · M. Reyes Verde · S. Álvarez"
PREF = "ACR-SCARA-"
TH1, TH3, D2 = 163.801, 51.008, 186.967
J3 = np.array([-192.06, 55.794])
TCP = np.array([-343.94, -49.8])
Z_TCP = 146.367
U_PINZA = -67.48 + 17.139                 # dirección de cierre de las mordazas en el mundo (pose del CAD)

SUBS = {
    1: ["Base#1", "Tapa_Base_mitad_A", "Tapa_Base_mitad_B", "PlatoBase#1", "PlatoInferior_Base#1", "PlatoSuperior_Base_0#1", "Pinion_Base#1",
        "Accionador_J1", "RodAxial_104x80mm#1", "RodAxial_104x80mm#2", "motor_dc#3", "SoporteMotor#3", "FinalCarrera_J1_inicio", "FinalCarrera_J1_fin",
        "Calzo_1", "Calzo_2", "Calzo_3", "Calzo_4"],
    2: ["Columna#1", "Columna#2", "Columna#3", "Columna#4", "Tornillo_sin_fin#1", "acoplador#1", "LimiteSuperoior#1", "fin_carrera_soporte_superior#1",
        "Rod_22x8mm#3", "motor_dc#1", "SoporteMotor#1", "FinalCarrera#3", "FinalCarrera#4"],
    3: ["Codo#1", "Codo_superior#1", "Cobertura_Codo#1", "antebrazo#1", "Polea_16mm#1", "Polea44mm#1", "RodAxial_42x25mm#1", "RodAxial_42x25mm#2",
        "Barra_150mm#1", "Rod_22x8mm#1", "Rod_22x8mm#2", "motor_dc#2", "SoporteMotor#2", "FinalCarrera#1", "FinalCarrera#2",
        "Tensor_Soporte_superior", "Tensor_Soporte_inferior", "Tensor_Buje_O", "Tensor_Buje_I", "Tensor_Anillo_O", "Tensor_Anillo_I",
        "Rod_22x8mm#4", "Rod_22x8mm#5", "Correa_J3"],
    4: ["Pinza_Carcasa", "Pinza_Tapa", "Pinza_Pinon", "Pinza_Brazo_SG90", "Pinza_Cremallera_1", "Pinza_Cremallera_2", "Pinza_Mordaza_1", "Pinza_Mordaza_2",
        "Servomotor#1"],
}
SUB_NOTES = {1: {10: "motor de J1", 11: "del motor de J1", 12: "J1 inicio y fin (tapa)"},
             2: {10: "motor de Z", 11: "del motor de Z", 12: "Z abajo y arriba", 18: "husillo, en la placa superior"},
             3: {10: "motor de J3", 11: "del motor de J3", 12: "J3 inicio y fin", 18: "eje de J3"}}
SUB_TITLES = {1: "Subconjunto 1: base y articulación J1", 2: "Subconjunto 2: columna y eje Z", 3: "Subconjunto 3: codo, antebrazo y J3",
              4: "Subconjunto 4: pinza v2.3 (tapa v2.4, piñón v2.2), explosionado"}

# Planos de pieza: marca -> (marco, origen, opciones)
GEAR_COLS = [("Dato", 50, "l"), ("Valor", 55, "l")]
PARTS = {
    1: ("base", "eje", {"notas": ["Taladros B: M6 para la tapa, con alojamiento de tuerca M6 (e/c 10) en la pared.",
                                  "Origen 0 = eje de J1."]}),
    2: ("base", "eje", {"notas": ["Mitad A (y ≥ 0): lleva las lengüetas de alineación y las 2 pestañas M3 (unión con la mitad B, marca 3).",
                                  "Taladro pasante Ø15 en (152,9; 34,9) para el paso de cables (añadido por el equipo).",
                                  "Avellanados de las esquinas para ISO 10642 M6 × 20. Origen 0 = eje de J1.",
                                  "Imprimir con la cara inferior sobre la cama (archivo Tapa_Base_mitad_A.stp)."]}),
    3: ("base", "eje", {"notas": ["Mitad B (y ≤ 0): bolsillos para las lengüetas y pestañas de la mitad A; la costura izquierda va pegada.",
                                  "Peanas de los finales de J1 y canales en arco para su ajuste angular. Origen 0 = eje de J1."]}),
    4: ("base", "eje", {"notas": ["Plato fijo entre los dos rodamientos axiales 104 × 80 (marca 9). Origen 0 = eje de J1."]}),
    5: ("j1", "eje", {"notas": ["Gira con J1; aprieta los rodamientos axiales. Dibujado con θ1 = 0. Origen 0 = eje de J1."]}),
    6: ("j1", "eje", {"tablas": [("DATOS DE LA RUEDA", GEAR_COLS, [["Número de dientes", "64"], ["Módulo (de Ø de cabeza)", "≈ 2"],
                                                                    ["Engrana con", "piñón z = 21 (marca 7)"], ["Relación", "64 : 21 = 3,048"],
                                                                    ["Distancia entre ejes", "85 (en el CAD)"]])],
                      "notas": ["Dibujada con θ1 = 0. Origen 0 = eje de J1."]}),
    7: ("base", "centro", {"tablas": [("DATOS DEL PIÑÓN", GEAR_COLS, [["Número de dientes", "21"], ["Módulo (de Ø de cabeza)", "≈ 2"],
                                                                      ["Engrana con", "corona z = 64 (marca 6)"]])],
                           "notas": ["Montado en el eje del motor de J1 (marca 10). Origen 0 = eje del piñón."]}),
    8: ("j1", "eje", {"notas": ["v3 (pc/cad_tools/accionador_j1_v3.py): conserva la abrazadera en U con M3 × 30 + tuerca de la v2.",
                                "El brazo rodea las placas de los finales por dentro con un travesaño en arco (r 97 … 109) y llega al faldón",
                                "en radial, a +12,6° del eje del brazo (z 30 … 37): ya no pasa sobre el conector de la placa HOME.",
                                "Faldón concéntrico con J1 (r 135,19) con rampas de entrada de 20°. Conmutación de diseño: 153,6° / 196,8°;",
                                "medida en el robot con los módulos al final de su arco: 146,6° / 204,7°. Dibujado con θ1 = 0. Origen 0 = eje de J1."]}),
    16: ("j1", "eje", {"notas": ["Une los extremos superiores de las 4 varillas; aloja el rodamiento del husillo (marca 18). Origen 0 = eje de J1."]}),
    17: ("j1", "esquina", {"notas": ["Soporte del final de carrera superior de Z."]}),
    19: ("j1", "eje", {"notas": ["Carro de Z: guiado por las 4 varillas y movido por el husillo. Dibujado con θ1 = 0: eje de J3 en x = 200.",
                                 "Origen 0 = eje de J1."]}),
    20: ("j1", "eje", {"notas": ["Dibujada con θ1 = 0: eje de J3 en x = 200. Origen 0 = eje de J1."]}),
    21: ("j1", "eje", {"notas": ["Dibujada con θ1 = 0: eje de J3 en x = 200. Origen 0 = eje de J1."]}),
    22: ("j3", "eje", {"notas": ["Origen 0 = eje de J3; el TCP (eje de la pinza) está en x = 184,98, y = 0.",
                                 "Los 6 taladros del extremo fijan la carcasa de la pinza (marca 28) con M3 × 10 y tuerca cautiva."]}),
    28: ("pinza", "eje", {"notas": ["Origen 0 = eje del piñón (TCP). X = dirección de cierre de las mordazas.",
                                    "Alojamiento hexagonal para tuerca M3 (e/c 5,8 × 2,6) bajo cada taladro del anillo (M3 × 10 desde el antebrazo).",
                                    "4 salientes laterales con ranura para tuerca M3, abierta hacia fuera: fijación de la tapa (marca 29).",
                                    "Ventana del SG90 (cuerpo + 0,25) en la posición original respecto del antebrazo.",
                                    "Paso del cable del servo junto al extremo del eje: ranura 5 × 2 + rebaje 4 × 1.",
                                    "v2.3: cámara del piñón de un solo cilindro r 22,5 hasta z 209,37, sin boca ni cono (holgura 1,6).",
                                    "Imprimir boca abajo sobre el anillo, sin soportes (perfil B: 4 perímetros, 25 % giroide)."]}),
    29: ("pinza", "eje", {"notas": ["4 orejetas con paso Ø3,4: M3 × 10 desde abajo hasta las tuercas de los salientes de la carcasa.",
                                    "Ø8 central: acceso al tornillo M2 del brazo del servo (opcional: el piñón v2.2 no lo necesita).",
                                    "v2.4: rebaje ciego en la cara interior, Ø33,2 en el fondo y Ø34,8 en la boca, 0,8 de fondo,",
                                    "pared a 45°: 1,0 de holgura axial al piñón. Imprimir con la cara exterior sobre la cama. Origen 0 = eje del piñón (TCP)."]}),
    30: ("pinza", "eje", {"tablas": [("DATOS DEL PIÑÓN v2.2", GEAR_COLS, [["Número de dientes", "18"], ["Módulo", "1,5"], ["Ángulo de presión", "20°"],
                                                                          ["Ø primitivo / cabeza / pie", "27 / 30 / 23,25"], ["Juego entre flancos", "0,30 (total)"],
                                                                          ["Carrera por grado", "0,236 mm/°"], ["Holgura del bolsillo", "0,20 (galga: 0,10 … 0,40)"]])],
                          "notas": ["Bolsillo del brazo en cruz del SG90 (4,4 de fondo, entrada de 0,4) alineado con las orejas; sin tornillo.",
                                    "Cubo: disco Ø30 + 2 orejas R20,9 (v ≥ 12): entra por la boca de la cámara con 0,6 de holgura.",
                                    "Anillo de apoyo r 4,5 … 9,5 a 0,2 de la tapa: retiene el piñón y el brazo. Paso central Ø6.",
                                    "Imprimir con la cara del bolsillo sobre la cama. Origen 0 = eje del piñón (docs/cad/pinza_v2.md § 9)."]}),
    91: ("pinza", "eje", {"tablas": [("JUEGO DE SUPLEMENTOS", GEAR_COLS, [["Espesores", "0,4 / 0,8 / 1,2 / 1,6 / 2,0 / 2,4"],
                                                                         ["Se elige", "el mayor ≤ D − 7,63"], ["Dibujado", "el de 0,8"]])],
                          "notas": ["Contorno del bolsillo del piñón 0,25 más pequeño, agujero Ø7 para el cubo del estriado.",
                                    "Va en el fondo del bolsillo, bajo el brazo del servo, solo si la medida D lo pide (docs/cad/pinza_v2.md § 9.6).",
                                    "Origen 0 = eje del piñón."]}),
    31: ("pinza", "eje", {"tablas": [("DATOS DE LA CREMALLERA", GEAR_COLS, [["Módulo", "1,5"], ["Ángulo de presión", "20°"], ["Paso", "4,712"],
                                                                            ["Altura del diente", "3,375"], ["Juego entre flancos", "0,10 (total)"]])],
                          "notas": ["Se fabrican 2 iguales (la segunda se monta girada 180°). Origen 0 = eje del piñón con la pinza cerrada.",
                                    "Cabeza con paso Ø3,4 y alojamiento hexagonal inferior para tuerca M3 (unión con la mordaza, M3 × 10).",
                                    "Imprimir plana, con los dientes en el plano de la cama."]}),
    32: ("pinza", "eje", {"y_corte": 0.0,
                          "tablas": [("COTAS FUNCIONALES (pinza_v2.py)", GEAR_COLS,
                                      [["Espesor / ancho del dedo", "6 / 19"], ["Longitud libre del dedo", "36,5"],
                                       ["Agarre → cara interior del brazo", "29,5 (1,5 a la carcasa)"],
                                       ["Paso de la cabeza de cremallera", "8,9 × 7,4 (y 13,3…22,2)"],
                                       ["Carrera por mordaza", "0 … 18 (hueco 0 … 36)"]])],
                          "notas": ["Se fabrican 2 iguales. Origen 0 = cara de agarre (x = 0) en el plano medio de la mordaza.",
                                    "Estrías horizontales de 0,6 mm a paso 2,5 en la cara de agarre (sin TPU).",
                                    "Imprimir tumbada sobre la cara y = −9,5, sin soportes."]}),
    92: ("base", "centro", {"notas": ["Se fabrican 4 iguales (pc/cad_tools/utillaje.py): uno bajo cada esquina de la base, girados 90° entre sí.",
                                      "Levantan la base 5 mm: la holgura del motor de Z sobre la mesa pasa de 2,5 a 7,5 mm.",
                                      "Nervios a 45° sobre una piel de 0,6; los labios abrazan la esquina de la base. Imprimir con la piel sobre la cama."]}),
    44: ("j1", "eje", {"notas": ["Cuelga de Codo_superior por sus 2 agujeros Ø4,3 (M4 × 16 + tuerca cautiva, sin taladrar).",
                                 "Ranura ±4 mm para el rodillo I y agujero fijo para el rodillo O. Dibujado con θ1 = 0. Origen 0 = eje de J1.",
                                 "Imprimir con la placa sobre la cama."]}),
    45: ("j1", "eje", {"notas": ["Se apoya en el suelo de Codo, en sus 2 agujeros Ø4,3 (desplazados ≈ 1,8 mm respecto de los del techo).",
                                 "Solo se une al soporte superior por los ejes de los rodillos. Dibujado con θ1 = 0. Origen 0 = eje de J1.",
                                 "Imprimir con la placa sobre la cama."]}),
    46: ("base", "centro", {"notas": ["Se fabrican 2 iguales. Tubo Ø7,9 para un rodamiento 608, paso Ø4,3 para M4 × 30.",
                                      "Imprimir de pie, con el resalte sobre la cama."]}),
    47: ("base", "centro", {"notas": ["Se fabrican 2 iguales. Aprieta la pista interior del rodamiento."]}),
}
SLICED = {2: "60,2 g", 3: "59,3 g", 31: "4,0 g", 32: "12,3 g"}     # laminado de la v2.1; el resto en docs/impresion


def pinza_shape(m):
    import pinon_pinza_v2_2 as p22
    import pinza_v2 as pz
    import pinza_carcasa_v2_3 as c3
    import pinza_tapa_v2_4 as t4
    b = {28: lambda: pz.rot(pz.build_housing().cut(c3.camara_nueva()), -pz.BETA), 29: lambda: pz.build_cover().cut(t4.rebaje()),
         30: lambda: pz.rot(p22.build_pinion(), -pz.BETA), 91: lambda: p22.shim(0.8),
         31: pz.build_rack, 32: pz.build_jaw}[m]
    return b().val().wrapped


def meta(numero, titulo, hoja, **kw):
    return {"numero": numero, "titulo": titulo, "hoja": hoja, "fecha": FECHA, "autor": AUTOR_CAJETIN, **kw}


def part_in_frame(shapes, cat, m):
    it = next(i for i in cat["items"] if i["marca"] == m)
    frame, datum, opts = PARTS[m]
    if frame == "pinza":
        return Hh.to_frame(pinza_shape(m), None, datum), it, opts
    return Hh.to_frame(shapes[it["instancias"][0]], frame if frame != "base" else None, datum), it, opts


def balloons_for(cat, marks, anchors, v, pl, instances):
    a2 = {}
    for it in cat["items"]:
        if it["marca"] not in marks:
            continue
        for n in it["instancias"]:
            if n in anchors and n in instances:
                a2[str(it["marca"])] = pl(v.p2(anchors[n]))
                break
    return a2


# --------------------------------------------------------------------------------------------
def sheet_general(shapes, cat, hoja, pdf, png):
    sh = D.Sheet(meta(PREF + "100", "Conjunto general", hoja, material="—", masa="—", escala=""))
    box = (42, 22, 214, 280)
    v, pl, s = C.draw_iso(sh, shapes, box)
    sh.set_scale(D.scale_txt(s))
    marks = {it["marca"] for it in cat["items"]}
    C.place_balloons(sh, balloons_for(cat, marks, C.visible_anchors(shapes, v), v, pl, set(shapes)), box)
    C.parts_list(sh, C.bom_rows(cat["items"], []), row_h=5.0)
    sh.text(30, 18, "Vista isométrica. Pose del CAD: θ1 = 163,8°, d2 = 187,0 mm, θ3 = 51,0°.", 2.3)
    sh.text(30, 13.5, "Piezas internas: cortes 102, 104 y subconjuntos. Tornillería: plano 103.", 2.3)
    sh.save(pdf, png)


def sheet_views_general(shapes, hoja, pdf, png):
    sh = D.Sheet(meta(PREF + "101", "Conjunto general: vistas y cotas principales", hoja, material="—", masa="—", escala="1:5"))
    s = 0.2
    comp = C.compound(list(shapes.values()))
    v_al, v_pl = D.View.named("alzado"), D.View.named("planta")
    g_al = D.hlr(comp, v_al, hidden=False, poly=True, mesh_tol=0.3, defl=0.1)
    g_pl = D.hlr(comp, v_pl, hidden=False, poly=True, mesh_tol=0.3, defl=0.1)
    lo_a, hi_a = D.bbox2(g_al["vis"])
    lo_p, hi_p = D.bbox2(g_pl["vis"])
    x_left = 72.0
    p_al = D.Place(s, np.array([lo_a[0], hi_a[1]]), np.array([x_left, 270]))
    y_al_bot = 270 - (hi_a[1] - lo_a[1]) * s
    p_pl = D.Place(s, np.array([lo_p[0], hi_p[1]]), np.array([x_left, y_al_bot - 26]))
    sh.draw_view(g_al, p_al, hidden=False)
    sh.draw_view(g_pl, p_pl, hidden=False)
    sh.view_label(x_left + (hi_a[0] - lo_a[0]) * s / 2, 274, "ALZADO")
    sh.view_label(x_left + (hi_p[0] - lo_p[0]) * s / 2, y_al_bot - 22, "PLANTA")
    for c, name in (((0.0, 0.0), "J1"), (J3, "J3"), (TCP, "TCP")):
        q = p_pl(np.array(c))
        sh.center_mark(q, 3, 2)
        sh.text(q[0] + 2, q[1] - 6.5, name, 2.5, weight="bold")
    for x in (0.0, J3[0], TCP[0]):
        a = p_al(np.array([x, lo_a[1]]))
        b = p_al(np.array([x, hi_a[1]]))
        sh.line([a - (0, 3), b + (0, 3)], "eje")
    kinematic_scheme(sh, np.array([382.0, 118.0]), 0.2)
    lo_b, hi_b = Hh.bbox(shapes["Base#1"])
    sh.dim(p_pl(np.array([lo_b[0], lo_b[1]])), p_pl(np.array([hi_b[0], lo_b[1]])), p_pl(np.array([0, lo_p[1]]))[1] - 8, hi_b[0] - lo_b[0])
    sh.dim(p_pl(np.array([hi_b[0], lo_b[1]])), p_pl(np.array([hi_b[0], hi_b[1]])), p_pl(np.array([hi_p[0], 0]))[0] + 8, hi_b[1] - lo_b[1], orient="v")
    za, zb = lo_a[1], hi_a[1]
    xr = p_al(np.array([hi_a[0], 0]))[0] + 8
    sh.dim(p_al(np.array([hi_a[0], za])), p_al(np.array([hi_a[0], zb])), xr, zb - za, orient="v")
    q = p_al(np.array([TCP[0], Z_TCP]))
    sh.dim(p_al(np.array([TCP[0], za])), q, p_al(np.array([lo_a[0], 0]))[0] - 8, Z_TCP - za, orient="v",
           txt=f"{D.fmt(Z_TCP - za, 1)} (TCP con d2 = 187)")
    rows = [["Configuración", "SCARA R-P-R (J1 giro, J2 vertical, J3 codo)"], ["L1 (J1–J3) / L3 (J3–TCP)", "200 / 184,98 mm"],
            ["Alcance radial", "15,02 … 384,98 mm"], ["Ventana de J1 (finales en la tapa)", "146,6° … 204,7° (medida)"],
            ["Límites de J3", "−112,4° … +78,9° medidos (geom. −117° … 117°)"], ["Carrera geométrica de Z", "246,6 mm (topes del CAD)"],
            ["Transmisión J1", "corona 64 : piñón 21 = 3,048"], ["Transmisión J2", "husillo TR8 × 8 (8 mm/vuelta, medido)"],
            ["Transmisión J3", "3,00 medida (poleas 20/60); el CAD: 44 : 16"], ["Pinza", "paralela, hueco 0 … 36 mm, servo SG90"],
            ["Pose dibujada", "θ1 = 163,8°, d2 = 187,0 mm, θ3 = 51,0°"]]
    y = sh.table(232, 282, [("Dato", 70, "l"), ("Valor", 106, "l")], rows, title="DATOS PRINCIPALES (pc/config/geometry.yaml)", row_h=5.0, size=2.4)
    sh.notes(232, y - 4, ["Cotas en mm. Ejes de J1, J3 y del TCP en trazo y punto.",
                          "Esquema cinemático: arco de trazo y punto = alcance máximo dentro de la ventana de J1.",
                          "La pinza, el accionador v3 y los calzos de 5 mm son los montados (planos 140 y 110)."], size=2.3, width=176)
    sh.save(pdf, png)


def kinematic_scheme(sh, o, s):
    """Esquema cinemático en planta (pose del CAD): eslabones, articulaciones, L1, L3, θ1, θ3, alcance y ventana de J1."""
    pl = D.Place(s, np.zeros(2), o)
    j3, tcp = pl(J3), pl(TCP)
    rmax = 200 + 184.98
    C.arc(sh, pl, (0, 0), rmax, 146.6, 204.7, "eje")
    for a in (146.6, 204.7):
        sh.line([o, pl(C.unit(a) * (rmax + 12))], "fino")
        t = pl(C.unit(a) * (rmax + 15))
        sh.text(t[0], t[1] - 1, D.fmt(a, 1) + "°", 2.3, ha="right")
    t = pl(C.unit(175) * (rmax + 6))
    sh.text(t[0] - 1, t[1] - 1, "R 384,98", 2.3, ha="right")
    sh.line([o, o + (18, 0)], "fino")                                   # referencia de θ1 (eje +X)
    C.arc(sh, pl, (0, 0), 60, 0, TH1, "fino")
    sh.arrowhead(pl(C.unit(TH1) * 60), pl(C.unit(TH1) * 60) - pl(C.unit(TH1 - 3) * 60))
    t = pl(C.unit(TH1 / 2) * 66)
    sh.text(t[0], t[1], "θ1 = 163,8°", 2.5, ha="left")
    ext = pl(J3 + (J3 / np.linalg.norm(J3)) * 70)                       # prolongación del eslabón 1 para θ3
    sh.line([j3, ext], "fino")
    C.arc(sh, pl, J3, 55, TH1, TH1 + TH3, "fino")
    sh.arrowhead(pl(J3 + C.unit(TH1 + TH3) * 55), pl(J3 + C.unit(TH1 + TH3) * 55) - pl(J3 + C.unit(TH1 + TH3 - 3) * 55))
    t = pl(J3 + C.unit(TH1 + TH3 / 2) * 62)
    sh.text(t[0], t[1], "θ3 = 51,0°", 2.5, ha="right")
    sh.line([o, j3], "marco")
    sh.line([j3, tcp], "marco")
    for p, lab in ((o, "J1"), (j3, "J3")):
        sh.ax.add_patch(D.Circle(p, 1.6, facecolor="white", edgecolor=D.INK, lw=D.LW["medio"], zorder=8))
        sh.text(p[0] + 1.5, p[1] + 2.5, lab, 2.5, weight="bold")
    sh.ax.add_patch(D.Circle(tcp, 1.6, facecolor="white", edgecolor=D.INK, lw=D.LW["medio"], zorder=8))
    sh.line([tcp - (2.6, 0), tcp + (2.6, 0)], "medio")
    sh.line([tcp - (0, 2.6), tcp + (0, 2.6)], "medio")
    sh.text(tcp[0] - 3, tcp[1] - 5, "TCP", 2.5, weight="bold", ha="right")
    sh.dim_aligned(o, j3, -9, 200.0, txt="L1 = 200")
    sh.dim_aligned(j3, tcp, 9, 184.98, txt="L3 = 184,98")
    sh.view_label(o[0] - 40, o[1] + 46, "ESQUEMA CINEMÁTICO (planta)", "1:5")


def _plane(angle_deg):
    a = math.radians(angle_deg)
    return np.array([math.cos(a), math.sin(a), 0.0]), np.array([math.sin(a), -math.cos(a), 0.0])


def _section_balloons(sh, cat, inner, box, instances, skip=()):
    """Globos a la derecha de un corte para las piezas cortadas (piezas internas)."""
    a2 = {}
    for it in cat["items"]:
        if str(it["marca"]) in skip:
            continue
        for n in it["instancias"]:
            if n in inner and n in instances:
                a2[str(it["marca"])] = inner[n]
                break
    C.place_balloons(sh, a2, box)


def sheet_sections(shapes, cat, hoja, pdf, png):
    sh = D.Sheet(meta(PREF + "102", "Conjunto general: corte B-B", hoja, material="—", masa="—", escala=""))
    x1, n1 = _plane(TH1)
    box = (40, 20, 262, 270)
    _, _, s, inner = C.section_assembly(sh, shapes, (0, 0, 0), n1, x1, box, label="SECCIÓN B-B (plano de los ejes J1 y J3)")
    sh.set_scale(D.scale_txt(s))
    _section_balloons(sh, cat, inner, box, set(shapes))
    # situación de los cortes
    v = D.View.named("planta")
    g = D.hlr(C.compound([shapes[k] for k in ("Base#1", "Tapa_Base_mitad_A", "Tapa_Base_mitad_B", "Codo#1", "antebrazo#1", "Pinza_Carcasa")]),
              v, hidden=False, poly=True, mesh_tol=0.5)
    lo, hi = D.bbox2(g["vis"])
    pl = D.Place(0.2, (lo + hi) / 2, np.array([330, 200]))
    sh.draw_view(g, pl, hidden=False)
    sh.view_label(330, 252, "SITUACIÓN DE LOS CORTES", "1:5")
    sh.cutting_plane(pl(-x1[:2] * 140), pl(x1[:2] * 250), "B", -n1[:2])
    x3, n3 = _plane(TH1 + TH3)
    sh.cutting_plane(pl(J3 - x3[:2] * 40), pl(J3 + x3[:2] * 240), "C", -n3[:2])
    sh.notes(290, 140, ["Corte B-B en esta hoja; corte C-C (antebrazo y pinza) en el plano 104.",
                        "Ejes, varillas y husillo no se seccionan (ISO 128-50).",
                        "Globos: marcas de la lista de piezas (planos 100 y 103)."], size=2.3, width=116)
    sh.save(pdf, png)


def sheet_section_cc(shapes, cat, hoja, pdf, png):
    sh = D.Sheet(meta(PREF + "104", "Corte C-C: antebrazo y pinza", hoja, material="—", masa="—", escala=""))
    x3, n3 = _plane(TH1 + TH3)
    inst = SUBS[3][3:4] + SUBS[3][4:6] + SUBS[4] + ["Barra_150mm#1", "RodAxial_42x25mm#1", "RodAxial_42x25mm#2", "Codo#1", "Codo_superior#1",
                                                  "Cobertura_Codo#1", "Rod_22x8mm#1", "Rod_22x8mm#2"]
    sub = {k: shapes[k] for k in dict.fromkeys(inst) if k in shapes}
    box = (40, 74, 384, 268)
    _, _, s, inner = C.section_assembly(sh, sub, (J3[0], J3[1], 0), n3, x3, box, label="SECCIÓN C-C (plano del eje J3 y del TCP)")
    sh.set_scale(D.scale_txt(s))
    _section_balloons(sh, cat, inner, box, set(sub))
    sh.notes(24, 64, ["Plano vertical que contiene el eje de J3 y el eje de la pinza (TCP); se mira según las flechas C del plano 102.",
                      "Pinza cerrada (dedos en contacto). Punta de los dedos a z = 146,37 con d2 = 187 (TCP).",
                      "Los ejes no se seccionan (ISO 128-50)."], size=2.4, width=200)
    sh.save(pdf, png)


def sheet_bom_full(cat, hoja, pdf, png):
    sh = D.Sheet(meta(PREF + "103", "Lista de piezas completa", hoja, material="—", masa="—", escala="—"))
    # 71 filas no caben en una columna: piezas sobre el cajetín y tornillería normalizada en la columna izquierda
    C.parts_list(sh, C.bom_rows(cat["items"], []), row_h=4.7, title="LISTA DE PIEZAS (1/2): PIEZAS IMPRESAS Y COMERCIALES")
    C.parts_list(sh, C.bom_rows([], cat["normalizados"]), x0=27, y_base=16, row_h=4.7, obs_w=62,
                 title="LISTA DE PIEZAS (2/2): TORNILLERÍA NORMALIZADA")
    sh.notes(24, 282, [
        "Piezas impresas (FDM, PLA o PETG): plano propio ACR-SCARA-2NN, donde NN es la marca.",
        "Piezas comerciales: modelo en cad/Part/PiezasExternas (motores JGB37-520 con su escuadra, rodamientos, varillas, husillo, poleas) y cad/Pinza/Servomotor.par.",
        "Tornillería normalizada: modelada de forma simplificada en el ensamblaje y contada por pc/cad_tools/design/tornilleria.py.",
        "Marca 27 (correa de J3): banda lisa en el CAD; 150 dientes TODO(HW).",
        "Ensamblaje completo: cad/Ensamblaje_Final_v3/SCARA_ensamblaje_final.stp (pose del CAD). Catálogo: catalogo.json. Compra consolidada: plano 105.",
    ], size=2.4, width=200, title="Notas de la lista de piezas")
    sh.save(pdf, png)


ELECTRONICA = [
    ("ESP32-DevKitC V4 (38 pines, USB CP2102)", "1", "control · docs/electronica/Pinout_completo_robot.pdf"),
    ("Módulo TB6612FNG (2 × 1,2 A, 3,2 A pico)", "2", "driver 1: J1 (A) + J2 (B) · driver 2: J3 (A ∥ B)"),
    ("Fuente 12 V DC, ≥ 3 A", "1", "solo a VM de los drivers"),
    ("Protoboard (regletas +3V3 y GND)", "1", "reparto de la lógica"),
    ("Cables dupont M-M, M-H y H-H", "1 lote", "señales y alimentación de la lógica"),
    ("Cable micro-USB de datos", "1", "programación, consola y 5 V"),
    ("Seta de emergencia en serie con +12 V", "1", "recomendada: no hay corte por software"),
]


def sheet_shopping(cat, hoja, pdf, png):
    """Lista de compra: tornillería sumada por designación, piezas comerciales, electrónica y consumibles."""
    sh = D.Sheet(meta(PREF + "105", "Lista de compra: comerciales, tornillería y electrónica", hoja, material="—", masa="—", escala="—"))
    tot = {}
    for n in cat["normalizados"]:
        r = tot.setdefault(n["nombre"], [0, []])
        r[0] += n["cantidad"]
        for u in n["uso"].split("; "):
            if u not in r[1]:
                r[1].append(u)

    def key(name):
        m = re.search(r"M(\d+)(?: × (\d+))?", name)
        kind = 0 if name.startswith("Tornillo ISO") else 1 if "avellanado" in name else 2 if name.startswith("Tuerca") else 3 if "Arandela" in name else 4
        return (kind, int(m.group(1)) if m else 99, int(m.group(2)) if m and m.group(2) else 0, name)
    rows = [[n, str(q), "; ".join(u)] for n, (q, u) in sorted(tot.items(), key=lambda kv: key(kv[0]))]
    y = sh.table(27, 282, [("Tornillería normalizada", 66, "l"), ("Total", 13, "c"), ("Dónde va", 116, "l")], rows,
                 title="TORNILLERÍA (TOTAL DEL ROBOT, CONTADA SOBRE LOS AGUJEROS DEL ENSAMBLAJE)", row_h=4.7, size=2.25, wrap=True)
    sh.notes(27, y - 4, ["Cantidades exactas del ensamblaje final (tornilleria.py). Compra un 10 % más de M3 y M4.",
                         "Tuercas de los soportes del tensor, de la tapa de la pinza y de las cremalleras: cautivas en la pieza.",
                         "Los antebrazos impresos con rebaje Ø5 hay que abrirlos a Ø6 para la cabeza de los M3 de la pinza."],
             size=2.3, width=195, title="Notas de la tornillería")
    com = [[str(it["marca"]), it["nombre"], str(it["cantidad"]), it.get("nota") or ""] for it in cat["items"] if not it["tipo"].startswith("Impresa")]
    y2 = sh.table(226, 282, [("Marca", 12, "c"), ("Pieza comercial", 74, "l"), ("Cant.", 11, "c"), ("Observaciones", 77, "l")], com,
                  title="PIEZAS COMERCIALES MECÁNICAS", row_h=4.7, size=2.25, wrap=True)
    y3 = sh.table(226, y2 - 5, [("Electrónica", 86, "l"), ("Cant.", 11, "c"), ("Observaciones", 77, "l")], ELECTRONICA,
                  title="ELECTRÓNICA (docs/electronica)", row_h=4.7, size=2.25, wrap=True)
    plan = ROOT / "docs" / "impresion" / "plan_impresion.json"
    fil_q, fil_obs = "≈ 2,5 kg", "ver docs/impresion/plan_impresion.md"
    if plan.exists():
        pdat = json.loads(plan.read_text(encoding="utf-8"))
        g = sum(p["gramos"] for p in pdat["platos"])
        h = sum(p["tiempo_s"] for p in pdat["platos"]) / 3600
        fil_q = f"{D.fmt(g / 1000, 2)} kg"
        fil_obs = f"{len(pdat['platos'])} platos, {D.fmt(h, 0)} h en Bambu Studio (docs/impresion/plan_impresion.md)"
    sh.table(226, y3 - 5, [("Consumibles", 86, "l"), ("Cant.", 15, "c"), ("Observaciones", 73, "l")],
             [["Filamento PETG (todas las piezas impresas)", fil_q, fil_obs],
              ["Bridas de nailon, cinta, pegamento para tuercas", "1 lote", "sujeción de cables"]],
             title="CONSUMIBLES", row_h=4.7, size=2.25, wrap=True)
    sh.save(pdf, png)


def sheet_sub(shapes, cat, sub, hoja, pdf, png):
    sh = D.Sheet(meta(PREF + f"1{sub}0", SUB_TITLES[sub], hoja, material="—", masa="—", escala=""))
    inst = set(SUBS[sub])
    shp = {k: shapes[k] for k in SUBS[sub]}
    if sub == 4:
        u = C.unit(U_PINZA)
        uu = np.array([u[0], u[1], 0.0])
        off = {"Pinza_Carcasa": (0, 0, 36), "Servomotor#1": (0, 0, 16), "Pinza_Brazo_SG90": (0, 0, 8), "Pinza_Tapa": (0, 0, -30),
               "Pinza_Cremallera_1": tuple(uu * 16 + [0, 0, -10]), "Pinza_Cremallera_2": tuple(-uu * 16 + [0, 0, -10]),
               "Pinza_Mordaza_1": tuple(uu * 34 + [0, 0, -30]), "Pinza_Mordaza_2": tuple(-uu * 34 + [0, 0, -30])}
        shp = C.explode(shp, off)
    normal = [m for m in cat["normalizados"] if m["sub"] == sub]
    rows = C.bom_rows(cat["items"], normal, instances=inst, notes=SUB_NOTES.get(sub))
    marks = {int(r[0]) for r in rows}
    top = C.parts_list(sh, rows, row_h=5.0, title=f"LISTA DE PIEZAS · SUBCONJUNTO {sub}")
    ibox = (40, 24, 214, 278)
    view = None
    if sub == 4:                       # cierre de las mordazas en horizontal en el papel
        u, w = np.r_[C.unit(U_PINZA), 0.0], np.r_[C.unit(U_PINZA + 90), 0.0]
        view = D.View(0.35 * u - 1.0 * w + 0.8 * np.array([0, 0, 1.0]), u)
        view.x = (u - (u @ view.n) * view.n) / np.linalg.norm(u - (u @ view.n) * view.n)
        view.y = np.cross(view.n, view.x)
    v, pl, s = C.draw_iso(sh, shp, ibox, view_name="iso" if sub != 3 else "iso_izq", view=view)
    sh.set_scale(D.scale_txt(s))
    a2 = balloons_for(cat, marks, C.visible_anchors(shp, v), v, pl, inst)
    C.place_balloons(sh, a2, ibox)
    sh.text(40, 14, f"Vista isométrica{' explosionada' if sub == 4 else ''}, escala {D.scale_txt(s)}. Globos del corte: piezas internas.", 2.4)
    box = (240, top + 12, 396, 272)
    if box[3] - box[1] > 40:
        if sub == 1:
            lo, hi = Hh.bbox(shapes["Pinion_Base#1"])
            ang, p0, lab = math.degrees(math.atan2((lo[1] + hi[1]) / 2, (lo[0] + hi[0]) / 2)), (0, 0, 0), "SECCIÓN D-D (ejes de J1 y del piñón)"
        elif sub == 2:
            lo, hi = Hh.bbox(shapes["Tornillo_sin_fin#1"])
            ang, p0, lab = math.degrees(math.atan2((lo[1] + hi[1]) / 2, (lo[0] + hi[0]) / 2)), (0, 0, 0), "SECCIÓN E-E (ejes de J1 y del husillo)"
        elif sub == 3:
            ang, p0, lab = TH1, (0, 0, 0), "SECCIÓN F-F (ejes de J1 y J3)"
        else:
            ang, p0, lab = U_PINZA, (TCP[0], TCP[1], 0), "SECCIÓN G-G (plano de las mordazas)"
        xd, nd = _plane(ang)
        _, _, _, inner = C.section_assembly(sh, {k: shapes[k] for k in SUBS[sub]}, p0, nd, xd, box, label=lab)
        _section_balloons(sh, cat, inner, box, inst, skip=set(a2))
    sh.save(pdf, png)


def sheet_part(shapes, cat, m, hoja, pdf, png):
    s, it, opts = part_in_frame(shapes, cat, m)
    v = it["volumen_cm3"] if it["volumen_cm3"] is not None else round(EF.cu.volume(s) / 1000, 2)
    vol = D.fmt(v, 1) + " cm³" + (f" · {SLICED[m]} impresa" if m in SLICED else "")
    qty = f" (cantidad {it['cantidad']})" if it["cantidad"] > 1 else ""
    mt = meta(PREF + f"2{m:02d}", it["nombre"] + qty, hoja, material=it["material"] + " (FDM)", masa=vol, fuente=it["fuente"])
    if m in (6, 30):
        lo, hi = Hh.bbox(s)
        opts = dict(opts, diam_ext=max(hi[0] - lo[0], hi[1] - lo[1]))
    return Hh.part_sheet(s, mt, opts, pdf, png)


def sheet_cover(index, hoja, pdf, png):
    sh = D.Sheet(meta(PREF + "000", "Anexo de planos: portada e índice", hoja, material="—", masa="—", escala="—"))
    sh.text(215, 268, "ROBOT SCARA R-P-R", 9.0, ha="center", weight="bold")
    sh.text(215, 258, "Anexo de planos · diseño final", 5.0, ha="center")
    sh.text(215, 251, "Arquitecturas de Control de Robots · Universidad Carlos III de Madrid", 3.5, ha="center")
    sh.text(215, 244.5, "Autores: " + ", ".join(AUTORES[:-1]) + " y " + AUTORES[-1], 3.2, ha="center")
    half = (len(index) + 1) // 2
    cols = [("Nº de plano", 31, "l"), ("Título", 120, "l"), ("Escala", 18, "c")]
    y1 = sh.table(26, 236, cols, index[:half], title="ÍNDICE DE PLANOS", row_h=4.8, size=2.4)
    sh.table(230, 236, cols, index[half:], title="ÍNDICE DE PLANOS (continuación)", row_h=4.8, size=2.4)
    sh.notes(26, min(y1, 236 - 4.8 * (len(index) - half) - 12) - 3, [
        "Representación en primer diedro (ISO 5456-2, método E). Formato A3 (UNE-EN ISO 5457), cajetín ISO 7200, líneas ISO 128, acotación ISO 129-1, lista de piezas ISO 7573.",
        "Unidades: mm. Tolerancia general de las piezas impresas ±0,3 mm salvo indicación. Pasos M3 a Ø3,4; pilotos de rosca a Ø2,5 (M3) y Ø1,8 (tornillos del SG90).",
        "Piezas impresas en FDM (PLA o PETG). Cada plano acota los rasgos funcionales (taladros, alojamientos, niveles y cotas generales); la geometría completa es la del modelo STEP indicado.",
        "Cada pieza se dibuja en su marco funcional (eje de J1, eje de J3 o eje de la pinza), con el origen 0 marcado en la planta.",
        "Ensamblaje completo: cad/Ensamblaje_Final_v3/SCARA_ensamblaje_final.stp (todas las piezas y su tornillería), diseñado por el equipo. Incluye la pinza con carcasa v2.3, tapa v2.4 y piñón v2.2 (docs/cad/pinza_v2.md, pinza_v2_4.md), la tapa de la base con el accionador de faldón v3 de J1, los calzos de realce de 5 mm y el tensor de J3 v2 (docs/cad/tensor_j3.md).",
        "Lista de compra (plano 105), plan de impresión (docs/impresion/plan_impresion.md) e instrucciones de montaje (docs/montaje/Montaje_SCARA.pdf).",
        "Medidas pendientes de verificar en el robot: TODO(HW) y TODO(verificar con calibre) de docs/PENDIENTES_HW.md.",
    ], size=2.4, width=200, title="Notas generales")
    sh.save(pdf, png)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo", nargs="*", help="números de plano (sin prefijo) a generar en PNG")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--reanudar", action="store_true", help="conserva las hojas ya hechas en _hojas_pdf/ y genera solo las que faltan")
    ap.add_argument("--hojas-pdf", help=argparse.SUPPRESS)        # uso interno: cada lote deja aquí una página por hoja
    ap.add_argument("--plan-json", help=argparse.SUPPRESS)        # uso interno: escribe aquí el índice de hojas y sale
    a = ap.parse_args(argv)
    out = Path(a.out)
    t0 = time.time()
    if not a.solo and not a.plan_json:
        # El índice necesita el ensamblaje (nombres y escalas): se calcula en un subproceso para que el orquestador no
        # retenga el modelo en memoria mientras corren los lotes (antes había dos copias a la vez y el PC se quedaba sin RAM).
        import subprocess
        out.mkdir(parents=True, exist_ok=True)
        pj = out / "_plan.json"
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--plan-json", str(pj), "--out", str(out)])
        if r.returncode != 0 or not pj.exists():
            raise SystemExit(f"No se pudo calcular el índice de hojas (código {r.returncode})")
        plan = [tuple(p) for p in json.loads(pj.read_text(encoding="utf-8"))]
        pj.unlink()
        return orchestrate(plan, out, a.reanudar, t0)
    shapes_cq, items = EF.build()
    shapes = {k: v.wrapped for k, v in shapes_cq.items()}
    cat = {"items": [dict(marca=i.marca, nombre=i.nombre, tipo=i.tipo, sub=i.sub, material=i.material, fuente=i.fuente, instancias=i.instancias,
                          nota=i.nota, cantidad=len(i.instancias) or 1,
                          volumen_cm3=round(shapes_cq[i.instancias[0]].Volume() / 1000, 2) if i.instancias else None) for i in items],
           "normalizados": [{"marca": m, "nombre": n, "cantidad": q, "sub": s, "uso": u} for m, n, q, s, u in EF.NORMALIZADOS]}
    # escalas de las piezas (solo dependen de su tamaño): para el índice de la portada
    esc = {}
    for m in PARTS:
        s, _, opts = part_in_frame(shapes, cat, m)
        lo, hi = Hh.bbox(s)
        esc[f"2{m:02d}"] = D.scale_txt(Hh.layout_scale(hi - lo, opts)[0])
    # escalas de las hojas de conjunto (las comprueba el final de main frente a las que salen al dibujar)
    plan = [("000", "Portada e índice", "—"), ("100", "Conjunto general (isométrica y lista de piezas)", "1:5"),
            ("101", "Conjunto general: vistas y cotas principales", "1:5"), ("102", "Conjunto general: corte B-B", "1:5"),
            ("103", "Lista de piezas completa", "—"), ("104", "Corte C-C: antebrazo y pinza", "1:2"),
            ("105", "Lista de compra: comerciales, tornillería y electrónica", "—")]
    plan += [(f"1{k}0", t, e) for (k, t), e in zip(SUB_TITLES.items(), ("1:2", "1:2", "1:2", "1:1"))]
    plan.insert(plan.index(next(p for p in plan if p[0] == "110")) + 1, ("111", "Montaje de los finales de J1 en la tapa", "Indicadas"))
    plan += [(f"2{m:02d}", next(i["nombre"] for i in cat["items"] if i["marca"] == m), esc[f"2{m:02d}"]) for m in sorted(PARTS)]
    N = len(plan)
    out.mkdir(parents=True, exist_ok=True)
    (out / "png").mkdir(exist_ok=True)
    if a.plan_json:
        Path(a.plan_json).write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
        return
    sel = set(a.solo)
    hdir = Path(a.hojas_pdf) if a.hojas_pdf else None
    escalas = {}
    for i, (num, tit, _) in enumerate(plan, 1):
        if num not in sel:
            continue
        hoja = f"{i}/{N}"
        png = out / "png" / f"{PREF}{num}.png"
        t = time.time()
        pdf = None
        if hdir is not None:                      # una página por hoja; se renombra al acabar (un archivo a medias no cuenta)
            from matplotlib.backends.backend_pdf import PdfPages
            hdir.mkdir(parents=True, exist_ok=True)
            pdf = PdfPages(hdir / f"{num}.pdf.tmp")
        if num == "000":
            sheet_cover([[PREF + n, tt, e] for n, tt, e in plan], hoja, pdf, png)
        elif num == "100":
            sheet_general(shapes, cat, hoja, pdf, png)
        elif num == "101":
            sheet_views_general(shapes, hoja, pdf, png)
        elif num == "102":
            sheet_sections(shapes, cat, hoja, pdf, png)
        elif num == "103":
            sheet_bom_full(cat, hoja, pdf, png)
        elif num == "111":
            import montaje_finales
            montaje_finales.sheet(shapes, meta(PREF + "111", "Montaje de los finales de J1 en la tapa", hoja, material="—", masa="—",
                                               escala="Indicadas"), pdf, png)
        elif num == "104":
            sheet_section_cc(shapes, cat, hoja, pdf, png)
        elif num == "105":
            sheet_shopping(cat, hoja, pdf, png)
        elif num.startswith("1"):
            sheet_sub(shapes, cat, int(num[1]), hoja, pdf, png)
        else:
            sheet_part(shapes, cat, int(num[1:]), hoja, pdf, png)
        escalas[num] = D.Sheet.last_scale
        if pdf is not None:
            pdf.close()
            (hdir / f"{num}.json").write_text(json.dumps({"escala": escalas[num]}), encoding="utf-8")
            (hdir / f"{num}.pdf.tmp").replace(hdir / f"{num}.pdf")
        import matplotlib.pyplot as plt
        plt.close("all")
        print(f"{PREF}{num} {tit}: {time.time() - t:.1f} s", flush=True)
    check_scales(plan, escalas)
    print(f"total {time.time() - t0:.0f} s")


def check_scales(plan, escalas):
    for num, tit, e in plan:                      # el índice de la portada debe coincidir con los cajetines
        if num in escalas and e not in ("—", escalas[num]):
            print(f"AVISO: índice {PREF}{num} dice {e} y el cajetín {escalas[num]}")


HEAVY = {"100"}           # la isométrica del conjunto entero tarda ~20 min y deja el proceso muy cargado: va sola
LOTE = 6


def orchestrate(plan, out, reanudar, t0):
    """Genera las hojas por lotes, cada lote en su propio proceso, y une las páginas en el PDF.

    En un solo proceso, OpenCASCADE acababa cayéndose tras la hoja 100 (0xC0000005): cada lote parte limpio y deja
    una página por hoja en `_hojas_pdf/`, así que si algo falla basta con `--reanudar` para hacer solo lo que falta."""
    import subprocess
    hdir = out / "_hojas_pdf"
    if hdir.exists() and not reanudar:
        for f in hdir.iterdir():
            f.unlink()
    hdir.mkdir(parents=True, exist_ok=True)
    pend = [num for num, _, _ in plan if not (hdir / f"{num}.pdf").exists()]
    lotes, cur = [], []
    for num in pend:
        if num in HEAVY:
            lotes.append([num])
            continue
        cur.append(num)
        if len(cur) == LOTE:
            lotes.append(cur)
            cur = []
    if cur:
        lotes.append(cur)
    print(f"{len(plan)} hojas · {len(pend)} pendientes en {len(lotes)} lotes", flush=True)
    for lote in lotes:
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--solo", *lote, "--hojas-pdf", str(hdir), "--out", str(out)])
        if r.returncode != 0:
            print(f"AVISO: el lote {' '.join(lote)} terminó con el código {r.returncode}", flush=True)
    falta = [num for num, _, _ in plan if not (hdir / f"{num}.pdf").exists()]
    if falta:
        raise SystemExit(f"Faltan {len(falta)} hojas ({' '.join(falta)}): vuelve a lanzar con --reanudar")
    from pypdf import PdfWriter
    w = PdfWriter()
    for num, _, _ in plan:
        w.append(str(hdir / f"{num}.pdf"))
    tmp = out / "Anexo_Planos_SCARA.pdf.tmp"
    with open(tmp, "wb") as fh:
        w.write(fh)
    tmp.replace(out / "Anexo_Planos_SCARA.pdf")   # solo se sustituye el PDF cuando están todas las hojas
    escalas = {num: json.loads((hdir / f"{num}.json").read_text(encoding="utf-8"))["escala"] for num, _, _ in plan}
    check_scales(plan, escalas)
    (out / "indice.json").write_text(json.dumps({"planos": plan, "escalas_piezas": escalas}, indent=1, ensure_ascii=False), encoding="utf-8")
    for f in hdir.iterdir():
        f.unlink()
    hdir.rmdir()
    print(f"PDF: {out / 'Anexo_Planos_SCARA.pdf'} ({len(plan)} hojas) · total {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
