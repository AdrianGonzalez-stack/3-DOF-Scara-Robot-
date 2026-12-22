# Tapa_Base y Accionador_J1: comprobaciones con calibre ANTES de imprimir

Anota la medida real. Si alguna difiere más de lo tolerado, cambia `pc/cad_tools/design/params.yaml`
y regenera con `python tapa_base.py --export`. Imprime antes la **probeta** (`cad/Tapa_Base/Probeta_Soporte_Final.stl`).

## Base

| # | Qué medir | Cota CAD | Tolerancia | Medida real |
|---|---|---|---|---|
| 1 | Distancia entre agujeros de esquina en X (A1–A3) | 230,0 mm | ±0,3 | ____ |
| 2 | Distancia entre agujeros de esquina en Y (A1–A2) | 210,0 mm | ±0,3 | ____ |
| 3 | Diagonal entre agujeros (A1–A4) | 312,57 mm | ±0,4 | ____ |
| 4 | Diámetro de los agujeros de esquina | 6,5 mm | ±0,2 | ____ |
| 5 | Profundidad del agujero hasta el alojamiento de la tuerca | 7,0 mm (z 12 → 5) | ±0,5 | ____ |
| 6 | Tuerca M6 entra en el alojamiento lateral (entrecaras 10, alto 6) | sí / no | — | ____ |
| 7 | Distancia del agujero de esquina al borde exterior (X e Y) | 10,0 mm | ±0,3 | ____ |
| 8 | Medidas exteriores de la base | 250,0 × 230,0 mm | ±0,5 | ____ |
| 9 | Cara superior del borde plana (sin rebabas) | z = 12 | — | ____ |

## Final de carrera (módulo RAMPS 1.4)

| # | Qué medir | Valor en el diseño | Tolerancia | Medida real |
|---|---|---|---|---|
| 10 | Largo × ancho de la PCB | 39,6 × 16,4 mm | ±0,3 | ____ |
| 11 | Distancia entre agujeros de fijación | 19,5 mm (CAD) | ±0,2 | ____ |
| 12 | Diámetro de los agujeros | 4,5 (CAD) / 3,2 típico | — | ____ |
| 13 | Posición de los agujeros respecto al centro de la PCB (x, y) | (−3,27; 4,65) y (16,23; 4,65) | ±0,3 | ____ |
| 14 | Espesor de la PCB | 1,6 (real) / 3,5 en el modelo | — | ____ |
| 15 | Altura de la cara superior del microinterruptor sobre la cara inferior de la PCB | 7,0 mm | ±0,3 | ____ |
**Palanca** (alambre que gira en el plano de la PCB). Marco local: x a lo largo de la PCB, y a lo ancho,
origen en el centro de la PCB, +y hacia el borde junto al que está el cuerpo del interruptor. Los huecos se
miden entre la cara del cuerpo y el lado del alambre que la mira, al final del tramo recto (antes de la punta
curvada). Para medir el de conmutación, empuja la palanca despacio hasta el clic (o hasta que se encienda el LED).

| # | Qué medir | Valor en el diseño (`params.yaml`, `switch:`) | Tolerancia | Medida real |
|---|---|---|---|---|
| 16 | Bisagra: posición del eje (x, y local) y en qué extremo del cuerpo está | (1,1; 8,7), extremo −x; la palanca va hacia +x (`lever_hinge_xy`, `lever_dir`) | ±0,3 | ____ |
| 17 | Longitud del tramo recto de la palanca desde el eje de la bisagra | 15,0 mm (`lever_len`) | ±0,3 | ____ |
| 18 | Altura del eje del alambre sobre la cara inferior de la PCB | 5,0 mm (`lever_plane_h`) | ±0,3 | ____ |
| 19 | Diámetro del alambre | 1,0 mm (`lever_d`) | ±0,1 | ____ |
| 20 | Hueco en reposo | 4,0 mm (`lever_gap_rest`) | ±0,2 | ____ |
| 21 | Hueco al conmutar | 2,0 mm (`lever_gap_switch`) | ±0,2 | ____ |

Además (comprobaciones):

| # | Qué comprobar | Valor en el diseño | Medida real |
|---|---|---|---|
| 22 | Tope: ¿llega la palanca a ras del cuerpo? Si no, el hueco que queda | 0 mm (`lever_gap_stop`) | ____ |
| 23 | Punta curvada: radio y ángulo (hacia el cuerpo) | r 1,5, 90° (`lever_tip_r`, `lever_tip_deg`) | ____ |
| 24 | Conector S/GND/VCC y LED: en qué extremo están y altura del conector **con el cable enchufado** sobre la cara inferior de la PCB | extremo −x; debe ser **≤ 7 mm** (el brazo pasa a z 28 sobre el módulo HOME) | ____ |

**Reglas:**
- La palanca en la meseta del faldón (hueco = mitad entre 21 y 22) debe quedar a **≥ 0,5 mm** de la
  conmutación y del tope. Hace falta que (21) − (22) ≥ 1,0 mm (con el juego del M3, ≥ 1,3 mm).
- Con las medidas 16–23, cámbialas en `params.yaml` y regenera. El faldón (radio, chaflanes y extremos) se
  recalcula solo y mantiene la conmutación en 153,6° / 196,7°.
- Si 18 sale < 2,2 mm, el faldón se acercaría a menos de 1 mm de la peana. Entonces hay que recortar 1 mm el
  margen exterior de la peana (`pedestal_margin`), que es el único cambio de la tapa que podría hacer falta.
- Si 24 pasa de 7 mm, sube el brazo (`tab_bottom`, `act_top`) o usa un conector acodado.

## Parte que gira con J1 (enganche del accionador)

| # | Qué medir | Cota CAD | Tolerancia | Medida real |
|---|---|---|---|---|
| 25 | Bloque de la columna 3 (detrás del eslabón): lado del cuadrado | 20,0 × 20,0 mm | ±0,2 | ____ |
| 26 | Radio de las esquinas del bloque | 5,0 mm | — | ____ |
| 27 | Altura libre del bloque sobre el disco de la corona hasta las orejas del apriete | 10,0 mm (z 20 → 30) | ±0,3 | ____ |
| 28 | Anchura de las orejas del apriete del bloque (lado −v) | 13,4 mm (±6,7) | ±0,3 | ____ |
| 29 | Cara superior del cubo del piñón respecto al borde de la base | 12,0 mm (z 24 − z 12) | ±0,5 | ____ |
| 30 | Holgura mínima entre el fondo del motor del codo y el borde de la base con Z abajo | 3,4 mm | — | ____ |

Si (30) es menor que 3,4 mm, la tapa (2 mm bajo el motor del codo) puede rozar con Z abajo: no bajes Z
del límite blando hasta comprobarlo.
