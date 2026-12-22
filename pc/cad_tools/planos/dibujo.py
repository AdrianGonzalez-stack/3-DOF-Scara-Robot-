"""Motor de planos: vistas con líneas ocultas (OpenCASCADE HLR), cortes rayados, cotas, tablas, globos y cajetín.

Normas seguidas: UNE-EN ISO 5457 (formato A3 y marco), ISO 7200 (cajetín), ISO 128 (líneas y cortes),
ISO 129-1 (acotación), ISO 5456-2 (primer diedro, método E) y ISO 3098 (rotulación, aproximada con DejaVu Sans).
Unidades del dibujo: mm de papel; el modelo, en mm reales.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import shapely.geometry as sg  # noqa: E402
from matplotlib.patches import Circle, Polygon  # noqa: E402
from OCP.BRep import BRep_Tool  # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface  # noqa: E402
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace  # noqa: E402
from OCP.BRepGProp import BRepGProp, BRepGProp_Face  # noqa: E402
from OCP.BRepLib import BRepLib  # noqa: E402
from OCP.BRepMesh import BRepMesh_IncrementalMesh  # noqa: E402
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder  # noqa: E402
from OCP.BRepTools import BRepTools  # noqa: E402
from OCP.GCPnts import GCPnts_QuasiUniformDeflection  # noqa: E402
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Line, GeomAbs_Plane  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Pln, gp_Vec  # noqa: E402
from OCP.HLRAlgo import HLRAlgo_Projector  # noqa: E402
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape, HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape  # noqa: E402
from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE, TopAbs_REVERSED, TopAbs_WIRE  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402

PT = 72.0 / 25.4                     # puntos por mm
LW = {"grueso": 0.5 * PT, "fino": 0.25 * PT, "medio": 0.35 * PT, "marco": 0.7 * PT, "corte": 0.7 * PT}
FONT = "DejaVu Sans"
INK = "#000000"
GRAY = "#555555"
plt.rcParams["font.family"] = FONT
plt.rcParams["pdf.fonttype"] = 42

# Vistas: (dirección hacia el observador, eje horizontal del papel). Primer diedro.
VIEWS = {
    "alzado": ((0, -1, 0), (1, 0, 0)),
    "planta": ((0, 0, 1), (1, 0, 0)),
    "perfil_izq": ((-1, 0, 0), (0, -1, 0)),
    "perfil_der": ((1, 0, 0), (0, 1, 0)),
    "posterior": ((0, 1, 0), (-1, 0, 0)),
    "iso": ((1, -1, 1), (1, 1, 0)),
    "iso_izq": ((-1, -1, 1), (1, -1, 0)),
    "iso_post": ((1, 1, 1), (-1, 1, 0)),
}


def fmt(v, nd=1):
    """Número con coma decimal y sin ceros sobrantes (ISO: 12,5 · 40)."""
    s = f"{v:.{nd}f}".rstrip("0").rstrip(".")
    return s.replace(".", ",").replace("-0", "0") if s not in ("-0",) else "0"


# --------------------------------------------------------------------------------------------
# Proyección
# --------------------------------------------------------------------------------------------
@dataclass
class View:
    n: np.ndarray
    x: np.ndarray
    y: np.ndarray = field(init=False)

    def __post_init__(self):
        self.n = np.asarray(self.n, float) / np.linalg.norm(self.n)
        self.x = np.asarray(self.x, float) / np.linalg.norm(self.x)
        self.y = np.cross(self.n, self.x)

    @classmethod
    def named(cls, name):
        return cls(*VIEWS[name])

    def p2(self, p):
        p = np.asarray(p, float)
        return np.stack([p @ self.x, p @ self.y], axis=-1)

    def depth(self, p):
        return np.asarray(p, float) @ self.n

    def ax2(self):
        return gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*self.n), gp_Dir(*self.x))


def _edges_to_polylines(comp, defl):
    out = []
    if comp is None or comp.IsNull():
        return out
    ex = TopExp_Explorer(comp, TopAbs_EDGE)
    while ex.More():
        e = TopoDS.Edge_s(ex.Current())
        BRepLib.BuildCurves3d_s(e, 1e-4)
        try:
            c = BRepAdaptor_Curve(e)
            if c.GetType() == GeomAbs_Line:
                a, b = c.Value(c.FirstParameter()), c.Value(c.LastParameter())
                pts = [(a.X(), a.Y()), (b.X(), b.Y())]
            else:
                d = GCPnts_QuasiUniformDeflection(c, defl)
                pts = [(d.Value(i).X(), d.Value(i).Y()) for i in range(1, d.NbPoints() + 1)] if d.IsDone() else []
            if len(pts) >= 2:
                out.append(np.array(pts))
        except Exception:  # noqa: BLE001 (arista degenerada de HLR)
            pass
        ex.Next()
    return out


def hlr(shape, view: View, hidden=True, poly=False, defl=0.05, mesh_tol=0.15):
    """Aristas visibles y ocultas de `shape` vistas según `view` (coordenadas del papel antes de escalar)."""
    if poly:
        try:
            return _hlr(shape, view, hidden, True, defl, mesh_tol)
        except Exception:  # noqa: BLE001 (PolyAlgo falla con algunas mallas reutilizadas: se usa el exacto)
            pass
    return _hlr(shape, view, hidden, False, defl, mesh_tol)


def _hlr(shape, view: View, hidden, poly, defl, mesh_tol):
    proj = HLRAlgo_Projector(view.ax2())
    if poly:
        BRepMesh_IncrementalMesh(shape, mesh_tol, False, 0.35, True)
        algo = HLRBRep_PolyAlgo()
        algo.Load(shape)
        algo.Projector(proj)
        algo.Update()
        hs = HLRBRep_PolyHLRToShape()
        hs.Update(algo)
        vis = [hs.VCompound(), hs.OutLineVCompound()]
        hid = [hs.HCompound(), hs.OutLineHCompound()] if hidden else []
    else:
        algo = HLRBRep_Algo()
        algo.Add(shape)
        algo.Projector(proj)
        algo.Update()
        algo.Hide()
        hs = HLRBRep_HLRToShape(algo)
        vis = [hs.VCompound(), hs.OutLineVCompound()]
        hid = [hs.HCompound(), hs.OutLineHCompound()] if hidden else []
    res = {"vis": [], "hid": []}
    for c in vis:
        res["vis"] += _edges_to_polylines(c, defl)
    for c in hid:
        res["hid"] += _edges_to_polylines(c, defl)
    return res


def bbox2(polys):
    a = np.vstack(polys) if polys else np.zeros((1, 2))
    return a.min(0), a.max(0)


# --------------------------------------------------------------------------------------------
# Cortes
# --------------------------------------------------------------------------------------------
def _half_space_box(point, normal, size=4000.0):
    """Caja enorme al lado +normal del plano (lo que se quita: queda entre el observador y el plano)."""
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    u = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    o = np.asarray(point, float) - u * size / 2 - v * size / 2
    ax = gp_Ax2(gp_Pnt(*o), gp_Dir(*n), gp_Dir(*u))
    return BRepPrimAPI_MakeBox(ax, size, size, size).Shape()


def cut_half(shape, point, normal):
    c = BRepAlgoAPI_Cut(shape, _half_space_box(point, normal))
    c.Build()
    return c.Shape()


def section_faces(cut_shape, point, normal, view: View):
    """Caras del corte (en el plano) como polígonos shapely en coordenadas de la vista."""
    n = np.asarray(normal, float) / np.linalg.norm(normal)
    d0 = float(np.dot(point, n))
    polys = []
    ex = TopExp_Explorer(cut_shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Plane:
            pl = s.Plane()
            fn = np.array([pl.Axis().Direction().X(), pl.Axis().Direction().Y(), pl.Axis().Direction().Z()])
            lo = pl.Location()
            if abs(abs(fn @ n) - 1) < 1e-6 and abs(np.dot([lo.X(), lo.Y(), lo.Z()], n) - d0) < 1e-3:
                outer = BRepTools.OuterWire_s(f)
                rings_out, rings_in = None, []
                wx = TopExp_Explorer(f, TopAbs_WIRE)
                while wx.More():
                    w = TopoDS.Wire_s(wx.Current())
                    pts = _wire_points(w, view)
                    if len(pts) >= 3:
                        if w.IsSame(outer):
                            rings_out = pts
                        else:
                            rings_in.append(pts)
                    wx.Next()
                if rings_out is not None:
                    p = sg.Polygon(rings_out, [r for r in rings_in if len(r) >= 3]).buffer(0)
                    if not p.is_empty:
                        polys.append(p)
        ex.Next()
    return polys


def _wire_points(w, view):
    pts = []
    ex = TopExp_Explorer(w, TopAbs_EDGE)
    edges = []
    while ex.More():
        e = TopoDS.Edge_s(ex.Current())
        c = BRepAdaptor_Curve(e)
        if c.GetType() == GeomAbs_Line:
            ps = [c.Value(c.FirstParameter()), c.Value(c.LastParameter())]
        else:
            d = GCPnts_QuasiUniformDeflection(c, 0.03)
            ps = [d.Value(i) for i in range(1, d.NbPoints() + 1)] if d.IsDone() else []
        q = np.array([[p.X(), p.Y(), p.Z()] for p in ps])
        if len(q):
            edges.append(view.p2(q))
        ex.Next()
    # encadenar aristas en un anillo
    if not edges:
        return []
    ring = list(edges.pop(0))
    while edges:
        end = np.array(ring[-1])
        best, bi, rev = 1e9, 0, False
        for i, e in enumerate(edges):
            d0, d1 = np.linalg.norm(e[0] - end), np.linalg.norm(e[-1] - end)
            if d0 < best:
                best, bi, rev = d0, i, False
            if d1 < best:
                best, bi, rev = d1, i, True
        e = edges.pop(bi)
        ring += list(e[::-1] if rev else e)[1:]
    return [tuple(p) for p in ring]


# --------------------------------------------------------------------------------------------
# Rasgos para acotar: cilindros (taladros, alojamientos, salientes) y planos horizontales
# --------------------------------------------------------------------------------------------
def _face_normal(f, u, v):
    g = BRepGProp_Face(f)
    p, n = gp_Pnt(), gp_Vec()
    g.Normal(u, v, p, n)
    return np.array([p.X(), p.Y(), p.Z()]), np.array([n.X(), n.Y(), n.Z()])


def cylinders(shape, min_span=300.0):
    groups = {}
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Cylinder:
            cy = s.Cylinder()
            a = cy.Axis()
            d = np.array([a.Direction().X(), a.Direction().Y(), a.Direction().Z()])
            k = np.argmax(np.abs(d))
            if d[k] < 0:
                d = -d
            o = np.array([a.Location().X(), a.Location().Y(), a.Location().Z()])
            o = o - d * (o @ d)                           # punto del eje más cercano al origen
            r = cy.Radius()
            u0, u1, v0, v1 = s.FirstUParameter(), s.LastUParameter(), s.FirstVParameter(), s.LastVParameter()
            p, nrm = _face_normal(f, (u0 + u1) / 2, (v0 + v1) / 2)
            radial = (p - o) - d * ((p - o) @ d)
            concave = float(nrm @ radial) < 0
            # extensión a lo largo del eje con los vértices de la cara
            ts = []
            vx = TopExp_Explorer(f, TopAbs_EDGE)
            while vx.More():
                c = BRepAdaptor_Curve(TopoDS.Edge_s(vx.Current()))
                for t in (c.FirstParameter(), c.LastParameter()):
                    q = c.Value(t)
                    ts.append(np.array([q.X(), q.Y(), q.Z()]) @ d)
                vx.Next()
            key = (tuple(np.round(d, 3)), tuple(np.round(o, 2)), round(r, 3), concave)
            g = groups.setdefault(key, {"dir": d, "o": o, "r": r, "concave": concave, "span": 0.0, "t": [1e9, -1e9]})
            g["span"] += math.degrees(abs(u1 - u0))
            if ts:
                g["t"] = [min(g["t"][0], min(ts)), max(g["t"][1], max(ts))]
        ex.Next()
    return [g for g in groups.values() if g["span"] >= min_span - 1e-6 and g["t"][1] > g["t"][0]]


def _rod(o, d, t0, t1, r):
    p = o + d * t0
    ax = gp_Ax2(gp_Pnt(*p), gp_Dir(*d))
    return BRepPrimAPI_MakeCylinder(ax, r, t1 - t0).Shape()


def _vol(a, b):
    c = BRepAlgoAPI_Common(a, b)
    c.Build()
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(c.Shape(), g)
    return g.Mass()


def holes(shape, min_r=0.6, max_r=30.0):
    """Taladros (cilindros cóncavos completos) agrupados por eje: diámetros escalonados, pasante o ciego, profundidad."""
    cyl = [c for c in cylinders(shape) if c["concave"] and min_r <= c["r"] <= max_r]
    axes = {}
    for c in cyl:
        key = (tuple(np.round(c["dir"], 3)), tuple(np.round(c["o"], 1)))
        axes.setdefault(key, []).append(c)
    clusters = []
    for cs in axes.values():                       # en un mismo eje, taladros distintos si los separan más de 5 mm
        cs = sorted(cs, key=lambda c: c["t"][0])
        cur, end = [cs[0]], cs[0]["t"][1]
        for c in cs[1:]:
            if c["t"][0] <= end + 5.0:
                cur.append(c)
                end = max(end, c["t"][1])
            else:
                clusters.append(cur)
                cur, end = [c], c["t"][1]
        clusters.append(cur)
    out = []
    for cs in clusters:
        d, o = cs[0]["dir"], cs[0]["o"]
        t0, t1 = min(c["t"][0] for c in cs), max(c["t"][1] for c in cs)
        rmin = min(c["r"] for c in cs)
        thin = rmin * 0.4
        open0 = _vol(shape, _rod(o, d, t0 - 3.0, t0 - 0.05, thin)) < 1e-6      # sale a aire (o a otro hueco) por cada extremo
        open1 = _vol(shape, _rod(o, d, t1 + 0.05, t1 + 3.0, thin)) < 1e-6
        through = open0 and open1 and _vol(shape, _rod(o, d, t0 + 0.05, t1 - 0.05, thin)) < 1e-6
        steps = sorted(({"r": c["r"], "t": c["t"]} for c in cs), key=lambda s: -s["r"])
        out.append({"dir": d, "o": o, "t": [t0, t1], "steps": steps, "pasante": bool(through), "abierto": [bool(open0), bool(open1)]})
    return out


def hole_text(h):
    """Designación de un taladro: Ø3,4 pasante · Ø4 prof. 8 · ⌴Ø6,5 prof. 3 (rebaje)."""
    st = sorted(h["steps"], key=lambda s: s["r"])
    main = st[0]
    if len(st) > 2:
        return "escalonado " + " / ".join(f"Ø{fmt(2 * s['r'], 2)}" for s in st) + " (ver sección)"
    txt = f"Ø{fmt(2 * main['r'], 2)} " + ("pas." if h["pasante"] else f"prof. {fmt(main['t'][1] - main['t'][0], 1)}")
    for s in st[1:]:
        L = s["t"][1] - s["t"][0]
        # un escalón casi sin altura es el borde de un avellanado cónico
        txt += f" + avell. Ø{fmt(2 * s['r'], 2)}" if L < 0.3 else f" + reb. Ø{fmt(2 * s['r'], 2)} × {fmt(L, 1)}"
    return txt


def z_levels(shape, axis=(0, 0, 1), min_area=4.0, tol=0.02):
    """Niveles de las caras planas perpendiculares a `axis` (con su área total)."""
    a = np.asarray(axis, float)
    lv = {}
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        s = BRepAdaptor_Surface(f)
        if s.GetType() == GeomAbs_Plane:
            pl = s.Plane()
            n = np.array([pl.Axis().Direction().X(), pl.Axis().Direction().Y(), pl.Axis().Direction().Z()])
            if abs(abs(n @ a) - 1) < 1e-6:
                g = GProp_GProps()
                BRepGProp.SurfaceProperties_s(f, g)
                c = g.CentreOfMass()
                z = round(np.array([c.X(), c.Y(), c.Z()]) @ a / tol) * tol
                lv[z] = lv.get(z, 0.0) + g.Mass()
        ex.Next()
    return sorted((z, ar) for z, ar in lv.items() if ar >= min_area)


# --------------------------------------------------------------------------------------------
# Hoja
# --------------------------------------------------------------------------------------------
@dataclass
class Place:
    """Transformación modelo (vista 2D) -> papel."""
    s: float
    m0: np.ndarray
    a0: np.ndarray

    def __call__(self, p):
        return self.a0 + self.s * (np.asarray(p, float) - self.m0)


class Sheet:
    W, H = 420.0, 297.0
    FX0, FY0, FX1, FY1 = 20.0, 10.0, 410.0, 287.0
    TB = (230.0, 10.0, 410.0, 66.0)          # cajetín (ISO 7200, 180 mm de ancho)

    def __init__(self, meta: dict):
        self.meta = meta
        self.fig = plt.figure(figsize=(self.W / 25.4, self.H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.W)
        self.ax.set_ylim(0, self.H)
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        self._frame()
        self._title_block(meta)

    # ---- primitivas
    def line(self, pts, kind="vis", color=INK, z=3):
        pts = np.asarray(pts, float)
        if kind == "vis":
            self.ax.plot(pts[:, 0], pts[:, 1], color=color, lw=LW["grueso"], solid_capstyle="round", zorder=z)
        elif kind == "hid":
            self.ax.plot(pts[:, 0], pts[:, 1], color=color, lw=LW["fino"], ls=(0, (12, 3)), zorder=z - 1)
        elif kind == "eje":
            self.ax.plot(pts[:, 0], pts[:, 1], color=color, lw=LW["fino"], ls=(0, (24, 3, 0.5, 3)), zorder=z - 1)
        elif kind == "fino":
            self.ax.plot(pts[:, 0], pts[:, 1], color=color, lw=LW["fino"], zorder=z)
        elif kind == "medio":
            self.ax.plot(pts[:, 0], pts[:, 1], color=color, lw=LW["medio"], zorder=z)
        elif kind == "marco":
            self.ax.plot(pts[:, 0], pts[:, 1], color=color, lw=LW["marco"], zorder=z)

    @staticmethod
    def fit(s, size, width):
        """Altura de texto que cabe en `width` mm (estimación para DejaVu Sans)."""
        while size > 1.6 and 0.72 * size * len(s) > width:
            size -= 0.1
        return size

    def text(self, x, y, s, size=3.5, ha="left", va="baseline", rot=0, weight="normal", color=INK, z=6, bg=False):
        t = self.ax.text(x, y, s, fontsize=size * PT * 1.25,             # size = altura de mayúscula (ISO 3098)
                         ha=ha, va=va, rotation=rot, fontweight=weight, color=color, zorder=z, rotation_mode="anchor")
        if bg:
            t.set_bbox(dict(facecolor="white", edgecolor="none", pad=0.4))
        return t

    def rect(self, x0, y0, x1, y1, kind="fino"):
        self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], kind)

    # ---- marco y cajetín
    def _frame(self):
        self.rect(self.FX0, self.FY0, self.FX1, self.FY1, "marco")
        cx, cy = (self.FX0 + self.FX1) / 2, (self.FY0 + self.FY1) / 2
        for p in ([(cx, 0), (cx, self.FY0 + 5)], [(cx, self.H), (cx, self.FY1 - 5)], [(5, cy), (self.FX0 + 5, cy)], [(self.W - 0, cy), (self.FX1 - 5, cy)]):
            self.line(p, "marco")
        # zonas de referencia: 8 columnas (1-8) y 6 filas (A-F)
        nc, nr = 8, 6
        for i in range(nc + 1):
            x = self.FX0 + (self.FX1 - self.FX0) * i / nc
            self.line([(x, self.FY0), (x, self.FY0 - 4)], "fino")
            self.line([(x, self.FY1), (x, self.FY1 + 4)], "fino")
            if i < nc:
                xm = x + (self.FX1 - self.FX0) / nc / 2
                self.text(xm, self.FY1 + 1.2, str(i + 1), 2.5, ha="center")
                self.text(xm, self.FY0 - 3.3, str(i + 1), 2.5, ha="center")
        for j in range(nr + 1):
            y = self.FY0 + (self.FY1 - self.FY0) * j / nr
            self.line([(self.FX1, y), (self.FX1 + 4, y)], "fino")
            self.line([(self.FX0, y), (self.FX0 - 4, y)], "fino")
            if j < nr:
                ym = y + (self.FY1 - self.FY0) / nr / 2
                self.text(self.FX1 + 2, ym, "ABCDEF"[nr - 1 - j], 2.5, ha="center", va="center")
                self.text(self.FX0 - 2, ym, "ABCDEF"[nr - 1 - j], 2.5, ha="center", va="center")
        self.line([(self.FX1 + 4, self.FY0), (self.FX1 + 4, self.FY1)], "fino")
        self.line([(self.FX0 - 4, self.FY0), (self.FX0 - 4, self.FY1)], "fino")
        self.line([(self.FX0 - 4, self.FY0 - 4), (self.FX1 + 4, self.FY0 - 4)], "fino")
        self.line([(self.FX0 - 4, self.FY1 + 4), (self.FX1 + 4, self.FY1 + 4)], "fino")

    def _title_block(self, m):
        x0, y0, x1, y1 = self.TB
        self.rect(x0, y0, x1, y1, "marco")
        rows = [y0, y0 + 13, y0 + 31, y0 + 39, y0 + 47, y1]
        for y in rows[1:-1]:
            self.line([(x0, y), (x1, y)], "medio")
        # fila 0: número de plano | hoja | formato
        self.line([(x0 + 112, y0), (x0 + 112, rows[1])], "medio")
        self.line([(x0 + 150, y0), (x0 + 150, rows[1])], "medio")
        self.text(x0 + 1.5, y0 + 10, "Nº de plano", 1.8, color=GRAY)
        self.text(x0 + 56, y0 + 3, m.get("numero", ""), 5.0, ha="center", weight="bold")
        self.text(x0 + 113.5, y0 + 10, "Hoja", 1.8, color=GRAY)
        self.text(x0 + 131, y0 + 3, m.get("hoja", ""), 3.5, ha="center")
        self.text(x0 + 151.5, y0 + 10, "Formato", 1.8, color=GRAY)
        self.text(x0 + 165, y0 + 3, "A3", 3.5, ha="center")
        # fila 1: título
        self.text(x0 + 1.5, rows[2] - 3, "Título", 1.8, color=GRAY)
        tit = m.get("titulo", "")
        self.text(x0 + 90, rows[1] + 8.5, tit, self.fit(tit, 5.0, 172), ha="center", weight="bold")
        self.text(x0 + 90, rows[1] + 2.2, m.get("subtitulo", "Robot SCARA R-P-R"), 2.5, ha="center")
        # fila 2: material | volumen | escala | proyección
        cols = [x0, x0 + 62, x0 + 104, x0 + 138, x1]
        for xc in cols[1:-1]:
            self.line([(xc, rows[2]), (xc, rows[3])], "medio")
        for (xa, lab, val) in ((cols[0], "Material", m.get("material", "")), (cols[1], "Volumen / masa", m.get("masa", "")),
                               (cols[2], "Escala", m.get("escala", ""))):
            self.text(xa + 1.5, rows[3] - 2.5, lab, 1.8, color=GRAY)
            t = self.text(xa + 1.5, rows[2] + 1.6, val, self.fit(val, 2.8, cols[cols.index(xa) + 1] - xa - 3))
            if lab == "Escala":
                self._scale_text = t
        self._projection_symbol(cols[3] + 8, rows[2] + 4.2)
        self.text(cols[3] + 26, rows[2] + 2.5, "ISO-E", 2.0, color=GRAY)
        # fila 3: autor | fecha | tolerancias
        c3 = [x0, x0 + 98, x0 + 124, x1]                 # autor ancho: caben los cuatro nombres
        for xc in c3[1:-1]:
            self.line([(xc, rows[3]), (xc, rows[4])], "medio")
        for (xa, lab, val) in ((c3[0], "Autor", m.get("autor", "")), (c3[1], "Fecha", m.get("fecha", "")),
                               (c3[2], "Tolerancia general / unidades", m.get("tolerancia", "±0,3 (FDM) · mm"))):
            self.text(xa + 1.5, rows[4] - 2.5, lab, 1.8, color=GRAY)
            self.text(xa + 1.5, rows[3] + 1.6, val, self.fit(val, 2.8, c3[c3.index(xa) + 1] - xa - 3))
        # fila 4: entidad
        self.text(x0 + 1.5, y1 - 3.5, "Universidad Carlos III de Madrid · Arquitecturas de Control de Robots", 2.8, weight="bold")
        self.text(x0 + 1.5, rows[4] + 2.0, m.get("proyecto", "Anexo de planos · diseño final"), 2.5)

    def set_scale(self, txt):
        """Escala del cajetín cuando solo se conoce después de dibujar la vista principal."""
        self._scale_text.set_text(txt)

    def _projection_symbol(self, x, y):
        # primer diedro: tronco de cono (trapecio, extremo grande a la izquierda) y, a su derecha, las circunferencias
        h1, h2, L = 3.2, 1.8, 6.0
        self.line([(x - L, y - h1), (x - L, y + h1), (x, y + h2), (x, y - h2), (x - L, y - h1)], "medio")
        self.line([(x - L - 1, y), (x + 1, y)], "eje")
        cx = x + 6.5
        for r in (h1, h2):
            self.ax.add_patch(Circle((cx, y), r, fill=False, lw=LW["medio"], color=INK))
        self.line([(cx - h1 - 1, y), (cx + h1 + 1, y)], "eje")
        self.line([(cx, y - h1 - 1), (cx, y + h1 + 1)], "eje")

    # ---- vistas
    def draw_view(self, geo, pl: Place, hidden=True, color=INK):
        for p in geo["vis"]:
            self.line(pl(p), "vis", color)
        if hidden:
            for p in geo.get("hid", []):
                self.line(pl(p), "hid", color)

    def view_label(self, x, y, s, scale=None):
        self.text(x, y, s, 3.5, ha="center", weight="bold")
        if scale:
            self.text(x, y - 4.2, f"Escala {scale}", 2.5, ha="center")

    def hatch(self, polys, pl: Place, angle=45.0, spacing=2.5, color=INK, fill=None):
        for P in polys:
            Q = sg.Polygon(pl(np.array(P.exterior.coords)), [pl(np.array(i.coords)) for i in P.interiors]).buffer(0)
            if Q.is_empty:
                continue
            if fill:
                for g in getattr(Q, "geoms", [Q]):
                    self.ax.add_patch(Polygon(np.array(g.exterior.coords), closed=True, facecolor=fill, edgecolor="none", zorder=1))
            minx, miny, maxx, maxy = Q.bounds
            c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
            nrm = np.array([-s, c])
            corners = np.array([(minx, miny), (minx, maxy), (maxx, miny), (maxx, maxy)])
            proj = corners @ nrm
            L = np.hypot(maxx - minx, maxy - miny) + 2
            ctr = np.array([(minx + maxx) / 2, (miny + maxy) / 2])
            for t in np.arange(math.floor(proj.min() / spacing) * spacing, proj.max() + spacing, spacing):
                p0 = ctr + nrm * (t - ctr @ nrm)
                seg = sg.LineString([p0 - np.array([c, s]) * L, p0 + np.array([c, s]) * L]).intersection(Q)
                for g in getattr(seg, "geoms", [seg]):
                    if g.geom_type == "LineString" and g.length > 0.05:
                        self.line(np.array(g.coords), "fino", color, z=2)

    def cutting_plane(self, p0, p1, letter, arrow_dir):
        """Traza de corte (ISO 128-40): línea fina de trazo y punto, extremos gruesos, flechas y letras."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        self.line([p0, p1], "eje")
        u = (p1 - p0) / np.linalg.norm(p1 - p0)
        a = np.asarray(arrow_dir, float) / np.linalg.norm(arrow_dir)
        for p, sgn in ((p0, 1), (p1, -1)):
            self.line([p, p + u * 6 * sgn], "marco")
            tip = p + u * 3 * sgn + a * 7
            self.arrow(p + u * 3 * sgn, tip)
            self.text(*(tip + a * 1.5 + u * 1.2 * sgn), letter, 5.0, ha="center", va="center", weight="bold")

    def arrow(self, base, tip, size=3.0, z=5):
        base, tip = np.asarray(base, float), np.asarray(tip, float)
        d = (tip - base) / max(np.linalg.norm(tip - base), 1e-9)
        n = np.array([-d[1], d[0]])
        w = size * math.tan(math.radians(9))
        self.line([base, tip - d * size * 0.5], "fino")
        self.ax.add_patch(Polygon([tip, tip - d * size + n * w, tip - d * size - n * w], closed=True, color=INK, lw=0, zorder=z))

    def arrowhead(self, tip, d, size=2.5, z=5):
        d = np.asarray(d, float) / np.linalg.norm(d)
        n = np.array([-d[1], d[0]])
        w = size * math.tan(math.radians(9))
        tip = np.asarray(tip, float)
        self.ax.add_patch(Polygon([tip, tip - d * size + n * w, tip - d * size - n * w], closed=True, color=INK, lw=0, zorder=z))

    # ---- cotas (ISO 129-1)
    def dim(self, a, b, off, value, orient="h", txt=None, size=3.0):
        """Cota lineal entre los puntos de papel a y b; `off`: posición de la línea de cota (y si 'h', x si 'v')."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        if orient == "h":
            A, B = np.array([a[0], off]), np.array([b[0], off])
            for p, q in ((a, A), (b, B)):
                sgn = 1 if q[1] > p[1] else -1
                self.line([(p[0], p[1] + sgn * 1.0), (q[0], q[1] + sgn * 2.0)], "fino")
        else:
            A, B = np.array([off, a[1]]), np.array([off, b[1]])
            for p, q in ((a, A), (b, B)):
                sgn = 1 if q[0] > p[0] else -1
                self.line([(p[0] + sgn * 1.0, p[1]), (q[0] + sgn * 2.0, q[1])], "fino")
        L = np.linalg.norm(B - A)
        u = (B - A) / max(L, 1e-9)
        s = txt or fmt(value, 1)
        tw = 0.72 * size * len(s) + 1.5
        self.line([A, B], "fino")
        if L > 2 * 2.5 + 1.0:
            self.arrowhead(A, -u)
            self.arrowhead(B, u)
        else:                                            # flechas por fuera
            self.line([A - u * 5, A], "fino")
            self.line([B, B + u * 5], "fino")
            self.arrowhead(A, u)
            self.arrowhead(B, -u)
        mid = (A + B) / 2
        if L < tw + 2:                                   # texto fuera, a continuación
            mid = B + u * (tw / 2 + 3)
            self.line([B, B + u * (tw + 3)], "fino")
        if orient == "h":
            self.text(mid[0], mid[1] + 0.8, s, size, ha="center", va="bottom", bg=False)
        else:
            self.text(mid[0] - 0.8, mid[1], s, size, ha="center", va="bottom", rot=90)

    def dim_aligned(self, a, b, off, value, txt=None, size=3.0):
        """Cota alineada con a–b, desplazada `off` mm hacia la izquierda de a→b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        u = (b - a) / np.linalg.norm(b - a)
        n = np.array([-u[1], u[0]])
        A, B = a + n * off, b + n * off
        sg_ = 1 if off > 0 else -1
        for p, q in ((a, A), (b, B)):
            self.line([p + n * sg_ * 1.0, q + n * sg_ * 2.0], "fino")
        self.line([A, B], "fino")
        self.arrowhead(A, -u)
        self.arrowhead(B, u)
        s = txt or fmt(value, 2)
        ang = math.degrees(math.atan2(u[1], u[0]))
        if ang > 90 or ang < -90:
            ang -= 180 if ang > 90 else -180
        up = np.array([-math.sin(math.radians(ang)), math.cos(math.radians(ang))])
        if up @ n * sg_ < 0:                       # el texto, por el lado de fuera de la línea de cota
            mid = (A + B) / 2 - up * (0.8 + size * 1.1)
        else:
            mid = (A + B) / 2 + up * 0.8
        self.text(mid[0], mid[1], s, size, ha="center", va="bottom", rot=ang)

    def dim_diam(self, c, r, angle_deg, value, txt=None, size=3.0, outside=8.0):
        """Cota de diámetro con línea de referencia (para circunferencias en una vista)."""
        c = np.asarray(c, float)
        d = np.array([math.cos(math.radians(angle_deg)), math.sin(math.radians(angle_deg))])
        p_far = c - d * r
        p_near = c + d * r
        knee = c + d * (r + outside)
        s = txt or f"Ø{fmt(value, 1)}"
        self.line([p_far, knee], "fino")
        self.arrowhead(p_near, d)
        self.arrowhead(p_far, -d)
        tw = 0.72 * size * len(s) + 1
        sgn = 1 if d[0] >= 0 else -1
        end = knee + np.array([sgn * tw, 0])
        self.line([knee, end], "fino")
        self.text((knee[0] + end[0]) / 2, knee[1] + 0.8, s, size, ha="center", va="bottom")

    def leader(self, target, at, s, size=3.0, dot=False):
        target, at = np.asarray(target, float), np.asarray(at, float)
        tw = 0.72 * size * len(s) + 1
        sgn = 1 if at[0] >= target[0] else -1
        self.line([target, at], "fino")
        self.line([at, at + np.array([sgn * tw, 0])], "fino")
        if dot:
            self.ax.add_patch(Circle(target, 0.6, color=INK, zorder=5))
        else:
            self.arrowhead(target, target - at)
        self.text(at[0] + sgn * tw / 2, at[1] + 0.8, s, size, ha="center", va="bottom")

    def center_mark(self, c, r, ext=2.0):
        c = np.asarray(c, float)
        L = r + ext
        self.line([c - (L, 0), c + (L, 0)], "eje")
        self.line([c - (0, L), c + (0, L)], "eje")

    def balloon(self, target, at, label, r=4.0):
        target, at = np.asarray(target, float), np.asarray(at, float)
        d = target - at
        Ln = np.linalg.norm(d)
        if Ln > r:
            self.line([at + d / Ln * r, target], "fino")
        self.ax.add_patch(Circle(target, 0.7, color=INK, zorder=6))
        self.ax.add_patch(Circle(at, r, facecolor="white", edgecolor=INK, lw=LW["medio"], zorder=7))
        self.text(at[0], at[1], str(label), 3.5 if len(str(label)) < 3 else 3.0, ha="center", va="center_baseline", z=8)

    # ---- tablas
    @staticmethod
    def wrap_text(v, size, width):
        """Parte `v` en líneas que quepan en `width` (mm) con el cuerpo `size`; corta por espacios."""
        out, cur = [], ""
        for w in str(v).split():
            if cur and 0.72 * size * len(cur + " " + w) > width:
                out.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        out.append(cur)
        return out

    def table(self, x0, ytop, cols, rows, title=None, row_h=5.0, head_h=6.0, size=2.5, head_size=2.5, wrap=False):
        """cols: [(cabecera, ancho, alineación)]; devuelve la y inferior.
        wrap=True: el texto que no cabe pasa a varias líneas (la fila crece) en vez de encogerse y cortarse con «…»."""
        W = sum(c[1] for c in cols)
        lh = size * 1.3
        cells = []                                   # por fila: [(líneas, cuerpo)] y alto de la fila
        for r in rows:
            row = []
            for (h, w, al), v in zip(cols, r):
                v = str(v)
                if wrap and al == "l" and 0.72 * size * len(v) > w - 1.5:     # solo las columnas de texto
                    row.append((self.wrap_text(v, size, w - 1.5), size))
                    continue
                fs = size
                while 0.72 * fs * len(v) > w - 1.5 and fs > 1.6:
                    fs -= 0.1
                while 0.72 * fs * len(v) > w - 1.5 and len(v) > 4:
                    v = v[:-2] + "…"
                row.append(([v], fs))
            cells.append((row, row_h + lh * (max(len(ls) for ls, _ in row) - 1)))
        H = sum(h for _, h in cells)
        y = ytop
        if title:
            self.rect(x0, y - head_h, x0 + W, y, "medio")
            self.text(x0 + W / 2, y - head_h + 1.8, title, self.fit(title, 3.0, W - 2), ha="center", weight="bold")
            y -= head_h
        self.rect(x0, y - head_h, x0 + W, y, "medio")
        x = x0
        for h, w, al in cols:
            self.text(x + w / 2, y - head_h + 1.8, h, head_size, ha="center", weight="bold")
            x += w
            self.line([(x, y), (x, y - head_h - H)], "fino")
        self.line([(x0, y), (x0, y - head_h - H)], "medio")
        self.line([(x0 + W, y), (x0 + W, y - head_h - H)], "medio")
        y -= head_h
        for row, rh in cells:
            x = x0
            for (h, w, al), (lines, fs) in zip(cols, row):
                for k, v in enumerate(lines):
                    yy = y - row_h + 1.5 - lh * k
                    if al == "c":
                        self.text(x + w / 2, yy, v, fs, ha="center")
                    elif al == "r":
                        self.text(x + w - 1.0, yy, v, fs, ha="right")
                    else:
                        self.text(x + 1.0, yy, v, fs)
                x += w
            y -= rh
            self.line([(x0, y), (x0 + W, y)], "fino")
        self.line([(x0, y), (x0 + W, y)], "medio")
        return y

    def notes(self, x0, ytop, lines, size=2.5, width=100, title="Notas"):
        self.text(x0, ytop - 3, title, 3.0, weight="bold")
        y = ytop - 3 - 4.5
        for i, ln in enumerate(lines, 1):
            words, cur, first = ln.split(), "", True
            out = []
            for w in words:
                if 0.7 * size * len(cur + " " + w) > width - 6:
                    out.append(cur)
                    cur = w
                else:
                    cur = (cur + " " + w).strip()
            out.append(cur)
            for j, s in enumerate(out):
                self.text(x0 + (0 if j == 0 else 4), y, (f"{i}. " if j == 0 else "") + s, size)
                y -= size * 1.55
            y -= 0.6
        return y

    last_scale = ""                                  # escala del cajetín de la última hoja guardada

    def save(self, pdf=None, png=None, dpi=110):
        Sheet.last_scale = self._scale_text.get_text()
        if pdf is not None:
            pdf.savefig(self.fig)
        if png is not None:
            self.fig.savefig(png, dpi=dpi)
        plt.close(self.fig)


def choose_scale(need_w, need_h, avail_w, avail_h, scales=(5, 2, 1, 0.5, 0.2, 0.1, 0.05)):
    for s in scales:
        if need_w * s <= avail_w and need_h * s <= avail_h:
            return s
    return scales[-1]


def scale_txt(s):
    if s >= 1:
        return f"{int(round(s))}:1"
    return f"1:{fmt(1 / s, 1)}"
