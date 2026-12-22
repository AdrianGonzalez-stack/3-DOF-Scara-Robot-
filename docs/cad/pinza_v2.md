# Pinza v2 — rediseño completo y orientación para coger cubos

> **Corrección del 30/10/2026:** el piñón con cubo Ø42 no podía entrar en la carcasa. Reimprimir solo `Pinza_v2_Pinon_imprimir.stp`; la carcasa no cambia.
>
> **Versión vigente: v2.1** (`cad/Pinza/Rediseno_v2_1/`): la misma pinza, con toda la tornillería en M3 × 10 + tuerca M3 (§ 6).
> `cad/Pinza/Rediseno_v2/` queda como histórico.
>
> **08/11/2026 — piñón v2.2** (`cad/Pinza/Rediseno_v2_2/`, § 9). Sustituye **solo al piñón**; carcasa, tapa, cremalleras y
> mordazas siguen siendo las de la v2.1. Cambios: entra en la carcasa con 0,6 mm de holgura, encaja el brazo en cruz del
> SG90 tal como viene, se sujeta sin tornillos y admite suplementos para ajustar la altura del brazo.

Generador: `pc/cad_tools/design/pinza_v2.py` (`--validate`, `--export <carpeta>`).
Orientación: `pc/cad_tools/design/pinza_orientacion.py`.
Archivos: `cad/Pinza/Rediseno_v2/` (`Imprimir/`: 5 STEP orientados sobre la cama; `Ensamblaje/`: 7 piezas + ensamblaje
en la pose del CAD del robot, para insertarlas en su sitio). Imágenes: `docs/cad/pinza_v2/`.
Los `.par`/`.asm` de Solid Edge y los STEP antiguos de `cad/Pinza/` no se han tocado.

## 1. Por qué no cerraba la pinza anterior

Con los dedos cerrados había **tres topes a la vez**: dedo contra dedo, brazo del dedo contra `tapa_pinza` (0,0 mm de
holgura) y brazo contra `Caja_Servo`. Cerrando 0,5 mm más, el brazo entraba 32 mm³ en la tapa. Además, el piñón
(23 dientes, m ≈ 2,08) solo daba unos 3,7 N por mordaza con el SG90.

## 2. Qué se conserva y qué cambia

| Se conserva (medido en `cad/As_Base_STEP.stp`) | Valor |
|---|---|
| Hueco del SG90 en la misma posición respecto del antebrazo | cuerpo 12,5 × 22,7 mm + 0,25 mm de holgura; repisa z 219,37–222,37 |
| Taladros de las orejas del servo | (0; −8,6) y (0; 18,8) en el marco del piñón anterior; piloto Ø1,8 × 8 para los tornillos del SG90 |
| Taladros al antebrazo | 6 × Ø3,4 en Ø52,5, **en la posición de los del antebrazo** |
| TCP (eje del piñón) y punta de los dedos | (−343,94; −49,80) en la pose del CAD; z 146,37 → `L3`, `z0` y la cinemática no cambian |
| Alojamiento del brazo en cruz del servo | copiado del piñón anterior |

> **Discrepancia del CAD anterior:** los taladros de `Caja_Servo` estaban girados **6,98°** respecto de los del antebrazo
> (mismo centro y mismo círculo). La pinza v2 usa los del antebrazo. TODO(verificar con calibre) en la pieza impresa.

Todo lo demás es nuevo:

- **Piñón** m 1,5, z 18, α 20°, evolvente con 0,10 mm de juego → **0,236 mm por grado de servo** y unos 6,5 N por
  mordaza con el par a rotor bloqueado del SG90 (antes, 3,7 N). Con 18 dientes (número par) las dos cremalleras son la misma pieza.
- **Cremalleras** guiadas por los cuatro lados: tapa por debajo (0,2 mm), techo de la guía por encima (0,3 mm), pared exterior
  (0,3 mm, recoge el empuje radial del engranaje) y bloques interiores (0,6 mm a las puntas de los dientes).
- **Mordazas paralelas**: brazo fuera de la caja (**1,5 mm de holgura**), travesaño bajo la tapa (1,5 mm) y dedo de 6 × 19 mm.
  **El único tope de cierre es dedo contra dedo.** Carrera de 0 a 18 mm por mordaza: **hueco de 0 a 36 mm**, más que la diagonal
  de un cubo de 25 mm (35,4 mm), así que la pinza baja alrededor del cubo en cualquier orientación.
- **Agarre sin TPU**: estrías horizontales de 0,6 mm en la cara de agarre. Sujetan en vertical y no impiden que el cubo gire para
  alinearse al cerrar. Chaflán de entrada de 0,8 mm en la punta.
- **Carcasa imprimible sin soportes**: anillo → cuello alrededor del servo → tronco a 45° → cámara de engranajes. Se imprime
  boca abajo sobre el anillo. Tuercas M3 cautivas bajo el anillo, salida del cable del servo hacia el codo.

## 3. Orientación de las mordazas respecto del antebrazo

Sin muñeca, las mordazas giran con el brazo: **ψ = q1 + q3 + φ0**, siendo φ0 el ángulo fijo entre la dirección de cierre y el
antebrazo (J3 → TCP). Para un cubo, ψ cuenta módulo 90°. Con la ventana de J1 (157,6°–192,7°), los límites de J3, la zona
prohibida y una zona cómoda de 30° ≤ |q3| ≤ 110°, se barrió φ0 y se midió el área de mesa en la que un cubo **a escuadra con la
mesa** se coge sin girarlo (±10°):

| φ0 (mód 90) | codo + | codo − | cualquiera |
|---|---|---|---|
| 77,7° (pinza anterior) | 51 cm² | 74 cm² | 125 cm² |
| **4,85° → montada a 94,85°** | **75 cm²** | **74 cm²** | **149 cm²** (máximo) |
| 50° (peor) | 51 cm² | 51 cm² | 102 cm² |

φ0 = 94,85° es el máximo y además es **simétrico** respecto de la bisectriz de la ventana de J1. Da una franja igual a cada
lado del robot: a la derecha con codo + y a la izquierda con codo −. Las mordazas cierran casi perpendiculares al antebrazo,
que es la dirección en la que más error da el robot (holguras de J1 y J3). Respecto de la pinza anterior, la cámara gira 17,14°.

![mapa](pinza_v2/orientacion_mapa.png)

**Para programar:**
- Un punto enseñado con q1 y q3 necesita el cubo girado `wrap90(q1 + q3 + 94,85°)` respecto de la mesa.
- A lo largo de la línea **q1 + q3 = 265,15° (codo +)** o **q1 + q3 = 85,15° (codo −)**, el cubo va exactamente a escuadra.
  Al enseñar, mover J1 y J3 en sentidos opuestos lo mismo mantiene esa orientación.
- Puntos sugeridos (calculados con la geometría del CAD; se enseñan en el robot real; cubo de 25 mm de EJEMPLO):

| punto | j1 | j3 | TCP (x, y) mm |
|---|---|---|---|
| c1 | 162° | 103,15° | (−205,9; −122,5) |
| c2 | 174° | 91,15° | (−214,5; −163,4) |
| c3 | 186° | 79,15° | (−214,5; −205,2) |
| pila | 175° | −89,85° | (−183,6; 201,7) |

  Entre c1–c3 (codo +) y la pila (codo −), `movej` pasa por el brazo estirado (q3 = 0). **Ya son los puntos de ejemplo de
  `firmware/data/points.csv`** (D19): `task_sim` da 12/12 sin entrar en la zona prohibida, con ciclo de 202 s.

## 4. Validación (`pinza_v2.py --validate`)

- 7 piezas, todas sólidos válidos.
- Barrido s = 0; 2; 4,5; 9; 12,5; 15; 18 mm: **0 interferencias** entre las piezas, con el servo y con el antebrazo.
- A s = −0,3 mm solo se solapan los dedos: el único tope de cierre es dedo contra dedo.
- Holguras mínimas: 0,05 mm entre flancos piñón–cremallera, 0,2 mm cremallera–tapa y cremallera–brazo (deslizamiento),
  1,5 mm brazo–carcasa y travesaño–tapa.
- Inserción del piñón desde abajo en la carcasa: 0 mm³ de solape en toda la bajada (`pinza_v2.py`, cubo con `HUB_CORE_R` y `HUB_EAR_V`).
- Hueco máximo 36,0 mm. Envolvente 61,46 mm desde el TCP con la pinza abierta, menor que `gripper_radius` = 61,67 mm de
  `geometry.yaml` (no hay que cambiarlo).
- Voladizos en la orientación de impresión: carcasa 16 mm² de puentes de 5 mm, piñón 177 mm² (techo del alojamiento del brazo
  en cruz, tramos de unos 4 mm), mordaza 69 mm² (techo del paso de la cremallera, 7,4 mm). Ninguna pieza necesita soportes.

![cortes](pinza_v2/pinza_v2_cortes.png)

## 5. Impresión (Bambu P1S 0,4, «0.20mm Standard», PETG genérico, PEI texturizada, sin soportes)

Laminado con la CLI de Bambu Studio 2.03 (sin errores):

| pieza | cant. | ajustes | g/ud | tiempo/ud |
|---|---|---|---|---|
| Carcasa (anillo sobre la cama) | 1 | 4 perímetros, 20 % giroide | 45,5 | 1 h 40 min |
| Tapa (cara interior sobre la cama) | 1 | 4 perímetros, 40 % | 9,7 | 22 min |
| Piñón (cubo sobre la cama) | 1 | 6 perímetros, 60 % | 9,7 | 31 min |
| Cremallera (plana) | 2 | 4 perímetros, 60 %, borde 3 mm | 4,0 | 17 min |
| Mordaza (tumbada) | 2 | 4 perímetros, 30 % giroide | 12,4 | 47 min |

Total: unos 98 g de PETG.

## 6. Tornillería y montaje (v2.1: solo M3 × 10 y tuercas M3)

La v2.1 (`cad/Pinza/Rediseno_v2_1/`) usa **12 tornillos M3 × 10 de cabeza cilíndrica (ISO 4762) y 12 tuercas M3**. Toda la
rosca trabaja en acero, nunca en el plástico. Volvió a validarse en toda la carrera: 0 interferencias y cabezas a ≥ 2,2 mm de
cualquier pieza que se mueva.

| uso | cant. | cómo va |
|---|---|---|
| carcasa → antebrazo | 6 + 6 tuercas | El tornillo entra desde arriba por el antebrazo (4 mm) y el anillo (5 mm) y rosca en una tuerca cautiva en la cara inferior del anillo. |
| tapa → carcasa | 4 + 4 tuercas | Va en las orejetas laterales, fuera del paso de los travesaños. El tornillo entra desde abajo y rosca en una tuerca que se mete de lado en la ranura de cada saliente. |
| mordaza → cremallera | 2 + 2 tuercas | El tornillo entra desde arriba por la placa del brazo y la cabeza de la cremallera, y rosca en una tuerca alojada debajo de la cremallera. |
| orejas del servo | 2 | tornillos que trae el SG90 (piloto Ø1,8) |
| brazo en cruz → servo | 1 | tornillo que trae el SG90, por el Ø10 del piñón y el Ø8 de la tapa |

> **Antebrazo:** sus 6 rebajes son de **Ø5** en el CAD, más estrechos que la cabeza de un M3 Allen (Ø5,5). Hay que abrirlos a
> **Ø6** con una broca (8,5 mm de profundidad) o reimprimir el antebrazo con el rebaje a Ø6. Si no, la cabeza se queda arriba y
> el M3 × 10 no llega a la tuerca. TODO(verificar con calibre) la cabeza de vuestros tornillos.

1. Meter las 6 tuercas en los alojamientos hexagonales de la cara inferior del anillo. Un punto de pegamento evita que se caigan.
2. Meter el servo desde abajo con el cable por la ranura del extremo del eje y atornillar las orejas desde abajo.
   - El cable del SG90 sale por el mismo extremo que el eje. La carcasa se corrigió en Solid Edge el 08/11/2026: ranura 5 × 2 + rebaje
     4 × 1 junto a la ventana, en v0 −8,5 … −6,5.
   - El paso y la salida lateral antiguos, en el extremo contrario, quedan cerrados.
   - `pinza_v2.py` ya genera la carcasa igual que el STEP editado, con una diferencia de 0,02 mm³.
3. Llevar el servo al pulso de montaje (§ 9.6, paso 2: a unos 20° del tope del lado de cerrar, no a mitad de recorrido), poner el brazo en cruz con su parte larga paralela al lado largo del servo y atornillarlo. Girar el servo hasta que la cruz quede como en el CAD con la pinza cerrada, y subir el piñón recto desde abajo: el cubo (disco Ø30,6 + 2 orejas) solo pasa por la boca de la cámara en esa posición, con ±1° aproximadamente.
4. Poner una tuerca en el alojamiento de la cara inferior de cada cremallera y colocar las cremalleras en sus guías desde abajo,
   con los dedos en contacto.
5. Meter las 4 tuercas en las ranuras de los salientes y atornillar la tapa desde abajo (4 × M3 × 10).
6. Meter cada mordaza sobre la cabeza de su cremallera y apretar el M3 × 10 desde arriba.
7. Atornillar la carcasa al antebrazo desde arriba (6 × M3 × 10).

Impresión de la v2.1, laminada igual que en § 5: carcasa 47,0 g (1 h 45 min), tapa 10,5 g, piñón 9,7 g, cremallera 4,0 g y
mordaza 12,3 g. En total, unos 100 g. Sigue sin soportes: las ranuras de las tuercas son puentes de 5,8 mm.

## 7. Calibración del firmware (TODO(HW))

Relación: **0,236 mm por grado y mordaza** (0,472 mm/° de hueco). La carrera completa (0 → 36 mm) son 76,4° de servo.
La app `t16_servo_rango` (comando `r`, después de `cerrada`) da ya los valores de los pasos 1 a 5 para el servo medido.
1. `gripcal` si hace falta (pulsos de 0° y 180°).
2. Con `grip <grados>`, buscar el ángulo en que los dedos **justo se tocan**: A_cerrada.
3. `gripcfg` con los límites mecánicos: A_cerrada y A_cerrada ± 76° (el signo depende de cómo quede el brazo en cruz).
4. `set grip open` = A_cerrada ± 72° (hueco de unos 34 mm).
5. `set grip close` = ángulo de hueco «cubo − 2 mm», es decir, unos 4° más allá del contacto con el cubo, para apretar.
   Para un cubo de 25 mm: A_cerrada ± (23 / 0,472) ≈ A_cerrada ± 49°.
6. `save`.

## 8. Pendiente

- TODO(HW): medir el cubo real (25 mm es el EJEMPLO de `demo_stack`). Si es mayor de 25 mm, revisar `S_MAX`.
- TODO(verificar con calibre): cuerpo del SG90 (12,5 × 22,7 en el CAD) y taladros del antebrazo impreso.
- Puntos de la tarea: enseñarlos en las franjas del mapa (§ 3).
- Piñón v2.2: imprimir la galga, elegir la holgura y medir la altura del brazo para elegir el suplemento (§ 9.6).

## 9. Piñón v2.2 (08/11/2026)

Generador: `pc/cad_tools/design/pinon_pinza_v2_2.py`. Opciones: `--validate`, `--export <carpeta>`, `--figuras <carpeta>` y
`--holgura <mm>`. Usa las piezas de `pinza_v2.py`.

![piñón v2.2](pinza_v2/pinon_v2_2_3d.png)

### 9.1 Qué fallaba

1. **No entraba en la carcasa.** La v2 tenía un cubo de Ø42 y no pasaba por la boca de la cámara (Ø31,2), como recoge D22.
   La v2.1 lo resolvió con un disco de Ø30,6 y dos orejas, pero con solo **0,3 mm de holgura radial**, tanto en el disco
   (r 15,3 frente a 15,6) como en las orejas (v ≥ 11,7 frente a las guías, a 11,4). En PETG, entre la pata de elefante, la
   contracción y el error de la impresora, se pierden 0,2–0,3 mm por lado.
2. **El brazo del servo podía no asentar.** El bolsillo copiaba el brazo del modelo CAD: una placa de 2,3 mm pegada a la torre
   del servo, con la cara a z 206,37. Según la hoja de datos, la altura total del SG90 con el brazo es de **31 mm**, frente a
   los 28,7 del CAD. Así, la cara del brazo real queda **unos 2 mm más abajo**, en z ≈ 204,1, y empujaría el piñón contra la tapa.
3. **El brazo solo se sujetaba con el tornillo M2 del servo**, que no tenemos (solo hay M3, M4 y M6, y el eje del servo es M2).

### 9.2 Los brazos («acoples») del SG90

- **Lo que trae el servo:** 3 brazos (sencillo, doble y en cruz asimétrica) y los tornillos.
  - El estriado es de **21 dientes y unos Ø4,8 mm**. Algunos clones son de Ø4,9 y el TowerPro es algo más fino.
  - El tornillo del brazo es **M2** (agujero central de unos 2,5 mm).
- **No hay un plano oficial de los brazos.** Las medidas cambian entre fabricantes: el largo del brazo va de 16,8 a 19,1 mm
  según las fuentes.
- **Medidas del brazo en cruz en el modelo CAD del servo**, que son las que se usan:
  - **brazos largos:** hasta r = 19,2 mm, con 6,2 mm de ancho en r = 4 y 3,7 mm en r = 18;
  - **brazos cortos:** hasta r = 9,9 mm, con 3,0 mm de ancho.
- El paso del estriado es 360/21 = **17,14°**, que coincide con el giro de la cámara respecto del diseño anterior (BETA). Por
  eso el brazo, girado un diente, queda alineado con las orejas del piñón.

Fuentes:
- [M5Stack, SG90](https://docs.m5stack.com/en/accessory/SG90_Servo): estriado 21T.
- [RobotShop, brazo circular para microservos](https://community.robotshop.com/forum/t/circular-servo-arm-for-micro-servos/95203): 21 dientes, Ø4,8 y agujero Ø2,5.
- [MakerWorld, brazo parametrizable](https://makerworld.com/models/777516) y [3dsearch, versión NoName Ø4,9](https://test.3dsearch.net/model/customizable-servo-arm-tv6853010).
- [Hoja de datos del SG90 (TowerPro, copia de la Univ. de Hamburgo)](https://tams.informatik.uni-hamburg.de/lehre/2023ss/vorlesung/es/doc/sg90.pdf): 22,2 × 11,8 × 31 mm, 16 mm hasta las orejas y 1,8 kgf·cm.
- [Hackaday, SG-90](https://hackaday.io/page/2936-sg-90-hobby-servo): 3 brazos y tornillería incluidos.
- [Hackaday, brazos parametrizables](https://hackaday.io/project/180210/log/200716): «no hay acuerdo entre fabricantes; mide tu brazo».

### 9.3 Diseño

| Elemento | v2.1 | v2.2 |
|---|---|---|
| Disco del cubo / boca de la cámara | r 15,3 / 15,6 (0,3) | **r 15,0 / 15,6 (0,6)** |
| Orejas / guías | v ≥ 11,7 / 11,4 (0,3) | **v ≥ 12,0 / 11,4 (0,6)**, r ≤ 20,9 (cámara 21,5) |
| Bolsillo del brazo | copia del CAD, 2,3 mm de profundidad, girado 17° respecto de las orejas | **brazo en cruz + 0,20 mm por lado**, 4,4 mm de profundidad, brazos largos alineados con las orejas y entrada de 0,4 mm |
| Largo del bolsillo | 19,3 / 10,0 | **19,6 / 11,0** (admite brazos más largos de otros fabricantes) |
| Fondo del bolsillo | z 206,37 | **z 204,0** (cara del brazo según la hoja de datos) + suplementos |
| Cara superior del cubo | 208,67 (pegada al servo) | **208,37** (0,3 mm del servo y 0,6 del techo de la cámara) |
| Juego entre flancos piñón–cremallera | 0,10 (0,047 mm por lado) | **0,30 (0,094 mm por lado)**: los dientes FDM salen más gruesos |
| Apoyo inferior | — | **anillo r 4,5–9,5 a 0,2 mm de la tapa** |
| Agujero central | Ø10 | Ø6 (pasa un tornillo M2 si algún día se pone) |

Valen el brazo en cruz (recomendado: 4 brazos de apoyo), el doble y el sencillo. El de estrella no vale.

### 9.4 Sujeción sin tornillos

- **El piñón queda atrapado.** Por abajo lo detiene la tapa: su anillo de apoyo queda a 0,2 mm. Por arriba lo detienen el servo
  (0,3 mm) y el techo de la cámara (0,6 mm). Así no puede bajar más de 0,2 mm.
- **El brazo queda atrapado** entre el fondo del bolsillo (o el suplemento) y el hombro del eje del servo. Como mucho puede
  bajar 0,2 mm más el resto que deje el suplemento elegido (< 0,4 mm), frente a unos 3 mm de estriado. **No se puede salir.**
- **El par pasa por los flancos de los brazos.** Con el par de calado del SG90 (0,177 N·m), la presión en los flancos de los
  brazos largos es de unos **0,7 MPa**. El PETG aguanta más de 40 MPa, y el brazo de plástico del servo aguanta más que el
  propio estriado.
- **Opcional:** una gota de **epoxi de 2 componentes** (o cianoacrilato) en el bolsillo, para quitar el juego si la galga no da
  un ajuste justo. Brazo y piñón se siguen pudiendo sacar juntos del estriado.
- **Opcional:** el tornillo M2 original del servo, por el agujero Ø6 del piñón y el Ø8 de la tapa. No hace falta.
- **No se puede usar M3**: el agujero del eje del SG90 es M2.

### 9.5 Contracción y tolerancias de impresión

- **Piezas impresas entre sí.** La contracción del PETG (≈ 0,3–0,5 % lineal) afecta igual a todas, así que no cambia el engrane
  ni la inserción. Además, la inserción tiene 0,6 mm de holgura, frente a unos 0,06 mm de contracción en un radio de 15.
- **El brazo moldeado contra el bolsillo impreso** es lo crítico: los huecos FDM salen 0,1–0,2 mm más pequeños. Por eso se
  imprime primero la **galga** (`Pinza_v2_2_Galga_brazo_imprimir.stp`, 13 g):
  - Tiene 4 bolsillos con holguras de **0,10 / 0,20 / 0,30 / 0,40 mm**, marcados con 1, 2, 3 y 4 puntos.
  - Imprímela **con la misma impresora, filamento y perfil** que el piñón.
  - Elige el bolsillo **más justo en el que el brazo entra a fondo apretando con el dedo**. Imprime el piñón con esa holgura
    (`Imprimir/Variantes_holgura/…_holgura_0XX_…`). Por defecto es la de 0,20.
- **Pata de elefante:** el piñón se imprime con la cara del bolsillo sobre la cama. La entrada de 0,4 mm compensa la primera capa.
  Deja activada la «compensación de pata de elefante» del laminador.
- **Los suplementos** son múltiplos de 0,4 mm (capas de 0,2): 0,4 / 0,8 / 1,2 / 1,6 / 2,0 / 2,4.

### 9.6 Montaje

1. Imprime **la galga** y elige la holgura (§ 9.5). Imprime el **piñón** con esa holgura y **los suplementos**. Parámetros:
   6 perímetros, 60 %, sin soportes, cara del bolsillo sobre la cama; unos 9 g y unos 30 min, estimado por volumen frente a la v2.1.
2. Monta el servo en la carcasa como en el § 6 (pasos 1 y 2). Lleva el servo al **pulso de montaje**: pinza cerrada con el
   servo a unos **20° de su tope del lado de cerrar** (ni en el centro ni en el tope). Lo calcula la app `t16_servo_rango`
   con el servo suelto (`min`, `max`, `sent`, `r`) y lo manda con `monta`.
   - Al abrir, el piñón gira **antihorario visto desde abajo** (el lado del brazo del servo). Si el servo gira antihorario al
     subir el pulso (`sent a`), el tope de cerrar es el de pulso bajo; si no (`sent h`), el de pulso alto.
   - Hasta el 13/12/2026 aquí decía «al centro». Desde el centro solo queda la mitad del recorrido menos 76,4° para abrir:
     con un servo de 180° son 13,6°, y el diente del estriado puede comerse hasta 8,6°. Con un servo que gire menos, no llega.
3. **Mide la altura del brazo.** Pon el brazo a fondo en el eje del servo, sin tornillo. Con la sonda de profundidad del pie de
   rey, mide **D**: la distancia desde la cara inferior de la carcasa (donde apoya la tapa) hasta la cara exterior del brazo.
   **Suplemento = D − 7,63 mm**, redondeado **hacia abajo** al más cercano (se pueden apilar):

   | D medido (mm) | suplemento |
   |---|---|
   | < 7,43 | ninguno, y **lija el anillo de apoyo** del piñón (0,3 mm) |
   | 7,43 – 8,02 | ninguno |
   | 8,03 – 8,42 | 0,4 |
   | 8,43 – 8,82 | 0,8 |
   | 8,83 – 9,22 | 1,2 |
   | 9,23 – 9,62 | 1,6 |
   | 9,63 – 10,02 | 2,0 (el CAD daría D = 10,0) |
   | ≥ 10,03 | 2,4 |

4. Saca el brazo del servo. Pon el suplemento en el fondo del bolsillo y **mete el brazo en cruz a presión**, con el cubo del
   estriado hacia fuera y los brazos largos en la ranura larga, que es la de las orejas.
5. Presenta el piñón desde abajo con **las orejas metidas en las guías de las cremalleras** (margen de ±1,5°) y súbelo hasta que
   el brazo toque el eje. Si el estriado no entra, gira un poco el eje del servo (con `+` y `-` de `t16_servo_rango`, como
   mucho medio diente: 8,6°) hasta que encaje, y empuja hasta el fondo. Después escribe `cerrada`: ese pulso es A_cerrada.
6. Sigue con el § 6 desde el paso 4 (cremalleras, tapa y mordazas). **La tapa es lo que retiene el piñón**: no hace falta
   ningún tornillo en el servo.
7. Calibra como en el § 7.

### 9.7 Validación (`pinon_pinza_v2_2.py --validate`)

| Comprobación | Resultado |
|---|---|
| Piñón | sólido válido, 7,2 cm³ (9,1 g de PETG) |
| Inserción desde abajo (13 mm de recorrido) | **0 solape; holgura mínima 0,60 mm**; entra con un giro de hasta **±1,5°** |
| Brazo del CAD girado un diente del estriado (17,14°) | cabe en el bolsillo: 0 mm³ de solape y 0,10 mm de holgura lateral mínima |
| Brazo real con la cara baja (z 204,0, 1,5 mm de espesor) | 0 interferencias en toda la carrera (s = 0…18 mm); puntas a **0,43 mm** de las cremalleras |
| Brazo a la altura del CAD (z 206,37, 2,3 mm) con el suplemento de 2,0 | 0 interferencias; queda 0,37 mm de juego axial |
| Piñón–cremalleras | 0,094 mm por flanco en toda la carrera |
| Retención | piñón–tapa 0,20 · piñón–servo 0,31 · piñón–techo de la cámara 0,60 mm |
| Esfuerzos (SG90, 1,8 kgf·cm) | 13,1 N entre las dos cremalleras, **6,5 N por mordaza**; 0,7 MPa en los flancos del brazo; 76,4° de servo para la carrera completa |

![planta y corte](pinza_v2/pinon_v2_2_planta_corte.png)

**Sobre la fuerza:** la fuerza de la pinza la fija el servo, porque F = par / radio primitivo (13,5 mm). Lo que gana la v2.2 es
que **todo el par llega a las mordazas** sin que el brazo patine ni se salga. Para apretar más, hay dos opciones:
- Cambiar a un **MG90S**: mismo tamaño y estriado, engranajes metálicos y unos 2,2 kgf·cm. Da un +22 %.
- Reducir el radio primitivo. Eso obliga a cambiar las cremalleras y la carcasa.

### 9.8 Archivos (`cad/Pinza/Rediseno_v2_2/`)

| Archivo | Qué es |
|---|---|
| `Imprimir/Pinza_v2_2_Pinon_imprimir.stp` | piñón con holgura 0,20 (por defecto), cara del bolsillo sobre la cama |
| `Imprimir/Variantes_holgura/Pinza_v2_2_Pinon_holgura_010…040_imprimir.stp` | el mismo piñón con holgura 0,10 / 0,20 / 0,30 / 0,40 |
| `Imprimir/Pinza_v2_2_Galga_brazo_imprimir.stp` | galga de 4 bolsillos (13 g) |
| `Imprimir/Pinza_v2_2_Suplementos_imprimir.stp` | 6 suplementos de 0,4 a 2,4 mm |
| `Ensamblaje/Pinza_v2_2_Pinon_pose_robot.stp` | piñón en la pose del CAD del robot |
| `Ensamblaje/Pinza_v2_2_Brazo_SG90_modelo_pose_robot.stp` | modelo del brazo real (cara baja), para comprobar |
