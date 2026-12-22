"""Carcasa v2.3 de la pinza: la carcasa impresa (STEP del 08/11/2026) con la cámara del piñón más grande y sin boca.

Por qué (13/12/2026): con el servo montado el piñón rozaba en la cámara y el SG90 no podía con él. A mano iba bien porque
el piñón suelto se centra solo; con el servo queda fijado a su eje, y con 0,5–0,6 mm de holgura nominal bastan 0,5 mm de
descentrado para tocar. La v2.1 tenía además una boca estrecha (r 15,6 + las dos guías) por la que el piñón solo entraba
en una posición, y un cono a 45° justo bajo las orejas del piñón.

Qué cambia: la cámara pasa a ser UN cilindro de r 22,5 desde el asiento de la tapa hasta el techo (z 209,37). Desaparecen
la boca y el cono: el piñón entra en cualquier posición. No se añade material ni se toca nada más (anillo, servo, cable,
guías de las cremalleras, salientes de la tapa). Valen el piñón v2.2, la tapa, las cremalleras y las mordazas actuales.

Se construye sobre el STEP que se imprimió, quitándole solo el cilindro. Usa los generadores archivados en
`_obsoletos/pc/cad_tools/design/` (pinza_v2.py y pinon_pinza_v2_2.py) solo para comprobar y dibujar.

Uso (desde pc/):
    python cad_tools/pinza_carcasa_v2_3.py --imagenes ../docs/cad/pinza_v2_3 [--barrido] [--export]
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc" / "cad_tools"))
sys.path.insert(0, str(ROOT / "_obsoletos" / "pc" / "cad_tools" / "design"))
import cadutil as cu  # noqa: E402

cu.ROOT = ROOT
import cadquery as cq  # noqa: E402
import pinon_pinza_v2_2 as pn  # noqa: E402
import pinza_v2 as pz  # noqa: E402
from OCP.BRepExtrema import BRepExtrema_DistShapeShape  # noqa: E402

PRINTED = ROOT / "cad" / "Pinza" / "Rediseno_v2_1" / "Imprimir" / "Pinza_v2_Carcasa_imprimir.stp"
DEST = ROOT / "cad" / "Pinza" / "Rediseno_v2_3" / "Imprimir" / "Pinza_v2_3_Carcasa_imprimir.stp"

R_CAM = 22.5          # radio de la cámara (v2.1: boca 15,6 y cámara 21,5)
Z_TECHO = 209.37      # techo de la cámara (v2.1: 208,97)
R_OLD_BOCA, R_OLD_CAM = pz.RA + 0.6, 21.5


def camara_nueva():
    return pz.cyl(0, 0, R_CAM, pz.Z_COVER[1] - 0.01, Z_TECHO)


def dist(a, b):
    d = BRepExtrema_DistShapeShape(a.val().wrapped, b.val().wrapped)
    d.Perform()
    p = d.PointOnShape1(1)
    return d.Value(), (math.hypot(p.X(), p.Y()), p.Z())


def zona(r, z):
    if z > 208.3:
        return "techo"
    return "pared" if r > 20.0 else "dientes/guías"


def area_asiento(hs):
    """Área de la cara donde apoya la tapa (z = 196,37)."""
    return sum(f.Area() for f in hs.val().Faces() if abs(f.Center().z - pz.Z_COVER[1]) < 1e-3 and abs(f.normalAt().z) > 0.99)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--imagenes", type=Path, metavar="CARPETA")
    ap.add_argument("--barrido", action="store_true", help="holguras con el piñón descentrado y desplazado en altura (lento)")
    ap.add_argument("--export", action="store_true", help=f"escribe {DEST.relative_to(ROOT)} (no sobrescribe)")
    a = ap.parse_args()

    hs_old = pz.build_housing()
    hs_new = hs_old.cut(camara_nueva())
    v0, v1 = hs_old.val().Volume(), hs_new.val().Volume()
    print(f"carcasa nueva: válida={hs_new.val().isValid()} sólidos={len(hs_new.val().Solids())} "
          f"vol={v1 / 1000:.2f} cm3 (antes {v0 / 1000:.2f}); se quitan {(v0 - v1) / 1000:.2f} cm3 = {(v0 - v1) / 1000 * 1.27:.1f} g")
    print(f"asiento de la tapa: {area_asiento(hs_new):.0f} mm2 (antes {area_asiento(hs_old):.0f})")
    print(f"pared mínima alrededor de la cámara: {pz.W - R_CAM:.2f} mm (antes {pz.W - R_OLD_CAM:.2f})")
    u_guia = math.sqrt(R_CAM ** 2 - pz.LANE[0] ** 2)
    print(f"pared interior de las guías (lado de los dientes): queda para |u| > {u_guia:.1f} mm, {pz.H - u_guia:.1f} mm en cada extremo "
          f"(antes desde |u| > {math.sqrt(R_OLD_BOCA ** 2 - pz.LANE[0] ** 2):.1f})")

    # el generador frente al STEP impreso, y la pieza nueva sobre el STEP impreso
    flip_old = pz._flip(hs_old)
    bb = flip_old.val().BoundingBox()
    T = (-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin)
    gen_print = flip_old.translate(T)
    printed = cq.Workplane().add(cq.importers.importStep(str(PRINTED)).val())
    dv = gen_print.cut(printed).val().Volume() + printed.cut(gen_print).val().Volume()
    print(f"STEP impreso frente al generador: diferencia simétrica {dv:.3f} mm3")
    new_print = printed.cut(pz._flip(camara_nueva()).translate(T))
    quitado = printed.cut(new_print).val()
    bq = quitado.BoundingBox()
    print(f"pieza nueva sobre el STEP impreso: válida={new_print.val().isValid()} sólidos={len(new_print.val().Solids())}; "
          f"quitado {quitado.Volume():.1f} mm3 entre {bq.zmin:.2f} y {bq.zmax:.2f} mm de la cama; añadido {new_print.cut(printed).val().Volume():.4f} mm3")
    bn = new_print.val().BoundingBox()
    print(f"en la cama: {bn.xlen:.1f} x {bn.ylen:.1f} x {bn.zlen:.1f} mm, zmin {bn.zmin:.2f}")

    # holguras nominales en toda la carrera con las piezas que no cambian
    pin = pn.build_pinion()
    horn = pn.horn_model(pn.Z_POCKET_FLOOR)
    parts, ctx, _ = pn.context()
    peor = {}
    for s in (0.0, 4.5, 9.0, 13.5, pz.S_MAX):
        d = (s * math.cos(math.radians(pz.BETA)), s * math.sin(math.radians(pz.BETA)), 0)
        ang = -math.degrees(s / pz.RP)
        mov = {"Piñón": pz.rot(pin, ang), "Brazo": pz.rot(horn, ang),
               "Cremallera_1": parts["Cremallera_1"].translate(d), "Cremallera_2": parts["Cremallera_2"].translate((-d[0], -d[1], 0)),
               "Mordaza_1": parts["Mordaza_1"].translate(d), "Mordaza_2": parts["Mordaza_2"].translate((-d[0], -d[1], 0))}
        for k, v in mov.items():
            dd = dist(v, hs_new)[0]
            if dd < peor.get(k, (9e9, 0))[0]:
                peor[k] = (dd, s)
    print("holgura mínima con la carcasa nueva en toda la carrera (nominal): "
          + "; ".join(f"{k} {v[0]:.2f} mm (s = {v[1]:g})" for k, v in peor.items()))

    if a.barrido:
        print("\npiñón fuera de su sitio: holgura mínima con la carcasa nueva (mm) y dónde")
        casos = [("nominal", 0, 0, 0)]
        for e in (0.5, 0.8, 1.2):
            casos += [(f"descentrado {e}", e, ang, 0) for ang in (0, 90, 180, 270)]
        casos += [("baja 0,2", 0, 0, -0.2), ("sube 0,3", 0, 0, 0.3), ("0,8 y baja 0,2", 0.8, 45, -0.2), ("0,8 y sube 0,3", 0.8, 45, 0.3)]
        res = {}
        for nm, e, ang, dz in casos:
            d = (e * math.cos(math.radians(ang)), e * math.sin(math.radians(ang)), dz)
            for s in (0.0, 4.5, 9.0, 13.5, pz.S_MAX):
                dd, (r, z) = dist(pz.rot(pin, -math.degrees(s / pz.RP)).translate(d), hs_new)
                if dd < res.get(nm, (9e9, ""))[0]:
                    res[nm] = (dd, zona(r, z))
        for k, v in res.items():
            print(f"  {k:16s} {v[0]:.2f} ({v[1]})")

    if a.imagenes:
        figura(a.imagenes, hs_old, hs_new, pin, horn, parts, ctx)

    if a.export:
        if DEST.exists():
            raise SystemExit(f"no se sobrescribe: ya existe {DEST}")
        DEST.parent.mkdir(parents=True, exist_ok=True)
        cq.exporters.export(new_print, str(DEST), exportType="STEP")
        chk = cq.importers.importStep(str(DEST)).val()
        cb = chk.BoundingBox()
        print(f"STEP: {DEST} | releído: válido={chk.isValid()} sólidos={len(chk.Solids())} vol={chk.Volume() / 1000:.2f} cm3 "
              f"({chk.Volume() / 1000 * 1.27:.1f} g macizo) {cb.xlen:.1f} x {cb.ylen:.1f} x {cb.zlen:.1f} mm zmin={cb.zmin:.2f}")


def figura(dest: Path, hs_old, hs_new, pin, horn, parts, ctx):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import Patch

    dest.mkdir(parents=True, exist_ok=True)
    quitado = hs_old.cut(hs_new)
    ang_ab = -math.degrees(pz.S_MAX / pz.RP)
    cb, sb = math.cos(math.radians(pz.BETA)), math.sin(math.radians(pz.BETA))

    def corte(wp, face, proj):
        tris = []
        for f in wp.val().intersect(face).Faces():
            vs, ts = f.tessellate(0.02)
            P = np.array([proj(v) for v in vs])
            tris += [P[list(t)] for t in ts]
        return tris

    # plano vertical por el eje, a lo largo de u (entre las dos guías)
    fv = cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(t * cb, t * sb, z) for t, z in ((-45, 188), (45, 188), (45, 236), (-45, 236))], close=True))
    pv = lambda v: (v.x * cb + v.y * sb, v.z)  # noqa: E731
    # plano horizontal a media altura de las cremalleras, visto desde abajo (u hacia la derecha, v hacia arriba)
    zh = 200.0
    fh = cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(x, y, zh) for x, y in ((-60, -60), (60, -60), (60, 60), (-60, 60))], close=True))
    ph = lambda v: (v.x * cb + v.y * sb, -(-v.x * sb + v.y * cb))  # noqa: E731

    cols = {"Tapa": "#8d8d8d", "Cremalleras": "#4f86c6", "Piñón v2.2": "#f08a24", "Brazo del servo": "#ffd23f", "Servo": "#9fb8d0"}
    fig, axs = plt.subplots(2, 2, figsize=(17, 15.5), dpi=120)
    for j, (tit, hs, nueva) in enumerate((("Carcasa actual (v2.1)", hs_old, False), ("Carcasa propuesta (v2.3): cámara única de r 22,5, sin boca", hs_new, True))):
        for i, (face, proj, s_mm) in enumerate(((fv, pv, pz.S_MAX), (fh, ph, 0.0))):
            ax = axs[i][j]
            ang = -math.degrees(s_mm / pz.RP)
            d = (s_mm * cb, s_mm * sb, 0)
            esc = [("Tapa", parts["Tapa"]), ("Cremalleras", parts["Cremallera_1"].translate(d).union(parts["Cremallera_2"].translate((-d[0], -d[1], 0)))),
                   ("Piñón v2.2", pz.rot(pin, ang)), ("Brazo del servo", pz.rot(horn, ang)), ("Servo", ctx["Servo"])]
            ax.add_collection(PolyCollection(corte(hs, face, proj), facecolors="#d9dde3", edgecolors="#d9dde3", linewidths=0.3))
            if nueva:
                ax.add_collection(PolyCollection(corte(quitado, face, proj), facecolors="#e4002b", edgecolors="#e4002b", linewidths=0.3, alpha=0.45))
            for n, w in esc:
                ax.add_collection(PolyCollection(corte(w, face, proj), facecolors=cols[n], edgecolors=cols[n], linewidths=0.3))
            ax.set_aspect("equal")
            ax.grid(True, lw=0.3, alpha=0.5)
            if i == 0:
                ax.set_xlim(-1, 29)
                ax.set_ylim(191.2, 212.6)
                ax.axvline(0, color="k", lw=0.6, ls="-.")
                ax.set_title(tit, fontsize=14, fontweight="bold", loc="left")
                ax.set_xlabel("corte vertical por el eje, entre las dos guías; pinza abierta del todo (mm desde el eje)")
                ax.set_ylabel("altura z (mm); la tapa queda abajo")
                if nueva:
                    notas = [((R_CAM - 0.3, 206.2), (25.3, 211.4), f"pared: {R_CAM - pn.EAR_R:.1f} mm a las orejas"),
                             ((R_CAM - 0.3, 199.5), (20.0, 193.3), f"sin boca ni cono: {R_CAM - pz.RA:.1f} mm\na las puntas de los dientes"),
                             ((17.0, Z_TECHO - 0.25), (13.0, 211.4), f"techo: {Z_TECHO - pn.Z_HUB[1]:.1f} mm al piñón")]
                else:
                    notas = [((R_OLD_CAM - 0.3, 206.2), (25.3, 211.4), f"pared: {R_OLD_CAM - pn.EAR_R:.1f} mm a las orejas"),
                             ((pn.EAR_R + 0.2, 203.7), (23.6, 199.6), "cono: 0,52 mm a la esquina\nde las orejas (lo más justo)"),
                             ((R_OLD_BOCA - 0.3, 197.3), (20.0, 193.3), f"boca: {R_OLD_BOCA - pz.RA:.1f} mm a las puntas\nde los dientes"),
                             ((17.0, pz.Z_HUBCAV_TOP - 0.25), (13.0, 211.4), f"techo: {pz.Z_HUBCAV_TOP - pn.Z_HUB[1]:.1f} mm al piñón")]
            else:
                ax.set_xlim(-31, 31)
                ax.set_ylim(-29, 29)
                ax.set_xlabel(f"corte horizontal a z = {zh:g} (media altura de las cremalleras), visto desde abajo; pinza cerrada (mm)")
                if nueva:
                    notas = [((R_CAM * 0.71, R_CAM * 0.71 * 0 + 6.0), (8.0, 0.5), "cámara redonda de r 22,5:\nel piñón entra en cualquier posición"),
                             ((24.0, 9.0), (10.0, -26.0), "queda pared interior de guía\nen los extremos (8,6 mm a cada lado)")]
                else:
                    notas = [((R_OLD_BOCA * 0.94, 5.0), (3.0, 0.5), "boca de r 15,6 + las dos guías:\nel piñón solo entra en una posición"),
                             ((19.0, 9.0), (10.0, -26.0), "pared interior de las guías")]
            for xy, xt, txt in notas:
                ax.annotate(txt.replace(".", ","), xy=xy, xytext=xt, fontsize=10.5, va="center", ha="center",
                            arrowprops=dict(arrowstyle="-|>", color="#b00020", lw=1.2),
                            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#b00020", lw=0.8))
    hd = [Patch(color="#d9dde3", label="Carcasa")] + [Patch(color=c, label=n) for n, c in cols.items()] + [Patch(color="#e4002b", alpha=0.45, label="material que se quita")]
    fig.legend(handles=hd, loc="lower center", ncol=7, fontsize=11, framealpha=0.95)
    fig.suptitle("Pinza: carcasa v2.3, cámara del piñón más grande y sin boca. Cotas nominales del CAD.", fontsize=15, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    f = dest / "carcasa_v2_3_camara_unica.png"
    fig.savefig(f)
    print("imagen:", f)


if __name__ == "__main__":
    main()
