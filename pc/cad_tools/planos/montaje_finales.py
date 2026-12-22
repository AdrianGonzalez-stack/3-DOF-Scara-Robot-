"""Hoja de montaje de los finales de carrera de J1 en la tapa (ACR-SCARA-111).

Planta de la tapa con las dos peanas, detalle a 2:1 de la peana HOME con el faldón del accionador en la posición de
conmutación (θ1 = 153,6°) y sección a 5:1 por un tornillo (M3 × 10, PCB, peana y tuerca en el canal en arco).
Geometría: pc/cad_tools/design/tapa_base.py y params.yaml (la palanca es TODO(verificar con calibre)).
"""
from __future__ import annotations

import math

import numpy as np
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf

import cadquery as cq
import conjuntos as C
import dibujo as D

TH1_CAD, TH1_HOME = 163.801, 153.6


def _rot(shape, deg):
    t = gp_Trsf()
    t.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), math.radians(deg))
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


def _clip(shape, solid):
    c = BRepAlgoAPI_Common(shape, solid)
    c.Build()
    return c.Shape()


def sheet(shapes: dict, meta: dict, pdf=None, png=None):
    import tapa_base as T
    Dp, Cp = T.D, T.C
    sh = D.Sheet(meta)
    lid = [shapes["Tapa_Base_mitad_A"], shapes["Tapa_Base_mitad_B"]]
    sw = {"HOME": shapes["FinalCarrera_J1_inicio"], "FIN": shapes["FinalCarrera_J1_fin"]}
    act_home = _rot(shapes["Accionador_J1"], TH1_HOME - TH1_CAD)          # faldón en la conmutación de HOME

    # ---------------- (A) planta general 1:2 ----------------
    v = D.View.named("planta")
    g = D.hlr(C.compound(lid + list(sw.values()) + [shapes["Accionador_J1"]]), v, hidden=False, poly=True, mesh_tol=0.1)
    lo, hi = D.bbox2(g["vis"])
    sA = 0.5
    pA = D.Place(sA, (lo + hi) / 2, np.array([100.0, 215.0]))
    sh.draw_view(g, pA, hidden=False)
    sh.view_label(100.0, 215.0 + (hi[1] - lo[1]) * sA / 2 + 6, "PLANTA DE LA TAPA (pose del CAD)", "1:2")
    o = pA(np.zeros(2))
    sh.center_mark(o, 3, 3)
    sh.text(o[0] + 2, o[1] + 2.5, "eje J1", 2.3)
    for n, a in T.sites():
        c = pA(np.array([Dp["site_r"] * math.cos(math.radians(a)), Dp["site_r"] * math.sin(math.radians(a))]))
        sh.ax.add_patch(D.Circle(c, 14.0, fill=False, lw=D.LW["fino"], color=D.INK, ls=(0, (12, 3))))
        sh.text(c[0] + 15, c[1] + (3 if a > 0 else -6), f"J1 {n} ({D.fmt(a, 0)}°)", 2.6, weight="bold")
    hc = pA(np.array([Dp["site_r"] * math.cos(math.radians(-32)), Dp["site_r"] * math.sin(math.radians(-32))]))
    sh.text(hc[0] - 16, hc[1] - 16, "X", 5.0, weight="bold")
    # sentido de θ1 creciente (antihorario visto desde arriba)
    C.arc(sh, pA, (0, 0), 92, 120, 150, "fino")
    tip = pA(C.unit(150) * 92)
    sh.arrowhead(tip, tip - pA(C.unit(147) * 92))
    t = pA(C.unit(135) * 99)
    sh.text(t[0] - 1, t[1], "θ1 +", 2.5, ha="right")

    # ---------------- (B) detalle X a 2:1 (peana HOME) ----------------
    a = -32.0
    ctr = np.array([Dp["site_r"] * math.cos(math.radians(a)), Dp["site_r"] * math.sin(math.radians(a))])
    clip = cq.Workplane("XY").workplane(offset=-50).center(*ctr).circle(34.0).extrude(150).val().wrapped
    parts = [_clip(s, clip) for s in lid + [sw["HOME"], act_home, T.lever_solid(a, T.S["lever_gap_switch"])]]
    gB = D.hlr(C.compound(parts), v, hidden=True, poly=True, mesh_tol=0.05)
    sB = 2.0
    cB = np.array([262.0, 200.0])
    pB = D.Place(sB, ctr, cB)
    sh.draw_view(gB, pB, hidden=True)
    sh.ax.add_patch(D.Circle(cB, 34.0 * sB, fill=False, lw=D.LW["fino"], color=D.INK))
    sh.view_label(cB[0], cB[1] + 34 * sB + 5, "DETALLE X: final HOME, faldón en la conmutación", "2:1")
    o_, ex, ey = T.site_frame(a, Dp["site_r"])
    W = lambda x, y: pB(T.local_to_world(o_, ex, ey, x, y)[:2])  # noqa: E731
    (h1x, h1y), (h2x, h2y) = Cp["switch_holes_local"]
    rc = Dp["site_r"] + Cp["switch_pcb"][1] / 2 + Dp["pedestal_margin"] + 3 + Dp["cable_hole"][1] / 2
    labels = [
        (W(h2x, h2y), (344, 262), "Agujero en arco ±15° (M3)"),
        (W(h1x, h1y + 2.5), (344, 254), "Canal de tuerca M3 (debajo)"),
        (pB(ctr + (rc - Dp["site_r"]) * C.unit(a)), (344, 246), "Pasacables 9 × 4,5"),
        (W(0.0, 0.0), (344, 160), "Módulo de final, plano"),
        (W(T.S["lever_len"] * 0.6, Cp["switch_pcb"][1] / 2 + 1.0), (344, 152), "Palanca, hacia fuera"),
        (pB(ctr + 11.5 * C.unit(a) + 9 * C.unit(a + 90)), (344, 144), "Faldón: empuja la palanca"),
    ]
    for tgt, at, txt in labels:
        sh.leader(tgt, np.array(at), txt, 2.3, dot=True)
    # flecha de ajuste ±15° a lo largo del arco del agujero
    rr = math.hypot(*T.local_to_world(o_, ex, ey, h2x, h2y)[:2])
    ah = math.degrees(math.atan2(*T.local_to_world(o_, ex, ey, h2x, h2y)[1::-1]))
    for d in (-1, 1):
        p0 = pB(C.unit(ah) * (rr + 9))
        p1 = pB(C.unit(ah + d * 6) * (rr + 9))
        sh.arrow(p0, p1, 2.2)
    t = pB(C.unit(ah) * (rr + 13))
    sh.text(t[0], t[1], "±15°", 2.5, ha="center")

    # ---------------- (C) sección Y-Y a 5:1 por el tornillo exterior ----------------
    hole = T.local_to_world(o_, ex, ey, h2x, h2y)
    pcb_t = 1.6                                                # TODO(HW): placa real del módulo (el modelo del CAD tiene 3,5)
    z_pcb = Dp["pcb_z"]
    z0 = Cp["base_top_z"]
    nut_top = z0 + Dp["m3_nut_h"] + Dp["nut_clear"]
    radial = np.array([math.cos(math.radians(ah)), math.sin(math.radians(ah)), 0.0])
    tang = np.array([-radial[1], radial[0], 0.0])
    box = cq.Workplane("XY").box(16, 16, 40).translate((*hole[:2], z0 + 8)).rotate((*hole[:2], 0), (*hole[:2], 1), ah).val().wrapped
    lidc = [_clip(s, box) for s in lid]
    pcb = (cq.Workplane("XY").box(16, 14, pcb_t).translate((0, 0, z_pcb + pcb_t / 2))
           .rotate((0, 0, 0), (0, 0, 1), ah).translate((*hole[:2], 0))
           .cut(cq.Workplane("XY").workplane(offset=z_pcb - 1).center(*hole[:2]).circle(1.6).extrude(5))).val().wrapped
    head0 = z_pcb + pcb_t
    screw = (cq.Workplane("XY").workplane(offset=head0).center(*hole[:2]).circle(2.75).extrude(3.0)
             .union(cq.Workplane("XY").workplane(offset=head0 - 10.0).center(*hole[:2]).circle(1.5).extrude(10.0))).val().wrapped
    nut = (cq.Workplane("XY").workplane(offset=nut_top - 2.4).center(*hole[:2]).polygon(6, 5.5 / math.cos(math.pi / 6)).extrude(2.4)
           .cut(cq.Workplane("XY").workplane(offset=nut_top - 3).center(*hole[:2]).circle(1.5).extrude(4))).val().wrapped
    sec = {"Tapa_A": lidc[0], "Tapa_B": lidc[1], "PCB": pcb, "Tuerca": nut, "Tornillo_M3": screw}
    secbox = (36, 74, 150, 146)
    # vista desde −tangencial: x del papel = radial hacia fuera, y del papel = +z
    vC, pC, sC, _ = C.section_assembly(sh, sec, tuple(hole), -tang, radial, secbox, scale=5.0,
                                       label="SECCIÓN Y-Y (radial, por un tornillo)", poly=True, nocut=("Tornillo_M3",))
    P = lambda r_off, z: pC(vC.p2(hole + radial * r_off + np.array([0, 0, z - hole[2]])))  # noqa: E731
    for (r_off, z, at, txt) in ((2.0, head0 + 2.0, (168, 140), "M3 × 10 ISO 4762"),
                                (4.5, z_pcb + pcb_t / 2, (168, 130), "PCB 1,6 TODO(HW)"),
                                (4.5, z_pcb - 2.0, (168, 120), "Peana z 16…20"),
                                (4.5, z0 + 3.2, (168, 110), "Tapa z 12…16"),
                                (2.4, nut_top - 1.2, (168, 100), "Tuerca M3 en el canal"),
                                (0.0, head0 - 9.6, (168, 90), "Punta a z 11,6")):
        sh.leader(P(r_off, z), np.array(at), txt, 2.3, dot=True)

    # ---------------- notas y tornillería ----------------
    sh.notes(24, 64, [
        "Antes de poner la tapa, mete por debajo 2 tuercas M3 en cada canal en arco (4 en total). Encajan de canto y no giran.",
        "Pon cada módulo plano sobre su peana, con el interruptor y la palanca en el borde EXTERIOR (lejos del eje J1). HOME en la "
        "peana de −32° (mitad B) y FIN en la de +32° (mitad A). Están grabados «J1 HOME» y «J1 FIN».",
        "Atornilla 2 × M3 × 10 por los agujeros del módulo y los agujeros en arco hasta las tuercas, sin apretar. Centra el módulo en "
        "su arco: es la posición de diseño (HOME conmuta a θ1 = 153,6° y FIN a 196,8°). En el robot se dejaron al final "
        "del arco: conmutan a 146,6° y 204,7°.",
        "Pasa el cable por el pasacables y llévalo plano sobre la tapa, sujeto con bridas en sus ranuras. El accionador v3 rodea "
        "las placas por dentro (r 97…109), así que el brazo ya no pasa sobre el conector.",
        "Ajuste: con los motores libres, lleva J1 a mano hasta el ángulo de home. Afloja los 2 M3, desliza el módulo por el arco "
        "(±15°) hasta que se encienda el LED y aprieta. Igual con FIN. Después ejecuta home j1, cal j1 y save.",
    ], size=2.3, width=200, title="Montaje y ajuste (docs/cad/tapa_base_diseno.md §7)")
    sh.table(232, 124, [("Elemento", 96, "l"), ("Cant.", 14, "c"), ("Uso", 66, "l")],
             [["Tornillo ISO 4762 M3 × 10", "4", "módulos → peanas (PCB 1,6)"], ["Tuerca ISO 4032 M3", "4", "canales en arco, bajo la tapa"],
              ["Brida de nailon, ancho ≤ 3,6", "2", "cables de los finales"]], title="TORNILLERÍA DE LOS FINALES", row_h=4.6, size=2.3)
    sh.save(pdf, png)
