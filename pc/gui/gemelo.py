"""Gemelo digital del SCARA R-P-R: vista en planta (XY) y alzado del eje Z.

Widget Tkinter sin dependencias externas (solo tkinter/ttk y math). Dibuja en
un Canvas que se adapta al tamaño de la ventana; los elementos se crean una
sola vez y después solo se actualizan sus coordenadas (sin parpadeo).

Convenio de ángulos (el mismo que pc/robotctl/kinematics.py y el firmware):
    x = L1·cos(θ1) + L3·cos(θ1 + θ3)
    y = L1·sin(θ1) + L3·sin(θ1 + θ3)
    z = z0 + d2
con grados, sentido antihorario positivo y θ3 relativo al brazo 1.

Demo:  pc\\.venv\\Scripts\\python.exe -m gui.gemelo   (desde la carpeta pc)
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk

# --------------------------------------------------------------------------
# Geometría (copiada de pc/config/geometry.yaml, generado desde el CAD)
# --------------------------------------------------------------------------
L1_MM = 200.0            # distancia J1-J3 en XY
L3_MM = 184.98           # distancia J3-TCP en XY (TCP = centro de la pinza)
Z0_MM = -40.597          # z del TCP con d2 = 0
Z_RECORRIDO_MM = 246.6   # carrera geométrica de Z entre topes (z_travel)
RADIO_PINZA_MM = 61.632  # radio de la pinza alrededor del TCP (gripper_radius)

# Límites articulares por defecto (joint_limits de geometry.yaml)
LIMITES_J1_DEG = (157.6, 192.7)
LIMITES_J2_MM = (12.0, 241.6)
LIMITES_J3_DEG = (-116.5, 115.0)

# Pinza: ángulos del servo medidos en el robot (flash del 13/12: open 92, close 59; docs/CALIBRACION.md §0).
# Son solo el valor inicial: la consola los sustituye por los que lee del robot con `get grip` (set_grip_cfg).
PINZA_ABIERTA_DEG = 92.0
PINZA_CERRADA_DEG = 59.0

# --------------------------------------------------------------------------
# Constantes propias del dibujo (no existen en el proyecto: supuestos)
# --------------------------------------------------------------------------
MARGEN_AVISO_DEG = 5.0        # distancia a un límite angular que activa el aviso
MARGEN_AVISO_MM = 8.0         # ídem para el eje Z
RADIO_BASE_MM = 55.0          # tamaño dibujado de la base (solo estético)
ANCHO_BRAZO1_MM = 36.0        # anchura dibujada del brazo 1 (solo estético)
ANCHO_BRAZO2_MM = 28.0        # anchura dibujada del brazo 2 (solo estético)
SEMIAPERTURA_ABIERTA_MM = 26.0  # media separación de dedos con la pinza abierta
SEMIAPERTURA_CERRADA_MM = 7.0   # ídem con la pinza cerrada
LARGO_DEDO_MM = 34.0          # longitud dibujada de los dedos
RADIO_ARCO_J1_MM = 82.0       # radio del arco de límites de J1
RADIO_ARCO_J3_MM = 52.0       # radio del arco de límites de J3

# --------------------------------------------------------------------------
# Paleta
# --------------------------------------------------------------------------
C_FONDO = "#eef0f3"
C_PANEL = "#ffffff"
C_BORDE = "#c3c9d1"
C_REJILLA = "#e4e7ec"
C_EJES = "#aab1bb"
C_TEXTO = "#2b323a"
C_TEXTO_SUAVE = "#7a838e"
C_ZONA = "#dcebf7"
C_LIMITE = "#7f9fbd"
C_FANTASMA = "#7b5ea7"
C_BASE = "#d5d9df"
C_BASE_BORDE = "#6d7681"
C_ARTICULACION = "#f7f8fa"
# (relleno, borde) según el nivel: normal, aviso, fuera de límite, desconectado
C_NIVEL = (("#4a7fb5", "#274b6d"), ("#e3a22b", "#8a5a00"), ("#d05a4e", "#7d241b"))
C_APAGADO = ("#b9c0c9", "#7b838d")
C_ROTULO = {"ok": "#2e7d4f", "aviso": "#b97400", "fallo": "#b6382c", "off": "#69727d"}

F_TEXTO = ("Segoe UI", 9)
F_NEGRITA = ("Segoe UI", 9, "bold")
F_PEQUE = ("Segoe UI", 7)
F_TITULO = ("Segoe UI", 8, "bold")


def cinematica_directa(j1_deg: float, j3_deg: float) -> tuple[float, float, float, float]:
    """Devuelve (x_codo, y_codo, x_punta, y_punta) en mm."""
    t1 = math.radians(j1_deg)
    t13 = math.radians(j1_deg + j3_deg)
    ex, ey = L1_MM * math.cos(t1), L1_MM * math.sin(t1)
    return ex, ey, ex + L3_MM * math.cos(t13), ey + L3_MM * math.sin(t13)


def _nivel(v: float, lim: tuple[float, float], margen: float) -> int:
    """0 = normal, 1 = cerca de un límite, 2 = fuera de límites."""
    lo, hi = lim
    if v < lo - 1e-6 or v > hi + 1e-6:
        return 2
    if v - lo < margen or hi - v < margen:
        return 1
    return 0


def _muestras(a: float, b: float, paso: float = 3.0) -> list[float]:
    """Valores de a hasta b (ambos incluidos) con un paso máximo dado."""
    n = max(1, int(math.ceil(abs(b - a) / paso)))
    return [a + (b - a) * i / n for i in range(n + 1)]


def _paso_rejilla(escala: float) -> float:
    """Paso de rejilla en mm para que las líneas queden a 38 px o más."""
    for paso in (25.0, 50.0, 100.0, 200.0, 500.0):
        if paso * escala >= 38:
            return paso
    return 1000.0


class GemeloDigital(ttk.Frame):
    """Representación en vivo del robot: planta XY y alzado del eje Z."""

    def __init__(self, master, **kw):
        ancho = kw.pop("width", 760)
        alto = kw.pop("height", 520)
        super().__init__(master, **kw)
        self._lim = [tuple(LIMITES_J1_DEG), tuple(LIMITES_J2_MM), tuple(LIMITES_J3_DEG)]
        self._pose = [sum(LIMITES_J1_DEG) / 2, sum(LIMITES_J2_MM) / 2, 0.0]
        self._grip_cfg = (PINZA_ABIERTA_DEG, PINZA_CERRADA_DEG)   # (abierta, cerrada) en grados de servo
        self._grip = PINZA_ABIERTA_DEG
        self._destino: list | None = None
        self._conectado = False
        self._ref: tuple | None = None
        self._fallo: str | None = None

        self._rot_cache: tuple | None = None
        self._tam = (0, 0)
        self._estatico_sucio = True
        self._pendiente = None
        self._s = 1.0             # px por mm en la planta
        self._ox = self._oy = 0.0  # origen del robot en el canvas
        self._planta = (0, 0, 1, 1)
        self._alzado = (0, 0, 1, 1)
        self._zy0 = self._zy1 = 0.0  # y de canvas para d2 = 0 y d2 = máximo
        self._zmax = Z_RECORRIDO_MM
        self._zx = 0.0

        self.cv = tk.Canvas(self, width=ancho, height=alto, background=C_FONDO,
                            highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self._it: dict[str, int] = {}
        self._crear_items()
        self.cv.bind("<Configure>", lambda e: self._programar())
        self._programar()

    # ------------------------------------------------------------------ API
    def set_pose(self, j1_deg: float, j2_mm: float, j3_deg: float, grip: float | None = None) -> None:
        """Posición real (la que informa el robot). grip en grados de servo; None = sin cambio."""
        self._pose = [float(j1_deg), float(j2_mm), float(j3_deg)]
        if grip is not None:
            self._grip = float(grip)
        self._programar()

    def set_grip_cfg(self, open_deg: float, close_deg: float) -> None:
        """Ángulos de pinza abierta y cerrada del robot (los de `get grip`); se ignoran si no son coherentes."""
        o, c = float(open_deg), float(close_deg)
        if o != c and (o, c) != self._grip_cfg:
            self._grip_cfg = (o, c)
            self._programar()

    def set_target(self, j1_deg: float | None, j2_mm: float | None, j3_deg: float | None) -> None:
        """Destino (fantasma). Todo None lo oculta; un None suelto usa la posición actual."""
        if j1_deg is None and j2_mm is None and j3_deg is None:
            self._destino = None
        else:
            self._destino = [None if v is None else float(v) for v in (j1_deg, j2_mm, j3_deg)]
        self._programar()

    def set_limits(self, j1: tuple[float, float], j2: tuple[float, float], j3: tuple[float, float]) -> None:
        """Límites blandos (mín, máx) de J1 [°], J2 [mm] y J3 [°]."""
        nuevos = [(min(map(float, p)), max(map(float, p))) for p in (j1, j2, j3)]
        if nuevos == self._lim:   # sin cambios: no se regenera la rejilla ni la zona
            return
        self._lim = nuevos
        self._estatico_sucio = True
        self._programar()

    def set_status(self, connected: bool, homed: tuple[bool, bool, bool] | None = None,
                   fault: str | None = None) -> None:
        """Estado: conexión, ejes referenciados (None = desconocido) y texto de fallo."""
        self._conectado = bool(connected)
        self._ref = None if homed is None else tuple(bool(h) for h in homed)
        self._fallo = str(fault) if fault else None
        self._programar()

    def punta(self) -> tuple[float, float, float]:
        """(x, y, z) de la punta en mm para la posición actual."""
        _, _, x, y = cinematica_directa(self._pose[0], self._pose[2])
        return x, y, Z0_MM + self._pose[1]

    # ------------------------------------------------------------ creación
    def _crear_items(self) -> None:
        c, it = self.cv, self._it
        linea = lambda **k: c.create_line(0, 0, 0, 0, **k)  # noqa: E731
        ovalo = lambda **k: c.create_oval(0, 0, 0, 0, **k)  # noqa: E731
        rect = lambda **k: c.create_rectangle(0, 0, 0, 0, **k)  # noqa: E731
        texto = lambda **k: c.create_text(0, 0, **k)  # noqa: E731

        # Orden de creación = orden de apilado (de abajo arriba)
        it["panel_p"] = rect(fill=C_PANEL, outline=C_BORDE)
        it["panel_a"] = rect(fill=C_PANEL, outline=C_BORDE)
        it["zona_a"] = c.create_polygon(0, 0, 0, 0, 0, 0, fill=C_ZONA, outline="", tags="zona")
        it["zona_b"] = c.create_polygon(0, 0, 0, 0, 0, 0, fill=C_ZONA, outline="", tags="zona")
        it["z_banda"] = rect(fill=C_ZONA, outline="", tags="zona")
        # (la rejilla, con etiqueta "rejilla", se inserta justo encima de la zona)

        # Límites en planta
        it["lim_j1_a"] = linea(fill=C_LIMITE, dash=(5, 3))
        it["lim_j1_b"] = linea(fill=C_LIMITE, dash=(5, 3))
        it["arco_j1"] = linea(fill=C_LIMITE, width=2)
        it["arco_j3"] = linea(fill=C_LIMITE, width=2)
        it["ref_j3"] = linea(fill=C_LIMITE, dash=(2, 3))

        # Alzado: columna, base y límites
        it["z_base"] = rect(fill=C_BASE, outline=C_BASE_BORDE)
        it["z_columna"] = rect(fill="#e6e9ee", outline=C_BASE_BORDE)
        it["z_lim_lo"] = linea(fill=C_LIMITE, dash=(5, 3))
        it["z_lim_hi"] = linea(fill=C_LIMITE, dash=(5, 3))
        it["z_txt_lo"] = texto(anchor="se", font=F_PEQUE, fill=C_LIMITE)
        it["z_txt_hi"] = texto(anchor="ne", font=F_PEQUE, fill=C_LIMITE)

        # Base del robot en planta
        it["base"] = ovalo(fill=C_BASE, outline=C_BASE_BORDE, width=1)

        # Fantasma del destino
        f = dict(fill=C_FANTASMA, dash=(6, 4), width=2, tags="fantasma")
        it["f_b1"] = linea(**f)
        it["f_b2"] = linea(**f)
        it["f_codo"] = ovalo(outline=C_FANTASMA, dash=(4, 3), tags="fantasma")
        it["f_punta"] = ovalo(outline=C_FANTASMA, dash=(4, 3), width=2, tags="fantasma")
        it["f_cruz1"] = linea(fill=C_FANTASMA, tags="fantasma")
        it["f_cruz2"] = linea(fill=C_FANTASMA, tags="fantasma")
        it["f_carro"] = rect(outline=C_FANTASMA, dash=(5, 3), width=2, tags="fantasma")
        it["f_z"] = linea(fill=C_FANTASMA, dash=(6, 4), tags="fantasma")

        # Robot en planta: cada brazo es una línea de borde y otra de relleno
        red = dict(capstyle="round")
        it["b1_borde"] = linea(**red)
        it["b1"] = linea(**red)
        it["b2_borde"] = linea(**red)
        it["b2"] = linea(**red)
        for n in ("palma", "dedo_a", "dedo_b"):
            it[n + "_borde"] = linea(**red)
            it[n] = linea(**red)
        it["art_j1"] = ovalo(fill=C_ARTICULACION, outline=C_BASE_BORDE, width=2)
        it["art_j3"] = ovalo(fill=C_ARTICULACION, outline=C_BASE_BORDE, width=2)
        it["eje_j1"] = ovalo(fill=C_BASE_BORDE, outline="")
        it["eje_j3"] = ovalo(fill=C_BASE_BORDE, outline="")
        it["tcp_h"] = linea(fill=C_TEXTO)
        it["tcp_v"] = linea(fill=C_TEXTO)

        # Robot en alzado
        it["z_brazo_borde"] = linea(**red)
        it["z_brazo"] = linea(**red)
        it["z_pinza"] = linea(width=3, fill=C_BASE_BORDE)
        it["z_carro"] = rect(width=2)
        it["z_cota"] = linea(fill=C_TEXTO, arrow="last", arrowshape=(7, 8, 3))

        # Textos
        it["tit_p"] = texto(anchor="nw", font=F_TITULO, fill=C_TEXTO_SUAVE, text="PLANTA  X-Y")
        it["tit_a"] = texto(anchor="nw", font=F_TITULO, fill=C_TEXTO_SUAVE, text="ALZADO  Z")
        it["lect_fondo"] = rect(fill=C_PANEL, outline=C_BORDE)
        it["lect_xy"] = texto(anchor="nw", font=F_NEGRITA, fill=C_TEXTO)
        it["lect_j1"] = texto(anchor="nw", font=F_TEXTO, fill=C_TEXTO)
        it["lect_j3"] = texto(anchor="nw", font=F_TEXTO, fill=C_TEXTO)
        it["lect_z"] = texto(anchor="n", font=F_NEGRITA, fill=C_TEXTO)
        it["lect_z2"] = texto(anchor="n", font=F_TEXTO, fill=C_TEXTO_SUAVE)
        it["rot_fondo"] = rect(outline="")
        it["rot"] = texto(anchor="ne", font=F_NEGRITA, fill="#ffffff")
        it["rot2"] = texto(anchor="ne", font=F_PEQUE, fill=C_FANTASMA)

    # --------------------------------------------------------- utilidades
    def _programar(self) -> None:
        """Agrupa todos los cambios en un único refresco cuando Tk quede libre."""
        if self._pendiente is None:
            self._pendiente = self.after_idle(self._refrescar)

    def _p(self, x: float, y: float) -> tuple[float, float]:
        """Mundo (mm) -> canvas (px). Único sitio donde se invierte el eje Y."""
        return self._ox + x * self._s, self._oy - y * self._s

    def _zy(self, d2: float) -> float:
        """Altura d2 (mm) -> y del canvas en el alzado."""
        return self._zy0 + (self._zy1 - self._zy0) * d2 / self._zmax

    def _poli(self, puntos) -> list[float]:
        plano: list[float] = []
        for x, y in puntos:
            plano.extend(self._p(x, y))
        return plano

    def _circ(self, nombre: str, x: float, y: float, r_px: float) -> None:
        cx, cy = self._p(x, y)
        self.cv.coords(self._it[nombre], cx - r_px, cy - r_px, cx + r_px, cy + r_px)

    @staticmethod
    def _arco(cx, cy, r, a0, a1):
        return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
                for a in _muestras(a0, a1)]

    def _zona_mundo(self) -> list[list[tuple[float, float]]]:
        """Contornos de la zona alcanzable por la punta según los límites de J1 y J3.

        La aplicación (θ1, θ3) -> (x, y) se pliega en θ3 = 0, así que si el rango de
        J3 cruza el cero se dibuja un polígono por cada signo del codo.
        """
        a0, a1 = self._lim[0]
        a1 = min(a1, a0 + 360.0)
        b0, b1 = self._lim[2]
        tramos = [(b0, 0.0), (0.0, b1)] if b0 < 0.0 < b1 else [(b0, b1)]
        polis = []
        for t0, t1 in tramos:
            pts = []
            pts += [cinematica_directa(a, t0)[2:] for a in _muestras(a0, a1)]
            pts += [cinematica_directa(a1, t)[2:] for t in _muestras(t0, t1)]
            pts += [cinematica_directa(a, t1)[2:] for a in _muestras(a1, a0)]
            pts += [cinematica_directa(a0, t)[2:] for t in _muestras(t1, t0)]
            polis.append(pts)
        return polis

    # ------------------------------------------------------------ refresco
    def _refrescar(self) -> None:
        self._pendiente = None
        ancho, alto = self.cv.winfo_width(), self.cv.winfo_height()
        if ancho < 160 or alto < 140:   # todavía sin mostrar o demasiado pequeño
            return
        if (ancho, alto) != self._tam or self._estatico_sucio:
            self._tam = (ancho, alto)
            self._estatico_sucio = False
            self._disponer(ancho, alto)
        self._dibujar_pose()

    def _disponer(self, ancho: int, alto: int) -> None:
        """Reparte los paneles y recoloca todo lo que no depende de la posición."""
        c, it = self.cv, self._it
        m = 8
        w_alz = max(120.0, min(210.0, ancho * 0.25))
        px0, py0, px1, py1 = m, m, ancho - w_alz - 2 * m, alto - m
        ax0, ay0, ax1, ay1 = px1 + m, m, ancho - m, alto - m
        self._planta, self._alzado = (px0, py0, px1, py1), (ax0, ay0, ax1, ay1)
        c.coords(it["panel_p"], px0, py0, px1, py1)
        c.coords(it["panel_a"], ax0, ay0, ax1, ay1)
        c.coords(it["tit_p"], px0 + 8, py0 + 6)
        c.coords(it["tit_a"], ax0 + 8, ay0 + 6)

        # --- Planta: escala para que quepa el alcance completo en cualquier giro
        alcance = L1_MM + L3_MM + RADIO_PINZA_MM
        self._s = s = max(0.05, min(px1 - px0, py1 - py0 - 16) / (2 * alcance * 1.04))
        self._ox, self._oy = (px0 + px1) / 2, (py0 + py1) / 2 + 6

        polis = self._zona_mundo()
        c.coords(it["zona_a"], *self._poli(polis[0]))
        c.coords(it["zona_b"], *self._poli(polis[-1]))

        a0, a1 = self._lim[0]
        a1 = min(a1, a0 + 360.0)
        for nombre, a in (("lim_j1_a", a0), ("lim_j1_b", a1)):
            ex, ey = cinematica_directa(a, 0.0)[:2]
            c.coords(it[nombre], *self._p(0, 0), *self._p(ex, ey))
        c.coords(it["arco_j1"], *self._poli(self._arco(0, 0, RADIO_ARCO_J1_MM, a0, a1)))
        self._circ("base", 0, 0, RADIO_BASE_MM * s)

        # --- Alzado: eje vertical de d2
        self._zmax = max(Z_RECORRIDO_MM, self._lim[1][1], 1.0)
        self._zy0, self._zy1 = ay1 - 78, ay0 + 44
        self._zx = zx = ax0 + 46
        c.coords(it["z_columna"], zx - 7, self._zy1 - 14, zx + 7, self._zy0 + 14)
        c.coords(it["z_base"], zx - 26, self._zy0 + 14, zx + 44, self._zy0 + 26)
        z_lo, z_hi = self._lim[1]
        c.coords(it["z_banda"], zx + 9, self._zy(z_hi), ax1 - 8, self._zy(z_lo))
        c.coords(it["z_lim_lo"], zx - 12, self._zy(z_lo), ax1 - 8, self._zy(z_lo))
        c.coords(it["z_lim_hi"], zx - 12, self._zy(z_hi), ax1 - 8, self._zy(z_hi))
        c.coords(it["z_txt_lo"], ax1 - 10, self._zy(z_lo) + 12)
        c.coords(it["z_txt_hi"], ax1 - 10, self._zy(z_hi) - 12)
        c.itemconfigure(it["z_txt_lo"], text=f"mín {z_lo:.0f}")
        c.itemconfigure(it["z_txt_hi"], text=f"máx {z_hi:.0f}")
        c.coords(it["lect_z"], (ax0 + ax1) / 2, ay1 - 44)
        c.coords(it["lect_z2"], (ax0 + ax1) / 2, ay1 - 26)

        self._rejilla()

    def _rejilla(self) -> None:
        """Rejilla y escalas (se regeneran solo al cambiar el tamaño o los límites)."""
        c = self.cv
        c.delete("rejilla")
        px0, py0, px1, py1 = self._planta
        s = self._s
        paso = _paso_rejilla(s)
        t = dict(tags="rejilla")

        k = math.ceil((px0 + 1 - self._ox) / s / paso)
        while self._ox + k * paso * s < px1 - 1:
            x = self._ox + k * paso * s
            c.create_line(x, py0 + 1, x, py1 - 1, fill=C_EJES if k == 0 else C_REJILLA, **t)
            if k != 0 and px0 + 16 < x < px1 - 16:
                c.create_text(x, py1 - 3, text=f"{k * paso:.0f}", anchor="s", font=F_PEQUE,
                              fill=C_TEXTO_SUAVE, **t)
            k += 1
        k = math.ceil((self._oy - py1 + 1) / s / paso)
        while self._oy - k * paso * s > py0 + 1:
            y = self._oy - k * paso * s
            c.create_line(px0 + 1, y, px1 - 1, y, fill=C_EJES if k == 0 else C_REJILLA, **t)
            if k != 0 and py0 + 22 < y < py1 - 16:
                c.create_text(px0 + 4, y, text=f"{k * paso:.0f}", anchor="w", font=F_PEQUE,
                              fill=C_TEXTO_SUAVE, **t)
            k += 1
        # Alcance máximo (brazo estirado) y nombres de los ejes
        r = (L1_MM + L3_MM) * s
        c.create_oval(self._ox - r, self._oy - r, self._ox + r, self._oy + r,
                      outline=C_EJES, dash=(2, 4), **t)
        c.create_text(px1 - 6, self._oy - 3, text="X", anchor="se", font=F_TITULO, fill=C_TEXTO_SUAVE, **t)
        c.create_text(self._ox + 5, py0 + 22, text="Y", anchor="nw", font=F_TITULO, fill=C_TEXTO_SUAVE, **t)
        c.create_text(px1 - 6, py1 - 14, text=f"rejilla {paso:.0f} mm", anchor="se", font=F_PEQUE,
                      fill=C_TEXTO_SUAVE, **t)

        # Escala del alzado
        paso_z = 50.0 if (self._zy0 - self._zy1) / self._zmax * 50.0 >= 18 else 100.0
        v = 0.0
        while v <= self._zmax + 1e-6:
            y = self._zy(v)
            c.create_line(self._zx - 14, y, self._zx - 8, y, fill=C_TEXTO_SUAVE, **t)
            c.create_text(self._zx - 17, y, text=f"{v:.0f}", anchor="e", font=F_PEQUE,
                          fill=C_TEXTO_SUAVE, **t)
            v += paso_z
        c.create_text(self._zx - 17, self._zy1 - 22, text="mm", anchor="e", font=F_PEQUE,
                      fill=C_TEXTO_SUAVE, **t)
        c.tag_raise("rejilla", "zona")

    def _brazo(self, j1: float, j3: float):
        """Puntos en mm de codo, punta, muñeca y dirección unitaria del brazo 2."""
        ex, ey, x, y = cinematica_directa(j1, j3)
        ux, uy = (x - ex) / L3_MM, (y - ey) / L3_MM
        return ex, ey, x, y, ux, uy

    def _dibujar_pose(self) -> None:
        c, it, s = self.cv, self._it, self._s
        j1, j2, j3 = self._pose
        niveles = [_nivel(j1, self._lim[0], MARGEN_AVISO_DEG),
                   _nivel(j2, self._lim[1], MARGEN_AVISO_MM),
                   _nivel(j3, self._lim[2], MARGEN_AVISO_DEG)]
        if self._ref is not None:
            # Un eje sin referencia no tiene posición fiable: no se le avisa de límites
            niveles = [n if h else 0 for n, h in zip(niveles, self._ref)]
        col = [C_NIVEL[n] if self._conectado else C_APAGADO for n in niveles]

        # ---- Planta
        ex, ey, x, y, ux, uy = self._brazo(j1, j3)
        nx, ny = -uy, ux
        w1 = max(7.0, ANCHO_BRAZO1_MM * s)
        w2 = max(6.0, ANCHO_BRAZO2_MM * s)
        wd = max(3.0, 9.0 * s)
        # La muñeca (palma) queda medio dedo por detrás del TCP
        mx, my = x - ux * LARGO_DEDO_MM / 2, y - uy * LARGO_DEDO_MM / 2
        g_abierta, g_cerrada = self._grip_cfg
        frac = (self._grip - g_cerrada) / (g_abierta - g_cerrada)
        frac = max(0.0, min(1.0, frac))
        ap = SEMIAPERTURA_CERRADA_MM + frac * (SEMIAPERTURA_ABIERTA_MM - SEMIAPERTURA_CERRADA_MM)
        d = LARGO_DEDO_MM

        def trazo(nombre, x0, y0, x1, y1, ancho, colores):
            c.coords(it[nombre + "_borde"], *self._p(x0, y0), *self._p(x1, y1))
            c.coords(it[nombre], *self._p(x0, y0), *self._p(x1, y1))
            c.itemconfigure(it[nombre + "_borde"], width=ancho + 2, fill=colores[1])
            c.itemconfigure(it[nombre], width=ancho, fill=colores[0])

        trazo("b1", 0, 0, ex, ey, w1, col[0])
        trazo("b2", ex, ey, mx, my, w2, col[2])
        trazo("palma", mx + nx * ap, my + ny * ap, mx - nx * ap, my - ny * ap, wd, col[2])
        trazo("dedo_a", mx + nx * ap, my + ny * ap, mx + nx * ap + ux * d, my + ny * ap + uy * d, wd, col[2])
        trazo("dedo_b", mx - nx * ap, my - ny * ap, mx - nx * ap + ux * d, my - ny * ap + uy * d, wd, col[2])
        self._circ("art_j1", 0, 0, w1 * 0.42)
        self._circ("art_j3", ex, ey, w2 * 0.46)
        self._circ("eje_j1", 0, 0, 2.5)
        self._circ("eje_j3", ex, ey, 2.5)
        c.itemconfigure(it["art_j1"], outline=col[0][1])
        c.itemconfigure(it["art_j3"], outline=col[2][1])
        tx, ty = self._p(x, y)
        c.coords(it["tcp_h"], tx - 6, ty, tx + 6, ty)
        c.coords(it["tcp_v"], tx, ty - 6, tx, ty + 6)

        # Arco de límites de J3: gira con el brazo 1
        b0, b1 = self._lim[2]
        b1 = min(b1, b0 + 360.0)
        c.coords(it["arco_j3"], *self._poli(self._arco(ex, ey, RADIO_ARCO_J3_MM, j1 + b0, j1 + b1)))
        rx, ry = cinematica_directa(j1, 0.0)[2:]
        k = (RADIO_ARCO_J3_MM + 14) / L3_MM
        c.coords(it["ref_j3"], *self._p(ex, ey), *self._p(ex + (rx - ex) * k, ey + (ry - ey) * k))
        c.itemconfigure(it["arco_j1"], fill=C_NIVEL[niveles[0]][0] if niveles[0] else C_LIMITE)
        c.itemconfigure(it["arco_j3"], fill=C_NIVEL[niveles[2]][0] if niveles[2] else C_LIMITE)

        # ---- Alzado
        ax0, ay0, ax1, ay1 = self._alzado
        zx, yc = self._zx, self._zy(max(0.0, min(self._zmax, j2)))   # el dibujo no sale del panel
        x_fin = ax1 - 26
        c.coords(it["z_carro"], zx - 13, yc - 9, zx + 13, yc + 9)
        c.itemconfigure(it["z_carro"], fill=col[1][0], outline=col[1][1])
        c.coords(it["z_brazo_borde"], zx + 16, yc, x_fin, yc)
        c.coords(it["z_brazo"], zx + 16, yc, x_fin, yc)
        c.itemconfigure(it["z_brazo_borde"], width=8, fill=col[1][1])
        c.itemconfigure(it["z_brazo"], width=6, fill=col[1][0])
        c.coords(it["z_pinza"], x_fin, yc + 4, x_fin, yc + 20)
        c.coords(it["z_cota"], zx + 30, self._zy(0.0), zx + 30, yc + 5)
        c.itemconfigure(it["z_lim_lo"], fill=C_NIVEL[niveles[1]][0] if niveles[1] else C_LIMITE)
        c.itemconfigure(it["z_lim_hi"], fill=C_NIVEL[niveles[1]][0] if niveles[1] else C_LIMITE)

        # ---- Fantasma del destino
        if self._destino is None:
            c.itemconfigure("fantasma", state="hidden")
        else:
            g1, g2, g3 = (p if v is None else v for v, p in zip(self._destino, self._pose))
            gex, gey, gx, gy, _, _ = self._brazo(g1, g3)
            c.itemconfigure("fantasma", state="normal")
            c.coords(it["f_b1"], *self._p(0, 0), *self._p(gex, gey))
            c.coords(it["f_b2"], *self._p(gex, gey), *self._p(gx, gy))
            self._circ("f_codo", gex, gey, w2 * 0.5)
            self._circ("f_punta", gx, gy, max(6.0, RADIO_PINZA_MM * 0.35 * s))
            fx, fy = self._p(gx, gy)
            c.coords(it["f_cruz1"], fx - 5, fy, fx + 5, fy)
            c.coords(it["f_cruz2"], fx, fy - 5, fx, fy + 5)
            gy2 = self._zy(max(0.0, min(self._zmax, g2)))
            c.coords(it["f_carro"], zx - 16, gy2 - 12, zx + 16, gy2 + 12)
            c.coords(it["f_z"], zx + 16, gy2, x_fin, gy2)

        # ---- Lecturas
        px0, py0, px1, py1 = self._planta
        txt = C_TEXTO if self._conectado else C_TEXTO_SUAVE
        c.itemconfigure(it["lect_xy"], fill=txt,
                        text=f"Punta   X {x:8.1f}   Y {y:8.1f} mm")
        c.itemconfigure(it["lect_j1"], text=f"J1 {j1:7.1f}°",
                        fill=C_NIVEL[niveles[0]][1] if niveles[0] and self._conectado else txt)
        c.itemconfigure(it["lect_j3"], text=f"J3 {j3:7.1f}°",
                        fill=C_NIVEL[niveles[2]][1] if niveles[2] and self._conectado else txt)
        c.coords(it["lect_xy"], px0 + 14, py0 + 28)
        c.coords(it["lect_j1"], px0 + 14, py0 + 46)
        c.coords(it["lect_j3"], px0 + 100, py0 + 46)
        caja = c.bbox(it["lect_xy"], it["lect_j1"], it["lect_j3"])
        if caja:
            c.coords(it["lect_fondo"], caja[0] - 6, caja[1] - 4, caja[2] + 6, caja[3] + 4)
        c.itemconfigure(it["lect_z"], text=f"J2  {j2:.1f} mm",
                        fill=C_NIVEL[niveles[1]][1] if niveles[1] and self._conectado else txt)
        c.itemconfigure(it["lect_z2"], text=f"z punta {Z0_MM + j2:.1f} mm")

        # ---- Rótulo de estado: desconectado > fallo > sin referencia > límite > listo
        if not self._conectado:
            rot, clase = "DESCONECTADO", "off"
        elif self._fallo:
            rot, clase = f"FALLO: {self._fallo}", "fallo"
        elif self._ref is not None and not all(self._ref):
            faltan = " ".join(f"J{i + 1}" for i, h in enumerate(self._ref) if not h)
            rot, clase = f"SIN REFERENCIA: {faltan}", "aviso"
        elif max(niveles) == 2:
            rot, clase = "FUERA DE LÍMITES", "fallo"
        elif max(niveles) == 1:
            cerca = " ".join(f"J{i + 1}" for i, n in enumerate(niveles) if n)
            rot, clase = f"CERCA DE LÍMITE: {cerca}", "aviso"
        else:
            rot, clase = "LISTO", "ok"
        # En paneles estrechos el rótulo baja por debajo de las lecturas; si aun así
        # no cabe (el texto de fallo es libre), se recorta con puntos suspensivos
        estrecho = caja is None or px1 - 32 - caja[2] < 190
        hueco = (px1 - px0 - 44) if estrecho else (px1 - 32 - caja[2])
        c.coords(it["rot"], px1 - 16, py0 + (72 if estrecho else 12))
        if (rot, hueco) != self._rot_cache:
            self._rot_cache = (rot, hueco)
            c.itemconfigure(it["rot"], text=rot)
            corto = rot
            while len(corto) > 4:
                b = c.bbox(it["rot"])
                if b is None or b[2] - b[0] <= hueco:
                    break
                corto = corto[:-1]
                c.itemconfigure(it["rot"], text=corto.rstrip() + "…")
        caja = c.bbox(it["rot"])
        if caja:
            c.coords(it["rot_fondo"], caja[0] - 8, caja[1] - 3, caja[2] + 8, caja[3] + 3)
        c.itemconfigure(it["rot_fondo"], fill=C_ROTULO[clase])
        c.itemconfigure(it["panel_p"], outline=C_ROTULO["fallo"] if clase == "fallo" else C_BORDE,
                        width=2 if clase == "fallo" else 1)
        c.coords(it["rot2"], px1 - 10, py0 + (96 if estrecho else 36))
        c.itemconfigure(it["rot2"], text="- - -  destino" if self._destino is not None else "")


# ==========================================================================
# Demo independiente
# ==========================================================================
def _demo(auto_cerrar: bool = False) -> int:
    import sys

    raiz = tk.Tk()
    raiz.title("Gemelo digital del SCARA — demo")
    errores: list[str] = []

    def al_fallar(tipo, valor, traza):
        # Tk se traga las excepciones de los callbacks: se anotan para salir con error
        import traceback
        errores.append("".join(traceback.format_exception(tipo, valor, traza)))
        sys.stderr.write(errores[-1])

    raiz.report_callback_exception = al_fallar
    gemelo = GemeloDigital(raiz)
    gemelo.pack(fill="both", expand=True)

    destinos = [(162.0, 220.0, 95.0), (188.0, 40.0, -100.0), (175.0, 130.0, 20.0),
                (158.5, 16.0, -114.0), (191.5, 238.0, 113.0)]
    est = {"t": 0.0, "i": 0, "q": [175.0, 120.0, 0.0], "grip": PINZA_ABIERTA_DEG, "espera": 0.0}
    dt = 0.03

    def paso():
        est["t"] += dt
        t = est["t"]
        if t < 1.2:
            gemelo.set_status(False)
        elif t < 2.4:
            gemelo.set_status(True, (True, False, False))
        elif 14.0 < t % 20.0 < 16.0:
            gemelo.set_status(True, (True, True, True), "STALL J2")
        else:
            gemelo.set_status(True, (True, True, True))
        if t >= 2.4:
            dest = destinos[est["i"]]
            vel = (25.0, 90.0, 70.0)   # °/s, mm/s, °/s
            llegado = True
            for k in range(3):
                err = dest[k] - est["q"][k]
                avance = max(-vel[k] * dt, min(vel[k] * dt, err))
                est["q"][k] += avance
                llegado = llegado and abs(err) < 1e-6
            if llegado:
                gemelo.set_target(None, None, None)
                est["espera"] += dt
                cerrar = est["i"] % 2 == 0
                objetivo = PINZA_CERRADA_DEG if cerrar else PINZA_ABIERTA_DEG
                est["grip"] += max(-4.0, min(4.0, objetivo - est["grip"]))
                if est["espera"] > 1.0:
                    est["espera"] = 0.0
                    est["i"] = (est["i"] + 1) % len(destinos)
            else:
                gemelo.set_target(*dest)
        gemelo.set_pose(*est["q"], est["grip"])
        raiz.after(int(dt * 1000), paso)

    paso()

    if auto_cerrar:
        def comprobar_fk():
            gemelo.set_pose(180.0, 100.0, 0.0)
            x, y, z = gemelo.punta()
            assert abs(x + (L1_MM + L3_MM)) < 1e-6 and abs(y) < 1e-6, (x, y)
            assert abs(z - (Z0_MM + 100.0)) < 1e-9, z
            gemelo.set_pose(90.0, 0.0, 90.0)
            x, y, _ = gemelo.punta()
            assert abs(x + L3_MM) < 1e-6 and abs(y - L1_MM) < 1e-6, (x, y)

        pruebas = [
            (300, comprobar_fk),
            (500, lambda: raiz.geometry("1100x700")),
            (800, lambda: gemelo.set_target(None, 60.0, None)),
            (1000, lambda: gemelo.set_limits((-180.0, 180.0), (0.0, 1000.0), (-180.0, 180.0))),
            (1300, lambda: raiz.geometry("420x300")),
            (1500, lambda: gemelo.set_limits((-90.0, 90.0), (0.0, 200.0), (10.0, 140.0))),
            (1700, lambda: gemelo.set_pose(95.0, 250.0, 12.0, None)),
            (1800, lambda: gemelo.set_status(True, None, "prueba")),
            (1900, lambda: gemelo.set_status(True, None, None)),
            (2000, lambda: gemelo.set_status(True, (False, False, False))),
            (2100, lambda: raiz.geometry("760x520")),
            (2200, lambda: gemelo.set_limits(LIMITES_J1_DEG, LIMITES_J2_MM, LIMITES_J3_DEG)),
            (2300, lambda: gemelo.set_target(None, None, None)),
            (3000, raiz.destroy),
        ]
        for ms, f in pruebas:
            raiz.after(ms, f)

    raiz.mainloop()
    if errores:
        print(f"Demo terminada con {len(errores)} error(es).", file=sys.stderr)
        return 1
    if auto_cerrar:
        print("Demo correcta: sin excepciones.")
    return 0


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Demo del gemelo digital del SCARA")
    ap.add_argument("--auto-cerrar", action="store_true",
                    help="ejecuta una batería de pruebas y se cierra sola a los 3 s")
    raise SystemExit(_demo(ap.parse_args().auto_cerrar))
