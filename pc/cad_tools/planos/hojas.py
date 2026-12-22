"""Hojas del anexo: plano de pieza con acotación automática de los rasgos funcionales.

Cada pieza se dibuja en su marco funcional (eje de J1, eje de J3, eje del piñón...) con el origen de
coordenadas marcado: alzado en corte A-A, planta con la traza de corte, perfil izquierdo, isométrica,
cotas generales, cotas de nivel (ordenadas en z), tabla de taladros y notas.
"""
from __future__ import annotations

import math
import string

import numpy as np
from OCP.gp import gp_Ax1, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform

import dibujo as D

TH1, TH3 = 163.801, 51.008
J3_AXIS = (-192.06, 55.794)


def transform(shape, rot_deg=0.0, about=(0.0, 0.0), shift=(0.0, 0.0, 0.0)):
    """Gira alrededor de un eje vertical por `about` y luego traslada `shift`."""
    t = gp_Trsf()
    t.SetRotation(gp_Ax1(gp_Pnt(about[0], about[1], 0), gp_Dir(0, 0, 1)), math.radians(rot_deg))
    t2 = gp_Trsf()
    t2.SetTranslation(gp_Vec(*shift))
    t2.Multiply(t)
    return BRepBuilderAPI_Transform(shape, t2, True).Shape()


def bbox(shape):
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, b, False, False)
    x0, y0, z0, x1, y1, z1 = b.Get()
    return np.array([x0, y0, z0]), np.array([x1, y1, z1])


def to_frame(shape, frame, datum):
    """Marco funcional de la pieza y origen del dibujo (z = 0 en la cara inferior)."""
    if frame == "j1":
        shape = transform(shape, -TH1)
    elif frame == "j3":
        shape = transform(shape, -(TH1 + TH3), about=J3_AXIS, shift=(-J3_AXIS[0], -J3_AXIS[1], 0))
    lo, hi = bbox(shape)
    if datum == "esquina":
        sh = (-lo[0], -lo[1], -lo[2])
    elif datum == "centro":
        sh = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
    elif isinstance(datum, tuple):
        sh = (-datum[0], -datum[1], -lo[2])
    else:                                    # "eje": se conserva x, y del marco (eje de la articulación)
        sh = (0.0, 0.0, -lo[2])
    return transform(shape, 0.0, shift=sh)


def _label_holes(hs):
    """Agrupa por designación y eje: letra por tipo (A, B, ...) y número por ejemplar."""
    groups = {}
    for h in hs:
        ax = "Z" if abs(h["dir"][2]) > 0.99 else ("X" if abs(h["dir"][0]) > 0.99 else ("Y" if abs(h["dir"][1]) > 0.99 else "incl."))
        h["eje"] = ax
        h["txt"] = D.hole_text(h)
        groups.setdefault((h["txt"], ax), []).append(h)
    letters = iter(string.ascii_uppercase)
    rows = []
    for (txt, ax), g in sorted(groups.items(), key=lambda kv: (kv[0][1], -max(s["r"] for s in kv[1][0]["steps"]), kv[0][0])):
        L = next(letters)
        for i, h in enumerate(sorted(g, key=lambda h: (round(h["entry"][0], 1), round(h["entry"][1], 1), round(h["entry"][2], 1))), 1):
            h["marca"] = f"{L}{i}"
            rows.append(h)
    return rows


def _entry_point(h):
    d, o = h["dir"], h["o"]
    t = h["t"][1] if (h["pasante"] or h["abierto"][1] or not h["abierto"][0]) else h["t"][0]
    return o + d * t


LAYOUT = (36.0, 296.0, 74.0, 272.0)       # zona de vistas (x0, x1, y0, y1) en mm de papel


def layout_scale(L, opts):
    """Escala normalizada y si cabe el perfil sin bajar de escala (L = dimensiones de la pieza)."""
    X0, X1, Y0, Y1 = LAYOUT
    s_con = D.choose_scale(L[0] + L[1], L[2] + L[1], X1 - X0 - 30, Y1 - Y0 - 30)
    s_sin = D.choose_scale(L[0], L[2] + L[1], X1 - X0 - 16, Y1 - Y0 - 30)
    perfil = opts.get("perfil", s_con >= s_sin)          # el perfil solo si no obliga a bajar de escala
    return opts.get("escala") or (s_con if perfil else s_sin), perfil


def part_sheet(shape, meta, opts, pdf=None, png=None):
    """Plano de una pieza ya colocada en su marco de dibujo (z hacia arriba, origen = referencia)."""
    lo, hi = bbox(shape)
    L = hi - lo
    hs = D.holes(shape)
    for h in hs:
        h["entry"] = _entry_point(h)
    hs = _label_holes(hs)
    # ---- plano de corte A-A (paralelo a XZ): el que corta más taladros verticales
    if "y_corte" in opts:
        y_cut = opts["y_corte"]
    else:
        cands = [(lo[1] + hi[1]) / 2] + [h["o"][1] for h in hs if h["eje"] == "Z"]
        def score(y):
            return sum(1 for h in hs if h["eje"] == "Z" and abs(h["o"][1] - y) < max(s["r"] for s in h["steps"]) * 0.9) - 0.01 * abs(y - (lo[1] + hi[1]) / 2)
        y_cut = max(cands, key=score)
    v_al, v_pl, v_pf, v_iso = (D.View.named(n) for n in ("alzado", "planta", "perfil_izq", opts.get("iso", "iso")))
    cut = D.cut_half(shape, (0, y_cut, 0), v_al.n)
    # HLR poligonal con malla fina (0,03 mm): igual en papel y mucho más rápido que el exacto con superficies libres
    kw = dict(poly=True, mesh_tol=0.03)
    g_sec = D.hlr(cut, v_al, hidden=False, **kw)
    polys = D.section_faces(cut, (0, y_cut, 0), v_al.n, v_al)
    g_pl = D.hlr(shape, v_pl, hidden=True, **kw)
    g_pf = D.hlr(shape, v_pf, hidden=True, **kw)
    g_iso = D.hlr(shape, v_iso, hidden=False, **kw)
    max_hid = opts.get("max_ocultas", 160)
    hid_pl = len(g_pl["hid"]) <= max_hid
    hid_pf = len(g_pf["hid"]) <= max_hid
    # ---- escala y disposición (primer diedro: planta debajo del alzado, perfil izquierdo a su derecha)
    X0, X1, Y0, Y1 = LAYOUT
    gapx, gapy = 30.0, 30.0
    s, perfil = layout_scale(L, opts)
    fx0 = X0 + 4
    fy1 = Y1 - 2
    p_al = D.Place(s, np.array([lo[0], hi[2]]), np.array([fx0, fy1]))                   # alzado: (x, z)
    fyb = fy1 - L[2] * s
    p_pl = D.Place(s, np.array([lo[0], hi[1]]), np.array([fx0, fyb - gapy + 4]))        # planta: (x, y)
    p_pf = D.Place(s, np.array([-hi[1], hi[2]]), np.array([fx0 + L[0] * s + gapx, fy1]))  # perfil: (-y, z)
    sh = D.Sheet(meta | {"escala": D.scale_txt(s)})
    # alzado en corte
    sh.hatch(polys, p_al, angle=45, spacing=2.5 if s * min(L) > 15 else 1.5)
    sh.draw_view(g_sec, p_al, hidden=False)
    sh.view_label(fx0 + L[0] * s / 2, fy1 + 4, "SECCIÓN A-A")
    sh.draw_view(g_pl, p_pl, hidden=hid_pl)
    plb = p_pl(np.array([lo[0], lo[1]]))
    sh.view_label(fx0 + L[0] * s / 2, p_pl(np.array([0, hi[1]]))[1] + 4, "PLANTA")
    if perfil:
        sh.draw_view(g_pf, p_pf, hidden=hid_pf)
        pf0 = p_pf(np.array([-hi[1], hi[2]]))
        sh.view_label(pf0[0] + L[1] * s / 2, fy1 + 4, "PERFIL IZQUIERDO")
    # traza de corte en la planta (se mira hacia +Y)
    a = p_pl(np.array([lo[0], y_cut])) - (7, 0)
    b = p_pl(np.array([hi[0], y_cut])) + (7, 0)
    sh.cutting_plane(a, b, "A", (0, 1))
    # ---- origen de coordenadas
    o_pl = p_pl(np.array([0.0, 0.0]))
    if lo[0] - 1e-6 <= 0 <= hi[0] + 1e-6 and lo[1] - 1e-6 <= 0 <= hi[1] + 1e-6 or opts.get("origen_visible", True):
        sh.ax.add_patch(D.Circle(o_pl, 1.6, fill=False, lw=D.LW["medio"], color=D.INK, zorder=8))
        sh.line([o_pl - (3, 0), o_pl + (3, 0)], "medio")
        sh.line([o_pl - (0, 3), o_pl + (0, 3)], "medio")
        sh.text(o_pl[0] + 2.2, o_pl[1] + 2.2, "0", 2.5, weight="bold")
    # ---- cotas generales
    ybot = plb[1] - 9
    sh.dim(p_pl(np.array([lo[0], lo[1]])), p_pl(np.array([hi[0], lo[1]])), ybot, L[0])
    if perfil:
        pfb = p_pf(np.array([-hi[1], lo[2]]))
        sh.dim(pfb, p_pf(np.array([-lo[1], lo[2]])), pfb[1] - 9, L[1])
    else:
        xr = p_pl(np.array([hi[0], lo[1]]))[0] + 9
        sh.dim(p_pl(np.array([hi[0], lo[1]])), p_pl(np.array([hi[0], hi[1]])), xr, L[1], orient="v")
    # cotas de nivel (ordenadas en z) a la izquierda del alzado
    lv = D.z_levels(shape)
    keep = {round(lo[2], 2), round(hi[2], 2)}
    for z, ar in sorted(lv, key=lambda t: -t[1]):
        if len(keep) >= opts.get("max_niveles", 9):
            break
        if all(abs(z - k) > 0.3 for k in keep):
            keep.add(round(z, 2))
    zs = sorted(keep)
    xl = p_al(np.array([lo[0], 0]))[0]
    ys = [p_al(np.array([0, z]))[1] for z in zs]
    ty = list(ys)
    for i in range(1, len(ty)):
        ty[i] = max(ty[i], ty[i - 1] + 3.4)
    for z, y, t in zip(zs, ys, ty):
        sh.line([(xl - 1.5, y), (xl - 8, y)], "fino")
        sh.line([(xl - 8, y), (xl - 10, t)], "fino")
        sh.text(xl - 10.5, t - 1.1, D.fmt(z - lo[2], 1), 2.5, ha="right")
    sh.ax.add_patch(D.Circle((xl - 8, ys[0]), 0.9, fill=False, lw=D.LW["fino"], color=D.INK))
    # diámetro exterior de piezas de revolución
    if opts.get("diam_ext"):
        r = opts["diam_ext"] / 2
        sh.dim_diam(p_pl(np.array([0.0, 0.0])), r * s, 35, 2 * r)
    # ---- taladros: marcas y ejes en la vista donde se ven como circunferencias
    for h in hs:
        rr = max(st["r"] for st in h["steps"])
        if h["eje"] == "Z":
            c = p_pl(h["o"][:2])
        elif h["eje"] == "Y":
            c = p_al(np.array([h["o"][0], h["o"][2]]))
        elif h["eje"] == "X" and perfil:
            c = p_pf(np.array([-h["o"][1], h["o"][2]]))
        else:
            continue
        sh.center_mark(c, rr * s, 1.5)
        if rr * s > 4.0:                                   # taladro grande: etiqueta con línea de referencia
            e = c + rr * s * np.array([-0.7071, -0.7071])
            sh.line([e, e + (-3.5, -3.5)], "fino", "#1f4e9a")
            sh.text(e[0] - 4.0, e[1] - 5.2, h["marca"], 2.0, color="#1f4e9a", weight="bold", ha="right", z=9)
        else:
            sh.text(c[0] + rr * s * 0.75 + 0.6, c[1] + rr * s * 0.75 + 0.4, h["marca"], 2.0, color="#1f4e9a", weight="bold", z=9)
    # ---- isométrica: en el hueco bajo la planta si es mayor que la esquina superior derecha
    lo2, hi2 = D.bbox2(g_iso["vis"])
    scl = (5, 2, 1, 0.5, 0.2, 0.1, 0.05)
    free_top = plb[1] - 22
    right = (300.0, 406.0, 200.0, 276.0)
    low = (X0, X1, 72.0, free_top)
    si_r = D.choose_scale(hi2[0] - lo2[0], hi2[1] - lo2[1], right[1] - right[0] - 4, right[3] - right[2] - 4, scales=scl)
    si_l = D.choose_scale(hi2[0] - lo2[0], hi2[1] - lo2[1], low[1] - low[0] - 4, low[3] - low[2] - 4, scales=scl) if free_top - 72 > 45 else 0
    IX0, IX1, IY0, IY1 = low if si_l > si_r else right
    si = max(si_l, si_r)
    p_iso = D.Place(si, (lo2 + hi2) / 2, np.array([(IX0 + IX1) / 2, (IY0 + IY1) / 2 - 2]))
    sh.draw_view(g_iso, p_iso, hidden=False)
    sh.view_label((IX0 + IX1) / 2, IY1 + 4, "VISTA ISOMÉTRICA", D.scale_txt(si) if si != s else None)
    # ---- tabla de taladros
    y = 194.0 if (IX0, IY0) == (right[0], right[2]) else 280.0
    if hs:
        rows = [[h["marca"], h["eje"], h["txt"], D.fmt(h["entry"][0], 1), D.fmt(h["entry"][1], 1), D.fmt(h["entry"][2], 1)] for h in hs]
        n_extra = sum(len(r) + 2 for _, _, r in opts.get("tablas", []))
        avail = y - 72 - 10 - 4.0 * n_extra
        rh = min(4.4, max(3.8, avail / max(len(rows), 1)))
        maxr = int(avail / rh)
        if len(rows) > maxr:                       # se comprimen los grupos repetidos más numerosos
            groups = {}
            for r in rows:
                groups.setdefault(r[0].rstrip("0123456789"), []).append(r)
            for L_ in sorted(groups, key=lambda k: -len(groups[k])):
                if sum(len(g) for g in groups.values()) <= maxr or len(groups[L_]) < 3:
                    break
                g = groups[L_]
                zs = {r[5] for r in g}
                groups[L_] = [[f"{g[0][0]}–{g[-1][0]}", g[0][1], f"{len(g)}× {g[0][2]}", "ver", "planta", zs.pop() if len(zs) == 1 else "var."]]
            rows = [r for g in groups.values() for r in g]
        if len(rows) > maxr:
            rows = rows[:maxr - 1] + [["…", "", f"{len(hs) - maxr + 1} taladros más: ver modelo STEP", "", "", ""]]
        y = sh.table(300, y, [("Marca", 9, "c"), ("Eje", 7, "c"), ("Designación", 46, "l"), ("X", 12.5, "r"), ("Y", 12.5, "r"), ("Z", 12.5, "r")],
                     rows, title="TABLA DE TALADROS", row_h=rh, head_h=5.0, size=min(2.2, rh * 0.55), head_size=2.2) - 3
    for title, cols, rows in opts.get("tablas", []):
        y = sh.table(300, y, cols, rows, title=title, row_h=4.4, head_h=5.0, size=2.3, head_size=2.2) - 3
    # ---- notas
    notes = opts.get("notas", []) + [
        f"Geometría completa en {meta.get('fuente', 'el modelo STEP')}. Este plano acota los rasgos funcionales.",
        "Cotas en mm. Origen 0 marcado en la planta; las cotas de nivel se miden desde la cara inferior. "
        "Tabla de taladros: punto de entrada (X, Y, Z) desde el origen 0; pas. = pasante, reb. = rebaje (Ø × profundidad), "
        "avell. = avellanado (Ø mayor).",
    ]
    if not (hid_pl and hid_pf):
        notes.append("Aristas ocultas omitidas en las vistas con demasiadas; ver la sección A-A.")
    sh.notes(24, 64, notes, size=2.3, width=202)
    sh.save(pdf, png)
    return {"escala": s, "taladros": len(hs), "y_corte": y_cut, "L": L.round(2).tolist()}
