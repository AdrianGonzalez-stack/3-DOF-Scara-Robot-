"""Parser de texto de ficheros STEP (ISO 10303-21) para ensamblajes.

Plan B independiente de OpenCASCADE: lee el fichero como texto, reconstruye el
árbol del ensamblaje (PRODUCT / NEXT_ASSEMBLY_USAGE_OCCURRENCE) con la
transformación 4x4 de cada instancia (ITEM_DEFINED_TRANSFORMATION) y extrae la
geometría que interesa para la cinemática: vértices, superficies cilíndricas y
aristas circulares de cada pieza, todo en mm y en coordenadas del ensamblaje.

Convenciones:
- REPRESENTATION_RELATIONSHIP(rep_1, rep_2) + ITEM_DEFINED_TRANSFORMATION(it_1, it_2):
  it_1 pertenece a rep_1 e it_2 a rep_2; la transformación que lleva rep_1 a
  rep_2 es T = A(it_2) · A(it_1)^-1. Se detecta cuál de las dos es la del hijo
  comparando con SHAPE_DEFINITION_REPRESENTATION; si rep_1 es la del padre, se
  invierte.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np


# ---------------------------------------------------------------------------
# Tokenizador
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Ref:
    """Referencia a otra entidad (#n)."""
    id: int


@dataclass(frozen=True)
class Enum:
    """Valor enumerado (.T., .MILLI., ...)."""
    name: str


_TOKEN_RE = re.compile(
    r"""\s*(?:
        (?P<ref>\#\d+)
      | (?P<str>'(?:[^']|'')*')
      | (?P<enum>\.[A-Z0-9_]+\.)
      | (?P<num>[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)
      | (?P<kw>[A-Z_][A-Z0-9_]*)
      | (?P<punct>[(),$*])
    )""",
    re.VERBOSE,
)


def _tokenize(text: str):
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOKEN_RE.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                return
            raise ValueError(f"Token no reconocido cerca de: {text[pos:pos + 40]!r}")
        pos = m.end()
        kind = m.lastgroup
        yield kind, m.group(kind)


def _parse_value(tokens: list, i: int):
    """Devuelve (valor, siguiente índice)."""
    kind, val = tokens[i]
    if kind == "ref":
        return Ref(int(val[1:])), i + 1
    if kind == "str":
        return val[1:-1].replace("''", "'"), i + 1
    if kind == "enum":
        return Enum(val[1:-1]), i + 1
    if kind == "num":
        f = float(val)
        return (int(f) if re.fullmatch(r"[-+]?\d+", val) else f), i + 1
    if kind == "punct" and val in "$*":
        return None, i + 1
    if kind == "punct" and val == "(":
        return _parse_list(tokens, i)
    if kind == "kw":
        # Valor tipado, p. ej. COUNT_MEASURE(0.) o LENGTH_MEASURE(2.)
        name = val
        args, j = _parse_list(tokens, i + 1)
        return (name, args), j
    raise ValueError(f"Valor inesperado: {kind} {val}")


def _parse_list(tokens: list, i: int):
    assert tokens[i] == ("punct", "(")
    i += 1
    out = []
    while True:
        kind, val = tokens[i]
        if kind == "punct" and val == ")":
            return out, i + 1
        if kind == "punct" and val == ",":
            i += 1
            continue
        v, i = _parse_value(tokens, i)
        out.append(v)


def _parse_entity_body(body: str):
    """Entidad simple -> (TIPO, args). Entidad compleja -> ('__complex__', {TIPO: args})."""
    tokens = list(_tokenize(body))
    if tokens[0] == ("punct", "("):
        parts: dict[str, list] = {}
        i = 1
        while tokens[i] != ("punct", ")"):
            kind, name = tokens[i]
            assert kind == "kw", tokens[i]
            args, i = _parse_list(tokens, i + 1)
            parts[name] = args
        return "__complex__", parts
    kind, name = tokens[0]
    assert kind == "kw", tokens[0]
    args, _ = _parse_list(tokens, 1)
    return name, args


# ---------------------------------------------------------------------------
# Modelo del fichero
# ---------------------------------------------------------------------------

@dataclass
class Instance:
    """Instancia de un producto dentro del ensamblaje."""
    path: str                    # ruta jerárquica, p. ej. "As_Base_1.0/pinza_assembly/Caja_Servo#1"
    product: str                 # nombre del producto (pieza o subensamblaje)
    nauo_id: int | None          # entidad NEXT_ASSEMBLY_USAGE_OCCURRENCE (None = raíz)
    pd_id: int                   # PRODUCT_DEFINITION del producto
    transform: np.ndarray        # 4x4, coordenadas de la pieza -> coordenadas del ensamblaje raíz (mm)
    children: list["Instance"] = field(default_factory=list)
    is_assembly: bool = False


class StepFile:
    """Fichero STEP cargado en memoria con utilidades de consulta."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        raw = self.path.read_bytes().decode("latin-1")
        self.header = raw[: raw.find("DATA;")]
        data = raw[raw.find("DATA;") + 5: raw.rfind("ENDSEC;")]
        # Quitar comentarios /* ... */
        data = re.sub(r"/\*.*?\*/", "", data, flags=re.S)
        self.entities: dict[int, tuple[str, Any]] = {}
        self._parse(data)
        self.length_unit_mm = self._detect_length_unit()
        self._index()

    # -- carga ---------------------------------------------------------------
    def _parse(self, data: str) -> None:
        # Separar entidades por ';' fuera de cadenas.
        buf = []
        in_str = False
        start = 0
        for idx, ch in enumerate(data):
            if ch == "'":
                in_str = not in_str
            elif ch == ";" and not in_str:
                buf.append(data[start:idx])
                start = idx + 1
        for stmt in buf:
            stmt = stmt.strip()
            if not stmt:
                continue
            m = re.match(r"#(\d+)\s*=\s*(.*)$", stmt, flags=re.S)
            if not m:
                continue
            self.entities[int(m.group(1))] = _parse_entity_body(m.group(2))

    def _detect_length_unit(self) -> float:
        """Factor para convertir las longitudes del fichero a mm."""
        prefixes = {"MILLI": 1.0, "CENTI": 10.0, "DECI": 100.0, None: 1000.0, "KILO": 1e6, "MICRO": 1e-3}
        for _, (typ, args) in self.entities.items():
            if typ == "__complex__" and "LENGTH_UNIT" in args and "SI_UNIT" in args:
                pre, name = args["SI_UNIT"]
                if isinstance(name, Enum) and name.name == "METRE":
                    return prefixes.get(pre.name if isinstance(pre, Enum) else None, 1.0)
            if typ == "__complex__" and "LENGTH_UNIT" in args and "CONVERSION_BASED_UNIT" in args:
                nm = args["CONVERSION_BASED_UNIT"][0]
                if isinstance(nm, str) and nm.upper() in ("INCH", "IN"):
                    return 25.4
        return 1.0

    def _index(self) -> None:
        self.by_type: dict[str, list[int]] = {}
        for eid, (typ, args) in self.entities.items():
            if typ == "__complex__":
                for t in args:
                    self.by_type.setdefault(t, []).append(eid)
            else:
                self.by_type.setdefault(typ, []).append(eid)

    # -- acceso básico -------------------------------------------------------
    def typ(self, eid: int) -> str:
        return self.entities[eid][0]

    def args(self, eid: int, part: str | None = None) -> list:
        typ, a = self.entities[eid]
        if typ == "__complex__":
            if part is None:
                raise KeyError(f"#{eid} es compleja; indica la parte")
            return a[part]
        return a

    def ids(self, typ: str) -> list[int]:
        return self.by_type.get(typ, [])

    def point(self, eid: int) -> np.ndarray:
        """CARTESIAN_POINT -> np.array en mm (3D)."""
        coords = self.args(eid)[1]
        v = np.zeros(3)
        v[: len(coords)] = coords
        return v * self.length_unit_mm

    def direction(self, eid: int) -> np.ndarray:
        d = np.zeros(3)
        c = self.args(eid)[1]
        d[: len(c)] = c
        return d / np.linalg.norm(d)

    def placement(self, eid: int) -> np.ndarray:
        """AXIS2_PLACEMENT_3D -> matriz 4x4 (columnas: x, y, z, origen)."""
        _, loc, axis, refdir = self.args(eid)
        o = self.point(loc.id)
        z = self.direction(axis.id) if axis is not None else np.array([0.0, 0.0, 1.0])
        if refdir is not None:
            x = self.direction(refdir.id)
        else:
            x = np.array([1.0, 0.0, 0.0]) if abs(z[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        x = x - np.dot(x, z) * z
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, o
        return m

    # -- productos y árbol ---------------------------------------------------
    def product_name(self, pd_id: int) -> str:
        pdf = self.args(pd_id)[2].id
        prod = self.args(pdf)[2].id
        return self.args(prod)[0].strip() or self.args(prod)[1].strip()

    def _pds_of(self, target_id: int) -> list[int]:
        return [e for e in self.ids("PRODUCT_DEFINITION_SHAPE") if self.args(e)[2] == Ref(target_id)]

    def shape_rep_of_pd(self, pd_id: int) -> int | None:
        pds = set(self._pds_of(pd_id))
        for e in self.ids("SHAPE_DEFINITION_REPRESENTATION"):
            d, rep = self.args(e)
            if d.id in pds:
                return rep.id
        return None

    def _rep_items(self, rep_id: int) -> list[int]:
        typ, a = self.entities[rep_id]
        if typ == "__complex__":
            for part in a.values():
                if len(part) >= 3 and isinstance(part[1], list):
                    return [r.id for r in part[1] if isinstance(r, Ref)]
            return []
        return [r.id for r in a[1] if isinstance(r, Ref)]

    def _nauo_transform(self, nauo_id: int, child_pd: int, parent_pd: int) -> np.ndarray:
        """Transformación hijo -> padre de una instancia (4x4, mm)."""
        child_rep = self.shape_rep_of_pd(child_pd)
        parent_rep = self.shape_rep_of_pd(parent_pd)
        for pds in self._pds_of(nauo_id):
            for cdsr in self.ids("CONTEXT_DEPENDENT_SHAPE_REPRESENTATION"):
                rel, d = self.args(cdsr)
                if d.id != pds:
                    continue
                parts = self.args(rel.id, None) if self.typ(rel.id) != "__complex__" else None
                cplx = self.entities[rel.id][1]
                rr = cplx["REPRESENTATION_RELATIONSHIP"]
                rep1, rep2 = rr[2].id, rr[3].id
                idt = cplx["REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION"][0].id
                it1, it2 = self.args(idt)[2].id, self.args(idt)[3].id
                a1, a2 = self.placement(it1), self.placement(it2)
                t = a2 @ np.linalg.inv(a1)          # rep_1 -> rep_2
                if rep1 == child_rep or rep2 == parent_rep:
                    return t
                if rep1 == parent_rep or rep2 == child_rep:
                    return np.linalg.inv(t)
                return t
        return np.eye(4)

    def assembly_tree(self) -> Instance:
        nauos = []
        for e in self.ids("NEXT_ASSEMBLY_USAGE_OCCURRENCE"):
            a = self.args(e)
            nauos.append((e, a[3].id, a[4].id))
        parents = {p for _, p, _ in nauos}
        children = {c for _, _, c in nauos}
        roots = sorted(parents - children)
        if not roots:
            pds = self.ids("PRODUCT_DEFINITION")
            root = Instance(self.product_name(pds[0]), self.product_name(pds[0]), None, pds[0], np.eye(4))
            return root
        root_pd = roots[0]
        root = Instance(self.product_name(root_pd), self.product_name(root_pd), None, root_pd, np.eye(4), is_assembly=True)

        def build(node: Instance):
            counts: dict[str, int] = {}
            for e, p, c in sorted(nauos):
                if p != node.pd_id:
                    continue
                name = self.product_name(c)
                counts[name] = counts.get(name, 0) + 1
                local = self._nauo_transform(e, c, p)
                child = Instance(
                    path=f"{node.path}/{name}#{counts[name]}",
                    product=name,
                    nauo_id=e,
                    pd_id=c,
                    transform=node.transform @ local,
                    is_assembly=c in parents,
                )
                node.children.append(child)
                if child.is_assembly:
                    build(child)

        build(root)
        return root

    def leaf_instances(self) -> list[Instance]:
        out = []

        def walk(n: Instance):
            if n.children:
                for c in n.children:
                    walk(c)
            else:
                out.append(n)

        walk(self.assembly_tree())
        return out

    # -- geometría por pieza -------------------------------------------------
    def _reachable(self, start: list[int]) -> set[int]:
        seen: set[int] = set()
        stack = list(start)
        while stack:
            e = stack.pop()
            if e in seen or e not in self.entities:
                continue
            seen.add(e)
            typ, a = self.entities[e]
            vals = a.values() if typ == "__complex__" else [a]
            for v in vals:
                stack.extend(_refs(v))
        return seen

    def part_breps(self, pd_id: int) -> list[int]:
        """MANIFOLD_SOLID_BREP (o BREP_WITH_VOIDS) asociados a la representación de la pieza."""
        rep = self.shape_rep_of_pd(pd_id)
        if rep is None:
            return []
        reps = {rep}
        # Representaciones ligadas sin transformación (SHAPE_REPRESENTATION_RELATIONSHIP simple)
        for e in self.ids("SHAPE_REPRESENTATION_RELATIONSHIP"):
            if self.typ(e) == "__complex__":
                continue
            r1, r2 = self.args(e)[2].id, self.args(e)[3].id
            if r1 == rep:
                reps.add(r2)
            elif r2 == rep:
                reps.add(r1)
        out = []
        for r in reps:
            for it in self._rep_items(r):
                if self.typ(it) in ("MANIFOLD_SOLID_BREP", "BREP_WITH_VOIDS", "SHELL_BASED_SURFACE_MODEL"):
                    out.append(it)
        return out

    def part_geometry(self, pd_id: int, arc_samples: int = 48) -> dict:
        """Geometría de la pieza en SUS coordenadas: vértices, puntos de muestreo de arcos, cilindros."""
        breps = self.part_breps(pd_id)
        ents = self._reachable(breps)
        verts = []
        for e in ents:
            if self.typ(e) == "VERTEX_POINT":
                verts.append(self.point(self.args(e)[1].id))
        samples = list(verts)
        circles = []
        for e in ents:
            if self.typ(e) != "EDGE_CURVE":
                continue
            _, v1, v2, curve, same = self.args(e)
            if self.typ(curve.id) != "CIRCLE":
                continue
            pl = self.placement(self.args(curve.id)[1].id)
            r = self.args(curve.id)[2] * self.length_unit_mm
            p1 = self.point(self.args(v1.id)[1].id)
            p2 = self.point(self.args(v2.id)[1].id)
            inv = np.linalg.inv(pl)
            a1 = _angle_in(inv, p1)
            a2 = _angle_in(inv, p2)
            if np.linalg.norm(p1 - p2) < 1e-6:
                span, start = 2 * math.pi, a1
            else:
                fwd = isinstance(same, Enum) and same.name == "T"
                if fwd:
                    span = (a2 - a1) % (2 * math.pi); start = a1
                else:
                    span = (a1 - a2) % (2 * math.pi); start = a2
            for k in range(arc_samples + 1):
                t = start + span * k / arc_samples
                loc = np.array([r * math.cos(t), r * math.sin(t), 0.0, 1.0])
                samples.append((pl @ loc)[:3])
            circles.append({"center": pl[:3, 3].copy(), "axis": pl[:3, 2].copy(), "radius": r,
                            "full": bool(np.linalg.norm(p1 - p2) < 1e-6), "span_deg": math.degrees(span)})
        cyls = []
        for e in ents:
            if self.typ(e) == "CYLINDRICAL_SURFACE":
                pl = self.placement(self.args(e)[1].id)
                cyls.append({"id": e, "origin": pl[:3, 3].copy(), "axis": pl[:3, 2].copy(),
                             "radius": self.args(e)[2] * self.length_unit_mm})
        return {"vertices": np.array(verts).reshape(-1, 3), "samples": np.array(samples).reshape(-1, 3),
                "circles": circles, "cylinders": cyls, "faces": self._cyl_faces(ents)}

    def _cyl_faces(self, ents: set[int]) -> list[dict]:
        """Caras cilíndricas con su extensión axial (a partir de los vértices de sus bordes)."""
        out = []
        for e in ents:
            if self.typ(e) != "ADVANCED_FACE":
                continue
            _, bounds, surf, _ = self.args(e)
            if self.typ(surf.id) != "CYLINDRICAL_SURFACE":
                continue
            pl = self.placement(self.args(surf.id)[1].id)
            r = self.args(surf.id)[2] * self.length_unit_mm
            pts = [self.point(self.args(v)[1].id) for v in self._reachable([b.id for b in bounds])
                   if self.typ(v) == "VERTEX_POINT"]
            if not pts:
                continue
            axis, org = pl[:3, 2], pl[:3, 3]
            ts = [float(np.dot(p - org, axis)) for p in pts]
            out.append({"face": e, "radius": r, "axis": axis.copy(),
                        "p0": org + axis * min(ts), "p1": org + axis * max(ts), "length": max(ts) - min(ts)})
        return out


def _refs(v) -> list[int]:
    if isinstance(v, Ref):
        return [v.id]
    if isinstance(v, list):
        out = []
        for x in v:
            out.extend(_refs(x))
        return out
    if isinstance(v, tuple):
        return _refs(v[1])
    return []


def _angle_in(inv_pl: np.ndarray, p: np.ndarray) -> float:
    q = inv_pl @ np.append(p, 1.0)
    return math.atan2(q[1], q[0])


def transform_points(t: np.ndarray, pts: np.ndarray) -> np.ndarray:
    if len(pts) == 0:
        return pts
    h = np.hstack([pts, np.ones((len(pts), 1))])
    return (t @ h.T).T[:, :3]


def transform_dir(t: np.ndarray, d: np.ndarray) -> np.ndarray:
    return t[:3, :3] @ d


REFERENCE_STEP = "Ensamblaje_Final/SCARA_ensamblaje_final.stp"   # robot del diseño final (D18)
DESIGN_STEP = "As_Base_STEP.stp"                                # CAD original: fuente de los generadores de diseño


def _explicit(cad_dir, env_name, candidates) -> Path:
    import os
    env = os.environ.get(env_name)
    if env:
        return Path(env).resolve()
    for c in candidates:
        p = Path(cad_dir) / c
        if p.exists():
            return p.resolve()
    found = find_assembly_step(cad_dir)
    if not found:
        raise FileNotFoundError(f"no hay STEP de ensamblaje en {cad_dir}")
    return found[0]


def reference_assembly(cad_dir: str | Path) -> Path:
    """Ensamblaje de referencia del robot: de él salen link_map.yaml, geometry.yaml, el gemelo y la presentación.

    Orden: variable de entorno SCARA_STEP, cad/Ensamblaje_Final/SCARA_ensamblaje_final.stp, cad/As_Base_STEP.stp y,
    si no hay ninguno, el de más piezas. Explícito para que otros STEP de cad/ (p. ej. exportaciones en curso de
    Solid Edge) no cambien la referencia sin querer.
    """
    return _explicit(cad_dir, "SCARA_STEP", (REFERENCE_STEP, DESIGN_STEP))


def design_source(cad_dir: str | Path) -> Path:
    """CAD original del que parten los generadores de diseño (pinza, tapa, ensamblaje final): SCARA_SOURCE_STEP
    o cad/As_Base_STEP.stp. No puede ser el ensamblaje final, que se genera a partir de él."""
    return _explicit(cad_dir, "SCARA_SOURCE_STEP", (DESIGN_STEP,))


def find_assembly_step(cad_dir: str | Path) -> list[Path]:
    """STEP de ensamblaje (contienen NEXT_ASSEMBLY_USAGE_OCCURRENCE): primero el de más piezas
    (el del robot, no los subconjuntos como cad/Tapa_Base/*.stp) y, a igualdad, el más reciente."""
    cad_dir = Path(cad_dir)
    found = {}
    for p in list(cad_dir.rglob("*.stp")) + list(cad_dir.rglob("*.step")) + list(cad_dir.rglob("*.STP")):
        try:
            with open(p, "rb") as fh:
                n = fh.read().count(b"NEXT_ASSEMBLY_USAGE_OCCURRENCE")
            if n:
                found[p.resolve()] = n
        except OSError:
            pass
    return sorted(found, key=lambda p: (found[p], p.stat().st_mtime), reverse=True)
