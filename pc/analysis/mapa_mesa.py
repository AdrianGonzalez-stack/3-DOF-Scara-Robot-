"""Mapa de mesa a escala 1:1: dónde va el robot y dónde van los cubos, para repetir siempre la misma colocación.

    python -m analysis.mapa_mesa                      # desde pc/: escribe docs/mapa_mesa/
    python -m analysis.mapa_mesa --cubo 30 --j1 150 200 --j3 -110 110

Salida (docs/mapa_mesa/):
  Mapa_mesa_A2.pdf              hoja A2 apaisada (594 × 420 mm), 1:1
  Mapa_mesa_A3_mosaico.pdf      la misma hoja en 4 A3 para pegar
  Mapa_mesa_A4_mosaico.pdf      la misma hoja en 8 A4 para pegar
  Plantillas_plataforma_A4.pdf  recortes A y B del mapa para pegar ENCIMA de la plataforma de los cubos
  Transportador_servo_A4.pdf    transportador para medir el giro del servo (t16_servo_rango)
  casillas.csv                  casillas con su postura nominal (q1, q3) y el giro del cubo
  Mapa_mesa_vista.png           vista previa

Marco {0} (docs/KINEMATICS.md): origen en el eje de J1, +X hacia el motor de J1, Z hacia arriba. En la hoja,
−X queda hacia arriba y +Y hacia la derecha (vista desde arriba, mirando desde detrás del robot).
Todo sale de la geometría NOMINAL del CAD (pc/config/geometry.yaml): mientras J1 no esté calibrado, el mapa
sirve para repetir la colocación, no como medida absoluta. Los puntos reales se enseñan sobre las casillas.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import math
import string
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Circle, Polygon as MplPolygon, Rectangle  # noqa: E402
from shapely.geometry import Point, Polygon, box  # noqa: E402
from shapely.ops import unary_union  # noqa: E402

from robotctl import kinematics as K  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "mapa_mesa"

# Huella de la base fija sobre la mesa: rectángulo de 250 × 230 mm (cara inferior de Base#1 en
# pc/sim/assets/clouds.npz, z = −68; ninguna pieza sobresale de él por debajo de z = 20).
BASE = (-72.5, 177.5, -115.0, 115.0)       # xmin, xmax, ymin, ymax
TABLE_Z = -68.0                            # z de la mesa en {0}
PHI0 = 94.85                               # dirección de cierre de las mordazas respecto del antebrazo (pinza v2)
JAW_OPEN, JAW_T, JAW_W = 18.0, 6.0, 19.0   # dedo abierto: cara interior a 18 mm del TCP, 6 × 19 mm
GRIPPER_R = 61.6                           # radio de la pinza abierta alrededor del TCP
HOME_SAFE = (175.0, -30.0)                 # postura segura de «home all» (q1, q3): Z baja aquí
Q3_COMFORT = (30.0, 110.0)                 # |q3| cómodo para coger (docs/cad/pinza_v2.md §3)
J1_MARGIN = 2.0                            # margen dentro de la ventana de J1
TIP_CLEAR = 5.0                            # punta de los dedos sobre la plataforma al coger

# Hoja A2 apaisada en coordenadas de hoja (u = y, v = −x), mm
SHEET_W, SHEET_H = 594.0, 420.0
U0, U1 = -SHEET_W / 2, SHEET_W / 2
V0 = -25.0
V1 = V0 + SHEET_H

A = {"azul": "#1f5fa8", "naranja": "#c05a00", "gris": "#777777", "rojo": "#b00020", "verde": "#1a7f37"}


def uv(x, y):
    """Marco {0} -> hoja."""
    return y, -x


def ang_uv(deg):
    """Ángulo de una dirección del marco {0} en la hoja."""
    return deg - 90.0


def wrap90(a):
    return (a + 45.0) % 90.0 - 45.0


def branch(g, q1a, q1b, q3a, q3b, n=160):
    """Imagen en XY del rectángulo articular [q1a, q1b] × [q3a, q3b] (un solo codo: sin pliegues)."""
    pts = []
    for q1, q3 in ([(q, q3a) for q in np.linspace(q1a, q1b, n)] + [(q1b, q) for q in np.linspace(q3a, q3b, n)]
                   + [(q, q3b) for q in np.linspace(q1b, q1a, n)] + [(q1a, q) for q in np.linspace(q3b, q3a, n)]):
        x, y, _, _ = K.fk(g, q1, 0.0, q3)
        pts.append((x, y))
    return Polygon(pts).buffer(0)


def to_sheet(poly):
    out = []
    for p in (poly.geoms if hasattr(poly, "geoms") else [poly]):
        if not p.is_empty and p.geom_type == "Polygon":
            out.append(np.array([uv(x, y) for x, y in p.exterior.coords]))
    return out


class Mapa:
    def __init__(self, cubo, paso, j1, j3):
        self.g = K.Geometry.load()
        self.cubo, self.paso, self.j1, self.j3 = cubo, paso, tuple(j1), tuple(j3)
        g = self.g
        self.reach = unary_union([branch(g, *self.j1, 0.0, self.j3[1]), branch(g, *self.j1, self.j3[0], 0.0)])
        keep = box(g.keep_xmin, g.keep_ymin, g.keep_xmax, g.keep_ymax)
        q1c = (self.j1[0] + J1_MARGIN, self.j1[1] - J1_MARGIN)
        self.zone = {"+": branch(g, *q1c, Q3_COMFORT[0], min(Q3_COMFORT[1], self.j3[1])).difference(keep),
                     "-": branch(g, *q1c, max(-Q3_COMFORT[1], self.j3[0]), -Q3_COMFORT[0]).difference(keep)}
        hx, hy, _, _ = K.fk(g, HOME_SAFE[0], 0.0, HOME_SAFE[1])
        self.home = (hx, hy)
        self.slots = self._slots()
        d2min = g.limits["j2"][0]
        self.tip_min = g.z0 + d2min - TABLE_Z            # punta de los dedos sobre la mesa con Z en su límite bajo
        self.h_min = math.ceil(self.tip_min - TIP_CLEAR)  # altura mínima de la plataforma
        self.h_rec = (self.h_min + 5, self.h_min + 10)

    def _slot(self, x, y, elbow):
        """Postura nominal para coger en (x, y) con ese codo, o None si no es cómoda."""
        sols = K.ik_both(self.g, x, y, 0.0)
        if not sols:
            return None
        q1, _, q3 = sols[0 if elbow == "+" else 1]
        if q1 < 0:
            q1 += 360.0
        ok = (self.j1[0] + J1_MARGIN <= q1 <= self.j1[1] - J1_MARGIN and Q3_COMFORT[0] <= abs(q3) <= Q3_COMFORT[1]
              and self.j3[0] <= q3 <= self.j3[1] and not K.in_keepout(self.g, x, y, -1e6))
        return (q1, q3) if ok else None

    def _slots(self):
        p, half = self.paso, self.cubo / 2
        xs = np.arange(-math.floor((V1 - 25) / p) * p, -math.ceil((V0 + 25) / p) * p + 1, p)
        ys = np.arange(math.ceil((U0 + 25) / p) * p, math.floor((U1 - 25) / p) * p + 1, p)
        rows = sorted({float(x) for x in xs}, reverse=True)       # fila 1 = la más cercana a la base
        found = []
        for x in rows:
            for y in ys:
                order = ("+", "-") if y < 0 else ("-", "+")
                for elbow in order:
                    q = self._slot(x, y, elbow)
                    if q is None:
                        continue
                    if math.hypot(x - self.home[0], y - self.home[1]) < GRIPPER_R + half * math.sqrt(2) + 5:
                        break                                    # bajo la pinza en la postura de home: sin plataforma
                    # psi: dirección de cierre de las mordazas (periodo 180°); yaw: giro del cubo (periodo 90°)
                    found.append(dict(x=float(x), y=float(y), elbow=elbow, q1=q[0], q3=q[1],
                                      psi=(q[0] + q[1] + PHI0) % 180.0, yaw=wrap90(q[0] + q[1] + PHI0)))
                    break
        cols = sorted({s["y"] for s in found})
        rws = sorted({s["x"] for s in found}, reverse=True)
        for s in found:
            s["name"] = f"{string.ascii_uppercase[cols.index(s['y'])]}{rws.index(s['x']) + 1}"
        return found

    # ------------------------------------------------------------------ dibujo
    def draw(self, ax, view, detail=True, only_inside=False):
        g, c = self.g, self.cubo
        ax.set_xlim(view[0], view[1])
        ax.set_ylim(view[2], view[3])
        ax.set_aspect("equal")
        ax.axis("off")
        t = dict(clip_on=True, zorder=6)

        # cuadrícula de 50 mm en {0} y rótulos de coordenadas
        for x in np.arange(-350, 1, 50):
            ax.plot([U0, U1], [-x, -x], color="#cfcfcf", lw=0.35, zorder=1)
            for u in (U0 + 3, U1 - 3):
                ax.text(u, -x + 1.2, f"x {x:+.0f}".replace("+0", "0"), fontsize=5.5, color=A["gris"], ha="left" if u < 0 else "right", va="bottom", **t)
        for y in np.arange(-250, 251, 50):
            ax.plot([y, y], [V0, V1], color="#cfcfcf", lw=0.35, zorder=1)
            ax.text(y + 1.2, V1 - 3, f"y {y:+.0f}".replace("+0", "0"), fontsize=5.5, color=A["gris"], ha="left", va="top", **t)

        # alcance y zonas cómodas
        for arr in to_sheet(self.reach):
            ax.add_patch(MplPolygon(arr, closed=True, fill=False, ec="#444444", lw=0.9, ls=(0, (6, 3)), zorder=2))
        for elbow, col in (("+", A["azul"]), ("-", A["naranja"])):
            for arr in to_sheet(self.zone[elbow]):
                ax.add_patch(MplPolygon(arr, closed=True, fc=col, alpha=0.07, ec=col, lw=0.7, zorder=2))
        ax.text(-17, 215, "línea de trazos: límite de alcance del TCP\n(ventana de J1 y límites de J3)\n\n"
                "zonas de color: donde se coge cómodo\n(azul, codo +; naranja, codo −)", fontsize=6, color="#444444",
                ha="center", va="center", **t)
        ax.add_patch(Rectangle((U0, V0), SHEET_W, SHEET_H, fill=False, ec="#999999", lw=0.4, zorder=1))

        # base del robot: contorno, eje de J1 y marcas de registro
        bx0, bx1, by0, by1 = BASE
        ax.add_patch(Rectangle(uv(bx1, by0), by1 - by0, bx1 - bx0, fc="#eeeeee", ec="none", zorder=2))
        ax.add_patch(Rectangle(uv(bx1, by0), by1 - by0, bx1 - bx0, fill=False, ec="black", lw=1.6, zorder=5))
        ax.plot([by0, by1], [-bx0, -bx0], color="black", lw=2.6, zorder=5)
        for y in (by0, by1):                                             # esquinas −X de la base
            s = 1 if y > 0 else -1
            ax.plot([y, y + s * 22], [-bx0, -bx0], color=A["rojo"], lw=1.2, zorder=5)
            ax.plot([y, y], [-bx0, -bx0 + 22], color=A["rojo"], lw=1.2, zorder=5)
            ax.add_patch(Circle(uv(bx0, y), 2.2, fc=A["rojo"], ec="none", zorder=6))
            ax.text(y + s * 4, -bx0 + 5, f"esquina de la base\n({bx0:.1f}; {y:+.0f})", fontsize=6, color=A["rojo"],
                    ha="left" if s > 0 else "right", va="bottom", **t)
        ax.add_patch(Circle((0, 0), 6, fill=False, ec="black", lw=0.9, zorder=5))
        ax.plot([-12, 12], [0, 0], color="black", lw=0.7, zorder=5)
        ax.plot([0, 0], [-12, 12], color="black", lw=0.7, zorder=5)
        ax.text(9, 7, "eje de J1 (0; 0)", fontsize=6.5, ha="left", va="bottom", **t)
        ax.annotate("", xy=(0, V0 + 3), xytext=(0, -14), arrowprops=dict(arrowstyle="-|>", lw=0.9, color="black"), zorder=5)
        ax.text(4, V0 + 5, "+X  →  motor de J1", fontsize=6.5, ha="left", va="bottom", **t)
        ax.text(0, -bx0 - 22, "BASE DEL ROBOT  (250 × 230 mm)", fontsize=9, weight="bold", ha="center", va="center", **t)
        ax.text(0, -bx0 - 32, "Robot ya sujeto a la mesa: recorta este rectángulo y encaja la hoja contra la base.\n"
                "Robot suelto: pon la base encima, con sus dos esquinas sobre las marcas rojas.", fontsize=6.3,
                ha="center", va="top", **t)
        ax.text(by0 + 6, -bx0 - 60, "lado −Y", fontsize=7, color=A["gris"], ha="left", va="center", **t)
        ax.text(by1 - 6, -bx0 - 60, "lado +Y", fontsize=7, color=A["gris"], ha="right", va="center", **t)

        # zona prohibida para el TCP a baja altura (base + radio de la pinza)
        ax.add_patch(Rectangle(uv(g.keep_xmax, g.keep_ymin), g.keep_ymax - g.keep_ymin, g.keep_xmax - g.keep_xmin, fill=False,
                               ec=A["gris"], lw=0.6, ls=(0, (2, 2)), zorder=3))
        ax.text(g.keep_ymin + 3, -g.keep_xmin - 2, "zona prohibida para el TCP por debajo de z = 37 mm (la plataforma va fuera)",
                fontsize=5.8, color=A["gris"], ha="left", va="top", **t)

        # postura de home: Z baja aquí
        ax.add_patch(Circle(uv(*self.home), GRIPPER_R, fill=False, ec=A["rojo"], lw=0.9, ls=(0, (4, 2)), zorder=3))
        ax.plot(*uv(*self.home), marker="x", color=A["rojo"], ms=5, zorder=5)
        ax.text(self.home[1], -self.home[0] + 22, "HOME", fontsize=8, weight="bold", color=A["rojo"], ha="center", va="center", **t)
        ax.text(self.home[1], -self.home[0] - 12, f"Z baja aquí en «home all»\n({self.home[0]:.0f}; {self.home[1]:.0f})\n"
                "DEJAR LIBRE: sin plataforma", fontsize=5.8, color=A["rojo"], ha="center", va="top", **t)

        # casillas
        h = c / 2
        for s in self.slots:
            col = A["azul"] if s["elbow"] == "+" else A["naranja"]
            if only_inside and not (view[0] + 19 <= s["y"] <= view[1] - 19 and view[2] + 19 <= -s["x"] <= view[3] - 19):
                continue                                                    # en una plantilla, solo las casillas enteras
            psi = math.radians(s["psi"])
            ex, ey = (math.cos(psi), math.sin(psi)), (-math.sin(psi), math.cos(psi))   # cierre / transversal

            def P(a, b, s=s, ex=ex, ey=ey):
                return uv(s["x"] + a * ex[0] + b * ey[0], s["y"] + a * ex[1] + b * ey[1])

            ax.add_patch(MplPolygon([P(-h, -h), P(h, -h), P(h, h), P(-h, h)], closed=True, fc="white", ec=col, lw=0.8, zorder=4))
            for sg in (-1, 1):                                              # caras que cogen las mordazas y dedos abiertos
                ax.plot(*zip(P(sg * h, -h), P(sg * h, h)), color=col, lw=2.2, solid_capstyle="butt", zorder=5)
                if detail:
                    ax.add_patch(MplPolygon([P(sg * JAW_OPEN, -JAW_W / 2), P(sg * (JAW_OPEN + JAW_T), -JAW_W / 2),
                                             P(sg * (JAW_OPEN + JAW_T), JAW_W / 2), P(sg * JAW_OPEN, JAW_W / 2)], closed=True,
                                            fill=False, ec="#9a9a9a", lw=0.45, ls=(0, (2, 1.5)), zorder=3))
            ax.plot(*uv(s["x"], s["y"]), marker="+", color=col, ms=4, mew=0.6, zorder=5)
            ax.text(s["y"], -s["x"] + 3.2, s["name"], fontsize=8.5, weight="bold", color=col, ha="center", va="bottom", **t)
            ax.text(s["y"], -s["x"] - 2.6, f"{s['x']:.0f}; {s['y']:.0f}", fontsize=4.6, color="#333333", ha="center", va="top", **t)

        # puntos de ejemplo de firmware/data/points.csv
        for name, q1, q3 in self._example_points():
            x, y, _, _ = K.fk(g, q1, 0.0, q3)
            ax.plot(*uv(x, y), marker="D", mfc="none", mec=A["verde"], ms=3.5, mew=0.7, zorder=5)
            ax.text(y + 3.5, -x, name, fontsize=5.5, color=A["verde"], ha="left", va="center", style="italic", **t)

    def _example_points(self):
        out = []
        f = ROOT / "firmware" / "data" / "points.csv"
        if f.exists():
            for line in f.read_text(encoding="utf-8").splitlines():
                p = line.split(",")
                if line.startswith("#") or len(p) < 4 or p[0] == "park":
                    continue
                out.append((p[0], float(p[1]), float(p[3])))
        return out

    def legend(self, ax):
        """Cajetín, instrucciones y reglas de comprobación, en las dos esquinas junto a la base."""
        t = dict(clip_on=True, zorder=7, bbox=dict(fc="white", ec="none", alpha=0.9, pad=1.2))
        n_a = sum(s["elbow"] == "+" for s in self.slots)
        hoy = datetime.date.today().strftime("%d/%m/%Y")
        # esquina inferior izquierda: instrucciones
        u, v = U0 + 26, 52.0
        ax.text(u, v, "MAPA DE MESA · robot SCARA R-P-R", fontsize=12, weight="bold", ha="left", va="top", **t)
        ax.text(u, v - 9, "Escala 1:1 · imprimir al 100 % (sin «ajustar a la página») · comprobar las dos reglas de 100 mm",
                fontsize=6.6, ha="left", va="top", **t)
        steps = [
            "1. Fija la hoja a la mesa con la base del robot en su rectángulo (esquinas rojas).",
            f"2. Plataforma de los cubos: {self.h_rec[0]}–{self.h_rec[1]} mm de alto (mínimo {self.h_min} mm): con Z en su límite bajo, la punta",
            f"   de los dedos queda a {self.tip_min:.1f} mm de la mesa. Ponla sobre las casillas que uses, fuera del círculo HOME.",
            "3. Pega encima de la plataforma la plantilla A o B (Plantillas_plataforma_A4.pdf), a plomo sobre su marco.",
            "4. Cada cubo va en una casilla, girado como está dibujada. Los lados gruesos son las caras que cogen las",
            "   mordazas; los rectángulos grises, los dedos abiertos. Apunta la casilla (p. ej. C3) al enseñar el punto.",
            f"5. Azul = codo + (q3 > 0), {n_a} casillas. Naranja = codo − (q3 < 0), {len(self.slots) - n_a} casillas. Postura nominal: casillas.csv.",
        ]
        ax.text(u, v - 17, "\n".join(steps), fontsize=5.9, ha="left", va="top", linespacing=1.45, **t)
        # esquina inferior derecha: cajetín
        u2 = U1 - 10
        info = [
            "GEOMETRÍA NOMINAL DEL CAD (J1 sin calibrar; J3 con 234° sin medir).",
            "Sirve para repetir la colocación, no como medida absoluta.",
            f"Marco {{0}}: origen en el eje de J1; −X hacia arriba; +Y a la derecha. L1 = {self.g.L1:.0f}, L3 = {self.g.L3:.2f} mm.",
            f"Ventana de J1: {self.j1[0]:.1f}°…{self.j1[1]:.1f}° · J3: {self.j3[0]:.0f}°…{self.j3[1]:.0f}° · casillas con {Q3_COMFORT[0]:.0f}° ≤ |q3| ≤ {Q3_COMFORT[1]:.0f}°.",
            f"Cubo de {self.cubo:g} mm · casillas cada {self.paso:g} mm · mordazas a {PHI0}° del antebrazo.",
            "Rombos verdes: puntos de ejemplo de firmware/data/points.csv.",
            f"pc/analysis/mapa_mesa.py · {hoy}",
        ]
        ax.text(u2, 52, "\n".join(info), fontsize=5.9, ha="right", va="top", linespacing=1.45, **t)
        # reglas de 100 mm (una por eje)
        for (ua, va, du, dv) in ((U1 - 125, -14.0, 1, 0), (U0 + 13, -20.0, 0, 1)):
            ax.plot([ua, ua + 100 * du], [va, va + 100 * dv], color="black", lw=0.8, zorder=7)
            for k in range(0, 101, 10):
                L = 3.0 if k % 50 else 5.0
                ax.plot([ua + k * du, ua + k * du + L * dv], [va + k * dv, va + k * dv + L * du], color="black", lw=0.6, zorder=7)
            if du:
                ax.text(ua + 50, va - 2, "100 mm", fontsize=6, ha="center", va="top", **t)
            else:
                ax.text(ua - 2, va + 50, "100 mm", fontsize=6, ha="right", va="center", rotation=90, **t)

    def template_rects(self):
        """Marcos (umin, umax, vmin, vmax) de las plantillas A (codo +) y B (codo −): 277 × 190 mm cada una."""
        out = {}
        for name, elbow in (("A", "+"), ("B", "-")):
            pts = [(s["y"], -s["x"]) for s in self.slots if s["elbow"] == elbow]
            if not pts:
                continue
            cu, cv = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            home = Point(self.home[1], -self.home[0]).buffer(GRIPPER_R + 3)
            base = box(BASE[2] - 5, -BASE[1], BASE[3] + 5, -BASE[0] + 5)
            best = None
            for w, hgt in ((277.0, 190.0), (190.0, 277.0)):
                for ua in np.arange(U0 + 3, U1 - 3 - w + 0.1, 5.0):
                    for va in np.arange(V0 + 3, V1 - 3 - hgt + 0.1, 5.0):
                        r = (ua, ua + w, va, va + hgt)
                        n = sum(r[0] + 20 <= p[0] <= r[1] - 20 and r[2] + 20 <= p[1] <= r[3] - 20 for p in pts)
                        if n == 0:
                            continue
                        rb = box(r[0], r[2], r[1], r[3])
                        if rb.intersects(home) or rb.intersects(base):
                            continue
                        key = (n, -math.hypot((r[0] + r[1]) / 2 - cu, (r[2] + r[3]) / 2 - cv))
                        if best is None or key > best[0]:
                            best = (key, r)
            if best:
                out[name] = tuple(float(v) for v in best[1])
        return out

    def template_slots(self, r):
        """Casillas que caben enteras en el marco r."""
        return sorted(s["name"] for s in self.slots
                      if r[0] + 19 <= s["y"] <= r[1] - 19 and r[2] + 19 <= -s["x"] <= r[3] - 19)

    def draw_templates(self, ax):
        for name, r in self.template_rects().items():
            col = A["azul"] if name == "A" else A["naranja"]
            ax.add_patch(Rectangle((r[0], r[2]), r[1] - r[0], r[3] - r[2], fill=False, ec=col, lw=0.9, ls=(0, (8, 3, 2, 3)), zorder=3))
            ax.text(r[0] + 3, r[3] - 3, f"PLANTILLA {name} (encima de la plataforma)", fontsize=6.5, color=col, weight="bold",
                    ha="left", va="top", clip_on=True, zorder=6)


# ---------------------------------------------------------------------- páginas
def page(pdf, mapa, size, view, title=None, frame=False, cut_note=None, only_inside=False):
    """Una página de `size` mm con la ventana `view` (umin, umax, vmin, vmax) del mapa a escala 1:1, centrada."""
    w, h = size
    vw, vh = view[1] - view[0], view[3] - view[2]
    fig = plt.figure(figsize=(w / 25.4, h / 25.4))
    ax = fig.add_axes([(w - vw) / 2 / w, (h - vh) / 2 / h, vw / w, vh / h])
    mapa.draw(ax, view, only_inside=only_inside)
    mapa.draw_templates(ax)
    mapa.legend(ax)
    ax.set_xlim(view[0], view[1])
    ax.set_ylim(view[2], view[3])
    if frame:
        ax.add_patch(Rectangle((view[0], view[2]), vw, vh, fill=False, ec="black", lw=0.5, ls=(0, (1, 2)), zorder=9, clip_on=False))
    if title:
        fig.text(0.5, 1 - 6.0 / h, title, fontsize=7, ha="center", va="center")
    if cut_note:
        fig.text(0.5, 6.0 / h, cut_note, fontsize=6, ha="center", va="center", color="#444444")
    pdf.savefig(fig)
    plt.close(fig)


def tiles(path, mapa, size, margin=10.0, overlap=10.0):
    """Mosaico de la hoja A2 en páginas de `size` mm."""
    cw, ch = size[0] - 2 * margin, size[1] - 2 * margin
    nx = math.ceil((SHEET_W - overlap) / (cw - overlap))
    ny = math.ceil((SHEET_H - overlap) / (ch - overlap))
    ox = oy = overlap
    su = (nx * cw - (nx - 1) * ox - SHEET_W) / 2      # lo que sobra queda en blanco alrededor de la hoja
    sv = (ny * ch - (ny - 1) * oy - SHEET_H) / 2
    with PdfPages(path) as pdf:
        for j in range(ny):                       # fila 1 = arriba
            for i in range(nx):
                u0 = U0 - su + i * (cw - ox)
                v1 = V1 + sv - j * (ch - oy)
                name = f"{string.ascii_uppercase[j]}{i + 1}"
                page(pdf, mapa, size, (u0, u0 + cw, v1 - ch, v1), frame=True,
                     title=f"Mapa de mesa 1:1 · hoja {name} (fila {j + 1} de {ny}, columna {i + 1} de {nx}) · imprimir al 100 %",
                     cut_note=f"Recorta por la línea de puntos y pega solapando {ox:.0f} mm; el borde fino gris es el de la hoja A2; "
                              "la cuadrícula de 50 mm tiene que continuar de una hoja a otra.")
    return nx, ny


def templates(path, mapa):
    with PdfPages(path) as pdf:
        for name, r in mapa.template_rects().items():
            wide = r[1] - r[0] > r[3] - r[2]
            page(pdf, mapa, (297.0, 210.0) if wide else (210.0, 297.0), r, frame=True, only_inside=True,
                 title=f"PLANTILLA {name} · va ENCIMA de la plataforma de los cubos, a plomo sobre su marco del mapa · 1:1",
                 cut_note="Recorta por la línea de puntos. Casillas: " + ", ".join(mapa.template_slots(r))
                          + ". La cuadrícula lleva las coordenadas del robot.")


def protractor(path):
    """Transportador para el SG90: se recorta el círculo central y se apoya sobre la tapa del servo, bajo el brazo."""
    w, h = 210.0, 297.0
    fig = plt.figure(figsize=(w / 25.4, h / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-w / 2, w / 2)
    ax.set_ylim(-h / 2 - 20, h / 2 - 20)
    ax.set_aspect("equal")
    ax.axis("off")
    r = 70.0
    ax.add_patch(Circle((0, 0), r, fill=False, ec="black", lw=0.8))
    ax.add_patch(Circle((0, 0), 6.0, fill=False, ec="black", lw=0.6, ls=(0, (2, 2))))
    ax.text(0, -9.5, "recortar Ø12", fontsize=5.5, ha="center", va="top")
    for d in range(360):
        L = 8.0 if d % 10 == 0 else (5.0 if d % 5 == 0 else 3.0)
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        ax.plot([(r - L) * c, r * c], [(r - L) * s, r * s], color="black", lw=0.7 if d % 10 == 0 else 0.35)
        if d % 10 == 0:
            ax.text((r - 13) * c, (r - 13) * s, str(d), fontsize=7, ha="center", va="center", rotation=d - 90)
    ri = 24.0                                   # escala interior, a la altura de la punta del brazo del servo
    ax.add_patch(Circle((0, 0), ri, fill=False, ec="black", lw=0.5))
    for d in range(0, 360, 5):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        L = 4.0 if d % 10 == 0 else 2.0
        ax.plot([ri * c, (ri + L) * c], [ri * s, (ri + L) * s], color="black", lw=0.6 if d % 10 == 0 else 0.35)
        if d % 30 == 0:
            ax.text((ri + 8) * c, (ri + 8) * s, str(d), fontsize=5.5, ha="center", va="center", rotation=d - 90)
            ax.plot([(ri + 12) * c, (r - 20) * c], [(ri + 12) * s, (r - 20) * s], color="#bbbbbb", lw=0.3)
    # cuerpo del SG90 (22,7 × 12,5 mm; el eje está a 5,3 mm del centro, hacia un extremo)
    ax.add_patch(Rectangle((-6.25, -16.65), 12.5, 22.7, fill=False, ec="#888888", lw=0.5, ls=(0, (3, 2))))
    ax.text(0, -19, "cuerpo del servo", fontsize=5.5, color="#666666", ha="center", va="top")
    ax.text(0, r + 14, "Transportador para el servo de la pinza (t16_servo_rango) · 1:1", fontsize=11, weight="bold", ha="center")
    ax.text(0, -r - 10, "1. Recorta el círculo central y apoya la hoja sobre la tapa del servo, con el eje por el agujero.\n"
            "2. Pon el brazo sencillo (el de una sola pala) como aguja.\n"
            "3. Lleva el servo a cada tope con + y − y anota los grados que marca el brazo: «min», «max» y «g <a> <b>».\n"
            "4. Los números crecen en sentido antihorario: si al subir el pulso la lectura sube, es «sent a»; si baja, «sent h».",
            fontsize=7.5, ha="center", va="top", linespacing=1.5)
    ax.plot([-50, 50], [-r - 62, -r - 62], color="black", lw=0.8)
    for k in range(0, 101, 10):
        ax.plot([-50 + k, -50 + k], [-r - 62, -r - 62 + (5 if k % 50 == 0 else 3)], color="black", lw=0.6)
    ax.text(0, -r - 65, "100 mm (comprobar con una regla: imprimir al 100 %)", fontsize=6.5, ha="center", va="top")
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cubo", type=float, default=25.0, help="arista del cubo [mm] (EJEMPLO 25: medir)")
    ap.add_argument("--paso", type=float, default=50.0, help="separación entre casillas [mm]")
    ap.add_argument("--j1", type=float, nargs=2, default=None, metavar=("MIN", "MAX"), help="ventana de J1 [deg]")
    ap.add_argument("--j3", type=float, nargs=2, default=(-115.0, 115.0), metavar=("MIN", "MAX"), help="límites de J3 [deg]")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    g = K.Geometry.load()
    m = Mapa(a.cubo, a.paso, a.j1 or g.limits["j1"], a.j3)
    a.out.mkdir(parents=True, exist_ok=True)

    full = (U0, U1, V0, V1)
    with PdfPages(a.out / "Mapa_mesa_A2.pdf") as pdf:
        page(pdf, m, (SHEET_W, SHEET_H), full)
    n3 = tiles(a.out / "Mapa_mesa_A3_mosaico.pdf", m, (420.0, 297.0))
    n4 = tiles(a.out / "Mapa_mesa_A4_mosaico.pdf", m, (210.0, 297.0))
    templates(a.out / "Plantillas_plataforma_A4.pdf", m)
    protractor(a.out / "Transportador_servo_A4.pdf")

    fig = plt.figure(figsize=(SHEET_W / 25.4, SHEET_H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    m.draw(ax, full)
    m.draw_templates(ax)
    m.legend(ax)
    ax.set_xlim(U0, U1)
    ax.set_ylim(V0, V1)
    fig.savefig(a.out / "Mapa_mesa_vista.png", dpi=110)
    plt.close(fig)

    with open(a.out / "casillas.csv", "w", newline="", encoding="utf-8") as f:
        f.write("# Casillas del mapa de mesa. Postura NOMINAL del CAD (enseñar el punto real en el robot).\n")
        f.write("# giro_cubo_deg: giro del cubo respecto de los ejes del mapa (antihorario visto desde arriba).\n")
        wr = csv.writer(f)
        wr.writerow(["casilla", "x_mm", "y_mm", "codo", "q1_deg", "q3_deg", "giro_cubo_deg"])
        for s in sorted(m.slots, key=lambda s: s["name"]):
            wr.writerow([s["name"], f"{s['x']:.0f}", f"{s['y']:.0f}", s["elbow"], f"{s['q1']:.2f}", f"{s['q3']:.2f}", f"{s['yaw']:.1f}"])

    print(f"casillas: {len(m.slots)} ({sum(s['elbow'] == '+' for s in m.slots)} codo +, {sum(s['elbow'] == '-' for s in m.slots)} codo -)")
    print(f"mosaico A3: {n3[0]} x {n3[1]} hojas · mosaico A4: {n4[0]} x {n4[1]} hojas")
    print(f"plataforma: punta a {m.tip_min:.1f} mm de la mesa con Z en su límite bajo -> mínimo {m.h_min} mm, recomendada {m.h_rec[0]}-{m.h_rec[1]} mm")
    for name, r in m.template_rects().items():
        print(f"plantilla {name}: {r[1] - r[0]:.0f} x {r[3] - r[2]:.0f} mm, casillas {', '.join(m.template_slots(r))}")
    print(f"salida: {a.out}")


if __name__ == "__main__":
    main()
