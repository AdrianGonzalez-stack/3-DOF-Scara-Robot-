"""Hojas de conjunto: isométrica con globos y lista de piezas, vistas principales acotadas y cortes del conjunto."""
from __future__ import annotations

import math

import numpy as np
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound

import dibujo as D

SHAFTS = ("Columna", "Tornillo_sin_fin", "Barra_150mm")      # ISO 128-50: ejes y varillas no se seccionan
HATCH = [(45, 2.2), (135, 2.2), (45, 1.4), (135, 1.4), (60, 3.0), (120, 3.0), (30, 1.8), (150, 1.8)]


def compound(shapes):
    c = TopoDS_Compound()
    b = BRep_Builder()
    b.MakeCompound(c)
    for s in shapes:
        b.Add(c, s)
    return c


def visible_anchors(shapes: dict, view: D.View, tol=0.8, n=120, seed=3):
    """Punto visible de cada pieza (trazado de rayos sobre la malla del conjunto): para colocar globos."""
    import trimesh
    import cadutil as cu
    rng = np.random.default_rng(seed)
    V, F, owner, names = [], [], [], list(shapes)
    off = 0
    for i, k in enumerate(names):
        nd, tr = cu.oa.mesh_arrays(shapes[k], tol)
        V.append(nd)
        F.append(tr + off)
        owner.append(np.full(len(tr), i))
        off += len(nd)
    V, F, owner = np.vstack(V), np.vstack(F), np.concatenate(owner)
    mesh = trimesh.Trimesh(V, F, process=False)
    tri = V[F]
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
    ctr = tri.mean(axis=1)
    out = {}
    for i, k in enumerate(names):
        idx = np.where(owner == i)[0]
        if not len(idx):
            continue
        p = area[idx] / area[idx].sum()
        pick = rng.choice(idx, size=min(n, len(idx)), p=p, replace=len(idx) < n)
        pts = ctr[pick]
        org = pts + view.n * 3000
        hit = mesh.ray.intersects_first(org, np.tile(-view.n, (len(pts), 1)))
        ok = (hit >= 0) & (owner[np.clip(hit, 0, None)] == i)
        if ok.any():
            q = pts[ok]
            q2 = view.p2(q)
            c = q2.mean(axis=0)
            out[k] = q[np.argmin(np.linalg.norm(q2 - c, axis=1))]
    return out


def place_balloons(sh, anchors2: dict, box, spacing=9.5):
    """Globos a izquierda y derecha de la vista, ordenados por altura para que las líneas no se crucen."""
    x0, y0, x1, y1 = box
    xc = (x0 + x1) / 2
    left = sorted([(k, p) for k, p in anchors2.items() if p[0] < xc], key=lambda t: t[1][1])
    right = sorted([(k, p) for k, p in anchors2.items() if p[0] >= xc], key=lambda t: t[1][1])
    for side, xb in ((left, x0 - 9), (right, x1 + 9)):
        if not side:
            continue
        ys = [p[1] for _, p in side]
        for i in range(1, len(ys)):
            ys[i] = max(ys[i], ys[i - 1] + spacing)
        over = ys[-1] - (y1 - 2)
        if over > 0:
            ys = [y - over for y in ys]
            for i in range(len(ys) - 2, -1, -1):
                ys[i] = min(ys[i], ys[i + 1] - spacing)
        for (k, p), y in zip(side, ys):
            sh.balloon(p, (xb, y), k)


def bom_rows(items, normal, subs=None, instances=None, notes=None):
    """Filas de la lista de piezas; con `instances`, solo las marcas presentes y su cantidad en ese grupo.
    `notes`: observaciones propias del grupo por marca (p. ej. a qué eje va cada motor)."""
    rows = []
    notes = notes or {}
    for it in items:
        if instances is not None:
            q = sum(1 for n in it["instancias"] if n in instances)
            if not q:
                continue
        else:
            if subs and it["sub"] not in subs:
                continue
            q = it["cantidad"]
        obs = f"ACR-SCARA-2{it['marca']:02d}" if it["tipo"].startswith("Impresa") else (notes.get(it["marca"]) or it.get("nota") or "—")
        rows.append([str(it["marca"]), it["nombre"], str(q), "Impresa" if it["tipo"].startswith("Impresa") else "Comercial", it["material"], obs])
    for m in normal:
        if subs and m["sub"] not in subs:
            continue
        rows.append([str(m["marca"]), m["nombre"], str(m["cantidad"]), "Normalizada", "Acero", m["uso"]])
    return rows


def parts_list(sh, rows, x0=230.0, y_base=66.0, row_h=5.2, title="LISTA DE PIEZAS", obs_w=46):
    """Lista de piezas ISO 7573 sobre el cajetín: cabecera abajo, marca 1 en la fila más baja."""
    cols = [("Marca", 12), ("Denominación", 64), ("Cant.", 10), ("Tipo", 20), ("Material", 28), ("Plano / observaciones", obs_w)]
    W = sum(c[1] for c in cols)
    y = y_base
    sh.rect(x0, y, x0 + W, y + 6, "medio")
    x = x0
    for h, w in cols:
        sh.text(x + w / 2, y + 1.8, h, 2.4, ha="center", weight="bold")
        x += w
    y += 6
    for r in rows:
        x = x0
        for (h, w), v in zip(cols, r):
            fs = sh.fit(v, 2.4, w - 1.5)
            while 0.72 * fs * len(v) > w - 1.5 and len(v) > 4:
                v = v[:-2] + "…"
            if h in ("Marca", "Cant."):
                sh.text(x + w / 2, y + 1.6, v, fs, ha="center")
            else:
                sh.text(x + 1.0, y + 1.6, v, fs)
            x += w
        sh.line([(x0, y + row_h), (x0 + W, y + row_h)], "fino")
        y += row_h
    x = x0
    for h, w in cols[:-1]:
        x += w
        sh.line([(x, y_base), (x, y)], "fino")
    sh.rect(x0, y_base, x0 + W, y, "medio")
    sh.text(x0 + W / 2, y + 1.5, title, 3.0, ha="center", weight="bold")
    return y + 6


def draw_iso(sh, shapes: dict, box, view_name="iso", tol=0.3, scale=None, view=None):
    v = view or D.View.named(view_name)
    comp = compound(list(shapes.values()))
    g = D.hlr(comp, v, hidden=False, poly=True, mesh_tol=tol, defl=0.1)
    lo, hi = D.bbox2(g["vis"])
    x0, y0, x1, y1 = box
    s = scale or D.choose_scale(hi[0] - lo[0], hi[1] - lo[1], x1 - x0, y1 - y0, scales=(2, 1, 0.5, 0.2, 0.1, 0.05))
    pl = D.Place(s, (lo + hi) / 2, np.array([(x0 + x1) / 2, (y0 + y1) / 2]))
    sh.draw_view(g, pl, hidden=False)
    return v, pl, s


def section_assembly(sh, shapes: dict, point, normal, xdir, box, scale=None, label="SECCIÓN B-B", poly=True, nocut=()):
    """Corte del conjunto por un plano vertical: cada pieza cortada con su rayado; ejes, varillas y tornillos enteros."""
    v = D.View(normal, xdir)
    cut, polys = {}, {}
    for k, s in shapes.items():
        if k.split("#")[0] in SHAFTS or k in nocut:
            cut[k] = s
            continue
        c = D.cut_half(s, point, v.n)
        if c is None or c.IsNull():
            continue
        cut[k] = c
        polys[k] = D.section_faces(c, point, v.n, v)
    g = D.hlr(compound(list(cut.values())), v, hidden=False, poly=poly, mesh_tol=0.2, defl=0.1)
    lo, hi = D.bbox2(g["vis"])
    x0, y0, x1, y1 = box
    s = scale or D.choose_scale(hi[0] - lo[0], hi[1] - lo[1], x1 - x0, y1 - y0, scales=(2, 1, 0.5, 0.2, 0.1))
    pl = D.Place(s, (lo + hi) / 2, np.array([(x0 + x1) / 2, (y0 + y1) / 2]))
    for i, (k, ps) in enumerate(sorted(polys.items())):
        ang, sp = HATCH[i % len(HATCH)]
        sh.hatch(ps, pl, angle=ang, spacing=sp * max(0.6, min(1.0, s * 2)), fill="white")
    sh.draw_view(g, pl, hidden=False)
    sh.view_label((x0 + x1) / 2, y1 + 3, label, D.scale_txt(s))
    # punto interior de la mayor cara cortada de cada pieza (para globos de piezas internas)
    inner = {}
    for k, ps in polys.items():
        if ps:
            big = max(ps, key=lambda p: p.area)
            if big.area * s * s > 4.0:
                rp = big.representative_point()
                inner[k] = pl(np.array([rp.x, rp.y]))
    return v, pl, s, inner


def explode(shapes: dict, offsets: dict):
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.gp import gp_Trsf, gp_Vec
    out = {}
    for k, s in shapes.items():
        d = offsets.get(k)
        if d is None:
            out[k] = s
            continue
        t = gp_Trsf()
        t.SetTranslation(gp_Vec(*d))
        out[k] = BRepBuilderAPI_Transform(s, t, True).Shape()
    return out


def arc(sh, pl, c, r, a0, a1, kind="fino", n=80):
    t = np.radians(np.linspace(a0, a1, n))
    pts = np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)]
    sh.line(pl(pts), kind)


def ang_text(a):
    return D.fmt(a, 1) + "°"


def unit(a_deg):
    return np.array([math.cos(math.radians(a_deg)), math.sin(math.radians(a_deg))])
