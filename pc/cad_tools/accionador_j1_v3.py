"""Accionador_J1 v3 (PROPUESTA, 13/12/2026): el accionador del 08/11 con el brazo desviado y el faldón concéntrico.

Por qué: con el accionador vigente (cad/Tapa_Base/Accionador_J1.stp, Solid Edge 08/11/2026) J1 no puede accionar el final
de HOME sin atascarse. Lo que dice el usuario: «roza la parte superior con el conector del cable de la placa del final de
carrera, y la curva también». En el CAD se ve que:
  A) el BRAZO pasa por encima del extremo de la placa de HOME por el que llega (θ1 151…160°, justo al accionar). Bajo el
     brazo solo hay 10,4 mm libres sobre una placa de 1,6 mm (techo del hueco a z 32): un conector enchufado no cabe;
  B) la cara interior del FALDÓN es recta en el centro (r 133,5) y pisa en planta 0,17 mm la esquina de la placa
     (r 133,67); lo que sobresalga ahí (conector, soldaduras, cable) roza;
  C) con la palanca del modelo, el centro del faldón la lleva 0,7 mm más allá de su tope a partir de 5° pasado el clic.

Qué cambia en la v3 (solo esta pieza; no cambian la tapa, los módulos ni el firmware):
  - se conserva TAL CUAL la abrazadera en U con su M3×30 y el primer tramo del brazo (hasta 97 mm del centro del bloque);
  - el brazo deja de pasar sobre las placas por su extremo del conector: gira con un travesaño en arco (r 97…109, por
    dentro de las peanas) y sale radial a +12,6° del eje del brazo, a z 30…37;
  - el faldón vuelve a ser concéntrico con J1 (r 135,19: palanca del modelo 1,0 mm pasada del clic y 1,0 mm antes del
    tope, sea cual sea el sobrerrecorrido), con rampas de entrada de 20° en los dos extremos;
  - los extremos del faldón se calculan para conmutar donde ahora: HOME 153,6° (bajando θ1) y FIN 196,8° (subiendo).

Se construye sobre el STEP vigente (corte + añadido). Usa como biblioteca los generadores archivados en
`_obsoletos/pc/cad_tools/design/` (tapa_base.py: tapa, módulos y modelo de la palanca), sin ejecutarlos ni tocarlos.
La palanca, el conector y el cable NO están en el CAD: son supuestos (ver `--validate`).

LÍMITES (ver --validate): la pata llega a la zona supuesta del conector unos 5° después de cada clic (tope duro), y si la
bisagra de la palanca está en el otro extremo hay que regenerar con --palanca lever_dir=-1 … antes de imprimir.

Uso (desde pc/):
    python cad_tools/accionador_j1_v3.py --validate [--rapido] [--palanca CLAVE=VALOR …] [--hueco-meseta MM]
    python cad_tools/accionador_j1_v3.py --imagenes ../docs/cad/accionador_j1_v3
    python cad_tools/accionador_j1_v3.py --export <carpeta FUERA del proyecto>     # no sobrescribe
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True          # no dejar .pyc en _obsoletos

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc" / "cad_tools"))
sys.path.insert(0, str(ROOT / "_obsoletos" / "pc" / "cad_tools" / "design"))
import cadutil as cu  # noqa: E402

cu.ROOT = ROOT                           # antes de importar tapa_base (copia ROOT al importarse)
import cadquery as cq  # noqa: E402
import tapa_base as tb  # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Curve  # noqa: E402
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section  # noqa: E402
from OCP.BRepClass3d import BRepClass3d_SolidClassifier  # noqa: E402
from OCP.gp import gp_Dir, gp_Pln, gp_Pnt  # noqa: E402
from OCP.TopAbs import TopAbs_EDGE, TopAbs_IN  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402

VIGENTE = ROOT / "cad" / "Tapa_Base" / "Accionador_J1.stp"

# ---------------------------------------------------------------------------------------------------------------------
# Parámetros de la v3 (mm y grados). «rel» = acimut respecto al eje del brazo del accionador (+ = antihorario).
# ---------------------------------------------------------------------------------------------------------------------
TH_HOME, TH_FIN = 153.6, 196.8   # θ1 de conmutación que se quieren conservar (los del accionador vigente)
U_CORTE = 97.0                   # se conserva del STEP vigente todo lo que queda a menos de este radio del eje de J1
R_TRAV = (97.0, 109.0)           # travesaño en arco: por dentro de las peanas (borde interior r 113,8)
A_PATA = 12.6                    # acimut rel. de la pata radial: deja 5,7° de margen a los extremos de las dos placas
ANCHO = 12.0                     # ancho del brazo, del travesaño (radial) y de la pata
Z_BRAZO = (28.0, 37.0)           # brazo y travesaño (como el brazo vigente)
Z_PATA = 30.0                    # cara inferior de la pata y del alero: 3 mm sobre el cuerpo del interruptor (z 27)
Z_FALDON = (23.0, 37.0)          # como el vigente
HUECO_MESETA = 1.0               # hueco de la palanca del modelo en la meseta (clic a 2,0; tope a 0)
RAMPA_DEG = 20.0                 # rampas de entrada respecto a la tangente (vigente ≈ 39° y 33°; paramétrico 30°)
ENTRADA = 0.5                    # la punta de la rampa pasa así de fuera de la palanca en reposo
PARED_PUNTA = 1.5                # pared que queda en la punta de la rampa
SOBRE_MIN = 4.0                  # sobrerrecorrido libre mínimo tras cada clic antes de que la pata llegue a la zona del conector
PCB_T = 1.6                      # SUPUESTO: grosor real de la placa (el modelo del CAD mide 3,5 con componentes)
# Zona donde se supone el conector (marco local del módulo: x a lo largo, y radial hacia fuera): extremo −x de la placa
ZONA_CON = (-19.8, -12.0, -8.2, 8.2)
DENS_PETG = 1.27

INK, MUT = "#1a1a1a", "#666666"
C_A, C_B, C_C, C_CON, C_NEW, C_OLD = "#d62728", "#e68a00", "#7b3fb3", "#1f77b4", "#1f77b4", "#8c8c8c"


def com(x, n=1):
    """Número con coma decimal."""
    return f"{x:.{n}f}".replace(".", ",")


# ---------------------------------------------------------------------------------------------------------------------
# Geometría
# ---------------------------------------------------------------------------------------------------------------------
_SK0 = None


def sk_base() -> dict:
    """Datos de la pose del CAD (acimut del accionador y θ1) del generador archivado."""
    global _SK0
    if _SK0 is None:
        _SK0 = dict(tb.skirt_geom())
    return _SK0


def cargar_vigente():
    return cq.importers.importStep(str(VIGENTE)).val()


def girar(shape, theta1):
    """La pieza (dada en la pose del CAD) con J1 en theta1."""
    return shape.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), theta1 - sk_base()["theta1_cad"])


def dentro(shape, r, rel, z) -> bool:
    a = math.radians(sk_base()["psi_cad"] + rel)
    c = BRepClass3d_SolidClassifier(shape.wrapped, gp_Pnt(r * math.cos(a), r * math.sin(a), z), 1e-6)
    return c.State() == TopAbs_IN


def perfil_interior(shape, z=None, paso=0.2):
    """Radio de la cara interior del faldón por acimut rel., medido en el sólido (bisección con punto-en-sólido)."""
    z = tb.lever_z() if z is None else z
    rels, rins = [], []
    for rel in np.arange(-17.0, 17.0 + 1e-9, paso):
        hi = next((h for h in np.arange(131.0, 146.0, 0.7) if dentro(shape, h, rel, z)), None)
        if hi is None:
            continue
        lo = 125.0
        for _ in range(26):
            mid = (lo + hi) / 2
            lo, hi = (lo, mid) if dentro(shape, mid, rel, z) else (mid, hi)
        rels.append(rel)
        rins.append(hi)
    return np.array(rels), np.array(rins)


_orig_boundary = tb.skirt_boundary


def _boundary(rel, sk):
    """Cara interior del faldón: la medida (si sk trae «perfil») o la paramétrica de tapa_base."""
    if "perfil" in sk:
        rels, rins = sk["perfil"]
        return np.interp(np.asarray(rel, float), rels, rins, left=np.inf, right=np.inf)
    return _orig_boundary(rel, sk)


tb.skirt_boundary = _boundary


def sk_vigente(act) -> dict:
    s = sk_base()
    return {"psi_cad": s["psi_cad"], "theta1_cad": s["theta1_cad"], "perfil": perfil_interior(act)}


_SK3 = None


def sk_v3() -> dict:
    """Faldón v3: concéntrico, con rampas de RAMPA_DEG y extremos calculados para conmutar en TH_HOME / TH_FIN."""
    global _SK3
    if _SK3 is not None:
        return _SK3
    s, S, D = sk_base(), tb.S, tb.D
    a_home, a_fin = D["site_home_deg"], D["site_fin_deg"]
    r_in = tb.lever_rmax(tb.phi_of_gap(HUECO_MESETA), a_home)
    c = tb.lever_rmax(tb.phi_of_gap(S["lever_gap_rest"]), a_home) + ENTRADA - r_in
    sk = {"r_in": r_in, "c_depth": c, "t": c + PARED_PUNTA + 1.5, "press_gap": HUECO_MESETA,
          "chamfer_deg": math.degrees(c / math.tan(math.radians(RAMPA_DEG)) / r_in),
          "z0": Z_FALDON[0], "z1": Z_FALDON[1], "psi_cad": s["psi_cad"], "theta1_cad": s["theta1_cad"],
          "h_cw": 12.0, "h_ccw": 10.0}
    sk["r_out"] = r_in + sk["t"]
    th_home, th_fin = (s["theta1_cad"] + a - s["psi_cad"] for a in (a_home, a_fin))
    t_home, t_fin = tb.LeverTable(a_home, 0.02), tb.LeverTable(a_fin, 0.02)
    for _ in range(5):
        sk["h_cw"] += TH_HOME - tb.lever_event(t_home, sk, th_home, "down", S["lever_gap_switch"])
        sk["h_ccw"] += tb.lever_event(t_fin, sk, th_fin, "up", S["lever_gap_switch"]) - TH_FIN
    _SK3 = sk
    return sk


def semiplano_exterior():
    """Todo lo que queda a r ≥ U_CORTE del eje de J1 (anillo que contiene el brazo exterior y el faldón)."""
    return cq.Workplane("XY").circle(400).circle(U_CORTE).extrude(80)


def _pol(r, a_deg):
    return (r * math.cos(math.radians(a_deg)), r * math.sin(math.radians(a_deg)))


def sector(r0, r1, a0, a1, z0, z1):
    """Sector anular (r0…r1, acimut a0…a1) con arcos de verdad, de z0 a z1."""
    am = (a0 + a1) / 2
    return (cq.Workplane("XY").workplane(offset=z0).moveTo(*_pol(r1, a0)).threePointArc(_pol(r1, am), _pol(r1, a1))
            .lineTo(*_pol(r0, a1)).threePointArc(_pol(r0, am), _pol(r0, a0)).close().extrude(z1 - z0))


def faldon_solido(sk, psi):
    """Faldón: arco exterior, meseta interior concéntrica y una rampa recta en cada extremo."""
    a0, a1, da = psi - sk["h_cw"], psi + sk["h_ccw"], sk["chamfer_deg"]
    rp = sk["r_in"] + sk["c_depth"]          # radio interior en la punta de las rampas
    return (cq.Workplane("XY").workplane(offset=sk["z0"]).moveTo(*_pol(sk["r_out"], a0))
            .threePointArc(_pol(sk["r_out"], (a0 + a1) / 2), _pol(sk["r_out"], a1))
            .lineTo(*_pol(rp, a1)).lineTo(*_pol(sk["r_in"], a1 - da))
            .threePointArc(_pol(sk["r_in"], (a0 + a1) / 2), _pol(sk["r_in"], a0 + da))
            .lineTo(*_pol(rp, a0)).close().extrude(sk["z1"] - sk["z0"]))


def construir_v3(act):
    """v3 = (vigente recortado en r < U_CORTE) + travesaño + pata + alero + faldón concéntrico."""
    sk, psi = sk_v3(), sk_base()["psi_cad"]
    conservado = cq.Workplane().add(act).cut(semiplano_exterior())
    semi = math.degrees(math.asin(ANCHO / 2 / R_TRAV[0]))
    trav = sector(R_TRAV[0], R_TRAV[1], psi - semi, psi + A_PATA + semi, *Z_BRAZO)
    disco = cq.Workplane("XY").circle(sk["r_out"]).extrude(80)
    pata = (cq.Workplane("XY").workplane(offset=Z_PATA).center((R_TRAV[0] + 160) / 2, 0).rect(160 - R_TRAV[0], ANCHO)
            .extrude(Z_BRAZO[1] - Z_PATA).rotate((0, 0, 0), (0, 0, 1), psi + A_PATA).intersect(disco))
    # Alero: une la pata con el faldón por encima del plano de la palanca (z ≥ Z_PATA), donde ya no hay nada que accionar
    a1 = A_PATA + math.degrees(math.asin(ANCHO / 2 / sk["r_in"]))
    pieza = conservado.union(trav).union(pata).union(faldon_solido(sk, psi))
    a0 = sk["h_ccw"] - sk["chamfer_deg"] - 1.0
    if a1 > a0:          # con otra palanca el faldón puede llegar más allá de la pata: entonces no hace falta alero
        pieza = pieza.union(sector(sk["r_in"], sk["r_out"], psi + a0, psi + a1, Z_PATA, Z_BRAZO[1]))
    return pieza.clean().val()


def pata_semiangulo(r=124.0):
    return math.degrees(math.asin(ANCHO / 2 / r))


# ---------------------------------------------------------------------------------------------------------------------
# Entorno fijo: módulos (modelo del CAD), tornillos M3, tapa y la zona supuesta del conector
# ---------------------------------------------------------------------------------------------------------------------
def marco(a_deg):
    return tb.site_frame(a_deg, tb.D["site_r"])


def caja_local(a_deg, x0, x1, y0, y1, z0, z1):
    """Caja dada en el marco local del módulo de acimut a_deg, colocada en el ensamblaje."""
    o, ex, ey = marco(a_deg)
    p = o[:2] + (x0 + x1) / 2 * ex[:2] + (y0 + y1) / 2 * ey[:2]
    return (cq.Workplane("XY").workplane(offset=z0).rect(x1 - x0, y1 - y0).extrude(z1 - z0)
            .rotate((0, 0, 0), (0, 0, 1), a_deg - 90).translate((p[0], p[1], 0)).val())


def entorno():
    """Sólidos fijos cerca de los finales. El conector NO está en el CAD: se usa una «zona» de 7,8 mm en el extremo −x."""
    env = {}
    for nombre, a, s in tb.switch_instances():
        env[f"módulo {nombre} (modelo)"] = cq.Shape.cast(s)
        o, ex, ey = marco(a)
        for k, (hx, hy) in enumerate(tb.C["switch_holes_local"]):
            p = o[:2] + hx * ex[:2] + hy * ey[:2]
            env[f"cabeza M3 {nombre} {k + 1}"] = (cq.Workplane("XY").workplane(offset=23.5).center(p[0], p[1]).circle(2.75)
                                                  .extrude(3.0).val())
        env[f"zona conector {nombre} (SUPUESTA, hasta z 45)"] = caja_local(a, *ZONA_CON, 20.0 + PCB_T, 45.0)
    env["tapa"] = tb.build_lid(text=False).val()
    return env


def dist(a, b):
    return cu.oa.min_distance(a.wrapped, b.wrapped)[0]


def vsection(shape, az_deg, n=30):
    """Corte por el plano vertical que contiene el eje J1 y el acimut az: polilíneas (r, z)."""
    a = math.radians(az_deg)
    s = BRepAlgoAPI_Section(shape.wrapped, gp_Pln(gp_Pnt(0, 0, 0), gp_Dir(-math.sin(a), math.cos(a), 0)))
    s.Build()
    out = []
    e = TopExp_Explorer(s.Shape(), TopAbs_EDGE)
    while e.More():
        c = BRepAdaptor_Curve(TopoDS.Edge_s(e.Current()))
        u0, u1 = c.FirstParameter(), c.LastParameter()
        pts = [c.Value(u0 + (u1 - u0) * k / n) for k in range(n + 1)]
        rz = np.array([[p.X() * math.cos(a) + p.Y() * math.sin(a), p.Z()] for p in pts])
        if rz[:, 0].min() > 0:
            out.append(rz)
        e.Next()
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Palanca (modelo 2D de tapa_base; TODO(verificar): no está en el CAD)
# ---------------------------------------------------------------------------------------------------------------------
def eventos(sk, a_mod, sentido):
    """θ1 de contacto, clic y tope de la palanca del módulo de acimut a_mod, llegando en `sentido` ('down'/'up')."""
    S = tb.S
    tab = tb.LeverTable(a_mod, 0.01)
    centro = sk["theta1_cad"] + a_mod - sk["psi_cad"]
    ev = {k: tb.lever_event(tab, sk, centro, sentido, lvl)
          for k, lvl in (("contacto", S["lever_gap_rest"] - 0.005), ("clic", S["lever_gap_switch"]), ("tope", S["lever_gap_stop"]))}
    # hueco mínimo en los 15° siguientes al clic
    sg = -1.0 if sentido == "down" else 1.0
    g = [tab.gap(ev["clic"] + sg * d, sk) for d in np.arange(0.2, 15.0, 0.2)] if not math.isnan(ev["clic"]) else [math.nan]
    ev["hueco_min_15"] = float(np.min(g))
    return ev, tab


def rampas_medidas(perfil):
    """Ángulo (°) con la tangente de las rampas horaria (la que acciona HOME) y antihoraria (FIN), medido en el perfil."""
    rels, rins = perfil
    r0 = float(np.median(rins[(rels > -6) & (rels < 4)]))
    out = []
    for lado in (rels < -6, rels > 4):
        m = lado & (rins > r0 + 1.5) & (rins < r0 + 4.5)
        if m.sum() < 2:
            out.append(math.nan)
            continue
        k = np.polyfit(np.radians(rels[m]) * np.mean(rins[m]), rins[m], 1)[0]
        out.append(abs(math.degrees(math.atan(k))))
    return out


def transmision(perfil):
    """Como tapa_base.actuation: ángulo entre el empuje de la rampa y el giro de la palanca al conmutar, con rozamiento
    μ = 0,5 de peor caso. Por debajo de 90° la rampa hace girar la palanca; cerca de 90° la clava."""
    rho = math.degrees(math.atan(tb.D["friction_mu"]))
    phi = math.degrees(tb.phi_of_gap(tb.S["lever_gap_switch"]))
    a_cw, a_ccw = rampas_medidas(perfil)
    return {"rampa_home": a_cw, "rampa_fin": a_ccw, "home_bisagra_primero": abs(a_cw - phi) + rho, "fin_punta_primero": a_ccw + phi + rho}


FAMILIA = [("nominal (modelo)", {}),
           ("tramo recto 13", {"lever_len": 13.0}), ("tramo recto 17", {"lever_len": 17.0}),
           ("bisagra 0,5 más dentro", {"lever_hinge_xy": [1.1, 8.2]}), ("bisagra 0,5 más fuera", {"lever_hinge_xy": [1.1, 9.2]}),
           ("reposo 3,0 / clic 1,5", {"lever_gap_rest": 3.0, "lever_gap_switch": 1.5}),
           ("reposo 5,0 / clic 2,5", {"lever_gap_rest": 5.0, "lever_gap_switch": 2.5}),
           ("clic 3,0", {"lever_gap_switch": 3.0}), ("clic 1,2", {"lever_gap_switch": 1.2}),
           ("tope a 0,6 del cuerpo", {"lever_gap_stop": 0.6}),
           ("bisagra en el otro extremo", {"lever_dir": -1, "lever_hinge_xy": [11.8, 8.7]})]


def familia(sks: dict):
    """Para cada variante de palanca: clic de HOME y FIN y margen al tope (hueco mínimo − tope) con cada faldón."""
    filas = []
    orig = dict(tb.S)
    try:
        for nombre, cambios in FAMILIA:
            tb.S.update(orig)
            tb.S.update(cambios)
            fila = {"palanca": nombre}
            for etq, sk in sks.items():
                eh, _ = eventos(sk, tb.D["site_home_deg"], "down")
                ef, _ = eventos(sk, tb.D["site_fin_deg"], "up")
                fila[etq] = (eh["clic"], ef["clic"], min(eh["hueco_min_15"], ef["hueco_min_15"]) - tb.S["lever_gap_stop"],
                             tb.S["lever_gap_switch"] - max(eh["hueco_min_15"], ef["hueco_min_15"]))
            filas.append(fila)
    finally:
        tb.S.clear()
        tb.S.update(orig)
    return filas


# ---------------------------------------------------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------------------------------------------------
def barrido_ventana(pieza, env, thetas):
    """Distancia exacta (BRep) de la pieza a cada sólido fijo para cada θ1: {nombre: array}."""
    out = {n: [] for n in env}
    for th in thetas:
        g = girar(pieza, th)
        for n, s in env.items():
            out[n].append(dist(g, s))
    return {n: np.array(v) for n, v in out.items()}


def barrido_360(pieza, paso=1.0):
    """Holgura aproximada (nubes de puntos del ensamblaje final) de la pieza contra todo lo fijo, J1 de 0 a 360°."""
    from scipy.spatial import cKDTree
    fx, fn = tb.fixed_clouds()
    tree = cKDTree(fx)
    pts = tb.sample_shape(pieza.wrapped, 0.5)
    res = []
    for a in np.arange(0, 360, paso):
        d, i = tree.query(tb.rot(pts, a), distance_upper_bound=30, workers=-1)
        k = int(np.argmin(d))
        res.append((sk_base()["theta1_cad"] + float(a), float(min(d[k], 30)), str(fn[i[k]]) if d[k] < 30 else "-"))
    return res


def comprobar_local(act, v3):
    """Demuestra que por dentro de U_CORTE la pieza no cambia, y que por fuera todo es nuevo."""
    ext = semiplano_exterior()
    a_in = cq.Workplane().add(act).cut(ext).val()
    n_in = cq.Workplane().add(v3).cut(ext).val()
    comun = cu.common_volume(a_in.wrapped, n_in.wrapped)
    r33 = [[c for c in cu.oa.cylinder_faces(s.wrapped) if abs(c["radius"] - 1.65) < 0.02] for s in (act, v3)]
    return {"vol_vigente": act.Volume(), "vol_v3": v3.Volume(), "vol_dentro_vigente": a_in.Volume(), "vol_dentro_v3": n_in.Volume(),
            "vol_dentro_comun": comun, "valido": v3.isValid(), "solidos": len(v3.Solids()),
            "agujero_3_3_vigente": len(r33[0]), "agujero_3_3_v3": len(r33[1]), "bbox_v3": cu.oa.bbox(v3.wrapped)}


def rangos(th, mask):
    """Intervalos de θ1 en los que se cumple mask, como texto."""
    out, ini = [], None
    for t, m in zip(th, mask):
        if m and ini is None:
            ini = t
        if not m and ini is not None:
            out.append((ini, prev))
            ini = None
        prev = t
    if ini is not None:
        out.append((ini, th[-1]))
    return ", ".join(f"{a:.0f}…{b:.0f}°" for a, b in out) or "nunca"


def validar(act, v3, rapido=False):
    ok = True
    print("== 1. Pieza ==")
    loc = comprobar_local(act, v3)
    print(f"vigente: {loc['vol_vigente'] / 1000:.2f} cm3 · v3: {loc['vol_v3'] / 1000:.2f} cm3 · v3 válida={loc['valido']} sólidos={loc['solidos']}")
    print(f"caja v3 (pose del CAD): {[round(v, 1) for v in loc['bbox_v3']]}")
    igual = abs(loc["vol_dentro_vigente"] - loc["vol_dentro_v3"]) < 0.01 and abs(loc["vol_dentro_vigente"] - loc["vol_dentro_comun"]) < 0.01
    print(f"abrazadera + brazo hasta r < {U_CORTE:.0f} del eje de J1: vigente {loc['vol_dentro_vigente']:.3f} mm3, v3 {loc['vol_dentro_v3']:.3f} mm3, "
          f"común {loc['vol_dentro_comun']:.3f} mm3 → {'IDÉNTICOS' if igual else 'DISTINTOS'}")
    print(f"caras del agujero Ø3,3 del M3×30: vigente {loc['agujero_3_3_vigente']}, v3 {loc['agujero_3_3_v3']}")
    ok &= igual and loc["valido"] and loc["solidos"] == 1 and loc["agujero_3_3_vigente"] == loc["agujero_3_3_v3"]
    masa = loc["vol_v3"] / 1000 * DENS_PETG * (0.35 + 0.65 * 0.40)
    print(f"masa estimada (PETG, 4 perímetros, relleno 40 %): {masa:.1f} g (vigente {loc['vol_vigente'] / 1000 * DENS_PETG * 0.61:.1f} g)")

    print("\n== 2. Palanca (MODELO sin verificar) ==")
    skv, sk3 = sk_vigente(act), sk_v3()
    p3 = perfil_interior(v3)
    sk3m = {"psi_cad": sk3["psi_cad"], "theta1_cad": sk3["theta1_cad"], "perfil": p3}      # v3 medida en el sólido
    print(f"faldón v3: r interior {sk3['r_in']:.2f}, r exterior {sk3['r_out']:.2f}, rampas {RAMPA_DEG:.0f}° ({sk3['chamfer_deg']:.2f}° de arco, "
          f"{sk3['c_depth']:.2f} de fondo), de {-sk3['h_cw']:.2f}° a +{sk3['h_ccw']:.2f}°; medido en el sólido: {p3[0][0]:.1f}°…{p3[0][-1]:.1f}°, "
          f"meseta r {np.min(p3[1]):.2f}")
    for etq, sk in (("vigente", skv), ("v3 (sólido)", sk3m)):
        for nombre, a, sentido in (("HOME", tb.D["site_home_deg"], "down"), ("FIN", tb.D["site_fin_deg"], "up")):
            ev, _ = eventos(sk, a, sentido)
            tope = "no llega al tope" if math.isnan(ev["tope"]) else f"tope a {ev['tope']:.2f}° ({abs(ev['tope'] - ev['clic']):.1f}° tras el clic)"
            hm = "pasa del tope más de 0,6 mm" if not np.isfinite(ev["hueco_min_15"]) else f"hueco mínimo {ev['hueco_min_15']:.2f} mm"
            print(f"  {etq:12s} {nombre}: contacto {ev['contacto']:.2f}°, clic {ev['clic']:.2f}°, {tope}; {hm}")
    for etq, sk in (("vigente", skv), ("v3 (sólido)", sk3m)):
        t = transmision(sk["perfil"])
        print(f"  {etq:12s} rampas medidas: {t['rampa_home']:.0f}° (HOME) / {t['rampa_fin']:.0f}° (FIN); ángulo de transmisión con μ 0,5: "
              f"HOME {t['home_bisagra_primero']:.0f}°, FIN {t['fin_punta_primero']:.0f}° (< 90° = empuja, no clava)")
    eh, _ = eventos(sk3m, tb.D["site_home_deg"], "down")
    ef, _ = eventos(sk3m, tb.D["site_fin_deg"], "up")
    ok &= abs(eh["clic"] - TH_HOME) < 0.3 and abs(ef["clic"] - TH_FIN) < 0.3
    print("  familia de palancas (clic HOME / clic FIN / margen al tope / margen pasado el clic, mm):")
    for f in familia({"vigente": skv, "v3": sk3m}):
        txt = "   ".join(f"{k}: {v[0]:6.1f}° {v[1]:6.1f}°  tope {v[2]:+.2f}  clic {v[3]:+.2f}" for k, v in f.items() if k != "palanca")
        print(f"    {f['palanca']:28s} {txt}")

    print("\n== 3. Holguras exactas en la ventana (θ1 140…210°, paso 1°) ==")
    env = entorno()
    th = np.arange(140.0, 210.5, 2.0 if rapido else 1.0)
    sobre = {}
    for etq, pieza in (("vigente", act), ("v3", v3)):
        res = barrido_ventana(pieza, env, th)
        print(f"  {etq}:")
        if etq == "v3":
            dh = res["zona conector HOME (SUPUESTA, hasta z 45)"]
            df = res["zona conector FIN (SUPUESTA, hasta z 45)"]
            bajo = th[(th < eh["clic"]) & (dh < 1.0)]
            alto = th[(th > ef["clic"]) & (df < 1.0)]
            sobre = {"HOME": eh["clic"] - (bajo.max() if len(bajo) else th[0]), "FIN": (alto.min() if len(alto) else th[-1]) - ef["clic"],
                     "en_ventana": bool(np.all(dh[(th >= eh["clic"]) & (th <= ef["clic"])] > 1.0) and np.all(df[(th >= eh["clic"]) & (th <= ef["clic"])] > 1.0))}
        for n, d in res.items():
            k = int(np.argmin(d))
            extra = f"; < 0,05 mm (choque) con θ1 {rangos(th, d < 0.05)}" if d[k] < 0.05 else ""
            print(f"    {n:42s} mín {d[k]:6.2f} mm en θ1 = {th[k]:.0f}°{extra}")
            if etq == "v3" and "SUPUESTA" in n:
                print(f"      libre (> 1 mm) con θ1 {rangos(th, d > 1.0)}")
            if etq == "v3" and "SUPUESTA" not in n:
                ok &= d[k] > 0.9
    print(f"  LÍMITE de la v3: sobrerrecorrido libre tras el clic hasta que la pata llega (a < 1 mm) a la zona supuesta del conector: "
          f"HOME {sobre['HOME']:.1f}°, FIN {sobre['FIN']:.1f}° (se exige ≥ {SOBRE_MIN:.0f}°; el margen de los límites blandos es 4°). Dentro de la "
          f"ventana entre clics la zona queda libre: {sobre['en_ventana']}")
    print("    Pasado ese ángulo el tope es DURO (pata contra conector), no la palanca. Solo desaparece si la pata sube por encima del conector.")
    ok &= sobre["HOME"] >= SOBRE_MIN and sobre["FIN"] >= SOBRE_MIN and sobre["en_ventana"]
    semi = pata_semiangulo()
    psi_h = sk3["psi_cad"] + TH_HOME - sk3["theta1_cad"]
    psi_f = sk3["psi_cad"] + TH_FIN - sk3["theta1_cad"]
    ext = math.degrees(math.atan2(19.8, 115.8))
    print(f"  pata v3 (geometría): en el clic de HOME su borde queda {(psi_h + A_PATA - semi) - (-32 + ext):.1f}° antes del extremo de la placa de HOME; "
          f"en el clic de FIN, {(32 + math.degrees(math.atan2(-ZONA_CON[1], 124))) - (psi_f + A_PATA + semi):.1f}° antes de la zona supuesta del conector de FIN "
          f"(ese es el sobrerrecorrido libre)")

    print("\n== 4. Barrido de J1 0…360° contra todo lo fijo (nubes del ensamblaje final; resolución ≈ 0,5 mm) ==")
    for etq, pieza in (("vigente", act), ("v3", v3)):
        sw = sorted(barrido_360(pieza, 2.0 if rapido else 1.0), key=lambda r: r[1])[:4]
        print(f"  {etq}: " + "; ".join(f"{d:.2f} mm con {n} (θ1 {t % 360:.0f}°)" for t, d, n in sw))
    print("\nRESULTADO:", "la v3 cumple los criterios CON LOS SUPUESTOS indicados (palanca, conector y cable sin medir; sobrerrecorrido limitado)" if ok else "REVISAR (algún criterio no se cumple)")
    return ok


# ---------------------------------------------------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------------------------------------------------
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 13, "axes.titlesize": 16, "axes.titleweight": "bold", "axes.spines.top": False,
                         "axes.spines.right": False, "figure.facecolor": "white", "savefig.facecolor": "white"})
    return plt


def a_local(P, a_mod):
    o, ex, ey = marco(a_mod)
    P = np.atleast_2d(P) - o[:2]
    return np.c_[P @ ex[:2], P @ ey[:2]]


def dibuja_modulo(ax, plt, conector=True, etiquetas=True):
    from matplotlib.patches import Rectangle
    ax.add_patch(Rectangle((-19.8, -8.2), 39.6, 16.4, fc="#d6ead6", ec="#2e7d32", lw=1.6, zorder=2))
    ax.add_patch(Rectangle((0.1, 1.1), 12.7, 7.1, fc="#555555", ec=INK, lw=1.0, zorder=3))
    for hx, hy in tb.C["switch_holes_local"]:
        ax.add_patch(plt.Circle((hx, hy), 2.75, fc="#bdbdbd", ec=INK, lw=0.8, zorder=3))
    if conector:
        x0, x1, y0, y1 = ZONA_CON
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#9ecbff", ec=C_CON, lw=1.4, hatch="///", alpha=0.8, zorder=4))
    if etiquetas:
        ax.text(6.4, 4.6, "interruptor", color="white", fontsize=11, ha="center", va="center", zorder=5)
        ax.text(9, -5.6, "placa del final", color="#1b5e20", fontsize=12, ha="center", va="center", zorder=5)


def dibuja_palanca(ax, huecos=((4.0, "-", "reposo"), (2.0, "--", "clic"), (0.0, ":", "tope"))):
    for g, ls, lab in huecos:
        w = tb.lever_local(tb.phi_of_gap(g))
        ax.plot(w[:, 0], w[:, 1], color="#8b0000", lw=2.4 if lab != "tope" else 1.8, ls=ls, zorder=6, label=f"palanca (modelo): {lab}")


def dibuja_pieza_local(ax, pieza, theta1, a_mod, color=INK, relleno="#e3e3e3", zs=(25.0, 34.0), lw=2.0):
    g = girar(pieza, theta1)
    for z in zs:
        for seg in cu.section(g.wrapped, z, 40):
            q = a_local(seg, a_mod)
            ax.plot(q[:, 0], q[:, 1], color=color, lw=lw, zorder=7)


def fig_zonas(act, carpeta, plt):
    """00: zonas candidatas de roce del accionador vigente sobre el final de HOME (planta + alzado)."""
    from matplotlib.patches import Polygon, Rectangle
    s = sk_base()
    a_mod = tb.D["site_home_deg"]
    psi = s["psi_cad"] + TH_HOME - s["theta1_cad"]
    skv = sk_vigente(act)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(23, 10.5), gridspec_kw={"width_ratios": [1.0, 1.05]})
    dibuja_modulo(ax, plt, etiquetas=False)
    ax.text(6.4, 4.6, "interruptor", color="white", fontsize=13, ha="center", va="center", zorder=5)
    ax.text(9, -5.6, "placa del final HOME", color="#1b5e20", fontsize=13, ha="center", va="center", zorder=5)
    dibuja_palanca(ax, ((4.0, "-", "reposo"), (2.0, "--", "clic")))
    dibuja_pieza_local(ax, act, TH_HOME, a_mod, lw=2.2)
    rels, rins = skv["perfil"]
    ang = np.radians(psi + rels)
    iw = a_local(np.c_[rins * np.cos(ang), rins * np.sin(ang)], a_mod)
    ax.plot(iw[:, 0], iw[:, 1], color=C_B, lw=7, alpha=0.85, zorder=8, solid_capstyle="round")
    ua = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi))])
    va = np.array([-ua[1], ua[0]])
    polyA = a_local(np.array([ua * 114 - va * 6, ua * 132.8 - va * 6, ua * 132.8 + va * 6, ua * 114 + va * 6]), a_mod)
    ax.add_patch(Polygon(polyA, fc=C_A, ec=C_A, alpha=0.30, lw=2, zorder=6.5))
    ax.text(*(polyA.mean(0) + np.array([4.5, -3])), "A", fontsize=34, color=C_A, weight="bold", ha="center", va="center", zorder=11)
    ax.text(13, 13.0, "B", fontsize=34, color=C_B, weight="bold", ha="center", va="center", zorder=11)
    ax.add_patch(Rectangle((-4.5, 13.2), 9, 4.5, fc="white", ec=C_CON, lw=1.5, zorder=4))
    ax.plot([-17, -9, 0], [0, 12, 15.4], color=C_CON, lw=3.5, ls=(0, (4, 2)), zorder=6.8)
    ax.plot([-19.8], [8.2], "o", ms=20, mfc="none", mec=C_C, mew=3.5, zorder=12)
    kw = dict(fontsize=15, zorder=13, arrowprops=dict(arrowstyle="-", color=INK, lw=1.3), bbox=dict(fc="white", ec="#999999", lw=0.8, pad=4))
    ax.annotate("A  «parte superior»: el brazo pasa por ENCIMA del conector.\nTecho del hueco del brazo a z 32 → 10,4 mm libres sobre la placa", (-13, -6.5), xytext=(-52, -27), **kw)
    ax.annotate("B  «la curva»: cara interior del faldón.\nPasa a 1,3 mm del canto de la placa", (17, 11.0), xytext=(6, 37), **kw)
    ax.annotate("B′  esquina de la placa: el faldón la pisa\n0,17 mm en planta (en altura libra 1,4 mm\nsobre una placa de 1,6: toca lo que sobresalga)", (-20.6, 9.4), xytext=(-57, 33), **kw)
    ax.annotate("zona del conector + cable\n(SUPUESTO: no está en el CAD)", (ZONA_CON[0], -1), xytext=(-57, -9), **kw)
    ax.annotate("palanca (modelo):\nreposo — / clic - -", (15.5, 12.4), xytext=(29, 22), **kw)
    ax.annotate("pasacables de la tapa\n(debajo del faldón)", (4.5, 15), xytext=(27, -16), **kw)
    ax.annotate("", (-30, 19.5), (-50, 17), arrowprops=dict(arrowstyle="->", color=MUT, lw=3))
    ax.text(-57, 24, "el accionador llega\npor aquí (θ1 baja)", fontsize=14, color=MUT, va="center")
    ax.text(-40, -17, "BRAZO", fontsize=15, weight="bold")
    ax.text(-30, 13.2, "FALDÓN", fontsize=15, weight="bold")
    ax.text(0, -36.5, "↓ hacia el eje de J1", fontsize=13, color=MUT, ha="center")
    ax.set_xlim(-59, 53)
    ax.set_ylim(-38, 47)
    ax.set_aspect("equal")
    ax.set_xlabel("a lo largo de la placa (mm)")
    ax.set_ylabel("radial, hacia fuera (mm)")
    ax.set_title(f"PLANTA (desde arriba) — accionador en el clic de HOME, θ1 = {com(TH_HOME)}°", loc="left")
    ax.grid(alpha=0.2)
    # Alzado: corte radial por el eje del brazo
    g = girar(act, TH_HOME)
    for seg in vsection(g, psi):
        bx.plot(seg[:, 0], seg[:, 1], color=INK, lw=2.2, zorder=6)
    bx.add_patch(Polygon([(86, 28), (99.3, 28), (99.3, 32), (132.84, 32), (132.84, 28), (133.5, 28), (133.5, 23), (141.6, 23), (141.6, 37), (86, 37)],
                         fc="#dddddd", ec="none", zorder=1))
    _alzado_fijo(bx, plt)
    z_pcb = 20.0 + PCB_T
    r0, r1 = 124 - 3.8, 124 + 3.8
    bx.add_patch(Rectangle((r0, z_pcb), r1 - r0, 2.5, fc="#333333", ec=INK, zorder=4))
    bx.add_patch(Rectangle((r0, z_pcb + 2.5), r1 - r0, 14.0, fc="#9ecbff", ec=C_CON, lw=1.5, hatch="///", alpha=0.75, zorder=7))
    bx.plot([124, 124, 126, 139.5, 139.5], [z_pcb + 16.5, z_pcb + 21.5, z_pcb + 23.5, 30, 16], color=C_CON, lw=3, ls=(0, (4, 2)), zorder=7)
    bx.plot([99.3, 132.84], [32, 32], color=C_A, lw=8, alpha=0.85, zorder=8, solid_capstyle="butt")
    bx.plot([133.5, 133.5], [23, 37], color=C_B, lw=8, alpha=0.85, zorder=8, solid_capstyle="butt")
    bx.plot([133.5, 141.6], [23, 23], color=C_C, lw=8, alpha=0.85, zorder=8, solid_capstyle="butt")
    bx.annotate("A  techo del hueco del brazo (z 32)\nSolo 10,4 mm libres sobre la placa.\nUn Dupont vertical mide ≈ 16,5 mm → choca ≈ 6 mm", (108, 32), xytext=(86.5, 59), fontsize=15, zorder=13,
                arrowprops=dict(arrowstyle="-", color=C_A, lw=2), bbox=dict(fc="white", ec=C_A, lw=2, pad=5))
    bx.annotate("B  cara interior del faldón («la curva»)\nA 1,3 mm del canto de la placa (r 132,2);\npisa la esquina 0,17 mm en planta", (133.5, 31), xytext=(147, 30.5), fontsize=15, zorder=13,
                arrowprops=dict(arrowstyle="-", color=C_B, lw=2), bbox=dict(fc="white", ec=C_B, lw=2, pad=5))
    bx.annotate("C  canto inferior del faldón (z 23)\n7 mm sobre la tapa: el cable que va\nal pasacables pasa por debajo", (138, 23), xytext=(147, 7), fontsize=15, zorder=13,
                arrowprops=dict(arrowstyle="-", color=C_C, lw=2), bbox=dict(fc="white", ec=C_C, lw=2, pad=5))
    bx.annotate("conector Dupont enchufado, pines\nverticales (SUPUESTO): llega a z ≈ 38", (r1, 37.5), xytext=(150, 47), fontsize=14, zorder=13,
                arrowprops=dict(arrowstyle="-", color=INK), bbox=dict(fc="white", ec="#999999", lw=0.8, pad=4))
    bx.text(128.5, 45.8, "cable (supuesto)", fontsize=13, color=MUT)
    _cota(bx, 106, z_pcb, 32, "10,4")
    _cota(bx, 93, 16, 28, "12,0")
    bx.text(87, 33.7, "BRAZO", fontsize=15, weight="bold", color=INK)
    bx.text(134.3, 38.2, "FALDÓN", fontsize=14, weight="bold", color=INK)
    bx.set_xlim(85, 186)
    bx.set_ylim(3, 70)
    bx.set_aspect("equal")
    bx.set_xlabel("distancia al eje de J1 (mm)")
    bx.set_ylabel("altura z (mm)")
    bx.set_title("ALZADO — corte a lo largo del brazo", loc="left")
    bx.grid(alpha=0.2)
    fig.suptitle("Accionador_J1 vigente (08/11) sobre el final de HOME: zonas candidatas de roce con el conector y el cable",
                 fontsize=21, weight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.015, "Del CAD: accionador, placa (modelo simplificado) y tapa. NO están en el CAD y son SUPUESTOS: conector (en el extremo de la placa "
             "por el que llega el brazo), cable y palanca.", fontsize=13.5, color=MUT)
    fig.tight_layout(rect=(0, 0.035, 1, 0.94))
    fig.savefig(carpeta / "00_zonas_de_roce.png", dpi=100)
    plt.close(fig)


def _alzado_fijo(bx, plt):
    from matplotlib.patches import Rectangle
    bx.add_patch(Rectangle((60, 12), 100, 4, fc="#e9eef5", ec="#8aa0bd", lw=1))
    bx.add_patch(Rectangle((113.8, 16), 20.4, 4, fc="#e9eef5", ec="#8aa0bd", lw=1))
    bx.text(88, 13.2, "tapa de la base", fontsize=12, color=MUT)
    bx.text(114.5, 17.2, "peana", fontsize=12, color=MUT)
    bx.add_patch(Rectangle((115.8, 20), 16.4, PCB_T, fc="#d6ead6", ec="#2e7d32", lw=1.5, zorder=3))
    bx.add_patch(Rectangle((125.1, 20 + PCB_T), 7.1, 27 - 20 - PCB_T, fc="#888888", ec=INK, lw=1, alpha=0.55, zorder=2))
    bx.plot([136.7], [25.0], "o", color="#8b0000", ms=9, zorder=5)
    bx.annotate("palanca\n(modelo)", (136.7, 25), xytext=(144.5, 18.5), fontsize=12, arrowprops=dict(arrowstyle="-", color=INK))


def _cota(bx, x, z0, z1, txt, dx=0.6):
    bx.annotate("", (x, z0), (x, z1), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.3))
    bx.text(x + dx, (z0 + z1) / 2, txt, fontsize=13, va="center", bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.5))


def fig_planta(act, v3, carpeta, plt):
    """01: planta del final de HOME con el faldón vigente y el propuesto (en el clic), en el marco de la placa."""
    s, sk3 = sk_base(), sk_v3()
    a_mod = tb.D["site_home_deg"]
    psi = s["psi_cad"] + TH_HOME - s["theta1_cad"]
    fig, axs = plt.subplots(1, 2, figsize=(22, 9.6), sharey=True)
    kw = dict(fontsize=13.5, zorder=13, arrowprops=dict(arrowstyle="-", color=INK, lw=1.2), bbox=dict(fc="white", ec="#999999", lw=0.8, pad=4))
    for ax, pieza, tit in ((axs[0], act, "VIGENTE (08/11)"), (axs[1], v3, "PROPUESTA v3")):
        dibuja_modulo(ax, plt)
        dibuja_palanca(ax)
        dibuja_pieza_local(ax, pieza, TH_HOME, a_mod, lw=2.2)
        # arcos de referencia concéntricos con J1: reposo, clic y tope de la palanca del modelo
        for g, ls in ((4.0, "-"), (2.0, "--"), (0.0, ":")):
            r = tb.lever_rmax(tb.phi_of_gap(g), a_mod)
            t = np.radians(np.linspace(a_mod - 22, a_mod + 22, 120))
            q = a_local(np.c_[r * np.cos(t), r * np.sin(t)], a_mod)
            ax.plot(q[:, 0], q[:, 1], color="#8b0000", lw=0.8, ls=ls, alpha=0.5, zorder=1)
        ax.set_xlim(-62, 50)
        ax.set_ylim(-34, 40)
        ax.set_aspect("equal")
        ax.grid(alpha=0.2)
        ax.set_xlabel("a lo largo de la placa (mm)")
        ax.set_title(tit, loc="left", fontsize=17)
        ax.text(0, -32.5, "↓ hacia el eje de J1", fontsize=12, color=MUT, ha="center")
    axs[0].set_ylabel("radial, hacia fuera (mm)")
    ax = axs[0]
    ax.annotate("el brazo queda ENCIMA de la\nzona del conector (rayada, supuesta)\ncon θ1 151…160°", (-12, -3), xytext=(-60, -27), **kw)
    ax.annotate("cara interior recta: r 133,5 en el centro.\nPisa la esquina de la placa (r 133,67)", (-19.8, 8.4), xytext=(-60, 30), **kw)
    ax.annotate("rampa de entrada ≈ 39°", (13.5, 12.8), xytext=(22, 30), **kw)
    ax.annotate("a 5° pasado el clic la palanca\nllega al tope y el faldón sigue\nempujando 0,7 mm más", (4, 9.4), xytext=(8, -24), **kw)
    ax = axs[1]
    sk = sk3
    ax.annotate(f"cara interior CONCÉNTRICA, r {com(sk['r_in'], 2)}:\npalanca 1,0 mm pasada del clic y 1,0 antes del tope,\ncon cualquier sobrerrecorrido. A 1,5 mm de la esquina", (-19, 11.6), xytext=(-61, 27), **kw)
    ax.annotate(f"rampa de entrada {RAMPA_DEG:.0f}° (más suave)", (16.5, 13.2), xytext=(18, 33), **kw)
    ax.annotate("nada pasa por encima de la placa\nde HOME: el brazo gira antes (travesaño)\ny sale por fuera de su extremo", (-17, -3), xytext=(-25, -24), **kw)
    ax.annotate("pata radial (z 30…37) a +12,6°:\n5,7° de margen hasta la placa", (-37, 3), xytext=(-61, -14), **kw)
    h, lab = axs[1].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower right", bbox_to_anchor=(0.985, 0.045), ncol=3, fontsize=13, frameon=False)
    fig.suptitle(f"Final de HOME en planta, en el clic (θ1 = {com(TH_HOME)}°): faldón vigente y propuesto. El accionador llega desde la izquierda",
                 fontsize=20, weight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.015, "Líneas finas rojas: radios (concéntricos con J1) que alcanza la palanca en reposo (138,2), clic (136,2) y tope (134,2). Contornos negros: accionador "
             "cortado a z 25 (faldón) y z 34 (brazo). Palanca y zona del conector (rayada): supuestos.", fontsize=12.5, color=MUT)
    fig.tight_layout(rect=(0, 0.075, 1, 0.94))
    fig.savefig(carpeta / "01_planta_faldon_actual_y_v3.png", dpi=100)
    plt.close(fig)


def fig_hueco(act, v3, carpeta, plt):
    """02: hueco palanca–cuerpo frente a θ1 con el faldón vigente y el propuesto (HOME y FIN)."""
    skv = sk_vigente(act)
    s3 = sk_v3()
    sk3 = {"psi_cad": s3["psi_cad"], "theta1_cad": s3["theta1_cad"], "perfil": perfil_interior(v3)}
    S = tb.S
    fig, axs = plt.subplots(1, 2, figsize=(18, 8), sharey=True)
    for ax, (nombre, a, sentido, lim) in zip(axs, (("HOME (se llega bajando θ1)", tb.D["site_home_deg"], "down", (163, 138)),
                                                   ("FIN (se llega subiendo θ1)", tb.D["site_fin_deg"], "up", (188, 213)))):
        tab = tb.LeverTable(a, 0.01)
        th = np.arange(min(lim), max(lim) + 0.05, 0.1)
        ax.axhspan(-0.9, S["lever_gap_stop"], color="#f4c7c3", alpha=0.6, zorder=0)
        ax.text(lim[0] + (-0.4 if sentido == "down" else 0.4), -0.45, "más allá del tope: la palanca se clava", fontsize=12, color="#8b0000",
                ha="left", va="center")
        for lvl, lab in ((S["lever_gap_rest"], "reposo"), (S["lever_gap_switch"], "clic"), (S["lever_gap_stop"], "tope")):
            ax.axhline(lvl, color=MUT, lw=1, ls=":")
            ax.text(lim[0] + (-0.4 if sentido == "down" else 0.4), lvl + 0.08, lab, fontsize=12, color=MUT, ha="left")
        for sk, col, lab in ((skv, C_OLD, "vigente (08/11)"), (sk3, C_NEW, "propuesta v3")):
            g = np.array([tab.gap(t, sk) for t in th])
            fuera = ~np.isfinite(g)
            g = np.where(fuera, np.nan, g)
            ax.plot(th, g, color=col, lw=2.6, label=lab)
            if fuera.any():
                ax.text(float(np.mean(th[fuera])), -0.72, "> 0,6 mm pasado el tope", fontsize=11, color=col, ha="center", va="center")
            ev, _ = eventos(sk, a, sentido)
            ax.plot([ev["clic"]], [S["lever_gap_switch"]], "o", ms=9, mfc="white", mec=col, mew=2.2, zorder=5)
        evv, _ = eventos(skv, a, sentido)
        ev3, _ = eventos(sk3, a, sentido)
        ax.annotate(f"clic: vigente {com(evv['clic'])}°, v3 {com(ev3['clic'])}°", (ev3["clic"], S["lever_gap_switch"]),
                    xytext=(ev3["clic"] + (-2.5 if sentido == "down" else 2.5), 3.1), fontsize=13, arrowprops=dict(arrowstyle="-", color=INK),
                    ha="left")
        if not math.isnan(evv["tope"]):
            ax.annotate(f"vigente: tope a {com(evv['tope'])}°\n({com(abs(evv['tope'] - evv['clic']))}° tras el clic)", (evv["tope"], 0),
                        xytext=(evv["tope"] + (-1.2 if sentido == "down" else 1.2), 0.5), fontsize=13, arrowprops=dict(arrowstyle="-", color=INK),
                        ha="left", va="center", bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))
        ax.text(ev3["clic"] + (-11 if sentido == "down" else 11), HUECO_MESETA + 0.12, "v3: meseta a 1,0 mm", fontsize=13, color=INK, ha="center")
        ax.set_xlim(*lim)
        ax.set_ylim(-0.9, 4.4)
        ax.set_xlabel("θ1 (°) — el sentido de llegada va de izquierda a derecha")
        ax.set_title(nombre, loc="left")
        ax.grid(alpha=0.2)
    axs[0].set_ylabel("hueco palanca–cuerpo (mm)")
    axs[0].legend(loc="upper right", fontsize=13)
    fig.suptitle("Recorrido de la palanca (modelo sin verificar) al girar J1: faldón vigente y propuesto", fontsize=19, weight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.015, "Modelo de palanca de docs/cad/final_carrera_medidas.md (hueco 4,0 en reposo, 2,0 al clic, 0 en el tope): TODO(verificar con calibre).",
             fontsize=12.5, color=MUT)
    fig.tight_layout(rect=(0, 0.04, 1, 0.93))
    fig.savefig(carpeta / "02_hueco_palanca_vs_theta1.png", dpi=100)
    plt.close(fig)


def fig_pieza(act, v3, carpeta, plt):
    """03: la pieza propuesta en planta (marco del brazo) con lo que cambia resaltado, y dos cortes."""
    from matplotlib.patches import Polygon
    s, sk = sk_base(), sk_v3()
    psi = s["psi_cad"]
    ca, sa = math.cos(math.radians(psi)), math.sin(math.radians(psi))

    def uv(P):
        P = np.atleast_2d(P)
        return np.c_[P[:, 0] * ca + P[:, 1] * sa, -P[:, 0] * sa + P[:, 1] * ca]

    fig = plt.figure(figsize=(22, 12))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.25, 1.0])
    ax = fig.add_subplot(gs[:, 0])
    # contorno en planta = unión de cortes a varias alturas
    for pieza, col, lw, ls, zo in ((act, C_OLD, 1.6, (0, (5, 3)), 3), (v3, INK, 2.2, "-", 5)):
        for z in (22.0, 25.0, 29.0, 34.0):
            for seg in cu.section(pieza.wrapped, z, 40):
                q = uv(seg)
                ax.plot(q[:, 0], q[:, 1], color=col, lw=lw, ls=ls, zorder=zo)
    # relleno de lo nuevo (r ≥ U_CORTE)
    t = np.radians(np.linspace(-sk["h_cw"], sk["h_ccw"], 200))
    rb = _orig_boundary(np.degrees(t), sk)
    poly = np.r_[np.c_[rb * np.cos(t), rb * np.sin(t)], np.c_[sk["r_out"] * np.cos(t[::-1]), sk["r_out"] * np.sin(t[::-1])]]
    ax.add_patch(Polygon(poly, fc=C_NEW, alpha=0.30, ec="none", zorder=2))
    semi = math.degrees(math.asin(ANCHO / 2 / R_TRAV[0]))
    t = np.radians(np.linspace(-semi, A_PATA + semi, 60))
    ax.add_patch(Polygon(np.r_[np.c_[R_TRAV[0] * np.cos(t), R_TRAV[0] * np.sin(t)], np.c_[R_TRAV[1] * np.cos(t[::-1]), R_TRAV[1] * np.sin(t[::-1])]],
                         fc=C_NEW, alpha=0.30, ec="none", zorder=2))
    ap = math.radians(A_PATA)
    up, vp = np.array([math.cos(ap), math.sin(ap)]), np.array([-math.sin(ap), math.cos(ap)])
    ax.add_patch(Polygon([up * R_TRAV[1] - vp * 6, up * sk["r_in"] - vp * 6, up * sk["r_in"] + vp * 6, up * R_TRAV[1] + vp * 6],
                         fc=C_NEW, alpha=0.30, ec="none", zorder=2))
    tc = np.radians(np.linspace(-33, 38, 80))
    ax.plot(U_CORTE * np.cos(tc), U_CORTE * np.sin(tc), color=C_A, lw=1.5, ls="--", zorder=1)
    ax.text(U_CORTE * math.cos(tc[0]) - 2, U_CORTE * math.sin(tc[0]) - 1, f"← igual que el vigente (r < {U_CORTE:.0f})", color=C_A, fontsize=13, ha="right")
    ax.text(U_CORTE * math.cos(tc[0]) + 2, U_CORTE * math.sin(tc[0]) - 1, "nuevo →", color=C_A, fontsize=13, ha="left")
    kw = dict(fontsize=13.5, zorder=13, arrowprops=dict(arrowstyle="-", color=INK, lw=1.2), bbox=dict(fc="white", ec="#999999", lw=0.8, pad=4))
    ax.annotate("abrazadera en U + M3×30 + tuerca:\nSIN CAMBIOS (mismo sólido)", (50, 9), xytext=(28, 33), **kw)
    ax.annotate(f"travesaño en arco r {R_TRAV[0]:.0f}…{R_TRAV[1]:.0f},\nz {Z_BRAZO[0]:.0f}…{Z_BRAZO[1]:.0f} (por dentro de las peanas)", (102, 14), xytext=(26, 52), **kw)
    ax.annotate(f"pata radial a +{com(A_PATA)}°,\n{ANCHO:.0f} de ancho, z {Z_PATA:.0f}…{Z_BRAZO[1]:.0f}", (120, 27), xytext=(106, 57), **kw)
    ax.annotate(f"faldón concéntrico: r {com(sk['r_in'], 2)}…{com(sk['r_out'], 2)},\nz {Z_FALDON[0]:.0f}…{Z_FALDON[1]:.0f}, de {com(-sk['h_cw'])}° a +{com(sk['h_ccw'])}°", (138.5, -8), xytext=(146, -22), **kw)
    ax.annotate(f"rampas de {RAMPA_DEG:.0f}° en los dos extremos\n({com(math.radians(sk['chamfer_deg']) * sk['r_in'])} mm de largo, {com(sk['c_depth'])} de fondo)", (131.5, -33.5), xytext=(100, -46), **kw)
    ax.annotate("alero z 30…37: une la pata\ncon el faldón por encima\ndel plano de la palanca", (134, 33.5), xytext=(146, 30), **kw)
    ax.annotate("brazo vigente (a trazos):\nse elimina; era lo que pasaba\nsobre el conector de HOME", (118, -3), xytext=(146, 2), **kw)
    ax.plot([], [], color=C_OLD, lw=1.6, ls=(0, (5, 3)), label="vigente (08/11)")
    ax.plot([], [], color=INK, lw=2.2, label="propuesta v3")
    ax.add_patch(Polygon([(0, 0)], fc=C_NEW, alpha=0.30, label="material nuevo"))
    ax.legend(loc="lower right", fontsize=13)
    ax.set_xlim(22, 192)
    ax.set_ylim(-62, 68)
    ax.set_aspect("equal")
    ax.grid(alpha=0.2)
    ax.set_xlabel("u: a lo largo del brazo, desde el eje de J1 (mm)")
    ax.set_ylabel("v (mm) — + = sentido antihorario (hacia FIN)")
    ax.set_title("PLANTA de la pieza (vista desde arriba)", loc="left")
    # cortes
    for k, (az, tit) in enumerate(((0.0, "CORTE por el eje del brazo (0°): ya no hay brazo sobre la placa"),
                                   (A_PATA, f"CORTE por la pata (+{com(A_PATA)}°)"))):
        bx = fig.add_subplot(gs[k, 1])
        for pieza, col, lw, ls in ((act, C_OLD, 1.5, (0, (5, 3))), (v3, INK, 2.2, "-")):
            for seg in vsection(pieza, psi + az):
                bx.plot(seg[:, 0], seg[:, 1], color=col, lw=lw, ls=ls, zorder=6 if col == INK else 4)
        _alzado_fijo(bx, plt)
        if k == 0:
            bx.text(62, 43.5, "A trazos: pieza vigente. Placa, interruptor y palanca: referencia\n(la pieza gira; pasa sobre ellos según θ1)", fontsize=12, color=MUT)
            _cota(bx, 136.2, Z_FALDON[0], Z_FALDON[1], "14")
            bx.annotate("libre sobre la placa", (122, 30), xytext=(112, 39.2), fontsize=13, arrowprops=dict(arrowstyle="-", color=INK))
        else:
            _cota(bx, 121, 27, Z_PATA, "3,0", dx=0.8)
            _cota(bx, 104, 24, 28, "4,0 (piñón)", dx=0.8)
            bx.text(62, 43.5, "la pata pasa sobre la placa de FIN solo por el lado\ndel interruptor (z ≤ 27), nunca sobre el conector", fontsize=12, color=MUT)
        bx.set_xlim(58, 160)
        bx.set_ylim(10, 50)
        bx.set_aspect("equal")
        bx.grid(alpha=0.2)
        bx.set_ylabel("z (mm)")
        bx.set_title(tit, loc="left", fontsize=14)
    bx.set_xlabel("distancia al eje de J1 (mm)")
    fig.suptitle("Accionador_J1 v3 (propuesta): qué cambia respecto a la pieza vigente", fontsize=20, weight="bold", x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0.0, 1, 0.95))
    fig.savefig(carpeta / "03_pieza_v3_cambios.png", dpi=100)
    plt.close(fig)


def imagenes(act, v3, carpeta: Path):
    plt = _plt()
    carpeta.mkdir(parents=True, exist_ok=True)
    fig_zonas(act, carpeta, plt)
    fig_planta(act, v3, carpeta, plt)
    fig_hueco(act, v3, carpeta, plt)
    fig_pieza(act, v3, carpeta, plt)
    for f in sorted(carpeta.glob("0*.png")):
        print("imagen:", f)


# ---------------------------------------------------------------------------------------------------------------------
# Exportación (solo fuera del proyecto mientras la propuesta no esté aprobada)
# ---------------------------------------------------------------------------------------------------------------------
def exportar(v3, carpeta: Path):
    carpeta = carpeta.resolve()
    if carpeta == ROOT or ROOT in carpeta.parents:
        raise SystemExit(f"--export: {carpeta} está dentro del proyecto. La v3 es una PROPUESTA sin aprobar: exporta a una carpeta de fuera.")
    carpeta.mkdir(parents=True, exist_ok=True)
    bb = v3.BoundingBox()
    impr = (v3.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180))
    b2 = impr.BoundingBox()
    impr = impr.translate(cq.Vector(-(b2.xmin + b2.xmax) / 2, -(b2.ymin + b2.ymax) / 2, -b2.zmin))
    destinos = {"Accionador_J1_v3.stp": v3, "Accionador_J1_v3_imprimir.stp": impr, "Accionador_J1_v3_imprimir.stl": impr}
    for nombre in destinos:
        if (carpeta / nombre).exists():
            raise SystemExit(f"--export: ya existe {carpeta / nombre}; no se sobrescribe.")
    for nombre, shp in destinos.items():
        if nombre.endswith(".stl"):
            cq.exporters.export(cq.Workplane().add(shp), str(carpeta / nombre), tolerance=0.02, angularTolerance=0.1)
        else:
            cq.exporters.export(cq.Workplane().add(shp), str(carpeta / nombre), exportType="STEP")
        print("exportado:", carpeta / nombre)
    re = cq.importers.importStep(str(carpeta / "Accionador_J1_v3.stp")).val()
    print(f"reimportado: vol {re.Volume():.2f} mm3 (original {v3.Volume():.2f}); caja en la pose del CAD "
          f"x {bb.xmin:.1f}…{bb.xmax:.1f}, y {bb.ymin:.1f}…{bb.ymax:.1f}, z {bb.zmin:.1f}…{bb.zmax:.1f}; "
          f"para imprimir (boca abajo): {b2.xlen:.1f} × {b2.ylen:.1f} × {b2.zlen:.1f} mm")


def main():
    global HUECO_MESETA
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--imagenes", type=Path, metavar="CARPETA", help="escribe las figuras 00…03 (PNG)")
    ap.add_argument("--validate", action="store_true", help="pieza, palanca, holguras y barrido de J1 (unos minutos)")
    ap.add_argument("--rapido", action="store_true", help="con --validate: barridos cada 2°")
    ap.add_argument("--export", type=Path, metavar="CARPETA", help="STEP (pose del CAD) y STEP/STL para imprimir; solo FUERA del proyecto")
    ap.add_argument("--palanca", nargs="+", metavar="CLAVE=VALOR", default=[],
                    help="medidas reales de la palanca en lugar de las del modelo (claves del bloque switch de params.yaml), p. ej. "
                         "lever_dir=-1 lever_hinge_xy=11.8,8.7 lever_len=14 lever_gap_rest=3.5 lever_gap_switch=1.8 lever_gap_stop=0.3")
    ap.add_argument("--hueco-meseta", type=float, metavar="MM", help=f"hueco palanca–cuerpo en la meseta (por defecto {HUECO_MESETA})")
    a = ap.parse_args()
    if a.hueco_meseta is not None:
        HUECO_MESETA = a.hueco_meseta
    for kv in a.palanca:
        k, v = kv.split("=", 1)
        if k not in tb.S:
            raise SystemExit(f"--palanca: clave desconocida {k}; valen {sorted(tb.S)}")
        tb.S[k] = [float(x) for x in v.split(",")] if "," in v else (int(v) if k == "lever_dir" else float(v))
    if a.palanca or a.hueco_meseta is not None:
        print("AVISO: palanca/meseta distintas del modelo:", {k: tb.S[k] for k in sorted(tb.S)}, "· hueco de meseta", HUECO_MESETA)
    act = cargar_vigente()
    v3 = construir_v3(act)
    print(f"v3: válida={v3.isValid()} sólidos={len(v3.Solids())} vol={v3.Volume() / 1000:.2f} cm3 (vigente {act.Volume() / 1000:.2f})")
    ok = True
    if a.validate:
        ok = validar(act, v3, a.rapido)
    if a.imagenes:
        imagenes(act, v3, a.imagenes)
    if a.export:
        exportar(v3, a.export)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
