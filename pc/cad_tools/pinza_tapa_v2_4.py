"""Tapa v2.4 de la pinza: la tapa impresa (v2.1) con un rebaje para el piñón, como el hueco que ya tiene la carcasa v2.3.

Por qué (13/12/2026): con la pinza montada, la tapa roza con el piñón y no se puede apretar del todo. En el CAD nominal
no hay solape: el anillo de apoyo del piñón v2.2 queda a 0,20 mm de la tapa y los dientes a 0,50 mm. Basta con que el
piñón quede 0,2 mm más bajo (altura real del brazo del servo, suplemento, pata de elefante) para que toque.

Qué cambia: un rebaje circular centrado en el eje del piñón, en la cara interior de la tapa. Misma lógica que la cámara
de la carcasa v2.3: 1,0 mm de holgura axial a la pieza que gira y 1,6 mm de holgura radial. La pared del rebaje va a 45°
para que la cola de las cremalleras no se enganche. No se añade material ni se toca nada más (contorno, orejetas,
4 taladros M3, agujero central Ø8). El rebaje es ciego: quedan 3,2 mm de fondo.

Se construye sobre el STEP que se imprimió. Usa los generadores archivados en `_obsoletos/pc/cad_tools/design/`
(pinza_v2.py y pinon_pinza_v2_2.py) y la cámara de `pinza_carcasa_v2_3.py` para comprobar y dibujar.

Uso (desde pc/):
    python cad_tools/pinza_tapa_v2_4.py [--barrido] [--imagenes ../docs/cad/pinza_v2_4] [--export] [--rapido]
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc" / "cad_tools"))
import pinza_carcasa_v2_3 as c3  # noqa: E402  (deja listos cadutil, pinza_v2 y pinon_pinza_v2_2)

cu, pz, pn, cq = c3.cu, c3.pz, c3.pn, c3.cq
dist = c3.dist

PRINTED = ROOT / "cad" / "Pinza" / "Rediseno_v2_1" / "Imprimir" / "Pinza_v2_Tapa_imprimir.stp"
DEST = ROOT / "cad" / "Pinza" / "Rediseno_v2_4"
DEST_PRINT = DEST / "Imprimir" / "Pinza_v2_4_Tapa_imprimir.stp"
DEST_POSE = DEST / "Ensamblaje" / "Pinza_v2_4_Tapa_pose_robot.stp"

# Lógica de la cámara de la carcasa v2.3: techo a 1,0 mm del piñón (209,37 − 208,37) y pared a 1,6 mm de lo que más
# sobresale (22,5 − 20,9 de las orejas). Aquí lo que más baja es el anillo de apoyo y lo que más sobresale, los dientes.
AXIAL = c3.Z_TECHO - pn.Z_HUB[1]              # 1,0 mm
RADIAL = c3.R_CAM - pn.EAR_R                  # 1,6 mm
Z_FONDO = pn.RING[2] - AXIAL                  # 195,57: fondo del rebaje
PROF = pz.Z_COVER[1] - Z_FONDO                # 0,8 mm = 4 capas de 0,2
R_FONDO = pz.RA + RADIAL                      # 16,6 mm en el fondo
R_BOCA = R_FONDO + PROF                       # 17,4 mm en la cara de la tapa (pared a 45°)
STEPS = (0.0, 2.0, 4.5, 9.0, 12.5, 15.0, pz.S_MAX)


def rebaje():
    """Rebaje en L (y en L0: es de revolución sobre el eje del piñón). Un solo tronco de cono a 45° que sigue 1 mm por
    encima de la cara de la tapa (sobrante del corte)."""
    return cq.Workplane().add(cq.Solid.makeCone(R_FONDO, R_BOCA + 1.0, PROF + 1.0, cq.Vector(0, 0, Z_FONDO)))


def en_cama(cover_l):
    """Tapa en L → sobre la cama con la cara interior (la del rebaje) hacia ARRIBA."""
    return cover_l.translate((0, 0, -pz.Z_COVER[0]))


def area_apoyo(rack, cover):
    """Área de la cara inferior de la cremallera que tiene tapa debajo (mm2)."""
    caras = [f for f in rack.val().Faces() if abs(f.Center().z - pz.Z_RACK[0]) < 1e-3 and abs(f.normalAt().z) > 0.99]
    top = [f for f in cover.val().Faces() if abs(f.Center().z - pz.Z_COVER[1]) < 1e-3 and abs(f.normalAt().z) > 0.99]
    a = 0.0
    for f in caras:
        col = cq.Workplane().add(cq.Solid.extrudeLinear(f, cq.Vector(0, 0, -0.5)))       # baja hasta cortar la cara de la tapa
        for t in top:
            losa = cq.Workplane().add(cq.Solid.extrudeLinear(t, cq.Vector(0, 0, 0.1)))
            a += col.intersect(losa).val().Volume() / 0.1
    return a


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--imagenes", type=Path, metavar="CARPETA")
    ap.add_argument("--barrido", action="store_true", help="piñón bajado, descentrado y apoyo de las cremalleras (lento)")
    ap.add_argument("--rapido", action="store_true", help="sin la comprobación de la carrera (para rehacer solo las imágenes)")
    ap.add_argument("--export", action="store_true", help=f"escribe los STEP en {DEST.relative_to(ROOT)} (no sobrescribe)")
    a = ap.parse_args()

    print(f"rebaje: holgura axial {AXIAL:.2f} mm y radial {RADIAL:.2f} mm (las de la cámara v2.3) -> fondo z {Z_FONDO:.2f}, "
          f"profundidad {PROF:.2f} mm, r {R_FONDO:.2f} en el fondo y {R_BOCA:.2f} en la boca (pared a 45°)")
    old_l = pz.build_cover()                     # tapa v2.1 en L
    new_l = old_l.cut(rebaje())
    v0, v1 = old_l.val().Volume(), new_l.val().Volume()
    print(f"tapa nueva: válida={new_l.val().isValid()} sólidos={len(new_l.val().Solids())} vol={v1 / 1000:.3f} cm3 (antes {v0 / 1000:.3f}); "
          f"se quitan {v0 - v1:.1f} mm3 = {(v0 - v1) / 1000 * 1.27:.2f} g; añadido {new_l.cut(old_l).val().Volume():.4f} mm3")
    print(f"fondo que queda bajo el rebaje: {Z_FONDO - pz.Z_COVER[0]:.2f} mm de {pz.Z_COVER[1] - pz.Z_COVER[0]:.2f} (rebaje ciego)")
    d_tal = min(math.hypot(x, y) for x, y in pz.COVER_SCREWS) - pz.PASS_D / 2 - R_BOCA
    print(f"del borde del rebaje al taladro M3 más cercano: {d_tal:.2f} mm; al borde largo de la tapa: {pz.W - R_BOCA:.2f} mm; "
          f"agujero central Ø{2 * 4.0:g} concéntrico (corona de fondo de {R_FONDO - 4.0:.1f} mm)")

    # el generador frente al STEP impreso, y la pieza nueva sobre el STEP impreso (dado la vuelta: rebaje hacia arriba)
    printed = cq.Workplane().add(cq.importers.importStep(str(PRINTED)).val())
    gen_print = pz._on_bed(pz._flip(old_l))
    dv = gen_print.cut(printed).val().Volume() + printed.cut(gen_print).val().Volume()
    print(f"STEP impreso (v2.1) frente al generador: diferencia simétrica {dv:.4f} mm3")
    printed_up = pz._on_bed(pz._flip(printed))                     # cara interior hacia arriba
    dv2 = printed_up.cut(en_cama(old_l)).val().Volume() + en_cama(old_l).cut(printed_up).val().Volume()
    print(f"STEP impreso dado la vuelta frente a la tapa en L bajada a la cama: diferencia simétrica {dv2:.4f} mm3")
    new_print = printed_up.cut(en_cama(rebaje()))
    quitado = printed_up.cut(new_print).val()
    bq, bn = quitado.BoundingBox(), new_print.val().BoundingBox()
    print(f"pieza nueva sobre el STEP impreso: válida={new_print.val().isValid()} sólidos={len(new_print.val().Solids())}; "
          f"quitado {quitado.Volume():.1f} mm3 entre {bq.zmin:.2f} y {bq.zmax:.2f} mm de la cama, centro ({bq.center.x:.3f}; {bq.center.y:.3f}); "
          f"añadido {new_print.cut(printed_up).val().Volume():.4f} mm3")
    print(f"en la cama: {bn.xlen:.1f} x {bn.ylen:.1f} x {bn.zlen:.1f} mm, zmin {bn.zmin:.2f}; rebaje hacia arriba")
    zs = sorted({round(f.Center().z, 3): 0 for f in new_print.val().Faces() if abs(f.normalAt().z) > 0.99})
    print(f"caras horizontales de la pieza en la cama: z = {zs}")

    # ---------- comprobación en toda la carrera (marco L0, como pinza_v2.validate) ----------
    hs = pz.build_housing().cut(c3.camara_nueva())                 # carcasa v2.3
    pin = pn.build_pinion()
    parts, ctx, _ = pn.context()
    tapa_old, tapa_new = parts["Tapa"], pz.L(new_l)
    brazos = {"Brazo (cara baja, z 204,0)": pn.horn_model(pn.Z_POCKET_FLOOR), "Brazo (altura del CAD, z 206,37)": pn.horn_model(206.37, t=2.3)}
    tornillos = pz.screws()
    fijos = {"Carcasa v2.3": hs, "Servo": ctx["Servo"], "Antebrazo": ctx["Antebrazo"]}
    fijos.update({f"Tornillo {k}": v for k, v in tornillos.items() if k.startswith("tapa")})

    def moviles(s):
        d = (s * math.cos(math.radians(pz.BETA)), s * math.sin(math.radians(pz.BETA)), 0)
        ang = -math.degrees(s / pz.RP)
        m = {"Piñón v2.2": pz.rot(pin, ang), "Cremallera_1": parts["Cremallera_1"].translate(d),
             "Cremallera_2": parts["Cremallera_2"].translate((-d[0], -d[1], 0)),
             "Mordaza_1": parts["Mordaza_1"].translate(d), "Mordaza_2": parts["Mordaza_2"].translate((-d[0], -d[1], 0)),
             "Tornillo mordaza_1": tornillos["mordaza_1"].translate(d), "Tornillo mordaza_2": tornillos["mordaza_2"].translate((-d[0], -d[1], 0))}
        m.update({k: pz.rot(v, ang) for k, v in brazos.items()})
        return m

    for nombre, tapa in (() if a.rapido else (("tapa v2.1 (la montada)", tapa_old), ("tapa v2.4 (nueva)", tapa_new))):
        peor, interf, contactos = {}, [], set()
        for s in STEPS:
            for k, v in list(moviles(s).items()) + (list(fijos.items()) if s == 0.0 else []):
                dd = dist(v, tapa)[0]
                if dd < 1e-6:
                    vol = pz._contact_or_overlap(v.val().wrapped, tapa.val().wrapped)
                    (interf.append(f"{k} {vol:.3f} mm3 (s = {s:g})") if vol > 1e-3 else contactos.add(k))
                elif dd < peor.get(k, (9e9, 0))[0]:
                    peor[k] = (dd, s)
        print(f"\n{nombre}: carrera s = {STEPS} mm por mordaza, posición nominal")
        print(f"  interferencias: {interf if interf else 0}")
        print(f"  contactos sin solape (apoyo): {sorted(contactos)}")
        print("  holgura mínima (mm): " + "; ".join(f"{k} {v[0]:.2f} (s = {v[1]:g})" for k, v in peor.items()))

    if a.barrido:
        print("\npiñón más bajo que en el CAD: holgura mínima en toda la carrera (mm); 0 = toca")
        print("  baja (mm) | tapa v2.1 | tapa v2.4 | cremalleras | carcasa v2.3")
        racks0 = parts["Cremallera_1"].union(parts["Cremallera_2"])
        for dz in (0.0, 0.1, 0.2, 0.3, 0.4, 0.43, 0.5, 0.8, 1.0):
            r = [9e9] * 4
            for s in STEPS:
                m = moviles(s)
                p = m["Piñón v2.2"].translate((0, 0, -dz))
                rk = m["Cremallera_1"].union(m["Cremallera_2"])
                for i, o in enumerate((tapa_old, tapa_new, rk, hs)):
                    r[i] = min(r[i], dist(p, o)[0])
            print(f"  {dz:9.2f} | {r[0]:9.2f} | {r[1]:9.2f} | {r[2]:11.2f} | {r[3]:12.2f}")
        del racks0
        print("\npiñón descentrado y bajado: holgura mínima con la tapa v2.4 (mm)")
        for nm, e, dz in (("descentrado 0,8", 0.8, 0.0), ("descentrado 1,2", 1.2, 0.0), ("0,8 y baja 0,4", 0.8, 0.4), ("1,2 y baja 0,9", 1.2, 0.9)):
            r = 9e9
            for ang in (0, 90, 180, 270):
                dd = (e * math.cos(math.radians(ang)), e * math.sin(math.radians(ang)), -dz)
                for s in (0.0, 9.0, pz.S_MAX):
                    r = min(r, dist(pz.rot(pin, -math.degrees(s / pz.RP)).translate(dd), tapa_new)[0])
            print(f"  {nm:16s} {r:.2f}")
        print("\napoyo de cada cremallera sobre la tapa (mm2 de su cara inferior con tapa debajo)")
        print("  s (mm) | tapa v2.1 | tapa v2.4 | cola de la cremallera 1 en u (el rebaje llega a |u| = "
              f"{math.sqrt(R_BOCA ** 2 - pz.V_IN ** 2):.1f} en la fila de puntas de diente)")
        for s in STEPS:
            rk = pz.build_rack().translate((s, 0, 0))                      # en L, donde la tapa no está girada
            print(f"  {s:6.1f} | {area_apoyo(rk, old_l):9.1f} | {area_apoyo(rk, new_l):9.1f} | {-pz.H + s:6.1f}")
        print(f"  franja del cuerpo de la cremallera que nunca pisa el rebaje: v de {R_BOCA:.1f} a {pz.V_OUT:.1f} = {pz.V_OUT - R_BOCA:.1f} mm de ancho, en toda su longitud")

    if a.imagenes:
        figura(a.imagenes, old_l, new_l, hs, pin, pn.horn_model(pn.Z_POCKET_FLOOR), parts, ctx)

    if a.export:
        for f in (DEST_PRINT, DEST_POSE):
            if f.exists():
                raise SystemExit(f"no se sobrescribe: ya existe {f}")
            f.parent.mkdir(parents=True, exist_ok=True)
        cq.exporters.export(new_print, str(DEST_PRINT), exportType="STEP")
        cq.exporters.export(pz.to_world(tapa_new), str(DEST_POSE), exportType="STEP")
        for f in (DEST_PRINT, DEST_POSE):
            chk = cq.importers.importStep(str(f)).val()
            cb = chk.BoundingBox()
            print(f"STEP: {f} | releído: válido={chk.isValid()} sólidos={len(chk.Solids())} vol={chk.Volume() / 1000:.3f} cm3 "
                  f"({chk.Volume() / 1000 * 1.27:.1f} g macizo) {cb.xlen:.1f} x {cb.ylen:.1f} x {cb.zlen:.1f} mm zmin={cb.zmin:.2f}")


def figura(dest: Path, old_l, new_l, hs, pin, horn, parts, ctx):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import Circle, Patch

    dest.mkdir(parents=True, exist_ok=True)
    cb, sb = math.cos(math.radians(pz.BETA)), math.sin(math.radians(pz.BETA))
    tapas = (pz.L(old_l), pz.L(new_l))
    quitado = tapas[0].cut(tapas[1])

    def corte(wp, face, proj):
        tris = []
        for f in wp.val().intersect(face).Faces():
            vs, ts = f.tessellate(0.02)
            P = np.array([proj(v) for v in vs])
            tris += [P[list(t)] for t in ts]
        return tris

    def plano_v(v_off):
        """Plano vertical paralelo a u (la dirección de las cremalleras), a v = v_off."""
        pts = [cq.Vector(t * cb - v_off * sb, t * sb + v_off * cb, z) for t, z in ((-45, 188), (45, 188), (45, 236), (-45, 236))]
        return cq.Face.makeFromWires(cq.Wire.makePolygon(pts, close=True))

    pv = lambda v: (v.x * cb + v.y * sb, v.z)  # noqa: E731
    cols = {"Tapa": "#8d8d8d", "Cremalleras": "#4f86c6", "Piñón v2.2": "#f08a24", "Brazo del servo": "#ffd23f", "Servo": "#9fb8d0"}
    s_mm = pz.S_MAX
    ang = -math.degrees(s_mm / pz.RP)
    d = (s_mm * cb, s_mm * sb, 0)
    racks = parts["Cremallera_1"].translate(d).union(parts["Cremallera_2"].translate((-d[0], -d[1], 0)))

    # ---- figura 1: dos cortes verticales, antes y después
    fig, axs = plt.subplots(2, 2, figsize=(18, 13.5), dpi=120)
    for j, (tit, tapa, nueva) in enumerate((("Tapa actual (v2.1)", tapas[0], False), (f"Tapa v2.4: rebaje de {PROF:.1f} mm, r {R_FONDO:.1f} (fondo) a {R_BOCA:.1f} (boca)".replace(".", ",").replace("v2,4", "v2.4"), tapas[1], True))):
        for i, v_off in enumerate((0.0, 13.5)):
            ax = axs[i][j]
            face = plano_v(v_off)
            esc = [("Cremalleras", racks), ("Piñón v2.2", pz.rot(pin, ang)), ("Brazo del servo", pz.rot(horn, ang)), ("Servo", ctx["Servo"])]
            ax.add_collection(PolyCollection(corte(hs, face, pv), facecolors="#d9dde3", edgecolors="#d9dde3", linewidths=0.3))
            ax.add_collection(PolyCollection(corte(tapa, face, pv), facecolors=cols["Tapa"], edgecolors=cols["Tapa"], linewidths=0.3))
            if nueva:
                ax.add_collection(PolyCollection(corte(quitado, face, pv), facecolors="#e4002b", edgecolors="#e4002b", linewidths=0.3, alpha=0.45))
            for n, w in esc:
                ax.add_collection(PolyCollection(corte(w, face, pv), facecolors=cols[n], edgecolors=cols[n], linewidths=0.3))
            ax.set_aspect("equal")
            ax.grid(True, lw=0.3, alpha=0.5)
            ax.set_xlim(-22.5, 1.0)
            ax.set_ylim(191.6, 200.6)
            ax.axvline(0, color="k", lw=0.6, ls="-.")
            if i == 0:
                ax.set_title(tit, fontsize=14, fontweight="bold", loc="left")
                ax.set_xlabel("corte vertical por el eje del piñón, paralelo a las cremalleras; pinza abierta del todo (mm desde el eje)")
                if nueva:
                    notas = [((-7.0, Z_FONDO + 0.5), (-4.5, 199.9), f"anillo de apoyo:\n{AXIAL:.1f} mm al fondo"),
                             ((-13.5, Z_FONDO + 0.65), (-11.5, 199.9), f"dientes:\n{pz.Z_GEAR[0] - Z_FONDO:.1f} mm al fondo"),
                             ((-R_FONDO - 0.4, Z_FONDO + 0.4), (-18.5, 199.9), f"pared a 45°: {RADIAL:.1f} mm\na las puntas de los dientes"),
                             ((-12.0, Z_FONDO - 1.6), (-12.0, 192.3), f"quedan {Z_FONDO - pz.Z_COVER[0]:.1f} mm de fondo (ciego)")]
                else:
                    notas = [((-7.0, 196.47), (-5.5, 199.9), f"anillo de apoyo:\n{pn.RING[2] - pz.Z_COVER[1]:.1f} mm a la tapa"),
                             ((-13.5, 196.6), (-14.0, 199.9), f"dientes:\n{pz.Z_GEAR[0] - pz.Z_COVER[1]:.1f} mm a la tapa")]
            else:
                ax.set_xlabel(f"corte vertical a v = {v_off:g} mm del eje (por los dientes de una cremallera); pinza abierta del todo (mm desde el eje)")
                if nueva:
                    notas = [((-18.0, 196.47), (-15.5, 199.9), "la cremallera sigue a 0,2 mm de la tapa\nfuera del rebaje y en su cuerpo (v > 17,4)"),
                             ((-12.2, Z_FONDO + 0.4), (-11.0, 192.3), "borde del rebaje bajo los dientes: pared a 45°,\nsin escalón donde enganchar la cola de la cremallera")]
                else:
                    notas = [((-12.0, 196.47), (-12.0, 199.9), "cremallera a 0,2 mm de la tapa")]
            ax.set_ylabel("altura z (mm); la tapa queda abajo")
            for xy, xt, txt in notas:
                ax.annotate(txt.replace(".", ","), xy=xy, xytext=xt, fontsize=10.5, va="center", ha="center",
                            arrowprops=dict(arrowstyle="-|>", color="#b00020", lw=1.2),
                            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#b00020", lw=0.8))
    hd = [Patch(color="#d9dde3", label="Carcasa v2.3")] + [Patch(color=c, label=n) for n, c in cols.items()] + [Patch(color="#e4002b", alpha=0.45, label="material que se quita")]
    fig.legend(handles=hd, loc="lower center", ncol=7, fontsize=11, framealpha=0.95)
    fig.suptitle("Pinza: tapa v2.4 con rebaje para el piñón. Cotas nominales del CAD (escala vertical = horizontal).", fontsize=15, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.04, 1, 0.96))
    f1 = dest / "tapa_v2_4_seccion.png"
    fig.savefig(f1)
    print("imagen:", f1)

    # ---- figura 2: planta de la cara interior (marco L: u horizontal, v vertical), con el piñón y las cremalleras cerradas
    fig, ax = plt.subplots(figsize=(11, 11.5), dpi=120)

    def contorno(wp_l, z, **kw):
        for p in cu.section(wp_l.val().wrapped, z, n=24):
            ax.plot(p[:, 0], p[:, 1], **kw)

    contorno(new_l, pz.Z_COVER[0] + 0.2, color="#404040", lw=1.6)
    ax.add_patch(Circle((0, 0), R_BOCA, fc="#e4002b", ec="#b00020", alpha=0.25, lw=1.2))
    ax.add_patch(Circle((0, 0), R_FONDO, fc="#e4002b", ec="#b00020", alpha=0.25, lw=1.2))
    ax.add_patch(Circle((0, 0), 4.0, fc="white", ec="#404040", lw=1.6))
    contorno(pz.rot(pin, -pz.BETA), pz.Z_GEAR[0] + 0.5, color=cols["Piñón v2.2"], lw=1.3)
    contorno(pz.rot(pin, -pz.BETA), pn.RING[2] + 0.1, color=cols["Piñón v2.2"], lw=1.0, ls="--")
    for rk in (pz.build_rack(), pz.rot(pz.build_rack(), 180)):
        contorno(rk, pz.Z_RACK[0] + 3.0, color=cols["Cremalleras"], lw=1.2)
    for txt, xy, xt in ((f"rebaje: Ø{2 * R_BOCA:.1f} en la boca,\nØ{2 * R_FONDO:.1f} en el fondo, {PROF:.1f} mm de profundidad", (R_BOCA * 0.71, -R_BOCA * 0.71), (17.0, -27.5)),
                        ("anillo de apoyo del piñón\n(r 4,5 a 9,5), a trazos", (0.0, -7.0), (-14.0, -28.5)),
                        ("Ø8 central,\nsin cambios", (2.8, 2.8), (35.0, 3.0)),
                        ("4 taladros Ø3,4 y contorno:\nsin cambios", (-12.0, 28.3), (-31.0, 31.0)),
                        (f"cuerpo de la cremallera: {pz.V_OUT - R_BOCA:.1f} mm\nsiempre apoyados en la tapa", (-20.0, 19.5), (-33.0, 6.0))):
        ax.annotate(txt.replace(".", ","), xy=xy, xytext=xt, fontsize=10.5, va="center", ha="center",
                    arrowprops=dict(arrowstyle="-|>", color="#b00020", lw=1.2), bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#b00020", lw=0.8))
    ax.set_aspect("equal")
    ax.grid(True, lw=0.3, alpha=0.5)
    ax.set_xlim(-42, 42)
    ax.set_ylim(-36, 36)
    ax.set_xlabel("u (mm), dirección de las cremalleras; cara interior de la tapa vista desde el lado del piñón (como queda en la cama)")
    ax.set_ylabel("v (mm)")
    hd = [Patch(fc="none", ec="#404040", label="Tapa v2.4"), Patch(color="#e4002b", alpha=0.4, label="rebaje"),
          Patch(fc="none", ec=cols["Piñón v2.2"], label="Piñón v2.2 (dientes)"), Patch(fc="none", ec=cols["Cremalleras"], label="Cremalleras (pinza cerrada)")]
    ax.legend(handles=hd, loc="lower left", fontsize=10, framealpha=0.95)
    ax.set_title("Pinza: tapa v2.4, planta de la cara interior con el rebaje", fontsize=14, fontweight="bold", loc="left")
    fig.tight_layout()
    f2 = dest / "tapa_v2_4_planta.png"
    fig.savefig(f2)
    print("imagen:", f2)


if __name__ == "__main__":
    main()
