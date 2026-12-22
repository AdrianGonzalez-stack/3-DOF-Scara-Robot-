# Cinemática del robot SCARA R-P-R

Documento generado por `pc/analysis/kinematics_derivation.py` (sympy) a partir de los ejes
extraídos del ensamblaje STEP (`docs/cad/medidas_cad.md`). El código C++ (`firmware/src/Kinematics.cpp`)
y Python (`pc/robotctl/kinematics.py`) implementan estas mismas expresiones y se comprueban con
los vectores de `pc/tests/data/kinematics_cases.json`.

## Sistemas de referencia y convenciones

- **Marco base {0}**: origen en el centro de PlatoBase sobre el eje J1, 68 mm por encima del apoyo de la base;
  Z vertical hacia arriba; X hacia el motor de J1 (el piñón está en (85, 0) mm). Unidades: mm y grados.
- **θ1**: ángulo del eslabón 1 (vector J1→J3) respecto a +X, positivo antihorario visto desde arriba.
- **d2**: altura del carro Z sobre su posición geométrica más baja del CAD (codo contra el final de Z abajo).
- **θ3**: ángulo del vector J3→TCP respecto al eslabón 1, positivo antihorario visto desde arriba.
- **TCP**: eje del piñón de la pinza (centro entre las dos cremalleras), a la altura de la punta de los dedos.
  Por eso $L_3$ es la distancia J3→TCP (184,98 mm) y no el extremo del antebrazo (215 mm).
- **Ceros articulares**: θ1 = 0 con el brazo hacia +X; θ3 = 0 con el brazo estirado; d2 = 0 abajo.
  En el robot real el cero lo fija el homing: `homeoff` es el valor articular en el borde del final (TODO(HW)).
- **Codo**: `+` = θ3 > 0, `-` = θ3 < 0.

## Tabla DH estándar

| i | θᵢ | dᵢ | aᵢ | αᵢ | Tipo |
|---|---|---|---|---|---|
| 1 | $\theta_1$ | $0$ | $0$ | 0 | rotación |
| 2 | $0$ | $d_2$ | $L_1$ | 0 | prismática |
| 3 | $\theta_3$ | $0$ | $L_3$ | 0 | rotación |

Valores (CAD): $L_1$ = 200.000 mm, $L_3$ = 184.980 mm, $z_0$ = -40.597 mm (herramienta: $T_{tool} = \mathrm{Trans}_z(z_0)$).

## Matrices homogéneas

$$
A_1 = \left[\begin{bmatrix}\cos{\left(\theta_{1} \right)} & - \sin{\left(\theta_{1} \right)} & 0 & 0\\\sin{\left(\theta_{1} \right)} & \cos{\left(\theta_{1} \right)} & 0 & 0\\0 & 0 & 1 & 0\\0 & 0 & 0 & 1\end{bmatrix}\right]
$$

$$
A_2 = \left[\begin{bmatrix}1 & 0 & 0 & L_{1}\\0 & 1 & 0 & 0\\0 & 0 & 1 & d_{2}\\0 & 0 & 0 & 1\end{bmatrix}\right]
$$

$$
A_3 = \left[\begin{bmatrix}\cos{\left(\theta_{3} \right)} & - \sin{\left(\theta_{3} \right)} & 0 & L_{3} \cos{\left(\theta_{3} \right)}\\\sin{\left(\theta_{3} \right)} & \cos{\left(\theta_{3} \right)} & 0 & L_{3} \sin{\left(\theta_{3} \right)}\\0 & 0 & 1 & 0\\0 & 0 & 0 & 1\end{bmatrix}\right]
$$

$$
T_{03} = \left[\begin{bmatrix}\cos{\left(\theta_{1} + \theta_{3} \right)} & - \sin{\left(\theta_{1} + \theta_{3} \right)} & 0 & L_{1} \cos{\left(\theta_{1} \right)} + L_{3} \cos{\left(\theta_{1} + \theta_{3} \right)}\\\sin{\left(\theta_{1} + \theta_{3} \right)} & \cos{\left(\theta_{1} + \theta_{3} \right)} & 0 & L_{1} \sin{\left(\theta_{1} \right)} + L_{3} \sin{\left(\theta_{1} + \theta_{3} \right)}\\0 & 0 & 1 & d_{2}\\0 & 0 & 0 & 1\end{bmatrix}\right]
$$

$$
T_{0E} = T_{03}\,T_{tool} = \left[\begin{bmatrix}\cos{\left(\theta_{1} + \theta_{3} \right)} & - \sin{\left(\theta_{1} + \theta_{3} \right)} & 0 & L_{1} \cos{\left(\theta_{1} \right)} + L_{3} \cos{\left(\theta_{1} + \theta_{3} \right)}\\\sin{\left(\theta_{1} + \theta_{3} \right)} & \cos{\left(\theta_{1} + \theta_{3} \right)} & 0 & L_{1} \sin{\left(\theta_{1} \right)} + L_{3} \sin{\left(\theta_{1} + \theta_{3} \right)}\\0 & 0 & 1 & d_{2} + z_{0}\\0 & 0 & 0 & 1\end{bmatrix}\right]
$$

## Cinemática directa

$$x = L_{1} \cos{\left(\theta_{1} \right)} + L_{3} \cos{\left(\theta_{1} + \theta_{3} \right)}$$
$$y = L_{1} \sin{\left(\theta_{1} \right)} + L_{3} \sin{\left(\theta_{1} + \theta_{3} \right)}$$
$$z = d_{2} + z_{0}$$
$$\varphi = \theta_1 + \theta_3$$ (orientación del antebrazo; la pinza no tiene muñeca)

## Jacobiano

Analítico de posición ($\dot p = J_v\,\dot q$, $q = [\theta_1, d_2, \theta_3]$):

$$J_v = \left[\begin{bmatrix}- L_{1} \sin{\left(\theta_{1} \right)} - L_{3} \sin{\left(\theta_{1} + \theta_{3} \right)} & 0 & - L_{3} \sin{\left(\theta_{1} + \theta_{3} \right)}\\L_{1} \cos{\left(\theta_{1} \right)} + L_{3} \cos{\left(\theta_{1} + \theta_{3} \right)} & 0 & L_{3} \cos{\left(\theta_{1} + \theta_{3} \right)}\\0 & 1 & 0\end{bmatrix}\right]$$

Geométrico (6×3, filas de velocidad lineal y angular):

$$J = \left[\begin{bmatrix}- L_{1} \sin{\left(\theta_{1} \right)} - L_{3} \sin{\left(\theta_{1} + \theta_{3} \right)} & 0 & - L_{3} \sin{\left(\theta_{1} + \theta_{3} \right)}\\L_{1} \cos{\left(\theta_{1} \right)} + L_{3} \cos{\left(\theta_{1} + \theta_{3} \right)} & 0 & L_{3} \cos{\left(\theta_{1} + \theta_{3} \right)}\\0 & 1 & 0\\0 & 0 & 0\\0 & 0 & 0\\1 & 0 & 1\end{bmatrix}\right]$$

$$\det J_v = - L_{1} L_{3} \sin{\left(\theta_{3} \right)}$$ (orden $q = [\theta_1, d_2, \theta_3]$); el firmware usa el bloque plano
$$\det J_{xy} = \det\frac{\partial(x,y)}{\partial(\theta_1,\theta_3)} = L_{1} L_{3} \sin{\left(\theta_{3} \right)}$$

**Singularidades**: $\sin\theta_3 = 0$, es decir θ3 = 0° (brazo estirado, borde exterior del espacio de trabajo,
$r = L_1 + L_3$) y θ3 = ±180° (plegado, borde interior $r = |L_1 - L_3|$). El firmware rechaza movimientos
cartesianos con $|\sin\theta_3| < \sin 3°$ (parámetro `geom singular`).

## Cinemática inversa (cerrada)

$$\cos\theta_3 = \frac{x^2 + y^2 - L_1^2 - L_3^2}{2 L_1 L_3}$$
$$\theta_3 = \operatorname{atan2}(\pm\sqrt{1-\cos^2\theta_3},\ \cos\theta_3)$$
$$\theta_1 = \operatorname{atan2}(y, x) - \operatorname{atan2}(L_3\sin\theta_3,\ L_1 + L_3\cos\theta_3)$$
$$d_2 = z - z_0$$

**Alcanzabilidad**: $|L_1 - L_3| \le \sqrt{x^2+y^2} \le L_1 + L_3$ (15.02 mm ≤ r ≤ 384.98 mm), $d_2$ dentro de sus límites, θ1/θ3 dentro de sus
límites blandos y el TCP fuera de la zona prohibida sobre la base. Con codo `auto` se elige la solución
válida más cercana a la posición actual.

## Validación

- FK(IK(p)) en 800 puntos (sympy -> numérico): error máx. 1.38e-12 mm
- FK sympy vs robotctl.kinematics (300 poses): diferencia máx. 2.05e-13 mm
- det del bloque plano sympy == firmware/robotctl (L1·L3·sinθ3): True
- Validación CAD: FK(θ1=163.801°, d2=186.967, θ3=51.008°) = (-343.940, -49.800, 146.370) vs TCP CAD (-343.940, -49.800, 146.370): error 0.0002 mm -> OK
- Validación CAD: origen del marco 2 (eje J3) error 0.0000 mm -> OK

## Espacio de trabajo

- Corona: 15.0 mm ≤ r ≤ 385.0 mm, recortada por los límites de θ1 y θ3.
- θ3 geométrico (CAD): [-117.0°, 117.0°].
- z del TCP: -40.6 + d2 mm; d2 ∈ [0, 246.6] mm (geométrico).
- Zona prohibida: x ∈ [-134, 239], y ∈ [-177, 177] con z < 37 mm.
- Figura: `informe/figuras/espacio_trabajo.png` (`pc/analysis/workspace.py`).
