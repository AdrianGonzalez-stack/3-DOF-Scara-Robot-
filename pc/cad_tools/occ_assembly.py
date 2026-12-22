"""Lectura del ensamblaje STEP con OpenCASCADE (OCP, instalado con cadquery).

Devuelve cada instancia hoja con su nombre, su ruta en el árbol y su forma ya
colocada en coordenadas del ensamblaje (mm). Si OCP no está disponible, las
herramientas recurren al parser de texto (step_parser.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

try:
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepBndLib import BRepBndLib
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.Bnd import Bnd_Box
    from OCP.GeomAbs import GeomAbs_Cylinder
    from OCP.gp import gp_Trsf, gp_Vec
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Label, TDF_LabelSequence
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopAbs import TopAbs_FACE, TopAbs_VERTEX
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS, TopoDS_Compound, TopoDS_Shape
    from OCP.BRep import BRep_Builder
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool
    HAVE_OCC = True
except ImportError:  # pragma: no cover - depende del entorno
    HAVE_OCC = False


@dataclass
class OccPart:
    path: str          # "As_Base_1.0/antebrazo#1"
    name: str          # nombre del producto
    shape: "TopoDS_Shape"  # forma colocada en coordenadas del ensamblaje


def _label_name(label) -> str:
    attr = TDataStd_Name()
    if label.FindAttribute(TDataStd_Name.GetID_s(), attr):
        return attr.Get().ToExtString().strip()
    return "?"


def load_parts(step_path: str | Path) -> list[OccPart]:
    """Lee el STEP con XCAF y devuelve las instancias hoja ya colocadas."""
    if not HAVE_OCC:
        raise RuntimeError("OCP/OpenCASCADE no disponible (instala cadquery)")
    doc = TDocStd_Document(TCollection_ExtendedString("doc"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    if reader.ReadFile(str(step_path)) != IFSelect_RetDone:
        raise RuntimeError(f"No se pudo leer {step_path}")
    reader.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots = TDF_LabelSequence()
    st.GetFreeShapes(roots)
    out: list[OccPart] = []

    def walk(label, loc: TopLoc_Location, path: str):
        if XCAFDoc_ShapeTool.IsAssembly_s(label):
            comps = TDF_LabelSequence()
            XCAFDoc_ShapeTool.GetComponents_s(label, comps)
            counts: dict[str, int] = {}
            for i in range(1, comps.Length() + 1):
                comp = comps.Value(i)
                ref = TDF_Label()
                XCAFDoc_ShapeTool.GetReferredShape_s(comp, ref)
                name = _label_name(ref)
                counts[name] = counts.get(name, 0) + 1
                cloc = XCAFDoc_ShapeTool.GetLocation_s(comp)
                walk(ref, loc.Multiplied(cloc), f"{path}/{name}#{counts[name]}")
        else:
            shape = XCAFDoc_ShapeTool.GetShape_s(label)
            if shape.IsNull():
                return
            out.append(OccPart(path=path, name=_label_name(label), shape=shape.Located(loc)))

    for i in range(1, roots.Length() + 1):
        lab = roots.Value(i)
        walk(lab, TopLoc_Location(), _label_name(lab))
    return out


def compound(shapes) -> "TopoDS_Compound":
    comp = TopoDS_Compound()
    b = BRep_Builder()
    b.MakeCompound(comp)
    for s in shapes:
        b.Add(comp, s)
    return comp


def translated(shape, dx=0.0, dy=0.0, dz=0.0):
    t = gp_Trsf()
    t.SetTranslation(gp_Vec(dx, dy, dz))
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


def rotated_z(shape, angle_rad: float, cx: float = 0.0, cy: float = 0.0):
    from OCP.gp import gp_Ax1, gp_Pnt, gp_Dir
    t = gp_Trsf()
    t.SetRotation(gp_Ax1(gp_Pnt(cx, cy, 0), gp_Dir(0, 0, 1)), angle_rad)
    return BRepBuilderAPI_Transform(shape, t, True).Shape()


def min_distance(a, b) -> tuple[float, tuple, tuple]:
    """Distancia mínima entre dos formas (BRepExtrema_DistShapeShape) y los puntos de contacto."""
    d = BRepExtrema_DistShapeShape(a, b)
    d.Perform()
    if not d.IsDone():
        raise RuntimeError("BRepExtrema no convergió")
    p1, p2 = d.PointOnShape1(1), d.PointOnShape2(1)
    return d.Value(), (p1.X(), p1.Y(), p1.Z()), (p2.X(), p2.Y(), p2.Z())


def bbox(shape) -> tuple[float, float, float, float, float, float]:
    box = Bnd_Box()
    box.SetGap(0.0)
    BRepBndLib.AddOptimal_s(shape, box, True, False)
    return box.Get()


def vertices(shape) -> list[tuple[float, float, float]]:
    out = []
    exp = TopExp_Explorer(shape, TopAbs_VERTEX)
    while exp.More():
        p = BRep_Tool.Pnt_s(TopoDS.Vertex_s(exp.Current()))
        out.append((p.X(), p.Y(), p.Z()))
        exp.Next()
    return out


def mesh_arrays(shape, deflection: float = 0.3):
    """Teselado de la forma: (nodos Nx3, triángulos Mx3) en coordenadas del ensamblaje."""
    import numpy as np
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_REVERSED
    BRepMesh_IncrementalMesh(shape, deflection, False, 0.3, True)
    nodes, tris = [], []
    base = 0
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is not None:
            tr = loc.Transformation()
            n = tri.NbNodes()
            for k in range(1, n + 1):
                p = tri.Node(k).Transformed(tr)
                nodes.append((p.X(), p.Y(), p.Z()))
            rev = face.Orientation() == TopAbs_REVERSED
            for k in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(k).Get()
                tris.append((base + a - 1, base + c - 1, base + b - 1) if rev else (base + a - 1, base + b - 1, base + c - 1))
            base += n
        exp.Next()
    return np.array(nodes, dtype=float).reshape(-1, 3), np.array(tris, dtype=np.int64).reshape(-1, 3)


def sample_surface(nodes, tris, spacing: float = 0.7, seed: int = 0):
    """Muestreo uniforme aproximado de la superficie (un punto cada ~spacing^2 mm^2) + nodos."""
    import numpy as np
    if len(tris) == 0:
        return nodes
    rng = np.random.default_rng(seed)
    a, b, c = nodes[tris[:, 0]], nodes[tris[:, 1]], nodes[tris[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    counts = np.ceil(area / (spacing * spacing)).astype(int)
    idx = np.repeat(np.arange(len(tris)), counts)
    r1, r2 = rng.random(len(idx)), rng.random(len(idx))
    s = np.sqrt(r1)
    pts = (1 - s)[:, None] * a[idx] + (s * (1 - r2))[:, None] * b[idx] + (s * r2)[:, None] * c[idx]
    return np.vstack([nodes, pts])


def cylinder_faces(shape) -> list[dict]:
    """Caras cilíndricas: radio, eje (punto, dirección) y extensión axial."""
    out = []
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        surf = BRepAdaptor_Surface(face, True)
        if surf.GetType() == GeomAbs_Cylinder:
            cyl = surf.Cylinder()
            ax = cyl.Axis()
            loc, d = ax.Location(), ax.Direction()
            v0, v1 = surf.FirstVParameter(), surf.LastVParameter()
            out.append({
                "radius": cyl.Radius(),
                "origin": (loc.X(), loc.Y(), loc.Z()),
                "axis": (d.X(), d.Y(), d.Z()),
                "v0": v0, "v1": v1, "length": abs(v1 - v0),
            })
        exp.Next()
    return out
