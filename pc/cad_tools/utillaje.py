"""Utillaje imprimible para las prácticas con el SCARA: realce de la base, plataforma de los cubos y cubos.

    python pc/cad_tools/utillaje.py --validate                    # sólidos, cama, voladizos, planta, gramos
    python pc/cad_tools/utillaje.py --imagenes docs/cad/utillaje  # renders PNG de la propuesta
    python pc/cad_tools/utillaje.py --export <carpeta>            # un STEP por pieza, orientado para la cama
    python pc/cad_tools/utillaje.py --validate --laminar          # además lamina con Bambu Studio (si está)

Piezas (todas paramétricas, ver `Par`):
  calzo_realce        ×4  calzo de esquina que levanta la base R mm (el motor de Z cuelga bajo el centro)
  pedestal_recogida   ×3  concepto (a): torre hueca por cubo, con dos guías que fijan el giro del cubo
  pedestal_pila       ×1  concepto (a): la misma torre sin guías, para apilar
  tablero_A/tablero_B ×1  concepto (b): mesa ligera por zona (tapa fina + nervios + patas), impresa boca abajo
  cubo                ×4  cubo hueco con la boca abierta (o macizo con `--cubo-macizo`)

Marco de la escena: x, y del marco {0} del robot (origen en el eje de J1, +X hacia el motor de J1) y z = 0
en la MESA. La cara inferior de la base queda en z = R. Geometría NOMINAL del CAD (J1 sin calibrar): las
casillas salen de docs/mapa_mesa/casillas.csv y pueden moverse; por eso ninguna pieza lleva casillas grabadas.

Criterio de diseño: poco filamento y poco tiempo en una Bambu P1S (boquilla 0,4; PETG; capa 0,20; sin
soportes). Las paredes son múltiplos del ancho de línea (0,86 = 2 líneas; 1,28 = 3) y no hay volúmenes
cerrados: el laminador no pone relleno y los gramos son volumen × densidad.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import cadquery as cq
import numpy as np
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
CASILLAS_CSV = ROOT / "docs" / "mapa_mesa" / "casillas.csv"
TAN = lambda g: math.tan(math.radians(g))  # noqa: E731


# ---------------------------------------------------------------------------------------------------------------
# Parámetros
# ---------------------------------------------------------------------------------------------------------------
@dataclass
class Par:
    # --- robot y mesa (comprobado en pc/sim/assets/clouds.npz, pieza Base#1) ---
    base: tuple = (-72.5, 177.5, -115.0, 115.0)   # huella de la base: xmin, xmax, ymin, ymax
    base_r: float = 10.0                          # radio de las esquinas verticales de la base
    base_alto: float = 80.0                       # z −68…+12 en {0}
    base_pared: float = 12.5                      # pared exterior de la base
    base_suelo: float = 10.0                      # losa inferior (z −68…−58)
    hueco: float = 60.0                           # hueco central de la losa: |x|, |y| < 60, esquinas R10
    hueco_r: float = 10.0
    motor_z: tuple = (2.2, 1.5, 18.3, 2.5)        # motor de Z: centro x, y; radio; holgura a la mesa SIN realce (CAD)
    motor_z_barrido: float = 21.0                 # radio que barre el motor de Z al girar J1
    punta_d2_0: float = 27.4                      # punta de los dedos sobre el apoyo de la base con d2 = 0
    d2_min: float = 12.0                          # límite blando inferior de Z
    d2_coger: float = 20.0                        # d2 con el que se quiere coger
    punta_libre: float = 5.0                      # punta de los dedos sobre la superficie donde apoya el cubo
    home: tuple = (-351.0, 124.0, 62.0)           # círculo HOME (x, y, radio): la pinza baja casi hasta la mesa
    phi0_pinza: float = 94.85                     # dirección de cierre respecto del antebrazo (pinza v2)
    dedo: tuple = (18.0, 6.0, 19.0)               # dedo abierto: cara interior a 18 mm del centro; 6 × 19 mm
    pinza_radio: float = 61.6                     # radio del cuerpo de la pinza alrededor del TCP
    pinza_cuerpo: float = 36.0                    # el cuerpo pasa 36 mm por encima de la punta de los dedos
    fuerza_mordaza: float = 6.5                   # N por mordaza
    paso: float = 50.0                            # retícula de casillas

    # --- impresión ---
    cama: float = 250.0                           # lado útil de la cama
    capa: float = 0.20
    linea2: float = 0.86                          # pared de 2 líneas
    linea3: float = 1.28                          # pared de 3 líneas
    voladizo: float = 50.0                        # ángulo de diseño de las caras inclinadas (desde la horizontal)
    densidad: float = 1.27                        # PETG, g/cm³
    modulo_E: float = 2000.0                      # PETG, MPa

    # --- realce ---
    realce: float = 5.0                           # R: lo que sube la base
    calzo_largo: float = 45.0                     # brazo de la L desde la esquina de la base
    calzo_ancho: float = 16.0                     # ancho del brazo bajo la base
    calzo_piel: float = 0.6                       # fondo (cara que apoya en la mesa)
    calzo_paso: float = 9.0                       # paso de los nervios
    labio_alto: float = 6.0                       # lo que sube el labio por fuera de la base
    labio_grosor: float = 1.72                    # 4 líneas
    labio_holgura: float = 0.3

    # --- cubo ---
    arista: float = 25.0
    cubo_chaflan: float = 1.0
    cubo_pared: float = 1.28
    cubo_techo: float = 1.0                       # cara cerrada (va sobre la cama)
    cubo_labio: float = 2.0                       # vuelta interior de la boca (apoyo y rigidez)
    cubo_cruz: bool = False                       # nervio en cruz interior (más rigidez, +1 g)
    cubo_macizo: bool = False

    # --- concepto (a): pedestal ---
    ped_pie: float = 43.0                         # pie: entre caras
    ped_circulo: float = 48.0                     # pie inscrito en este círculo: gira libre en la celda de 50 mm
    ped_cabeza_x: float = 1.0                     # la cabeza sobresale esto del cubo en la dirección de cierre
    ped_cabeza_chaflan: float = 1.5
    ped_pared: float = 0.86
    ped_brida: tuple = (6.0, 0.8)                 # brida interior del pie: ancho, grosor (para cinta de doble cara)
    ped_repisa: float = 3.5                       # cada repisa entra esto bajo el cubo (boca = arista − 2 · repisa)
    ped_repisa_min: float = 0.6
    ped_ventana: tuple = (14.0, 4.0)              # ventana: ancho, altura del alféizar
    guia: tuple = (2.0, 1.6, 0.4)                 # guías: alto, grosor, holgura por lado con el cubo
    recogida: tuple = ("A3", "B4", "C5")          # casillas de los tres pedestales de recogida
    pila: str = "F3"                              # casilla del pedestal de la pila

    # --- concepto (b): tablero ---
    tab_piel: float = 0.8
    tab_nervio: tuple = (0.86, 6.0)               # nervios: grosor, alto
    tab_margen: float = 5.0                       # margen alrededor de la diagonal del cubo
    tab_pata: tuple = (16.0, 10.0, 0.86)          # pata cónica hueca: Ø en la tapa, Ø en la mesa, pared
    tab_home_holgura: float = 3.0
    tab_base_holgura: float = 5.0

    @property
    def H(self) -> float:
        """Altura sobre la mesa de la superficie donde apoyan los cubos."""
        return round(self.punta_d2_0 + self.realce + self.d2_coger - self.punta_libre, 2)

    @property
    def H_min(self) -> float:
        return round(self.punta_d2_0 + self.realce + self.d2_min - self.punta_libre, 2)

    @property
    def ped_boca(self) -> float:
        """Separación entre las dos repisas del pedestal donde apoya el cubo."""
        return self.arista - 2 * self.ped_repisa


P = Par()


@dataclass
class Casilla:
    nombre: str
    x: float
    y: float
    codo: str
    psi: float                                    # dirección de cierre de las mordazas, grados en {0}
    zona: str = field(init=False)

    def __post_init__(self):
        self.zona = "A" if self.codo == "+" else "B"


@lru_cache(maxsize=1)
def casillas() -> dict:
    out = {}
    with open(CASILLAS_CSV, encoding="utf-8") as f:
        rows = [r for r in f if not r.startswith("#")]
    for r in csv.DictReader(rows):
        psi = (float(r["q1_deg"]) + float(r["q3_deg"]) + P.phi0_pinza) % 180.0
        out[r["casilla"]] = Casilla(r["casilla"], float(r["x_mm"]), float(r["y_mm"]), r["codo"], psi)
    return out


# ---------------------------------------------------------------------------------------------------------------
# Utilidades de geometría
# ---------------------------------------------------------------------------------------------------------------
def _wire(coords, z):
    pts = [cq.Vector(float(x), float(y), z) for x, y in list(coords)[:-1]]
    return cq.Wire.makePolygon(pts, close=True)


def prisma(poly, z0: float, z1: float):
    """Extrusión entre z0 y z1 de un polígono de shapely (con agujeros) o de varios."""
    out = None
    for p in (poly.geoms if hasattr(poly, "geoms") else [poly]):
        if p.geom_type != "Polygon" or p.area < 1e-4:
            continue
        p = orient(p)
        face = cq.Face.makeFromWires(_wire(p.exterior.coords, z0), [_wire(i.coords, z0) for i in p.interiors])
        s = cq.Solid.extrudeLinear(face, cq.Vector(0, 0, z1 - z0))
        out = s if out is None else out.fuse(s)
    return out


def ocho(ax, ay=None, cx=None, cy=None):
    """Octógono: rectángulo de semilados ax, ay con las esquinas recortadas hasta (ax, cy) y (cx, ay)."""
    ay = ax if ay is None else ay
    cx = ax if cx is None else cx
    cy = ay if cy is None else cy
    return [(ax, -cy), (ax, cy), (cx, ay), (-cx, ay), (-ax, cy), (-ax, -cy), (-cx, -ay), (cx, -ay)]


def tronco(p0, z0, p1, z1):
    """Sólido reglado entre dos polígonos con el mismo número de vértices."""
    w0 = cq.Wire.makePolygon([cq.Vector(x, y, z0) for x, y in p0], close=True)
    w1 = cq.Wire.makePolygon([cq.Vector(x, y, z1) for x, y in p1], close=True)
    return cq.Solid.makeLoft([w0, w1], ruled=True)


def une(*s):
    s = [x for x in s if x is not None]
    out = s[0]
    for x in s[1:]:
        out = out.fuse(x)
    return out.clean()


def mover(shape, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Gira `giro` grados alrededor de Z y traslada."""
    if giro:
        shape = shape.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), giro)
    return shape.translate(cq.Vector(x, y, z))


def volcar(shape, alto):
    """Da la vuelta a la pieza (180° alrededor de X) y la deja apoyada en z = 0."""
    return shape.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180).translate(cq.Vector(0, 0, alto))


def rect_redondo(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=8)


# ---------------------------------------------------------------------------------------------------------------
# Realce: calzo de esquina
# ---------------------------------------------------------------------------------------------------------------
def calzo_planta():
    """Planta del calzo en su marco local: esquina teórica de la base en (0, 0), la base ocupa x ≥ 0, y ≥ 0.
    Devuelve (huella, labios)."""
    o = P.labio_holgura + P.labio_grosor
    L, W, rb = P.calzo_largo, P.calzo_ancho, P.base_r
    ele = unary_union([box(-o, -o, L, W), box(-o, -o, W, L)])
    esquina = box(-o, -o, rb, rb).difference(Point(rb, rb).buffer(rb + o, quad_segs=10))
    huella = ele.difference(esquina).buffer(-1.5, quad_segs=4).buffer(1.5, quad_segs=4)   # redondea las esquinas vivas
    s0 = rb + 2.0                                                              # los labios solo en los tramos rectos
    labios = unary_union([box(-o, s0, -P.labio_holgura, L - 1.5), box(s0, -o, L - 1.5, -P.labio_holgura)])
    return huella, labios


def calzo():
    """Calzo de esquina (posición de uso = posición de impresión). Fondo fino sobre la mesa, pared perimetral y
    nervios hasta R (la base apoya sobre ellos) y dos labios por fuera que abrazan los tramos rectos de la esquina.
    La esquina teórica de la base queda a la vista (marcas rojas del mapa de mesa)."""
    huella, labios = calzo_planta()
    R = P.realce
    x0, y0, x1, y1 = huella.bounds
    red = [huella.difference(huella.buffer(-P.linea2))]
    for k in np.arange(P.calzo_ancho / 2, x1 + y1, P.calzo_paso):               # nervios a 45°: cortos y rígidos
        red.append(LineString([(k - 100, -100), (k + 100, 100)]).buffer(P.linea2 / 2, cap_style=2))
    nervios = unary_union(red).intersection(huella)
    return une(prisma(huella, 0, P.calzo_piel), prisma(nervios, P.calzo_piel, R),
               prisma(labios, P.calzo_piel, R + P.labio_alto))


def esquinas_base():
    """(x, y, giro) de los cuatro calzos en la escena."""
    x0, x1, y0, y1 = P.base
    return [(x0, y0, 0.0), (x0, y1, -90.0), (x1, y1, 180.0), (x1, y0, 90.0)]


# ---------------------------------------------------------------------------------------------------------------
# Cubo
# ---------------------------------------------------------------------------------------------------------------
def cubo(macizo=None):
    """Cubo en posición de IMPRESIÓN: cara cerrada sobre la cama (z = 0) y boca abierta arriba; sin puentes.
    La boca lleva una vuelta interior a `voladizo` grados: borde de apoyo ancho y cara de agarre más rígida."""
    macizo = P.cubo_macizo if macizo is None else macizo
    a, t = P.arista, P.cubo_pared
    s = cq.Workplane("XY").box(a, a, a, centered=(True, True, False)).edges().chamfer(P.cubo_chaflan).val()
    if macizo:
        return s
    li, lo = a / 2 - t, a / 2 - t - P.cubo_labio
    z2 = a - 0.4
    z1 = z2 - P.cubo_labio * TAN(P.voladizo)
    cuad = lambda h: [(h, -h), (h, h), (-h, h), (-h, -h)]  # noqa: E731
    s = s.cut(tronco(cuad(li), P.cubo_techo, cuad(li), z1)).cut(tronco(cuad(li), z1, cuad(lo), z2))
    s = s.cut(tronco(cuad(lo), z2, cuad(lo), a + 0.1))
    if P.cubo_cruz:
        for g in (0, 90):
            n = cq.Workplane("XY").box(2 * li, P.linea2, z1 - P.cubo_techo, centered=(True, True, False)).val()
            s = s.fuse(mover(n, z=P.cubo_techo, giro=g))
    return s.clean()


def cubo_uso():
    """Cubo como se usa: boca abajo."""
    return volcar(cubo(), P.arista)


def flecha_cara_cubo():
    """Flecha (mm) de la cara que aprieta la mordaza: franja biapoyada entre las dos paredes laterales, sin contar
    el efecto placa ni el labio (cota superior)."""
    Lz = P.arista - 2 * P.cubo_pared
    b = P.arista - P.punta_libre
    inercia = b * P.cubo_pared ** 3 / 12
    return 5 * P.fuerza_mordaza * Lz ** 3 / (384 * P.modulo_E * inercia)


# ---------------------------------------------------------------------------------------------------------------
# Concepto (a): pedestal
# ---------------------------------------------------------------------------------------------------------------
def _ped_secciones():
    """Octógonos exteriores del pedestal, como (ax, ay, cx, cy) de `ocho`: pie y cabeza. La cabeza sale del cubo:
    estrecha en X (dirección de cierre: los dedos abiertos pasan por fuera) y con sitio para las guías en Y."""
    af = P.ped_pie / 2
    cf = math.sqrt((P.ped_circulo / 2) ** 2 - af ** 2)
    ax = P.arista / 2 + P.ped_cabeza_x
    ay = P.arista / 2 + P.guia[2] + P.guia[1]
    ch = P.ped_cabeza_chaflan
    return (af, af, cf, cf), (ax, ay, ax - ch, ay - ch)


def pedestal(guias=True):
    """Torre hueca troncopiramidal (uso = impresión, de pie). Local: X = dirección de cierre de las mordazas.
    - pie octogonal inscrito en Ø48 con brida interior plana (cinta de doble cara);
    - cuatro ventanas ojivales: menos material y se ve la casilla del mapa por dentro;
    - arriba no hay tapa: el cubo apoya en dos repisas a `voladizo` grados (sin puentes) y la boca deja ver el «+»;
    - dos guías bajas en las caras que NO cogen las mordazas fijan el giro y la posición transversal del cubo."""
    H, t = P.H, P.ped_pared
    pie, cab = _ped_secciones()
    k = math.sqrt(2) - 1

    def ext(z):
        return tuple(p + (c - p) * z / H for p, c in zip(pie, cab))

    def inte(z):
        ax, ay, cx, cy = ext(z)
        return ax - t, ay - t, cx - k * t, cy - k * t

    s = tronco(ocho(*pie), 0, ocho(*cab), H)
    # repisas: el hueco interior se estrecha en Y hasta la boca; en X sigue recto
    z2 = H - P.ped_repisa_min
    by = P.ped_boca / 2
    zc = z2 - 5.0
    for _ in range(6):
        zc = z2 - (inte(zc)[1] - by) * TAN(P.voladizo)
    bx = inte(z2)[0]
    boca = ocho(bx, by, bx - 0.8, by - 0.8)
    s = s.cut(tronco(ocho(*inte(0)), -0.01, ocho(*inte(zc)), zc))
    s = s.cut(tronco(ocho(*inte(zc)), zc, boca, z2)).cut(tronco(boca, z2, boca, H + 0.1))
    # brida interior del pie
    w, e = P.ped_brida
    af, cf = pie[0], pie[2]
    a0, c0 = af - t + 0.2, cf - k * (t - 0.2)
    brida = Polygon(ocho(a0, a0, c0, c0)).difference(Polygon(ocho(af - w, af - w, cf - k * w, cf - k * w)))
    s = s.fuse(prisma(brida, 0, e))
    # ventanas ojivales en las cuatro caras
    wv, z0 = P.ped_ventana
    if wv > 0:
        zp = zc - 2.0                                           # vértice de la ojiva
        z1 = zp - wv / 2 * TAN(P.voladizo)
        perfil = [(-wv / 2, z0), (wv / 2, z0), (wv / 2, z1), (0, zp), (-wv / 2, z1)]
        v = cq.Workplane("YZ").polyline(perfil).close().extrude(af + 5, both=True).val()
        s = s.cut(v).cut(mover(v, giro=90))
    if guias:
        gh, gt, gj = P.guia
        y0 = P.arista / 2 + gj
        perfil = [(y0, H - 0.01), (y0 + gt, H - 0.01), (y0 + gt, H + gh), (y0 + gt - 0.6, H + gh), (y0, H + gh - (gt - 0.6))]
        g = cq.Workplane("YZ").polyline(perfil).close().extrude(cab[2], both=True).val()
        s = s.fuse(g).fuse(mover(g, giro=180))
    return s.clean()


# ---------------------------------------------------------------------------------------------------------------
# Concepto (b): tablero por zona
# ---------------------------------------------------------------------------------------------------------------
def zona_prohibida():
    """HOME (con holgura) y huella de la base (con holgura), en planta."""
    hx, hy, hr = P.home
    x0, x1, y0, y1 = P.base
    return unary_union([Point(hx, hy).buffer(hr + P.tab_home_holgura, quad_segs=24),
                        box(x0, y0, x1, y1).buffer(P.tab_base_holgura)])


@lru_cache(maxsize=None)
def plantillas_mapa():
    """Marcos en {0} (x0, y0, x1, y1) de las plantillas de papel A4 que saca pc/analysis/mapa_mesa.py, por zona.
    Comprobación opcional: si ese módulo no se puede cargar devuelve {} y el resto del script no lo necesita."""
    try:
        for d in (ROOT / "pc", ROOT / "pc" / "analysis"):
            if str(d) not in sys.path:
                sys.path.insert(0, str(d))
        import mapa_mesa as M
        g = M.K.Geometry.load()
        m = M.Mapa(P.arista, P.paso, g.limits["j1"], (-115.0, 115.0))    # los mismos valores por defecto que su main()
        return {z: (-r[3], r[0], -r[2], r[1]) for z, r in m.template_rects().items()}
    except Exception:                                                      # noqa: BLE001
        return {}


def fuera_de_plantilla(zona):
    """Casillas de la zona que NO caben en la plantilla de papel A4 del mapa (None si no se ha podido comprobar)."""
    r = plantillas_mapa().get(zona)
    if r is None:
        return None
    return sorted(c.nombre for c in casillas().values()
                  if c.zona == zona and not (r[0] + 19 <= c.x <= r[2] - 19 and r[1] + 19 <= c.y <= r[3] - 19))


def texto_plantillas():
    """Frase sobre el papel que va encima de los tableros."""
    fa, fb = fuera_de_plantilla("A"), fuera_de_plantilla("B")
    if fa is None or fb is None:
        return "Encima se pega el papel del mapa recortado a ras (no se ha podido comprobar la plantilla A4 de mapa_mesa.py)."
    if not fa and not fb:
        return "Encima se pega la plantilla de papel A4 del mapa (277 × 190), recortada a ras: cubre todas las casillas."
    faltan = " y ".join(f"{', '.join(v)} ({z})" for z, v in (("A", fa), ("B", fb)) if v)
    return ("Papel: la plantilla A4 actual del mapa (277 × 190) NO cubre el tablero entero; deja fuera " + faltan
            + ". O el papel sale del mosaico del mapa, o el tablero se recorta a la plantilla (menos plástico).")


def distancia_home(zona):
    hx, hy, hr = P.home
    return tablero_planta(zona)[0].distance(Point(hx, hy).buffer(hr, quad_segs=24))


def tablero_planta(zona):
    """Contorno del tablero de una zona: envolvente convexa de las casillas (cada una como un disco del tamaño de la
    diagonal del cubo más un margen: vale con cualquier giro), menos HOME y menos la base. Devuelve (contorno, patas)."""
    cs = [c for c in casillas().values() if c.zona == zona]
    r = P.arista * math.sqrt(2) / 2 + P.tab_margen
    hull = unary_union([Point(c.x, c.y).buffer(r, quad_segs=6) for c in cs]).convex_hull
    cont = hull.difference(zona_prohibida())
    if cont.geom_type == "MultiPolygon":
        cont = max(cont.geoms, key=lambda g: g.area)
    cont = cont.simplify(0.02)
    centros = MultiPoint([(c.x, c.y) for c in cs]).convex_hull            # patas bajo las casillas del borde
    patas = [(x, y) for x, y in list(centros.exterior.coords)[:-1]
             if cont.buffer(-P.tab_pata[0] / 2 - 1.0).contains(Point(x, y))]
    return cont, patas


def tablero(zona):
    """Tablero en posición de USO (z = 0 en la mesa, tapa en z = H). Tapa fina, nervio perimetral y nervios sobre la
    retícula de 50 mm (pasan justo por debajo de las casillas) y patas cónicas huecas bajo las casillas del borde.
    Se imprime boca abajo (tapa sobre la cama): sin soportes ni puentes."""
    cont, patas = tablero_planta(zona)
    H, e = P.H, P.tab_piel
    tn, hn = P.tab_nervio
    x0, y0, x1, y1 = cont.bounds
    red = [cont.difference(cont.buffer(-tn))]
    for v in np.arange(math.ceil(x0 / P.paso) * P.paso, x1, P.paso):
        red.append(LineString([(v, y0 - 5), (v, y1 + 5)]).buffer(tn / 2, cap_style=2))
    for v in np.arange(math.ceil(y0 / P.paso) * P.paso, y1, P.paso):
        red.append(LineString([(x0 - 5, v), (x1 + 5, v)]).buffer(tn / 2, cap_style=2))
    nervios = unary_union(red).intersection(cont)
    s = une(prisma(cont, H - e, H), prisma(nervios, H - e - hn, H - e))
    d1, d0, tp = P.tab_pata
    for x, y in patas:
        fuera = cq.Solid.makeCone(d0 / 2, d1 / 2, H - e)
        dentro = cq.Solid.makeCone(d0 / 2 - tp, d1 / 2 - tp, H - e - 0.02, pnt=cq.Vector(0, 0, -0.01))
        s = s.fuse(mover(fuera.cut(dentro), x, y))
    return s.clean()


def giro_cama(cont):
    """Giro en planta (grados) con el que el contorno ocupa menos cama; 0 si ya cabe sin girar."""
    from shapely import affinity
    mejor = (1e9, 0.0)
    for g in range(0, 180, 2):
        x0, y0, x1, y1 = affinity.rotate(cont, g, origin=(0, 0)).bounds
        lado = max(x1 - x0, y1 - y0)
        if g == 0 and lado <= P.cama:
            return 0.0
        mejor = min(mejor, (lado, float(g)))
    return mejor[1]


def tablero_imprimir(zona):
    """Tablero boca abajo, centrado y, si hace falta, girado en planta para que quepa en la cama."""
    cont, _ = tablero_planta(zona)
    return centrar(volcar(mover(tablero(zona), giro=giro_cama(cont)), P.H))


def centrar(shape):
    b = shape.BoundingBox()
    return shape.translate(cq.Vector(-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


# ---------------------------------------------------------------------------------------------------------------
# Catálogo de piezas
# ---------------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=None)
def pieza(nombre):
    """Sólido en posición de impresión (apoyado en z = 0, centrado en XY)."""
    if nombre == "calzo_realce":
        return centrar(calzo())
    if nombre == "pedestal_recogida":
        return pedestal(True)
    if nombre == "pedestal_pila":
        return pedestal(False)
    if nombre == "cubo":
        return cubo()
    if nombre in ("tablero_A", "tablero_B"):
        return tablero_imprimir(nombre[-1])
    raise KeyError(nombre)


# nombre: (unidades, grupo)
PIEZAS = {"calzo_realce": (4, "realce"), "pedestal_recogida": (3, "a"), "pedestal_pila": (1, "a"),
          "tablero_A": (1, "b"), "tablero_B": (1, "b"), "cubo": (4, "cubos")}
ROTULO = {"calzo_realce": "Calzo de realce", "pedestal_recogida": "Pedestal de recogida", "pedestal_pila": "Pedestal de pila",
          "tablero_A": "Tablero zona A", "tablero_B": "Tablero zona B", "cubo": "Cubo"}


def gramos(nombre):
    """Gramos de PETG. Las piezas de pared fina no llevan relleno: volumen × densidad × EXTRUSION (el laminador
    deposita algo menos que el volumen del modelo). El cubo macizo se estima con 2 paredes, 3 + 5 capas de suelo y
    techo y 15 % de relleno."""
    return volumen_impreso(nombre) * P.densidad / 1000.0 * EXTRUSION


def volumen_impreso(nombre):
    """Volumen (mm³) que se imprime: el del modelo, salvo en el cubo macizo (piel + 15 % de relleno)."""
    v = pieza(nombre).Volume()
    if nombre == "cubo" and P.cubo_macizo:
        a = P.arista
        piel = 4 * a * a * P.linea2 + a * a * (3 + 5) * P.capa
        v = piel + 0.15 * (v - piel)
    return v


def minutos_estimados(nombre):
    """Estimación propia del tiempo de impresión de UNA unidad, sin la preparación de la máquina: caudal medio
    efectivo y un tiempo fijo por capa (desplazamientos, retracciones y capa mínima). Constantes ajustadas con los
    laminados de Bambu Studio de estas mismas piezas (13/12/2026): acierta dentro de un ±15 %."""
    s = pieza(nombre)
    capas = s.BoundingBox().zlen / P.capa
    return volumen_impreso(nombre) / CAUDAL / 60.0 + capas * SEG_CAPA / 60.0


CAUDAL = 6.2       # mm³/s medios de volumen de modelo en piezas de pared fina
SEG_CAPA = 0.6     # s fijos por capa y pieza
PREPARACION = 5.5  # min por plato (calentar, nivelar, purgar)
EXTRUSION = 0.90   # gramos laminados / (volumen del modelo × densidad)


# ---------------------------------------------------------------------------------------------------------------
# Laminado opcional con la CLI de Bambu Studio (gramos y minutos reales)
# ---------------------------------------------------------------------------------------------------------------
BAMBU = Path(r"C:\Program Files\Bambu Studio\bambu-studio.exe")
BAMBU_PERFILES = BAMBU.parent / "resources" / "profiles" / "BBL"
BAMBU_MAQUINA, BAMBU_PROCESO, BAMBU_FILAMENTO = "Bambu Lab P1S 0.4 nozzle", "0.20mm Standard @BBL X1C", "Generic PETG"


def _perfil(tipo, nombre):
    """Perfil del sistema con sus padres (`inherits`) fusionados."""
    for f in (BAMBU_PERFILES / tipo).glob("*.json"):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if d.get("name") == nombre:
            base = _perfil(tipo, d["inherits"]) if d.get("inherits") else {}
            base.update({k: v for k, v in d.items() if k != "inherits"})
            return base
    raise KeyError(nombre)


def laminar(plato: list, tmp: Path, etiqueta: str) -> dict | None:
    """Lamina un plato [(nombre, unidades), ...] y devuelve {"g": gramos, "min": minutos} o None si no se puede."""
    if not BAMBU.exists():
        return None
    d = tmp / etiqueta
    d.mkdir(parents=True, exist_ok=True)
    stls = []
    for nombre, n in plato:
        for i in range(n):
            f = d / f"{nombre}_{i + 1}.stl"
            pieza(nombre).exportStl(str(f), 0.01, 0.1)
            stls.append(f)
    maq, pro, fil = _perfil("machine", BAMBU_MAQUINA), _perfil("process", BAMBU_PROCESO), None
    for cand in (BAMBU_FILAMENTO + " @BBL X1C", BAMBU_FILAMENTO):
        try:
            fil, fsys = _perfil("filament", cand), cand
            break
        except KeyError:
            continue
    pro.update({"enable_support": "0", "brim_type": "no_brim", "wall_loops": "2", "sparse_infill_density": "15%"})
    comp = [BAMBU_MAQUINA, "utillaje P1S"]
    for dd in (maq, pro):
        dd["curr_bed_type"] = "Textured PEI Plate"
    maq["printer_settings_id"], pro["print_settings_id"], fil["filament_settings_id"] = "utillaje P1S", "utillaje 0.20", ["utillaje PETG"]
    for dd in (pro, fil):
        dd["compatible_printers"], dd["compatible_printers_condition"] = comp, ""
    rutas = []
    for dd, nombre, hereda, fich in ((maq, "utillaje P1S", BAMBU_MAQUINA, "maquina.json"), (pro, "utillaje 0.20", BAMBU_PROCESO, "proceso.json"),
                                     (fil, "utillaje PETG", fsys, "filamento.json")):
        dd.update({"name": nombre, "from": "User", "inherits": hereda, "instantiation": "true"})
        (d / fich).write_text(json.dumps(dd, indent=1, ensure_ascii=False), encoding="utf-8")
        rutas.append(d / fich)
    cmd = [str(BAMBU), "--load-settings", f"{rutas[0]};{rutas[1]}", "--load-filaments", str(rutas[2]), "--arrange", "1", "--orient", "0",
           "--slice", "0", "--outputdir", str(d), "--export-3mf", "plato.3mf"] + [str(s) for s in stls]
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=1800, errors="replace")
    except Exception:
        return None
    f3 = d / "plato.3mf"
    if not f3.exists():
        return None
    with zipfile.ZipFile(f3) as z:
        if "Metadata/slice_info.config" not in z.namelist():
            return None
        t = z.read("Metadata/slice_info.config").decode("utf-8", "replace")
    seg = sum(float(m) for m in re.findall(r'key="prediction" value="([\d.]+)"', t))
    g = sum(float(m) for m in re.findall(r'key="weight" value="([\d.]+)"', t))
    platos = len(re.findall(r"<plate>", t))
    return {"g": g, "min": seg / 60.0, "platos": platos} if seg > 0 else None


# platos de impresión propuestos
PLATOS = {
    "realce": [("calzo_realce", 4)],
    "cubos": [("cubo", 4)],
    "pedestales": [("pedestal_recogida", 3), ("pedestal_pila", 1)],
    "tablero_A": [("tablero_A", 1)],
    "tablero_B": [("tablero_B", 1)],
    "todo_a": [("calzo_realce", 4), ("cubo", 4), ("pedestal_recogida", 3), ("pedestal_pila", 1)],
}
LAMINADO: dict = {}   # resultados de `--laminar` de esta ejecución


def cifras(plato):
    """(gramos, minutos, origen) de un plato: laminado si se ha hecho en esta ejecución; si no, estimación propia."""
    if LAMINADO.get(plato):
        r = LAMINADO[plato]
        return r["g"], r["min"], "laminado"
    g = sum(gramos(n) * k for n, k in PLATOS[plato])
    t = PREPARACION + sum(minutos_estimados(n) * k for n, k in PLATOS[plato])
    return g, t, "estimado"


def texto_cifras(plato):
    g, t, o = cifras(plato)
    t = round(t)
    return f"{g:.0f} g · {int(t // 60)} h {int(t % 60):02d} min ({o})" if t >= 60 else f"{g:.0f} g · {t:.0f} min ({o})"


# ---------------------------------------------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------------------------------------------
def voladizos(shape, limite=44.0):
    """Área (mm²) de las caras que piden soporte en la orientación de impresión: miran hacia abajo con menos de
    `limite` grados respecto de la horizontal y no están sobre la cama. Con sus caras a 45° o más, da 0."""
    vs, ts = shape.tessellate(0.05, 0.2)
    v = np.array([[p.x, p.y, p.z] for p in vs])
    t = np.array(ts)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    area = np.linalg.norm(n, axis=1) / 2
    nz = n[:, 2] / np.maximum(2 * area, 1e-12)
    zmin = np.minimum(np.minimum(a[:, 2], b[:, 2]), c[:, 2])
    zmax = np.maximum(np.maximum(a[:, 2], b[:, 2]), c[:, 2])
    malo = (nz < -math.cos(math.radians(limite))) & (zmax > 0.05)
    vol = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)
    return float(area[malo].sum()), vol, (float(zmin[malo].min()) if malo.any() else None)


def huella_base_solida():
    """Cara inferior de la base en planta: rectángulo con esquinas R10 menos el hueco central."""
    x0, x1, y0, y1 = P.base
    return rect_redondo(x0, y0, x1, y1, P.base_r).difference(rect_redondo(-P.hueco, -P.hueco, P.hueco, P.hueco, P.hueco_r))


def calzo_en_escena(esq):
    from shapely import affinity
    x, y, g = esq
    h, lab = calzo_planta()
    f = lambda p: affinity.translate(affinity.rotate(p, g, origin=(0, 0)), x, y)  # noqa: E731
    return f(h), f(lab)


def pie_en_escena(c: Casilla):
    from shapely import affinity
    return affinity.translate(affinity.rotate(Polygon(ocho(*_ped_secciones()[0])), c.psi, origin=(0, 0)), c.x, c.y)


def validar(laminar_tambien=False) -> bool:
    ok = True

    def chk(cond, txt):
        nonlocal ok
        ok &= bool(cond)
        print(f"  [{'OK' if cond else 'FALLO'}] {txt}")

    print(f"Parámetros: realce R = {P.realce:g} mm · H = {P.H:g} mm (mínimo absoluto {P.H_min:g}) · cubo {P.arista:g} mm")
    print(f"  Punta de los dedos sobre la mesa: {P.punta_d2_0 + P.realce:g} + d2 → {P.punta_d2_0 + P.realce + P.d2_coger:g} mm al coger "
          f"(d2 = {P.d2_coger:g}), {P.punta_d2_0 + P.realce + P.d2_min:g} mm con d2 = {P.d2_min:g}")
    print("\nPiezas (posición de impresión):")
    print(f"  {'pieza':20s} {'ud':>2s} {'X':>6s} {'Y':>6s} {'Z':>6s} {'cm³':>6s} {'g/ud':>6s} {'min/ud*':>8s}  comprobaciones")
    for nombre, (n, _) in PIEZAS.items():
        s = pieza(nombre)
        b = s.BoundingBox()
        area, vol_malla, z_malo = voladizos(s)
        fallos = []
        if not s.isValid():
            fallos.append("sólido NO válido")
        if len(s.Solids()) != 1:
            fallos.append(f"{len(s.Solids())} sólidos")
        if abs(vol_malla - s.Volume()) > 0.02 * s.Volume():
            fallos.append("malla mal orientada")
        if max(b.xlen, b.ylen) > P.cama + 1e-6:
            fallos.append("no cabe en la cama")
        if abs(b.zmin) > 1e-6:
            fallos.append("no apoya en z = 0")
        if area > 0.5:
            fallos.append(f"voladizo de {area:.1f} mm² desde z = {z_malo:.1f}")
        ok &= not fallos
        print(f"  {nombre:20s} {n:2d} {b.xlen:6.1f} {b.ylen:6.1f} {b.zlen:6.1f} {s.Volume() / 1000:6.2f} {gramos(nombre):6.1f} "
              f"{minutos_estimados(nombre):8.0f}  {'OK: válido, cabe en 250 × 250, sin voladizos' if not fallos else 'FALLO: ' + '; '.join(fallos)}")
    print(f"  * estimación propia por unidad, sin los ~{PREPARACION:g} min de preparación de cada plato")

    print("\nRealce:")
    suelo = huella_base_solida()
    hueco = rect_redondo(-P.hueco, -P.hueco, P.hueco, P.hueco, P.hueco_r)
    x0, x1, y0, y1 = P.base
    redonda = rect_redondo(x0, y0, x1, y1, P.base_r)
    for esq in esquinas_base():
        h, lab = calzo_en_escena(esq)
        bajo = h.intersection(redonda)
        chk(bajo.difference(suelo.buffer(0.05)).area < 0.5 and h.distance(hueco) > 5.0,
            f"calzo en ({esq[0]:g}; {esq[1]:g}): apoya en losa maciza ({bajo.intersection(suelo).area:.0f} mm²) y queda a {h.distance(hueco):.1f} mm del hueco central")
        chk(lab.intersection(redonda).area < 1e-6, "  los labios quedan por fuera de la base")
    chk(math.hypot(P.motor_z[0], P.motor_z[1]) + P.motor_z[2] <= P.motor_z_barrido + 0.5 < P.hueco,
        f"el motor de Z barre r = {P.motor_z_barrido:g} mm dentro del hueco de ±{P.hueco:g}; holgura a la mesa en el CAD: "
        f"{P.motor_z[3]:g} mm sin realce → {P.motor_z[3] + P.realce:g} mm con R = {P.realce:g}")

    print("\nCubo:")
    if not P.cubo_macizo:
        f = flecha_cara_cubo()
        chk(f < 0.25, f"cara de agarre: flecha ≤ {f:.2f} mm con {P.fuerza_mordaza:g} N (franja biapoyada de {P.cubo_pared:g} mm, sin efecto placa)")
    chk(P.arista + 2 * P.guia[2] < 2 * P.dedo[0], f"el cubo ({P.arista:g}) cabe entre los dedos abiertos ({2 * P.dedo[0]:g})")

    print("\nConcepto (a), pedestales:")
    cs = casillas()
    prohibida = zona_prohibida()
    cab = _ped_secciones()[1]
    chk(P.H >= P.H_min, f"H = {P.H:g} ≥ mínimo {P.H_min:g}")
    chk(P.ped_circulo < P.paso, f"pie inscrito en Ø{P.ped_circulo:g} < {P.paso:g}: dos pedestales vecinos no se tocan con ningún giro")
    chk(cab[0] + 2.0 <= P.dedo[0], f"cabeza de {2 * cab[0]:g} mm en la dirección de cierre: {P.dedo[0] - cab[0]:.1f} mm de margen a cada dedo abierto "
        f"(con d2 = {P.d2_min:g} la punta baja {P.H - (P.punta_d2_0 + P.realce + P.d2_min):.1f} mm por debajo de la repisa)")
    chk(P.guia[0] < P.punta_libre - 2.0 and P.arista / 2 + P.guia[2] > P.dedo[2] / 2,
        f"las guías ({P.guia[0]:g} mm de alto) quedan fuera del dedo (±{P.dedo[2] / 2:g}) y por debajo de su punta")
    dentro = P.ped_boca / 2 if P.cubo_macizo else max(P.arista / 2 - P.cubo_pared - P.cubo_labio, P.ped_boca / 2)
    pisa = P.arista / 2 - P.cubo_chaflan - dentro
    chk(pisa >= 1.5, f"el borde de la boca del cubo pisa {pisa:.1f} mm de cada repisa (boca del pedestal de {P.ped_boca:g} mm)")
    for n in P.recogida + (P.pila,):
        pie = pie_en_escena(cs[n])
        chk(pie.distance(prohibida) > 0, f"pedestal en {n}: a {pie.distance(prohibida):.0f} mm de HOME/base")
    dmin = min(math.hypot(cs[n].x - cs[P.pila].x, cs[n].y - cs[P.pila].y) for n in P.recogida)
    need = P.pinza_radio + P.arista * math.sqrt(2) / 2
    chk(dmin >= need, f"pila ({P.pila}) a {dmin:.0f} mm de la recogida más cercana (≥ {need:.0f}: el cuerpo de la pinza no toca la pila)")

    print("\nConcepto (b), tableros:")
    for zona in "AB":
        cont, patas = tablero_planta(zona)
        x0, y0, x1, y1 = cont.bounds
        dentro = [c for c in cs.values() if c.zona == zona]
        cubre = all(cont.contains(Point(c.x, c.y).buffer(P.arista * math.sqrt(2) / 2)) for c in dentro)
        chk(cubre, f"tablero {zona}: {x1 - x0:.0f} × {y1 - y0:.0f} mm, {cont.area / 100:.0f} cm², {len(patas)} patas; cubre sus {len(dentro)} casillas con cualquier giro")
        chk(cont.intersection(prohibida).area < 1e-6, f"tablero {zona}: fuera de HOME (+{P.tab_home_holgura:g}) y de la base (+{P.tab_base_holgura:g}); "
            f"distancia al círculo HOME {cont.distance(Point(P.home[0], P.home[1]).buffer(P.home[2])):.1f} mm")
    for zona in "AB":
        fuera = fuera_de_plantilla(zona)
        if fuera is None:
            print(f"  [AVISO] tablero {zona}: no se ha podido comparar con la plantilla de papel de mapa_mesa.py")
        elif fuera:
            print(f"  [AVISO] tablero {zona}: la plantilla de papel A4 del mapa (277 × 190) no cubre {', '.join(fuera)}")
        else:
            print(f"  [OK] tablero {zona}: la plantilla de papel A4 del mapa cubre todas sus casillas")
    print(f"  [AVISO] en el tablero los dedos chocan con la tapa si Z baja de d2 = {P.H + P.punta_libre - P.punta_d2_0 - P.realce - P.punta_libre:g} mm "
          f"(el límite blando es {P.d2_min:g})")

    if laminar_tambien:
        print("\nLaminado con Bambu Studio (P1S 0,4 · 0,20 Standard · Generic PETG · 2 paredes · sin soportes ni borde):")
        if not BAMBU.exists():
            print("  Bambu Studio no está instalado: se dejan las estimaciones.")
        else:
            with tempfile.TemporaryDirectory(prefix="utillaje_") as td:
                for plato in PLATOS:
                    r = laminar(PLATOS[plato], Path(td), plato)
                    LAMINADO[plato] = r
                    desc = " + ".join(f"{k} × {n}" for n, k in PLATOS[plato])
                    if r:
                        ge = sum(gramos(n) * k for n, k in PLATOS[plato])
                        te = PREPARACION + sum(minutos_estimados(n) * k for n, k in PLATOS[plato])
                        print(f"  {plato:11s} {desc:55s} {r['g']:6.1f} g  {r['min']:6.0f} min  ({r['platos']} plato)   [estimación propia: {ge:.1f} g, {te:.0f} min]")
                    else:
                        print(f"  {plato:11s} {desc:55s} no se pudo laminar")
    print("\nResumen por plato de impresión:")
    for plato in PLATOS:
        print(f"  {plato:11s} {texto_cifras(plato)}")
    print("\nRESULTADO:", "todo correcto" if ok else "HAY FALLOS")
    return ok


def exportar(carpeta: Path):
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre in PIEZAS:
        f = carpeta / f"{nombre}_imprimir.stp"
        pieza(nombre).exportStep(str(f))
        print(f"  {f}  ({f.stat().st_size / 1024:.0f} kB)")


# ---------------------------------------------------------------------------------------------------------------
# Render: VTK fuera de pantalla (proyección paralela, aristas vivas) + rótulos con matplotlib
# ---------------------------------------------------------------------------------------------------------------
COL = {"calzo": "#e8792b", "ped": "#3d7ebf", "pila": "#2a9d8f", "tabA": "#5b8fc9", "tabB": "#d99040", "base": "#c9cdd2",
       "motor": "#6d7178", "mesa": "#f4f1ea", "dedo": "#8a8f98", "cama": "#3a3d42",
       "cubos": ("#f2c230", "#d9534f", "#5cb85c", "#9b6bc7")}
SS = 2   # sobremuestreo del render


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


class Escena:
    def __init__(self):
        self.actores = []
        self.esquinas = []

    def _registra(self, actor, cuenta=True):
        self.actores.append(actor)
        if cuenta:
            b = actor.GetBounds()
            self.esquinas += [(b[i], b[j], b[k]) for i in (0, 1) for j in (2, 3) for k in (4, 5)]

    def add(self, shape, color, aristas=True, cuenta=True, brillo=1.0):
        import vtk
        vs, ts = shape.tessellate(0.06, 0.25)
        pts = vtk.vtkPoints()
        for p in vs:
            pts.InsertNextPoint(p.x, p.y, p.z)
        cel = vtk.vtkCellArray()
        for t in ts:
            cel.InsertNextCell(3, t)
        pd = vtk.vtkPolyData()
        pd.SetPoints(pts)
        pd.SetPolys(cel)
        lim = vtk.vtkCleanPolyData()
        lim.SetInputData(pd)
        lim.Update()
        nor = vtk.vtkPolyDataNormals()
        nor.SetInputConnection(lim.GetOutputPort())
        nor.SetFeatureAngle(28)
        nor.SplittingOn()
        nor.ConsistencyOff()
        nor.AutoOrientNormalsOff()
        m = vtk.vtkPolyDataMapper()
        m.SetInputConnection(nor.GetOutputPort())
        a = vtk.vtkActor()
        a.SetMapper(m)
        pr = a.GetProperty()
        pr.SetColor(*[min(1.0, c * brillo) for c in _rgb(color)])
        pr.SetAmbient(0.32)
        pr.SetDiffuse(0.72)
        pr.SetSpecular(0.06)
        self._registra(a, cuenta)
        if aristas:
            fe = vtk.vtkFeatureEdges()
            fe.SetInputConnection(lim.GetOutputPort())
            fe.BoundaryEdgesOn()
            fe.FeatureEdgesOn()
            fe.ManifoldEdgesOff()
            fe.NonManifoldEdgesOff()
            fe.SetFeatureAngle(24)
            fe.ColoringOff()
            me = vtk.vtkPolyDataMapper()
            me.SetInputConnection(fe.GetOutputPort())
            ae = vtk.vtkActor()
            ae.SetMapper(me)
            ae.GetProperty().SetColor(0.13, 0.13, 0.15)
            ae.GetProperty().SetLineWidth(1.1 * SS)
            ae.GetProperty().LightingOff()
            self._registra(ae, False)
        return self

    def linea(self, pts, color, ancho=1.0, cerrar=False):
        """Polilínea 3D (dibujos sobre la mesa)."""
        import vtk
        pts = list(pts) + ([pts[0]] if cerrar else [])
        vp = vtk.vtkPoints()
        for p in pts:
            vp.InsertNextPoint(*p)
        cel = vtk.vtkCellArray()
        cel.InsertNextCell(len(pts))
        for i in range(len(pts)):
            cel.InsertCellPoint(i)
        pd = vtk.vtkPolyData()
        pd.SetPoints(vp)
        pd.SetLines(cel)
        m = vtk.vtkPolyDataMapper()
        m.SetInputData(pd)
        a = vtk.vtkActor()
        a.SetMapper(m)
        a.GetProperty().SetColor(*_rgb(color))
        a.GetProperty().SetLineWidth(ancho * SS)
        a.GetProperty().LightingOff()
        self._registra(a, False)
        return self

    def render(self, vista, tam=(1200, 900), margen=0.05, arriba=(0, 0, 1)):
        """Devuelve (imagen RGB, proy) con proy(p3d) -> píxel (x, y) de la imagen."""
        import vtk
        from vtk.util.numpy_support import vtk_to_numpy
        vtk.vtkMapper.SetResolveCoincidentTopologyToPolygonOffset()
        W, Hh = tam[0] * SS, tam[1] * SS
        rw = vtk.vtkRenderWindow()
        rw.SetOffScreenRendering(1)
        rw.SetSize(W, Hh)
        ren = vtk.vtkRenderer()
        ren.SetBackground(1, 1, 1)
        ren.AutomaticLightCreationOff()
        rw.AddRenderer(ren)
        for a in self.actores:
            ren.AddActor(a)
        kit = vtk.vtkLightKit()
        kit.SetKeyLightIntensity(0.85)
        kit.SetKeyLightWarmth(0.5)
        kit.SetFillLightWarmth(0.5)
        kit.SetBackLightWarmth(0.5)
        kit.SetHeadLightWarmth(0.5)
        kit.SetKeyToFillRatio(2.2)
        kit.SetKeyToHeadRatio(2.5)
        kit.AddLightsToRenderer(ren)
        cam = ren.GetActiveCamera()
        cam.ParallelProjectionOn()
        esq = np.array(self.esquinas)
        c = (esq.min(0) + esq.max(0)) / 2
        diag = float(np.linalg.norm(esq.max(0) - esq.min(0))) + 1.0
        v = np.asarray(vista, float)
        v /= np.linalg.norm(v)
        cam.SetFocalPoint(*c)
        cam.SetPosition(*(c + v * diag * 3))
        cam.SetViewUp(*arriba)
        cam.OrthogonalizeViewUp()
        up = np.array(cam.GetViewUp())
        der = np.cross(-v, up)
        u, w = esq @ der, esq @ up
        cu, cw = (u.min() + u.max()) / 2, (w.min() + w.max()) / 2
        c = c + der * (cu - c @ der) + up * (cw - c @ up)
        escala = max((w.max() - w.min()) / 2, (u.max() - u.min()) / 2 * Hh / W) * (1 + margen)
        cam.SetFocalPoint(*c)
        cam.SetPosition(*(c + v * diag * 3))
        cam.SetParallelScale(escala)
        ren.ResetCameraClippingRange()
        rw.Render()
        w2i = vtk.vtkWindowToImageFilter()
        w2i.SetInput(rw)
        w2i.Update()
        im = w2i.GetOutput()
        arr = vtk_to_numpy(im.GetPointData().GetScalars()).reshape(Hh, W, -1)[::-1, :, :3].astype(float)
        arr = arr.reshape(tam[1], SS, tam[0], SS, 3).mean((1, 3)) / 255.0

        def proy(p):
            p = np.asarray(p, float)
            return (tam[0] / 2 + (p @ der - c @ der) / escala * tam[1] / 2, tam[1] / 2 - (p @ up - c @ up) / escala * tam[1] / 2)
        return arr, proy


# --- rótulos -------------------------------------------------------------------------------------------------------
DPI = 130


def _es(txt):
    """Coma decimal en los rótulos."""
    return re.sub(r"(\d)\.(\d)", r"\1,\2", txt)


def panel(fig, rect, escena, vista, titulo=None, pie=None, **kw):
    """Renderiza la escena al tamaño exacto del hueco `rect` de la figura. Devuelve (ax, proy)."""
    w, h = fig.get_size_inches()
    tam = (int(round(rect[2] * w * DPI)), int(round(rect[3] * h * DPI)))
    img, proy = escena.render(vista, tam, **kw)
    ax = fig.add_axes(rect)
    ax.imshow(img, interpolation="nearest")
    ax.set_xlim(0, tam[0])
    ax.set_ylim(tam[1], 0)
    ax.axis("off")
    if titulo:
        ax.set_title(_es(titulo), fontsize=12.5, weight="bold", loc="left", pad=6)
    if pie:
        ax.text(0.0, -0.015, _es(pie), transform=ax.transAxes, fontsize=9.6, va="top", ha="left", linespacing=1.4, color="#222222")
    return ax, proy


def cota(ax, proy, a, b, texto, desde=None, lado=(0, 0), color="#b00020", fs=9.5):
    """Cota entre los puntos 3D a y b. `desde` = (o1, o2): puntos de la pieza de donde salen las líneas de referencia.
    `lado` desplaza el texto (px)."""
    pa, pb = np.array(proy(a)), np.array(proy(b))
    for o, q in zip(desde or (), (pa, pb)):
        if o is not None:
            po = np.array(proy(o))
            ax.plot([po[0], q[0]], [po[1], q[1]], color=color, lw=0.6, zorder=8)
    ax.annotate("", xy=pa, xytext=pb, arrowprops=dict(arrowstyle="<|-|>", color=color, lw=1.0, shrinkA=0, shrinkB=0, mutation_scale=9), zorder=9)
    m = (pa + pb) / 2 + np.array(lado, float)
    ax.text(m[0], m[1], _es(texto), fontsize=fs, color=color, ha="center", va="center", zorder=10,
            bbox=dict(fc="white", ec="none", alpha=0.88, pad=1.2))


def rotulo(ax, proy, p, texto, dxy, color="#111111", fs=9.5, ha=None):
    q = np.array(proy(p))
    t = q + np.array(dxy, float)
    ax.annotate(_es(texto), xy=q, xytext=t, fontsize=fs, color=color, ha=ha or ("left" if dxy[0] >= 0 else "right"), va="center", zorder=10,
                arrowprops=dict(arrowstyle="-", color=color, lw=0.8, shrinkA=2, shrinkB=1),
                bbox=dict(fc="white", ec="none", alpha=0.88, pad=1.5))
    ax.plot([q[0]], [q[1]], marker="o", ms=3, color=color, zorder=10)


# --- elementos de la escena -----------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def base_esquema():
    """Base del robot esquemática: caja de 250 × 230 × 80 con sus paredes, la losa y el hueco central."""
    x0, x1, y0, y1 = P.base
    R = P.realce
    fuera = rect_redondo(x0, y0, x1, y1, P.base_r)
    dentro = fuera.buffer(-P.base_pared)
    hueco = rect_redondo(-P.hueco, -P.hueco, P.hueco, P.hueco, P.hueco_r)
    return une(prisma(fuera.difference(hueco), R, R + P.base_suelo), prisma(fuera.difference(dentro), R + P.base_suelo, R + P.base_alto),
               prisma(fuera, R + P.base_alto, R + P.base_alto + 8))


def torre_esquema():
    """Plato giratorio y arranque de las columnas, solo como referencia visual."""
    z = P.realce + P.base_alto + 8
    s = cq.Solid.makeCylinder(66, 26, cq.Vector(0, 0, z))
    for x, y in ((-14, -48), (-48, 14), (48, -14), (14, 48)):
        s = s.fuse(cq.Solid.makeCylinder(6, 45, cq.Vector(x, y, z + 26)))
    return s


def dedos(c: Casilla | None = None, z=0.0, abiertos=True):
    """Los dos dedos de la pinza (6 × 19 mm) con la punta en z."""
    d0, dt, dw = P.dedo
    d0 = d0 if abiertos else P.arista / 2
    out = []
    for sg in (-1, 1):
        b = cq.Workplane("XY").box(dt, dw, 42, centered=(True, True, False)).val().translate(cq.Vector(sg * (d0 + dt / 2), 0, z))
        out.append(mover(b, c.x, c.y, giro=c.psi) if c else b)
    return out


def mesa_y_mapa(esc: Escena, xr=(-400, 190), yr=(-265, 300), casillas_on=True):
    """Mesa con el dibujo del mapa: retícula de 50 mm, casillas, círculo HOME y huella de la base."""
    esc.add(cq.Workplane("XY").box(xr[1] - xr[0], yr[1] - yr[0], 2, centered=False).val().translate(cq.Vector(xr[0], yr[0], -2)),
            COL["mesa"], aristas=False)
    z = 0.25
    for x in np.arange(-350, 1, 50):
        esc.linea([(x, yr[0] + 5, z), (x, yr[1] - 5, z)], "#d6d2c8", 0.6)
    for y in np.arange(-250, 251, 50):
        esc.linea([(xr[0] + 5, y, z), (min(-20, xr[1] - 5), y, z)], "#d6d2c8", 0.6)
    hx, hy, hr = P.home
    th = np.linspace(0, 2 * np.pi, 73)
    esc.linea([(hx + hr * math.cos(t), hy + hr * math.sin(t), z) for t in th], "#b00020", 1.8)
    if casillas_on:
        casillas_dibujo(esc, z, None)


def home_en_alto(esc: Escena):
    """Círculo HOME repetido a la altura de la tapa (con generatrices): en perspectiva el tablero parece pisarlo."""
    hx, hy, hr = P.home
    th = np.linspace(0, 2 * np.pi, 73)
    esc.linea([(hx + hr * math.cos(a), hy + hr * math.sin(a), P.H) for a in th], "#b00020", 1.4)
    for a in np.arange(0, 2 * np.pi, np.pi / 6):
        x, y = hx + hr * math.cos(a), hy + hr * math.sin(a)
        esc.linea([(x, y, 0.25), (x, y, P.H)], "#b00020", 0.7)


def casillas_dibujo(esc: Escena, z, color):
    h = P.arista / 2
    for c in casillas().values():
        col = color or ("#1f5fa8" if c.zona == "A" else "#c05a00")
        cs, sn = math.cos(math.radians(c.psi)), math.sin(math.radians(c.psi))
        esc.linea([(c.x + a * cs - b * sn, c.y + a * sn + b * cs, z) for a, b in ((-h, -h), (h, -h), (h, h), (-h, h))], col, 1.3, cerrar=True)


def robot_en_escena(esc: Escena):
    esc.add(base_esquema(), COL["base"])
    esc.add(torre_esquema(), "#b4b9c0")
    for x, y, g in esquinas_base():
        esc.add(mover(calzo(), x, y, giro=g), COL["calzo"])


def cubos_en(esc: Escena, nombres, z):
    cs = casillas()
    for i, n in enumerate(nombres):
        esc.add(mover(cubo_uso(), cs[n].x, cs[n].y, z, giro=cs[n].psi), COL["cubos"][i % 4])


def a_cama(zona, x, y, z):
    """Punto del tablero (marco de uso) en el marco de impresión (boca abajo y centrado; sin giro en planta)."""
    b = tablero_planta(zona)[0].bounds
    return (x - (b[0] + b[2]) / 2, -y + (b[1] + b[3]) / 2, P.H - z)


# --- figuras --------------------------------------------------------------------------------------------------------
VISTA_MESA = (0.62, -0.25, 0.74)    # desde detrás del robot, como se mira el mapa: −X hacia arriba, +Y a la derecha


def _fig(ancho, alto):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(ancho, alto), dpi=DPI)
    fig.patch.set_facecolor("white")
    return plt, fig


def _guarda(plt, fig, ruta, titulo, nota=None):
    fig.text(0.008, 0.985, _es(titulo), fontsize=15, weight="bold", ha="left", va="top")
    if nota:
        fig.text(0.008, 0.012, _es(nota), fontsize=9.6, color="#222222", ha="left", va="bottom", linespacing=1.45)
    fig.savefig(ruta, dpi=DPI, facecolor="white")
    plt.close(fig)
    print("  ", ruta)


def fig_conjunto(ruta):
    plt, fig = _fig(17.5, 8.3)
    cs = casillas()
    x0, x1, y0, y1 = P.base
    hx, hy, hr = P.home
    # (a)
    e = Escena()
    mesa_y_mapa(e)
    robot_en_escena(e)
    for n in P.recogida:
        e.add(mover(pedestal(True), cs[n].x, cs[n].y, giro=cs[n].psi), COL["ped"])
    e.add(mover(pedestal(False), cs[P.pila].x, cs[P.pila].y, giro=cs[P.pila].psi), COL["pila"])
    cubos_en(e, P.recogida, P.H)
    ax, proy = panel(fig, [0.004, 0.155, 0.493, 0.745], e, VISTA_MESA, "Concepto (a): pedestales individuales",
                     f"3 pedestales de recogida + 1 de pila sobre las casillas del mapa (aquí {', '.join(P.recogida)} y {P.pila}); se cambian de casilla sin reimprimir.\n"
                     f"Los cuatro: {texto_cifras('pedestales')}. Se fijan a la mesa con cinta de doble cara por la brida del pie.", margen=0.02)
    rotulo(ax, proy, (x1 - 6, y0, P.realce / 2), f"calzo de realce ×4 (+{P.realce:g} mm)", (-40, 42), "#b85a14")
    c = cs[P.recogida[0]]
    rotulo(ax, proy, (c.x, c.y - 20, P.H * 0.5), f"pedestal de recogida ×3\napoyo del cubo a H = {P.H:g} mm", (-30, 105), "#1f5fa8", ha="center")
    c = cs[P.pila]
    rotulo(ax, proy, (c.x, c.y + 14, P.H), "pedestal de pila ×1\n(sin guías)", (90, 60), "#1b7a6f")
    rotulo(ax, proy, (hx, hy + hr, 0), "HOME: la pinza baja aquí;\nlibre, sin plataforma", (60, -34), "#b00020")
    rotulo(ax, proy, (150, 60, P.realce + P.base_alto + 8), "base del robot\n(esquema 250 × 230)", (120, 50), "#444444")
    # (b)
    e = Escena()
    mesa_y_mapa(e)
    robot_en_escena(e)
    e.add(tablero("A"), COL["tabA"])
    e.add(tablero("B"), COL["tabB"])
    casillas_dibujo(e, P.H + 0.3, "#ffffff")
    home_en_alto(e)
    cubos_en(e, P.recogida, P.H)
    gA, gB = cifras("tablero_A")[0], cifras("tablero_B")[0]
    ax, proy = panel(fig, [0.503, 0.155, 0.493, 0.745], e, VISTA_MESA, "Concepto (b): un tablero por zona",
                     "Mesa ligera con el contorno de las casillas de la zona; encima se pega el papel del mapa recortado a ras.\n"
                     f"Tablero A: {texto_cifras('tablero_A')}. Tablero B: {texto_cifras('tablero_B')}. Los dos: {gA + gB:.0f} g.", margen=0.02)
    ca, _ = tablero_planta("A")
    cb, _ = tablero_planta("B")
    rotulo(ax, proy, (-150, ca.bounds[1] + 28, P.H), f"tablero A (codo +)\n{ca.bounds[2] - ca.bounds[0]:.0f} × {ca.bounds[3] - ca.bounds[1]:.0f} mm · H = {P.H:g}", (-20, 105), "#1f5fa8", ha="center")
    rotulo(ax, proy, (-150, cb.bounds[3] - 12, P.H), f"tablero B (codo −)\n{cb.bounds[2] - cb.bounds[0]:.0f} × {cb.bounds[3] - cb.bounds[1]:.0f} mm", (70, 70), "#a04a00")
    rotulo(ax, proy, (hx, hy - hr, P.H), f"HOME libre: el tablero B pasa a {distancia_home('B'):.0f} mm", (-70, -40), "#b00020")
    rotulo(ax, proy, (x1 - 6, y0, P.realce / 2), f"calzo de realce ×4 (+{P.realce:g} mm)", (-40, 42), "#b85a14")
    _guarda(plt, fig, ruta, f"Utillaje propuesto: realce de la base (+{P.realce:g} mm), plataforma de cubos (dos conceptos) y cubos de {P.arista:g} mm",
            "Vista desde detrás del robot, como se mira el mapa de mesa. Casillas del mapa dibujadas sobre la mesa (azul: zona A; naranja: zona B); geometría nominal del CAD.\n"
            f"Común a los dos conceptos: realce (4 calzos), {texto_cifras('realce')} · 4 cubos huecos, {texto_cifras('cubos')}.")


def fig_realce(ruta):
    from matplotlib.patches import Circle, Polygon as MPoly, Rectangle
    plt, fig = _fig(17.5, 9.0)
    R = P.realce
    o = P.labio_holgura + P.labio_grosor
    L, W = P.calzo_largo, P.calzo_ancho
    zt = R + P.labio_alto
    x0, x1, y0, y1 = P.base
    # 1) el calzo, visto desde dentro de la esquina
    e = Escena().add(calzo(), COL["calzo"])
    ax, proy = panel(fig, [0.004, 0.455, 0.37, 0.445], e, (0.6, 0.62, 0.5), "Calzo de esquina (así se imprime; los 4 son iguales)", margen=0.62)
    cota(ax, proy, (-o, -o, zt + 7), (L, -o, zt + 7), f"{L + o:.0f}", desde=((-o, -o, zt), (L, -o, zt)), lado=(0, -12))
    cota(ax, proy, (L + 7, -o, 0), (L + 7, W, 0), f"{W + o:.0f}", desde=((L, -o, 0), (L, W, 0)), lado=(-14, 10))
    cota(ax, proy, (W, L + 7, 0), (W, L + 7, R), f"R = {R:g}", desde=((W, L, 0), (W, L, R)), lado=(-4, 20))
    cota(ax, proy, (-o, L + 6, R), (-o, L + 6, zt), f"labio {P.labio_alto:g}", desde=((-o, L - 1.5, R), (-o, L - 1.5, zt)), lado=(34, 0))
    rotulo(ax, proy, (W * 0.45, L * 0.62, R), f"nervios de {P.linea2:g} mm hasta R:\naquí apoya la base", (150, -150), ha="center")
    rotulo(ax, proy, (W * 0.5, W * 0.5, P.calzo_piel), f"fondo de {P.calzo_piel:g} mm (sobre la mesa)", (-10, 120), ha="center")
    rotulo(ax, proy, (L * 0.55, -o + 0.8, zt), f"labios de {P.labio_grosor:g} mm\npor fuera de la base\n({P.labio_holgura:g} de holgura)", (-225, -30), ha="left")
    # 2) colocado, visto desde fuera
    e = Escena()
    e.add(cq.Workplane("XY").box(170, 150, 2, centered=False).val().translate(cq.Vector(-100, -140, -2)), COL["mesa"], aristas=False)
    cajon = cq.Workplane("XY").box(120, 95, 46, centered=False).val().translate(cq.Vector(-80, -120, 0))
    e.add(base_esquema().intersect(cajon), COL["base"])
    e.add(mover(calzo(), x0, y0), COL["calzo"])
    ax, proy = panel(fig, [0.004, 0.035, 0.37, 0.36], e, (-0.6, -0.72, 0.36), "Colocado en la esquina (−72,5; −115), visto desde fuera", margen=0.12)
    cota(ax, proy, (x0 + L + 8, y0 - o, 0), (x0 + L + 8, y0 - o, R), f"{R:g} mm", desde=((x0 + L, y0 - o, 0), (x0 + L, y0 - o, R)), lado=(32, 0))
    rotulo(ax, proy, (x0 + 2.9, y0 + 2.9, R + 9), "esquina R10 de la base a la vista:\nno tapa la marca roja del mapa", (-60, -105), ha="center")
    rotulo(ax, proy, (x0 + 34, y0, R + 30), "base del robot (cortada)", (110, -86), "#444444")
    rotulo(ax, proy, (x0 - o, y0 + 30, R + 4), "labio", (-60, 46))
    # 3) planta de la cara inferior (misma orientación que el mapa: −X arriba, +Y a la derecha)
    ax = fig.add_axes([0.385, 0.065, 0.35, 0.835])
    uv = lambda g: np.array(g.coords)[:, ::-1] * (1, -1)  # noqa: E731
    suelo = huella_base_solida()
    hueco = rect_redondo(-P.hueco, -P.hueco, P.hueco, P.hueco, P.hueco_r)
    ax.add_patch(MPoly(uv(suelo.exterior), closed=True, fc="#dfe2e6", ec="#333333", lw=1.2))
    for i in suelo.interiors:
        ax.add_patch(MPoly(uv(i), closed=True, fc="white", ec="#333333", lw=1.2))
    mx, my, mr, hol = P.motor_z
    ax.add_patch(Circle((0, 0), P.motor_z_barrido, fc="none", ec="#b00020", lw=1.0, ls=(0, (4, 2))))
    ax.add_patch(Circle((my, -mx), mr, fc="#9aa0a8", ec="#333333", lw=0.8))
    ax.add_patch(Rectangle((-18.3, -109.9), 36.6, 36.4, fc="#c4c8ce", ec="#555555", lw=0.8))
    ax.text(0, -91.5, "motor de J1\n(dentro)", fontsize=8.5, ha="center", va="center", color="#333333")
    for esq in esquinas_base():
        h, lab = calzo_en_escena(esq)
        ax.add_patch(MPoly(uv(h.exterior), closed=True, fc=COL["calzo"], ec="#7a3a0c", lw=0.9, alpha=0.92))
        for g in lab.geoms:
            ax.add_patch(MPoly(uv(g.exterior), closed=True, fc="#7a3a0c", ec="none"))
    ax.plot([0], [0], marker="+", color="k", ms=9)
    ax.text(0, 38, _es(f"motor de Z (cuelga y gira con J1)\nbarre r = {P.motor_z_barrido:g} mm"), fontsize=9, color="#b00020", ha="center", va="center")
    ax.text(0, -40, _es(f"hueco central {2 * P.hueco:g} × {2 * P.hueco:g} (R{P.hueco_r:g})\nqueda libre"), fontsize=9, ha="center", va="center")
    ax.annotate("", xy=(y0, -x1 - 10), xytext=(y1, -x1 - 10), arrowprops=dict(arrowstyle="<|-|>", color="#b00020", lw=1))
    ax.text(0, -x1 - 14, f"{y1 - y0:g}", color="#b00020", fontsize=9.5, ha="center", va="top")
    ax.annotate("", xy=(y1 + 10, -x0), xytext=(y1 + 10, -x1), arrowprops=dict(arrowstyle="<|-|>", color="#b00020", lw=1))
    ax.text(y1 + 14, -(x0 + x1) / 2, f"{x1 - x0:g}", color="#b00020", fontsize=9.5, ha="left", va="center", rotation=90)
    hq, _ = calzo_en_escena(esquinas_base()[0])
    hq2, _ = calzo_en_escena(esquinas_base()[3])
    ax.annotate(_es(f"calzo ×4: L de {L + o:.0f} × {L + o:.0f},\nbrazos de {W + o:.0f} mm"), xy=(y0 + 12, -x1 + 12), xytext=(y0 + 22, -x1 + 52), fontsize=9,
                ha="left", va="center", arrowprops=dict(arrowstyle="-", lw=0.8))
    ax.annotate(_es(f"a {hq.distance(hueco):.1f} mm\ndel hueco"), xy=(y0 + 14, -x0 - L + 2), xytext=(y0 + 4, -x0 - L - 22), fontsize=9, ha="left", va="center",
                arrowprops=dict(arrowstyle="-", lw=0.8))
    ax.text(62, -x1 + 52, "losa maciza de 10 mm:\ncara inferior plana,\nsin taladros", fontsize=9, color="#333333", va="center", ha="center")
    ax.text(0, -x0 + 9, "lado −X (hacia los cubos)", fontsize=9, color="#555555", ha="center")
    ax.text(0, -x1 - 32, "lado +X (motor de J1)", fontsize=9, color="#555555", ha="center")
    ax.set_xlim(y0 - 14, y1 + 30)
    ax.set_ylim(-x1 - 40, -x0 + 18)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Cara inferior de la base, medida en el CAD (planta)", fontsize=12.5, weight="bold", loc="left", pad=6)
    # 4) alzado: holgura del motor de Z
    ax = fig.add_axes([0.75, 0.10, 0.245, 0.80])
    for k, (r, tit) in enumerate(((0.0, "sin realce"), (R, f"con R = {R:g} mm"))):
        yo = -k * 88
        ax.add_patch(Rectangle((-8, yo - 6), 116, 6, fc=COL["mesa"], ec="#777777", lw=0.8))
        ax.text(-4, yo - 3, "mesa", fontsize=7.5, ha="left", va="center", color="#555555")
        ax.add_patch(Rectangle((0, yo + r), 26, P.base_suelo, fc="#dfe2e6", ec="#333333", lw=1))
        ax.add_patch(Rectangle((0, yo + r + P.base_suelo), 10, 30, fc="#dfe2e6", ec="#333333", lw=1))
        ax.text(15, yo + r + 5, "losa", fontsize=7.5, ha="center", va="center")
        if r:
            ax.add_patch(Rectangle((-2, yo), 18, r, fc=COL["calzo"], ec="#7a3a0c", lw=1))
            ax.add_patch(Rectangle((-2, yo), 1.7, r + P.labio_alto, fc=COL["calzo"], ec="#7a3a0c", lw=1))
            ax.text(8, yo + r / 2, "calzo", fontsize=7, ha="center", va="center")
        ax.add_patch(Rectangle((46, yo + r + hol), 30, 40 - hol, fc="#9aa0a8", ec="#333333", lw=1))
        ax.text(61, yo + r + 22, "motor\nde Z", fontsize=8.5, ha="center", va="center")
        ax.annotate("", xy=(82, yo), xytext=(82, yo + r + hol), arrowprops=dict(arrowstyle="<|-|>", color="#b00020", lw=1, shrinkA=0, shrinkB=0, mutation_scale=7))
        ax.plot([76, 85], [yo + r + hol, yo + r + hol], color="#b00020", lw=0.6)
        ax.text(86, yo + (r + hol) / 2 + 1, _es(f"{r + hol:g} mm"), color="#b00020", fontsize=10.5, ha="left", va="center", weight="bold")
        ax.text(-8, yo + 50, tit, fontsize=10.5, ha="left", weight="bold")
    ax.text(-8, -104, "Holgura NOMINAL del CAD entre el motor de Z\ny la mesa. En el robot real el motor toca:\nfalta medir cuánto sobresale de verdad\n(cables, tapa del encóder). R es un parámetro.", fontsize=9, va="top", linespacing=1.45)
    ax.set_xlim(-12, 112)
    ax.set_ylim(-150, 62)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Alzado: holgura del motor de Z", fontsize=12.5, weight="bold", loc="left", pad=6)
    _guarda(plt, fig, ruta, f"Realce de la base: 4 calzos de esquina de +{P.realce:g} mm",
            f"Los cuatro calzos: {texto_cifras('realce')}; {gramos('calzo_realce'):.1f} g cada uno. Se ponen levantando un lado de la base, sin desmontar nada; "
            "valen igual con sargentos (mejor apretar cerca de una esquina, sobre el calzo).")


def fig_pedestal(ruta):
    plt, fig = _fig(17.5, 9.0)
    H, a = P.H, P.arista
    (af, _, cf, _), (atx, at, ctx, ct) = _ped_secciones()
    d0 = P.dedo[0]
    v1 = (0.72, -0.58, 0.38)
    # 1) con cubo y dedos
    e = Escena().add(pedestal(True), COL["ped"]).add(mover(cubo_uso(), z=H), COL["cubos"][0])
    for d in dedos(None, H + P.punta_libre):
        e.add(d, COL["dedo"])
    ax, proy = panel(fig, [0.004, 0.105, 0.33, 0.80], e, v1, "Pedestal de recogida con el cubo y los dedos abiertos", margen=0.34)
    cota(ax, proy, (af + 8, af + 14, 0), (af + 8, af + 14, H), f"H = {H:g}", desde=((cf, af, 0), (ctx, at, H)), lado=(-4, 0))
    cota(ax, proy, (af + 8, -af, 0), (af + 8, af, 0), f"pie: {P.ped_pie:g} entre caras\n(inscrito en Ø{P.ped_circulo:g})", desde=((cf, -af, 0), (cf, af, 0)), lado=(30, 34))
    cota(ax, proy, (-atx, -at - 7, H), (atx, -at - 7, H), f"cabeza {2 * atx:g} × {2 * at:g}", desde=((-atx, -ct, H), (atx, -ct, H)), lado=(-62, 10))
    rotulo(ax, proy, (-d0 - 3, 0, H + P.punta_libre + 34), f"dedos abiertos:\n{2 * d0:g} mm libres", (-40, -100), ha="center")
    rotulo(ax, proy, (d0 + 6, -9.5, H + P.punta_libre + 0.5), f"punta del dedo\n{P.punta_libre:g} mm sobre el apoyo", (182, -110), ha="center")
    rotulo(ax, proy, (-6, -(a / 2 + P.guia[2] + 0.8), H + 1.4), "guía: fija el giro\ndel cubo", (-150, 140))
    rotulo(ax, proy, (-5, -af + 4.5, 14), "ventana: se ve la\ncasilla del mapa", (-80, 150), ha="center")
    # 2) corte
    medio = cq.Workplane("XY").box(100, 100, 120, centered=(True, False, False)).val().translate(cq.Vector(0, -100, -5))
    e = Escena().add(pedestal(True).cut(medio), COL["ped"]).add(mover(cubo_uso(), z=H).cut(medio), COL["cubos"][0])
    ax, proy = panel(fig, [0.337, 0.105, 0.33, 0.80], e, (0.35, -0.86, 0.36), "Cortado por el eje de las mordazas (cierran ↔)", margen=0.36)
    w, eb = P.ped_brida
    rotulo(ax, proy, (-af + 3, 0, 22), f"pared de {P.ped_pared:g} mm\n(2 líneas)", (-90, 110), ha="center")
    rotulo(ax, proy, (af - w / 2, 0, eb), f"brida del pie de {w:g} × {eb:g} mm:\ncinta de doble cara", (-10, 62), ha="center")
    rotulo(ax, proy, (-5, at - 3.2, H - 3.5), f"repisas a {P.voladizo:g}° (sin puentes):\nel cubo apoya en las dos", (160, 40))
    rotulo(ax, proy, (4, P.ped_boca / 2 - 2, H), f"boca de {P.ped_boca:g} mm: desde arriba\nse ve el «+» de la casilla", (60, -310), ha="center")
    rotulo(ax, proy, (-a / 2 + 0.6, 0, H + a * 0.55), f"cubo hueco,\npared de {P.cubo_pared:g} mm", (-74, -30))
    # 3) pila
    e = Escena().add(pedestal(False), COL["pila"])
    for i in range(3):
        e.add(mover(cubo_uso(), z=H + i * a), COL["cubos"][i])
    ax, proy = panel(fig, [0.668, 0.105, 0.33, 0.80], e, v1, "Pedestal de pila (sin guías) con tres cubos", margen=0.30)
    cota(ax, proy, (af + 4, af + 9, 0), (af + 4, af + 9, H), f"{H:g}", desde=((cf, af, 0), (ctx, at, H)), lado=(28, 0))
    cota(ax, proy, (af + 4, af + 9, H), (af + 4, af + 9, H + 3 * a), f"3 × {a:g} = {3 * a:g}", desde=(None, (a / 2, a / 2, H + 3 * a)), lado=(52, 0))
    rotulo(ax, proy, (-at + 1, -at, H - 1), "sin guías: admite el error\nde colocación del robot", (-110, -110), ha="center")
    need = P.pinza_radio + a * math.sqrt(2) / 2
    _guarda(plt, fig, ruta, "Concepto (a): pedestal individual por cubo (torre hueca; se imprime de pie, tal cual)",
            f"Cada pedestal: {gramos('pedestal_recogida'):.1f} g (recogida) y {gramos('pedestal_pila'):.1f} g (pila). Los cuatro en un plato: {texto_cifras('pedestales')}. "
            "Sin soportes ni puentes.\nColocación: centrado en la casilla (se ve por la boca y las ventanas) y con las guías en las caras que NO cogen las mordazas. "
            f"La pila, a ≥ {need:.0f} mm de las casillas de recogida (cuerpo de la pinza).")


def fig_tablero(ruta):
    plt, fig = _fig(17.5, 8.5)
    cs = casillas()
    H = P.H
    hx, hy, hr = P.home
    # 1) en su sitio
    e = Escena()
    mesa_y_mapa(e, xr=(-400, -50), casillas_on=False)
    e.add(tablero("A"), COL["tabA"]).add(tablero("B"), COL["tabB"])
    casillas_dibujo(e, H + 0.3, "#ffffff")
    home_en_alto(e)
    cubos_en(e, P.recogida, H)
    ax, proy = panel(fig, [0.004, 0.13, 0.52, 0.775], e, VISTA_MESA, "Los dos tableros en su sitio (casillas en blanco; el robot queda abajo)", margen=0.03)
    ca, pa = tablero_planta("A")
    cb, pb = tablero_planta("B")
    a0, a1, a2, a3 = ca.bounds
    b0, b1, b2, b3 = cb.bounds
    cota(ax, proy, (a0, a1 - 12, H), (a2, a1 - 12, H), f"{a2 - a0:.0f}", lado=(-18, 0))
    cota(ax, proy, (a2 + 14, a1, H), (a2 + 14, a3, H), f"{a3 - a1:.0f}", lado=(0, 14))
    cota(ax, proy, (b0, b3 + 12, H), (b2, b3 + 12, H), f"{b2 - b0:.0f}", lado=(18, 0))
    cota(ax, proy, (b2 + 14, b1, H), (b2 + 14, b3, H), f"{b3 - b1:.0f}", lado=(0, 14))
    rotulo(ax, proy, (hx - hr, hy, H), f"HOME (r = {hr:g}) libre, dibujado en la mesa y a la altura\nde la tapa: el tablero B pasa a {distancia_home('B'):.0f} mm (planta en 05)",
           (0, -52), "#b00020", ha="center")
    rotulo(ax, proy, (a0 + 14, -90, H), f"tablero A (codo +):\n{sum(c.zona == 'A' for c in cs.values())} casillas, {len(pa)} patas", (-90, -70), "#1f5fa8", ha="center")
    rotulo(ax, proy, (b2 - 26, b3 - 50, H), f"tablero B (codo −):\n{sum(c.zona == 'B' for c in cs.values())} casillas, {len(pb)} patas", (90, 140), "#a04a00", ha="center")
    # 2) boca abajo, como se imprime
    s = pieza("tablero_A")
    e = Escena().add(s, COL["tabA"])
    ax, proy = panel(fig, [0.53, 0.13, 0.465, 0.775], e, (-0.5, -0.62, 0.6), "Tablero A boca abajo: así se imprime (tapa sobre la cama)", margen=0.22)
    bb = s.BoundingBox()
    tn, hn = P.tab_nervio
    cota(ax, proy, (bb.xmin, bb.ymin - 12, 0), (bb.xmax, bb.ymin - 12, 0), f"{bb.xlen:.0f}", lado=(0, 14))
    cota(ax, proy, (bb.xmax + 12, bb.ymin, 0), (bb.xmax + 12, bb.ymax, 0), f"{bb.ylen:.0f}", lado=(18, 4))
    pt = max(pa, key=lambda p: a_cama("A", p[0], p[1], 0)[1])          # la pata del fondo
    q = a_cama("A", pt[0], pt[1], 0)
    cota(ax, proy, (q[0] - 8, q[1] + 22, 0), (q[0] - 8, q[1] + 22, H), f"H = {H:g}", desde=((q[0], q[1], 0), (q[0], q[1], H)), lado=(-40, 0))
    pf = min(pa, key=lambda p: a_cama("A", p[0], p[1], 0)[1])          # la pata de delante
    rotulo(ax, proy, a_cama("A", pf[0] + 4, pf[1], H * 0.45), f"patas cónicas huecas Ø{P.tab_pata[0]:g}→Ø{P.tab_pata[1]:g},\npared de {P.tab_pata[2]:g}; bajo las casillas del borde", (215, -70), ha="center")
    rotulo(ax, proy, a_cama("A", -250, -175, H - P.tab_piel - hn), f"nervios de {tn:g} × {hn:g} mm sobre la\nretícula de {P.paso:g} mm (bajo las casillas)", (-170, -200), ha="center")
    rotulo(ax, proy, a_cama("A", -225, -175, H - P.tab_piel), f"tapa de {P.tab_piel:g} mm (4 capas)", (-150, 150), ha="center")
    gA, gB = cifras("tablero_A")[0], cifras("tablero_B")[0]
    _guarda(plt, fig, ruta, "Concepto (b): tablero ligero por zona (tapa fina + nervios + patas; se imprime boca abajo)",
            f"Tablero A: {texto_cifras('tablero_A')}. Tablero B: {texto_cifras('tablero_B')}. Los dos: {gA + gB:.0f} g. Sin soportes ni puentes.\n"
            "El contorno es la envolvente de las casillas de la zona (vale con cualquier giro del cubo) menos el círculo HOME y la base.\n"
            + texto_plantillas() + "\n"
            f"Ojo: aquí los dedos chocan con la tapa si Z baja de d2 = {P.d2_coger - P.punta_libre:g} mm (el límite blando es {P.d2_min:g}); en el pedestal pasan por fuera.")


def fig_planta(ruta):
    from matplotlib.patches import Circle, Polygon as MPoly
    from shapely.ops import nearest_points
    plt, fig = _fig(17.5, 7.9)
    cs = casillas()
    uv = lambda g: np.array(g.exterior.coords)[:, ::-1] * (1, -1)  # noqa: E731   hoja: u = y, v = −x (como el mapa impreso)
    x0, x1, y0, y1 = P.base
    hx, hy, hr = P.home
    r_pila = P.pinza_radio + P.arista * math.sqrt(2) / 2
    for k, (tit, concepto) in enumerate((("Concepto (a): pedestales sobre las casillas", "a"), ("Concepto (b): tableros A y B", "b"))):
        ax = fig.add_axes([0.004 + 0.498 * k, 0.065, 0.492, 0.835])
        for x in np.arange(-350, 1, 50):
            ax.plot([-270, 300], [-x, -x], color="#dddddd", lw=0.5, zorder=1)
            ax.text(-268, -x + 2, f"x {x:g}", fontsize=6.5, color="#888888")
        for y in np.arange(-250, 251, 50):
            ax.plot([y, y], [-40, 392], color="#dddddd", lw=0.5, zorder=1)
            ax.text(y + 2, -38, f"y {y:g}", fontsize=6.5, color="#888888", va="bottom")
        ax.add_patch(MPoly(uv(rect_redondo(x0, y0, x1, y1, P.base_r)), closed=True, fc="#e4e6e9", ec="#222222", lw=1.4, zorder=2))
        ax.text(0, -18, "BASE DEL ROBOT", fontsize=9, ha="center", weight="bold")
        ax.plot([0], [0], marker="+", color="k", ms=9)
        for esq in esquinas_base()[:2]:
            h, _ = calzo_en_escena(esq)
            ax.add_patch(MPoly(uv(h), closed=True, fc=COL["calzo"], ec="#7a3a0c", lw=0.8, zorder=3))
        ax.add_patch(Circle((hy, -hx), hr, fc="#fbeaec", ec="#b00020", lw=1.2, ls=(0, (4, 2)), zorder=2))
        ax.text(hy, -hx, "HOME\nlibre", fontsize=9, color="#b00020", ha="center", va="center", weight="bold")
        if concepto == "b":
            for zona, col, pos in (("A", COL["tabA"], (-193, 62)), ("B", COL["tabB"], (212, 40))):
                cont, patas = tablero_planta(zona)
                ax.add_patch(MPoly(uv(cont), closed=True, fc=col, ec="#222222", lw=1.3, alpha=0.45, zorder=3))
                for px, py in patas:
                    ax.add_patch(Circle((py, -px), P.tab_pata[0] / 2, fc="none", ec="#222222", lw=1.0, zorder=6))
                b = cont.bounds
                ax.text(pos[0], pos[1], _es(f"TABLERO {zona}\n{b[2] - b[0]:.0f} × {b[3] - b[1]:.0f} mm · {cont.area / 100:.0f} cm²\n{len(patas)} patas (círculos)"),
                        fontsize=8.8, ha="center", va="center", weight="bold", zorder=8, color="#1f5fa8" if zona == "A" else "#a04a00")
            pb, ph = nearest_points(tablero_planta("B")[0], Point(hx, hy).buffer(hr))
            ax.annotate(_es(f"{pb.distance(ph):.0f} mm entre el tablero B\ny el círculo HOME"), xy=((pb.y + ph.y) / 2, -(pb.x + ph.x) / 2), xytext=(250, 352), fontsize=8.3,
                        color="#b00020", ha="center", va="center", arrowprops=dict(arrowstyle="-", color="#b00020", lw=0.8), zorder=8)
        for c in cs.values():
            col = "#1f5fa8" if c.zona == "A" else "#c05a00"
            h = P.arista / 2
            cc, sn = math.cos(math.radians(c.psi)), math.sin(math.radians(c.psi))
            en_hoja = lambda pts: np.array([(c.y + a * sn + b * cc, -(c.x + a * cc - b * sn)) for a, b in pts])  # noqa: E731
            usada = concepto == "a" and c.nombre in P.recogida + (P.pila,)
            if usada:
                ax.add_patch(MPoly(uv(pie_en_escena(c)), closed=True, fc=COL["pila"] if c.nombre == P.pila else COL["ped"], ec="#222222", lw=1.1, alpha=0.75, zorder=4))
                d0, dt, dw = P.dedo
                for sg in (-1, 1):
                    ax.add_patch(MPoly(en_hoja(((sg * d0, -dw / 2), (sg * (d0 + dt), -dw / 2), (sg * (d0 + dt), dw / 2), (sg * d0, dw / 2))), closed=True,
                                       fc="none", ec="#444444", lw=0.8, ls=(0, (2, 1.5)), zorder=7))
            ax.add_patch(MPoly(en_hoja(((-h, -h), (h, -h), (h, h), (-h, h))), closed=True, fc="white" if not usada else "#fff3c4", ec=col, lw=1.0, zorder=5))
            ax.text(c.y, -c.x, c.nombre, fontsize=7.2, color=col, ha="center", va="center", weight="bold", zorder=6)
        if concepto == "a":
            p = cs[P.pila]
            ax.add_patch(Circle((p.y, -p.x), r_pila, fc="none", ec="#2a9d8f", lw=0.9, ls=(0, (5, 3)), zorder=3))
            ax.text(212, 40, _es(f"PILA ({P.pila})\nninguna casilla de recogida dentro\nde r = {r_pila:.0f} mm (círculo verde)"), fontsize=8.5, color="#1b7a6f", ha="center", va="center")
            ax.text(-190, 66, _es(f"RECOGIDA ({', '.join(P.recogida)})\npie octogonal de {P.ped_pie:g} mm (Ø{P.ped_circulo:g}):\ngira libre en su celda de {P.paso:g};\n"
                                  "sus caras van paralelas\na los dedos (trazos)"), fontsize=8.5, color="#1f5fa8", ha="center", va="center")
        ax.set_xlim(-272, 302)
        ax.set_ylim(-42, 394)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(tit, fontsize=12.5, weight="bold", loc="left", pad=6)
    _guarda(plt, fig, ruta, "Planta de la mesa (misma orientación que el mapa impreso: −X hacia arriba, +Y a la derecha)",
            "Casillas de docs/mapa_mesa/casillas.csv, geometría NOMINAL: si cambian al calibrar J1, los pedestales se recolocan; el tablero sigue valiendo "
            "mientras las casillas no se salgan de su contorno (solo se reimprime el papel).")


def fig_cubo(ruta):
    plt, fig = _fig(17.5, 7.6)
    a = P.arista
    h = a / 2
    e = Escena().add(cubo_uso(), COL["cubos"][0])
    ax, proy = panel(fig, [0.004, 0.14, 0.30, 0.76], e, (0.7, -0.6, 0.45), "Como se usa: boca abajo", margen=0.5)
    cota(ax, proy, (h + 4, -h, 0), (h + 4, h, 0), f"{a:g}", desde=((h, -h, 0), (h, h, 0)), lado=(14, 14))
    cota(ax, proy, (-h, -h - 4, 0), (h, -h - 4, 0), f"{a:g}", desde=((-h, -h, 0), (h, -h, 0)), lado=(-14, 14))
    cota(ax, proy, (h + 3, h + 5, 0), (h + 3, h + 5, a), f"{a:g}", desde=((h, h, 0), (h, h, a)), lado=(-16, 0))
    rotulo(ax, proy, (h - 0.5, 0, a - 0.5), f"chaflán de {P.cubo_chaflan:g} mm\nen las 12 aristas", (50, -96), ha="center")
    e = Escena().add(cubo(False), COL["cubos"][0])
    ax, proy = panel(fig, [0.31, 0.14, 0.30, 0.76], e, (0.55, -0.6, 0.62), "Como se imprime: cara cerrada sobre la cama", margen=0.55)
    rotulo(ax, proy, (-3, -h + P.cubo_pared + 1.0, a), f"vuelta interior de {P.cubo_labio:g} mm a {P.voladizo:g}°:\nborde de apoyo ancho, sin soportes", (-10, -190), ha="center")
    rotulo(ax, proy, (h, 2, 0.5), f"cara cerrada de {P.cubo_techo:g} mm\n(queda arriba al usarlo)", (-20, 60), ha="center")
    medio = cq.Workplane("XY").box(100, 100, 300, centered=(True, False, False)).val().translate(cq.Vector(0, -100, -5))
    e = Escena()
    for i in range(3):
        e.add(mover(cubo_uso(), z=i * a).cut(medio), COL["cubos"][i])
    for d in dedos(None, 2 * a + P.punta_libre, abiertos=False):
        e.add(d.cut(medio), COL["dedo"])
    ax, proy = panel(fig, [0.615, 0.14, 0.38, 0.76], e, (0.3, -0.88, 0.36), "Pila de tres cortada, con la pinza cerrada sobre el de arriba", margen=0.12)
    rotulo(ax, proy, (-h + P.cubo_pared / 2, 0, a * 0.5), f"pared de {P.cubo_pared:g} mm\n(3 líneas)", (-110, 30))
    rotulo(ax, proy, (h - 2, 0, a + 0.2), "el borde de la boca apoya\nen la cara cerrada de abajo", (120, 40))
    rotulo(ax, proy, (h, 0, 2 * a + 15), f"mordaza: {P.fuerza_mordaza:g} N\nla cara cede ≤ {flecha_cara_cubo():.2f} mm", (120, -30))
    cota(ax, proy, (-h - 16, 0, 2 * a), (-h - 16, 0, 2 * a + P.punta_libre), f"{P.punta_libre:g} mm", desde=((-h, 0, 2 * a), (-h - 6, 0, 2 * a + P.punta_libre)), lado=(-30, 0))
    P.cubo_macizo = True
    pieza.cache_clear()
    gm, tm = gramos("cubo"), minutos_estimados("cubo")
    P.cubo_macizo = False
    pieza.cache_clear()
    _guarda(plt, fig, ruta, f"Cubo de {P.arista:g} mm: hueco, con la boca abierta y chaflanes en todas las aristas",
            f"Hueco (propuesto): {gramos('cubo'):.1f} g por cubo; los 4 en un plato: {texto_cifras('cubos')}. Sin relleno, sin puentes y sin soportes; el chaflán de la cama absorbe la pata de elefante.\n"
            f"Alternativa maciza (--cubo-macizo; 2 paredes y 15 % de relleno): ≈ {gm:.1f} g y ≈ {tm:.0f} min por cubo (estimación propia), con el techo sobre relleno.")


def fig_camas(ruta):
    plt, fig = _fig(17.5, 6.3)
    cama = cq.Workplane("XY").box(256, 256, 2, centered=(True, True, False)).val().translate(cq.Vector(0, 0, -2))
    marco = [(-125, -125, 0.2), (125, -125, 0.2), (125, 125, 0.2), (-125, 125, 0.2)]

    def plato(rect, piezas, titulo, pie):
        e = Escena().add(cama, COL["cama"], aristas=False)
        e.linea(marco, "#e8e8e8", 1.0, cerrar=True)
        for s, col in piezas:
            e.add(s, col)
        panel(fig, rect, e, (-0.35, -0.72, 0.6), titulo, pie, margen=0.03)

    lote = []
    for i in range(4):
        lote.append((mover(pieza("calzo_realce"), -90 + 60 * i, -85), COL["calzo"]))
        lote.append((mover(pieza("cubo"), -90 + 60 * i, -15), COL["cubos"][i]))
        lote.append((mover(pieza("pedestal_recogida" if i < 3 else "pedestal_pila"), -90 + 60 * i, 60), COL["ped"] if i < 3 else COL["pila"]))
    plato([0.004, 0.17, 0.328, 0.70], lote, "Concepto (a): todo en un solo plato",
          f"4 calzos + 4 cubos + 4 pedestales: {texto_cifras('todo_a')}")
    plato([0.336, 0.17, 0.328, 0.70], [(pieza("tablero_A"), COL["tabA"])], "Concepto (b): tablero A, boca abajo", texto_cifras("tablero_A"))
    plato([0.668, 0.17, 0.328, 0.70], [(pieza("tablero_B"), COL["tabB"])], "Concepto (b): tablero B, boca abajo", texto_cifras("tablero_B"))
    _guarda(plt, fig, ruta, "Orientación de impresión (Bambu P1S, cama de 256 × 256; marco blanco = 250 × 250 útiles)",
            "PETG, boquilla 0,4, capa 0,20, 2 paredes, sin soportes y sin borde. Con el concepto (a) todo el utillaje sale en UN plato; "
            "con el (b), realce y cubos en un plato y un plato más por tablero.")


def imagenes(carpeta: Path):
    carpeta.mkdir(parents=True, exist_ok=True)
    print("Imágenes:")
    fig_conjunto(carpeta / "01_conjunto.png")
    fig_realce(carpeta / "02_realce_calzo.png")
    fig_pedestal(carpeta / "03_concepto_a_pedestal.png")
    fig_tablero(carpeta / "04_concepto_b_tablero.png")
    fig_planta(carpeta / "05_planta_mesa.png")
    fig_cubo(carpeta / "06_cubo.png")
    fig_camas(carpeta / "07_camas_impresion.png")


# ---------------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Utillaje imprimible: realce de la base, plataforma de cubos y cubos.")
    ap.add_argument("--imagenes", type=Path, metavar="CARPETA", help="escribe los renders PNG")
    ap.add_argument("--export", type=Path, metavar="CARPETA", help="escribe un STEP por pieza (*_imprimir.stp)")
    ap.add_argument("--validate", action="store_true", help="comprueba sólidos, cama, voladizos, planta y gramos")
    ap.add_argument("--laminar", action="store_true", help="lamina con Bambu Studio para tener gramos y minutos reales")
    ap.add_argument("--realce", type=float, help=f"mm que sube la base (por defecto {P.realce:g})")
    ap.add_argument("--cubo", type=float, help=f"arista del cubo en mm (por defecto {P.arista:g})")
    ap.add_argument("--cubo-macizo", action="store_true", help="cubo macizo en vez de hueco")
    a = ap.parse_args()
    if a.realce is not None:
        P.realce = a.realce
    if a.cubo is not None:
        P.arista = a.cubo
    P.cubo_macizo = a.cubo_macizo
    if not (a.imagenes or a.export or a.validate):
        ap.print_help()
        return 0
    ok = True
    if a.validate or a.laminar:
        ok = validar(a.laminar)
    if a.export:
        print("STEP:")
        exportar(a.export)
    if a.imagenes:
        imagenes(a.imagenes)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
