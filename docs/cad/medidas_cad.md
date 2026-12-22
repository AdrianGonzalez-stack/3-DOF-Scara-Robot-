# Medidas extraídas del CAD

Generado por `pc/cad_tools/extract_kinematics.py` el 2026-11-09 03:31 a partir de `cad\Ensamblaje_Final\SCARA_ensamblaje_final.stp`.
No editar a mano: volver a ejecutar `scripts/extract_cad.ps1`.

Confianza: **alta** = medida directa de una cara/eje; **media** = deducida (supuestos razonables);
**baja** = estimación (masas) o asignación dudosa. Contraste con los valores conocidos con tolerancia 0,5 mm.

| Clave | Magnitud | Valor | Unidad | Origen | Método | Confianza | Conocido | Contraste |
|---|---|---|---|---|---|---|---|---|
| `length_unit` | Unidad de longitud del STEP | 1.000 | mm/unidad | SCARA_ensamblaje_final.stp | SI_UNIT(.MILLI.,.METRE.) en la cabecera de unidades | alta | - |  |
| `j1_axis_x` | Eje J1, x | 5.44029e-15 | mm | PlatoSuperior_Base_0 (corona) | mediana de centros de caras cilíndricas verticales r>10 mm | alta | 0 | ✔ Δ = +0.00 |
| `j1_axis_y` | Eje J1, y | -4.88027e-15 | mm | PlatoSuperior_Base_0 (corona) | ídem | alta | 0 | ✔ Δ = -0.00 |
| `j3_axis_x` | Eje J3, x | -192.060 | mm | Barra_150mm (eje de J3) | centro de las caras cilíndricas del eje | alta | -192.1 | ✔ Δ = +0.00 |
| `j3_axis_y` | Eje J3, y | 55.794 | mm | Barra_150mm (eje de J3) | ídem | alta | 55.79 | ✔ Δ = +0.00 |
| `j3_shaft_d` | Diámetro del eje de J3 | 8.000 | mm | Barra_150mm | radio de la cara cilíndrica | alta | - |  |
| `L1` | L1 (distancia J1-J3 en XY) | 200.000 | mm | ejes J1 y J3 | distancia en el plano XY | alta | 200 | ✔ Δ = +0.00 |
| `screw_d` | Diámetro del husillo de Z | 8.000 | mm | Tornillo_sin_fin | radio máx. de caras cilíndricas | alta | 8 | ✔ Δ = +0.00 |
| `screw_length` | Longitud del husillo | 400.000 | mm | Tornillo_sin_fin | extensión en Z de la caja envolvente | alta | 400 | ✔ Δ = +0.00 |
| `screw_offset` | Excentricidad husillo - eje J1 | 9.341 | mm | Tornillo_sin_fin | distancia XY al eje J1 | alta | - | el husillo no es coaxial con J1 (eje de salida excéntrico del JGB37) |
| `guide_radius` | Radio de las 4 varillas guía | 50.000 | mm | Columna x4 | distancia XY media al eje J1 | alta | 50 | ✔ Δ = +0.00 |
| `guide_d` | Diámetro de las varillas guía | 12.000 | mm | Columna | radio de la cara cilíndrica | alta | 12 | ✔ Δ = +0.00 |
| `guide_length` | Longitud de las varillas guía | 400.000 | mm | Columna | extensión en Z | alta | - |  |
| `gear_center_distance` | Distancia entre centros piñón-corona (J1) | 85.000 | mm | Pinion_Base / PlatoSuperior_Base_0 | distancia XY entre ejes | alta | 85 | ✔ Δ = +0.00 |
| `gear_module` | Módulo del engranaje de J1 | 2.000 | mm | radios de cabeza de piñón y corona | módulo que da nº de dientes enteros y a = m(z1+z2)/2 | media | 2 | ✔ Δ = +0.00 |
| `gear_teeth_pinion` | Dientes del piñón de J1 | 21.000 | - | Pinion_Base | z = 2·r_cabeza/m − 2 | media | 21 | ✔ Δ = +0.00 |
| `gear_teeth_crown` | Dientes de la corona de J1 | 64.000 | - | PlatoSuperior_Base_0 | z = 2·r_cabeza/m − 2 | media | 64 | ✔ Δ = +0.00 |
| `j1_transmission_ratio` | Relación de transmisión de J1 (corona/piñón) | 3.048 | - | dientes | z_corona / z_piñón | media | 3.048 | ✔ Δ = +0.00 |
| `belt_center_distance` | Distancia entre centros de poleas (J3) | 104.849 | mm | Polea_16mm / Polea44mm | distancia XY entre ejes | alta | 104.9 | ✔ Δ = -0.05 |
| `pulley_small_d` | Diámetro polea motriz J3 | 16.000 | mm | Polea_16mm | radio máx. de caras cilíndricas | alta | 16 | ✔ Δ = +0.00 |
| `pulley_big_d` | Diámetro polea conducida J3 | 44.000 | mm | Polea44mm | ídem | alta | 44 | ✔ Δ = +0.00 |
| `j3_transmission_ratio` | Relación de transmisión de J3 | 2.750 | - | diámetros de polea | d_conducida / d_motriz (si el nº de dientes es proporcional) | media | 2.75 | ✔ Δ = +0.00 |
| `pulley44_vs_j3` | Desalineación polea 44 - eje J3 | 4.9738e-14 | mm | Polea44mm | distancia XY de su eje al eje J3 | alta | 0 | ✔ Δ = +0.00 |
| `forearm_far_point` | Punto del antebrazo más alejado del eje J3 | 215.000 | mm | antebrazo (malla 0,05 mm) | máx. distancia XY al eje J3 de la superficie teselada | alta | 215 | ✔ Δ = +0.00 |
| `tcp_x_cad` | TCP en la pose del CAD, x | -343.940 | mm | Pinion_Pinza | centro de su eje | media | - | TCP = eje del piñón de la pinza (centro entre cremalleras) a la altura de la punta de los dedos |
| `tcp_y_cad` | TCP en la pose del CAD, y | -49.800 | mm | Pinion_Pinza | centro de su eje | media | - |  |
| `tcp_z_cad` | TCP en la pose del CAD, z (punta de dedos) | 146.370 | mm | Cremallera_Pinza x2 | z mín. de las cremalleras | media | - |  |
| `L3` | L3 (distancia J3-TCP en XY) | 184.980 | mm | eje J3 / TCP | distancia en el plano XY | media | 215 | ✘ Δ = -30.02 (el valor conocido 215 es el extremo del antebrazo; el TCP real (centro de la pinza) está más cerca) |
| `tcp_vs_rack_mid` | TCP vs centro de las cremalleras (XY) | 5.14596e-11 | mm | Cremallera_Pinza | comprobación | media | - |  |
| `theta1_cad` | θ1 en la pose del CAD | 163.801 | deg | ejes J1/J3 | atan2 del vector J1->J3 | alta | - |  |
| `theta3_cad` | θ3 en la pose del CAD | 51.008 | deg | eje J3 / TCP | ángulo del vector J3->TCP menos θ1 | media | - |  |
| `z_clear_down` | Holgura del carro Z hacia abajo (pose CAD) | 186.967 | mm | Codo#1 contra FinalCarrera#3 | rasterizado XY 0,6 mm de nubes de superficie | media | - |  |
| `z_clear_up` | Holgura del carro Z hacia arriba (pose CAD) | 59.633 | mm | Codo_superior#1 contra FinalCarrera#4 | ídem | media | - |  |
| `z_travel` | Carrera geométrica de Z | 246.600 | mm | carro (codo+antebrazo+pinza) entre topes | holgura abajo + holgura arriba | media | 253 | ✘ Δ = -6.40 (tope mecánico; los finales de carrera actúan antes (TODO(HW))) |
| `d2_cad` | d2 en la pose del CAD | 186.967 | mm | carro Z | altura sobre la posición geométrica más baja | media | - |  |
| `tcp_z_at_d2_0` | z del TCP con d2 = 0 | -40.597 | mm | TCP / carro Z | z_TCP(CAD) − d2(CAD) | media | - |  |
| `codo_z_at_d2_0` | z inferior del codo con d2 = 0 | 36.400 | mm | Codo | z mín. − d2(CAD) | media | - |  |
| `d2_min_safe` | d2 mínimo seguro (peor azimut de J1) | 8.600 | mm | motor_dc#2 a θ1 = -11° | barrido de θ1 cada 5° con el carro bajando hasta tocar | media | - | sin margen; añadir margen en el límite blando de Z |
| `theta3_geom_max` | θ3 máximo sin colisión (CAD) | 117.008 | deg | antebrazo#1 toca la estructura | barrido de θ3 cada 2° (KD-tree, contacto < 1 mm) | media | - | los finales de J3 deben actuar antes |
| `theta3_geom_min` | θ3 mínimo sin colisión (CAD) | -116.992 | deg | antebrazo#1 toca la estructura | ídem | media | - |  |
| `gripper_radius` | Radio de la pinza alrededor del TCP (XY), abierta | 61.632 | mm | pinza | máx. distancia XY de su superficie al TCP (mordazas a fondo de carrera) | media | - |  |
| `base_top_z` | z máxima de la base fija | 27.000 | mm | grupo base | máx. z de la nube de superficie | alta | - |  |
| `keep_xmin` | Zona prohibida: x mín. | -134.132 | mm | huella de la base + radio de la pinza | caja XY inflada | media | - |  |
| `keep_xmax` | Zona prohibida: x máx. | 239.132 | mm | ídem | ídem | media | - |  |
| `keep_ymin` | Zona prohibida: y mín. | -176.632 | mm | ídem | ídem | media | - |  |
| `keep_ymax` | Zona prohibida: y máx. | 176.632 | mm | ídem | ídem | media | - |  |
| `keep_z` | Zona prohibida: z mínima del TCP sobre la base | 37.000 | mm | base_top_z + 10 mm de margen | el TCP es el punto más bajo de la pinza | media | - |  |
| `reach_tcp_max` | Alcance máximo del TCP (L1+L3) | 384.980 | mm | L1, L3 | suma | media | - |  |
| `reach_tcp_min` | Alcance mínimo del TCP |L1−L3| | 15.020 | mm | L1, L3 | diferencia | media | - |  |
| `max_envelope_radius` | Radio máximo de la envolvente (L1 + punto lejano antebrazo) | 415.000 | mm | L1, antebrazo | suma | alta | 415 | ✔ Δ = +0.00 |
| `mass_z_carriage` | Masa transportada por Z (carro+antebrazo+pinza) | 1.170 | kg | volúmenes del CAD | PLA 1.24 g/cm3 x relleno 0.45, acero 7.85, motores de catálogo | baja | - | ESTIMADO |
| `mass_j3_link` | Masa del antebrazo + pinza | 0.400 | kg | volúmenes del CAD | ídem | baja | - | ESTIMADO |
| `inertia_j1` | Inercia respecto a J1 (todo lo que gira con J1, pose CAD) | 0.045 | kg·m² | volúmenes del CAD | Izz en el CDM + Steiner | baja | - | ESTIMADO |
| `inertia_j3` | Inercia respecto a J3 (antebrazo + pinza) | 0.00595778 | kg·m² | volúmenes del CAD | Izz en el CDM + Steiner | baja | - | ESTIMADO |

## Altura mínima segura de Z según el azimut de J1

Ver `altura_minima_z.csv` (barrido de θ1; d2 mínimo para que el carro no toque la base fija ni la corona).

## Piezas con asignación de eslabón dudosa

- `SCARA_final/RodAxial_104x80mm#1`
- `SCARA_final/RodAxial_104x80mm#2`
- `SCARA_final/Barra_150mm#1`
