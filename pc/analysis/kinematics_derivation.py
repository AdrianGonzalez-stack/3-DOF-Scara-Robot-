"""Derivación simbólica de la cinemática del SCARA R-P-R a partir del CAD (sympy).

1. Marcos de eslabón con los ejes extraídos del CAD (docs/cad/medidas_cad.json):
   los tres ejes son verticales; J1 en el origen, J3 a L1 de J1, TCP a L3 de J3.
2. Tabla DH estándar (θ, d, a, α) y matrices homogéneas A_i, T01, T02, T03, T0E = T03·Ttool.
3. FK (posición y orientación), Jacobiano geométrico 6x3 y analítico 3x3, determinante.
4. IK cerrada (dos soluciones de codo) y condiciones de alcanzabilidad; verificación
   simbólica/numérica de FK(IK(p)) = p.
5. Validación FK contra la pose con la que está exportado el STEP (TCP y eje J3, < 0,5 mm).
6. Genera: docs/KINEMATICS.md, informe/tablas/dh.md, informe/tablas/matrices_T.md,
   pc/tests/data/kinematics_cases.json y firmware/test/test_kinematics/kinematics_cases.h
   (los mismos vectores los usan pytest y los tests nativos de C++).

Uso:  python pc/analysis/kinematics_derivation.py
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

import sympy as sp

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc"))

from robotctl import kinematics as kn  # noqa: E402

MEDIDAS = ROOT / "docs" / "cad" / "medidas_cad.json"

th1, d2, th3 = sp.symbols("theta_1 d_2 theta_3", real=True)
L1, L3, z0 = sp.symbols("L_1 L_3 z_0", positive=True)
x, y, z = sp.symbols("x y z", real=True)


def dh(theta, d, a, alpha):
    """Matriz homogénea DH estándar: Rot_z(θ)·Trans_z(d)·Trans_x(a)·Rot_x(α)."""
    ct, st = sp.cos(theta), sp.sin(theta)
    ca, sa = sp.cos(alpha), sp.sin(alpha)
    return sp.Matrix([[ct, -st * ca, st * sa, a * ct],
                      [st, ct * ca, -ct * sa, a * st],
                      [0, sa, ca, d],
                      [0, 0, 0, 1]])


DH_TABLE = [
    # (θ, d, a, α)
    (th1, 0, 0, 0),
    (0, d2, L1, 0),
    (th3, 0, L3, 0),
]


def derive():
    A = [sp.simplify(dh(*row)) for row in DH_TABLE]
    T01 = A[0]
    T02 = sp.simplify(T01 * A[1])
    T03 = sp.simplify(T02 * A[2])
    Ttool = sp.Matrix([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, z0], [0, 0, 0, 1]])
    T0E = sp.simplify(T03 * Ttool)
    p = T0E[:3, 3]
    phi = th1 + th3
    q = [th1, d2, th3]
    Jv = sp.simplify(p.jacobian(q))
    # Jacobiano geométrico: rotacional, prismática, rotacional (ejes z de los marcos 0, 1, 2)
    origins = [sp.Matrix([0, 0, 0]), T01[:3, 3], T02[:3, 3]]
    zs = [sp.Matrix([0, 0, 1]), T01[:3, 2], T02[:3, 2]]
    cols = []
    for i, kind in enumerate(["R", "P", "R"]):
        if kind == "R":
            jv = zs[i].cross(p - origins[i])
            jw = zs[i]
        else:
            jv = zs[i]
            jw = sp.Matrix([0, 0, 0])
        cols.append(sp.Matrix.vstack(jv, jw))
    Jg = sp.simplify(sp.Matrix.hstack(*cols))
    detJ = sp.simplify(Jv.det())  # = -L1·L3·sinθ3 con el orden q = [θ1, d2, θ3]
    detXY = sp.simplify(Jv.extract([0, 1], [0, 2]).det())  # bloque plano (θ1, θ3): +L1·L3·sinθ3
    # IK cerrada
    c3 = (x ** 2 + y ** 2 - L1 ** 2 - L3 ** 2) / (2 * L1 * L3)
    s3p = sp.sqrt(1 - c3 ** 2)
    ik = {}
    for name, s3 in (("+", s3p), ("-", -s3p)):
        t3 = sp.atan2(s3, c3)
        t1 = sp.atan2(y, x) - sp.atan2(L3 * s3, L1 + L3 * c3)
        ik[name] = (t1, z - z0, t3)
    return dict(A=A, T01=T01, T02=T02, T03=T03, Ttool=Ttool, T0E=T0E, p=p, phi=phi, Jv=Jv, Jg=Jg, detJ=detJ, detXY=detXY, ik=ik)


def numeric(d, vals):
    fk = sp.lambdify((th1, d2, th3), list(d["p"].subs(vals)), "math")
    iks = {k: sp.lambdify((x, y, z), [e.subs(vals) for e in v], "math") for k, v in d["ik"].items()}
    det = sp.lambdify((th3,), d["detXY"].subs(vals), "math")
    return fk, iks, det


def latex_matrix(M) -> str:
    return sp.latex(M, mat_delim="[", mat_str="bmatrix")


def main() -> int:
    med = {r["key"]: r["valor"] for r in json.loads(MEDIDAS.read_text(encoding="utf-8"))["rows"]}
    g = kn.Geometry.load()
    # Misma geometría que el firmware y robotctl (geometry.yaml, 3 decimales)
    vals = {L1: g.L1, L3: g.L3, z0: g.z0}
    d = derive()
    fk_s, ik_s, det_s = numeric(d, vals)
    report = []

    # --- Comprobación simbólica de la IK: FK(IK(p)) = p en una malla ----------------
    rng = random.Random(1)
    max_err = 0.0
    for _ in range(400):
        r = rng.uniform(abs(g.L1 - g.L3) + 2, g.L1 + g.L3 - 2)
        a = rng.uniform(-math.pi, math.pi)
        px, py, pz = r * math.cos(a), r * math.sin(a), rng.uniform(-40, 200)
        for k in ("+", "-"):
            t1, dd, t3 = ik_s[k](px, py, pz)
            ex = fk_s(t1, dd, t3)
            max_err = max(max_err, math.dist(ex, (px, py, pz)))
    report.append(f"FK(IK(p)) en 800 puntos (sympy -> numérico): error máx. {max_err:.2e} mm")

    # --- Comparación sympy <-> robotctl.kinematics -----------------------------------
    max_diff = 0.0
    for _ in range(300):
        q = (rng.uniform(-170, 170), rng.uniform(0, 240), rng.uniform(-170, 170))
        a = fk_s(math.radians(q[0]), q[1], math.radians(q[2]))
        b = kn.fk(g, *q)[:3]
        max_diff = max(max_diff, math.dist(a, b))
    report.append(f"FK sympy vs robotctl.kinematics (300 poses): diferencia máx. {max_diff:.2e} mm")
    det_ok = all(abs(det_s(math.radians(t)) - kn.jacobian_det(g, t)) < 1e-9 for t in range(-180, 181, 7))
    report.append(f"det del bloque plano sympy == firmware/robotctl (L1·L3·sinθ3): {det_ok}")

    # --- Validación contra el CAD ---------------------------------------------------------
    q_cad = (med["theta1_cad"], med["d2_cad"], med["theta3_cad"])
    p_cad = (med["tcp_x_cad"], med["tcp_y_cad"], med["tcp_z_cad"])
    p_fk = fk_s(math.radians(q_cad[0]), q_cad[1], math.radians(q_cad[2]))
    err_tcp = math.dist(p_fk, p_cad)
    T02n = sp.lambdify((th1, d2), list(d["T02"][:3, 3].subs(vals)), "math")
    j3 = T02n(math.radians(q_cad[0]), q_cad[1])
    err_j3 = math.hypot(j3[0] - med["j3_axis_x"], j3[1] - med["j3_axis_y"])
    report.append(f"Validación CAD: FK(θ1={q_cad[0]:.3f}°, d2={q_cad[1]:.3f}, θ3={q_cad[2]:.3f}°) = "
                  f"({p_fk[0]:.3f}, {p_fk[1]:.3f}, {p_fk[2]:.3f}) vs TCP CAD ({p_cad[0]:.3f}, {p_cad[1]:.3f}, {p_cad[2]:.3f}): "
                  f"error {err_tcp:.4f} mm -> {'OK' if err_tcp < 0.5 else 'FALLA'}")
    report.append(f"Validación CAD: origen del marco 2 (eje J3) error {err_j3:.4f} mm -> {'OK' if err_j3 < 0.5 else 'FALLA'}")

    # --- Vectores de prueba compartidos -------------------------------------------------
    cases = {"geometry": {"L1": g.L1, "L3": g.L3, "z0": g.z0, "keep": [g.keep_xmin, g.keep_xmax, g.keep_ymin, g.keep_ymax, g.keep_z],
                          "singular_deg": g.singular_deg},
             "fk": [], "ik": [], "unreachable": [], "singular": []}
    hand = [(0, 0, 0), (90, 0, 0), (0, 0, 180), (45, 100, 90), (-30, 50, -60), (120, 200, 45), (163.801, 186.967, 51.008)]
    for q in hand + [(rng.uniform(-170, 170), rng.uniform(0, 240), rng.uniform(-150, 150)) for _ in range(40)]:
        xx, yy, zz, ph = kn.fk(g, *q)
        cases["fk"].append({"q": list(q), "p": [xx, yy, zz], "phi": ph})
    for _ in range(40):
        r = rng.uniform(abs(g.L1 - g.L3) + 5, g.L1 + g.L3 - 5)
        a = rng.uniform(-math.pi, math.pi)
        p = (r * math.cos(a), r * math.sin(a), rng.uniform(-40, 200))
        sols = kn.ik_both(g, *p)
        cases["ik"].append({"p": list(p), "q_pos": list(sols[0]), "q_neg": list(sols[1])})
    cases["unreachable"] = [[g.L1 + g.L3 + 1, 0, 0], [0, 0, 0], [5, 5, 50], [-500, 300, 0]]
    cases["singular"] = [[0, 50, 0], [30, 10, 1.0], [10, 20, 179.5], [-45, 0, -2.0]]
    out_json = ROOT / "pc" / "tests" / "data" / "kinematics_cases.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(cases, indent=1), encoding="utf-8")
    write_cpp_header(cases, ROOT / "firmware" / "test" / "test_kinematics" / "kinematics_cases.h")

    # --- Documentos ---------------------------------------------------------------------
    write_docs(d, med, g, report)
    for r in report:
        print(r)
    return 0 if err_tcp < 0.5 and err_j3 < 0.5 and max_err < 1e-6 and max_diff < 1e-9 and det_ok else 1


def write_cpp_header(cases: dict, path: Path) -> None:
    lines = ["// GENERADO por pc/analysis/kinematics_derivation.py desde pc/tests/data/kinematics_cases.json.",
             "// No editar: volver a ejecutar el script. (pytest comprueba que está sincronizado)",
             "#pragma once", "",
             "struct FkCase { double q[3]; double p[3]; };",
             "struct IkCase { double p[3]; double qPos[3]; double qNeg[3]; };", ""]
    g = cases["geometry"]
    lines.append(f"constexpr double CASES_L1 = {g['L1']!r};")
    lines.append(f"constexpr double CASES_L3 = {g['L3']!r};")
    lines.append(f"constexpr double CASES_Z0 = {g['z0']!r};")
    lines.append("")
    lines.append("static const FkCase FK_CASES[] = {")
    for c in cases["fk"]:
        lines.append("    {{%r, %r, %r}, {%r, %r, %r}}," % (*c["q"], *c["p"]))
    lines.append("};")
    lines.append("static const IkCase IK_CASES[] = {")
    for c in cases["ik"]:
        lines.append("    {{%r, %r, %r}, {%r, %r, %r}, {%r, %r, %r}}," % (*c["p"], *c["q_pos"], *c["q_neg"]))
    lines.append("};")
    lines.append("static const double UNREACHABLE_CASES[][3] = {")
    for c in cases["unreachable"]:
        lines.append("    {%r, %r, %r}," % tuple(c))
    lines.append("};")
    lines.append("static const double SINGULAR_CASES[][3] = {")
    for c in cases["singular"]:
        lines.append("    {%r, %r, %r}," % tuple(c))
    lines.append("};")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_docs(d, med, g, report) -> None:
    dh_rows = [("1", r"\theta_1", "0", "0", "0", "rotación"),
               ("2", "0", "d_2", "L_1", "0", "prismática"),
               ("3", r"\theta_3", "0", "L_3", "0", "rotación")]
    dh_md = ["| i | θᵢ | dᵢ | aᵢ | αᵢ | Tipo |", "|---|---|---|---|---|---|"]
    for i, t, dd, a, al, k in dh_rows:
        dh_md.append(f"| {i} | ${t}$ | ${dd}$ | ${a}$ | {al} | {k} |")
    dh_md.append("")
    dh_md.append(f"Valores (CAD): $L_1$ = {med['L1']:.3f} mm, $L_3$ = {med['L3']:.3f} mm, "
                 f"$z_0$ = {med['tcp_z_at_d2_0']:.3f} mm (herramienta: $T_{{tool}} = \\mathrm{{Trans}}_z(z_0)$).")
    tab_dir = ROOT / "informe" / "tablas"
    tab_dir.mkdir(parents=True, exist_ok=True)
    (tab_dir / "dh.md").write_text("# Tabla DH estándar del robot (origen: CAD)\n\n" + "\n".join(dh_md) + "\n", encoding="utf-8")

    def blk(name, M):
        return f"$$\n{name} = {latex_matrix(M)}\n$$\n"

    mats = ["# Matrices de transformación homogénea (DH estándar)\n",
            "Generado por `pc/analysis/kinematics_derivation.py` (sympy).\n",
            blk("A_1", d["A"][0]), blk("A_2", d["A"][1]), blk("A_3", d["A"][2]),
            blk("T_{02} = A_1 A_2", d["T02"]), blk("T_{03} = A_1 A_2 A_3", d["T03"]),
            blk("T_{0E} = T_{03}\\,T_{tool}", d["T0E"])]
    (tab_dir / "matrices_T.md").write_text("\n".join(mats), encoding="utf-8")

    p = d["p"]
    k = ["# Cinemática del robot SCARA R-P-R",
         "",
         "Documento generado por `pc/analysis/kinematics_derivation.py` (sympy) a partir de los ejes",
         "extraídos del ensamblaje STEP (`docs/cad/medidas_cad.md`). El código C++ (`firmware/src/Kinematics.cpp`)",
         "y Python (`pc/robotctl/kinematics.py`) implementan estas mismas expresiones y se comprueban con",
         "los vectores de `pc/tests/data/kinematics_cases.json`.",
         "",
         "## Sistemas de referencia y convenciones",
         "",
         "- **Marco base {0}**: origen en el centro de PlatoBase sobre el eje J1, 68 mm por encima del apoyo de la base;",
         "  Z vertical hacia arriba; X hacia el motor de J1 (el piñón está en (85, 0) mm). Unidades: mm y grados.",
         "- **θ1**: ángulo del eslabón 1 (vector J1→J3) respecto a +X, positivo antihorario visto desde arriba.",
         "- **d2**: altura del carro Z sobre su posición geométrica más baja del CAD (codo contra el final de Z abajo).",
         "- **θ3**: ángulo del vector J3→TCP respecto al eslabón 1, positivo antihorario visto desde arriba.",
         "- **TCP**: eje del piñón de la pinza (centro entre las dos cremalleras), a la altura de la punta de los dedos.",
         "  Por eso $L_3$ es la distancia J3→TCP (184,98 mm) y no el extremo del antebrazo (215 mm).",
         "- **Ceros articulares**: θ1 = 0 con el brazo hacia +X; θ3 = 0 con el brazo estirado; d2 = 0 abajo.",
         "  En el robot real el cero lo fija el homing: `homeoff` es el valor articular en el borde del final (TODO(HW)).",
         "- **Codo**: `+` = θ3 > 0, `-` = θ3 < 0.",
         "",
         "## Tabla DH estándar",
         "",
         *dh_md,
         "",
         "## Matrices homogéneas",
         "",
         blk("A_1", d["A"][0]), blk("A_2", d["A"][1]), blk("A_3", d["A"][2]),
         blk("T_{03}", d["T03"]), blk("T_{0E} = T_{03}\\,T_{tool}", d["T0E"]),
         "## Cinemática directa",
         "",
         f"$$x = {sp.latex(p[0])}$$",
         f"$$y = {sp.latex(p[1])}$$",
         f"$$z = {sp.latex(p[2])}$$",
         "$$\\varphi = \\theta_1 + \\theta_3$$ (orientación del antebrazo; la pinza no tiene muñeca)",
         "",
         "## Jacobiano",
         "",
         "Analítico de posición ($\\dot p = J_v\\,\\dot q$, $q = [\\theta_1, d_2, \\theta_3]$):",
         "",
         f"$$J_v = {latex_matrix(d['Jv'])}$$",
         "",
         "Geométrico (6×3, filas de velocidad lineal y angular):",
         "",
         f"$$J = {latex_matrix(d['Jg'])}$$",
         "",
         f"$$\\det J_v = {sp.latex(d['detJ'])}$$ (orden $q = [\\theta_1, d_2, \\theta_3]$); el firmware usa el bloque plano",
         f"$$\\det J_{{xy}} = \\det\\frac{{\\partial(x,y)}}{{\\partial(\\theta_1,\\theta_3)}} = {sp.latex(d['detXY'])}$$",
         "",
         "**Singularidades**: $\\sin\\theta_3 = 0$, es decir θ3 = 0° (brazo estirado, borde exterior del espacio de trabajo,",
         "$r = L_1 + L_3$) y θ3 = ±180° (plegado, borde interior $r = |L_1 - L_3|$). El firmware rechaza movimientos",
         "cartesianos con $|\\sin\\theta_3| < \\sin 3°$ (parámetro `geom singular`).",
         "",
         "## Cinemática inversa (cerrada)",
         "",
         "$$\\cos\\theta_3 = \\frac{x^2 + y^2 - L_1^2 - L_3^2}{2 L_1 L_3}$$",
         "$$\\theta_3 = \\operatorname{atan2}(\\pm\\sqrt{1-\\cos^2\\theta_3},\\ \\cos\\theta_3)$$",
         "$$\\theta_1 = \\operatorname{atan2}(y, x) - \\operatorname{atan2}(L_3\\sin\\theta_3,\\ L_1 + L_3\\cos\\theta_3)$$",
         "$$d_2 = z - z_0$$",
         "",
         "**Alcanzabilidad**: $|L_1 - L_3| \\le \\sqrt{x^2+y^2} \\le L_1 + L_3$ "
         f"({abs(g.L1 - g.L3):.2f} mm ≤ r ≤ {g.L1 + g.L3:.2f} mm), $d_2$ dentro de sus límites, θ1/θ3 dentro de sus",
         "límites blandos y el TCP fuera de la zona prohibida sobre la base. Con codo `auto` se elige la solución",
         "válida más cercana a la posición actual.",
         "",
         "## Validación",
         "",
         *[f"- {r}" for r in report],
         "",
         "## Espacio de trabajo",
         "",
         f"- Corona: {abs(g.L1 - g.L3):.1f} mm ≤ r ≤ {g.L1 + g.L3:.1f} mm, recortada por los límites de θ1 y θ3.",
         f"- θ3 geométrico (CAD): [{med['theta3_geom_min']:.1f}°, {med['theta3_geom_max']:.1f}°].",
         f"- z del TCP: {g.z0:.1f} + d2 mm; d2 ∈ [0, {med['z_travel']:.1f}] mm (geométrico).",
         f"- Zona prohibida: x ∈ [{g.keep_xmin:.0f}, {g.keep_xmax:.0f}], y ∈ [{g.keep_ymin:.0f}, {g.keep_ymax:.0f}] con z < {g.keep_z:.0f} mm.",
         "- Figura: `informe/figuras/espacio_trabajo.png` (`pc/analysis/workspace.py`).",
         ""]
    (ROOT / "docs" / "KINEMATICS.md").write_text("\n".join(k), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
