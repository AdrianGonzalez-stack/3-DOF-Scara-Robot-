# Tapa_Base y Accionador_J1: informe técnico

> **08/11/2026 — Accionador_J1 rediseñado por el equipo en Solid Edge.**
> - **Archivos:** `cad/Tapa_Base/Accionador_J1_faldon_imprimir.par` → `cad/Tapa_Base/Accionador_J1.stp`, en la pose del CAD. Este STEP
>   es ahora la pieza vigente: `tapa_base.py` ya no la genera, y el ensamblaje final y los planos la toman de él.
> - **Cambios** respecto al diseño paramétrico (§ 4.2 a 4.4):
>   - volumen de 11,0 a 17,1 cm³;
>   - altura z 21 … 37 (antes 21 … 33);
>   - faldón hasta r 144,2 y con **cara interior recta**: r 133,5 en el centro y 134,3 … 136 hacia los extremos, frente a r 135,2 constante;
>   - extensión de −14,7° a +11,3° respecto del accionador (antes −13,3° a +10,0°);
>   - vaciado interior nuevo.
> - **Revalidado** con `pc/cad_tools/design/validar_accionador_j1.py`, que usa el modelo de la palanca de este informe con el faldón
>   medido en el sólido:
>   - **sin interferencias** en la pose del CAD; 3,0 mm a la tapa y 0,47 mm al módulo «J1 inicio»;
>   - barrido de J1 de 0 a 360°: holgura mínima de 0,03 mm con los módulos, como en el diseño anterior;
>   - **conmutación prácticamente igual:** «J1 inicio» a **153,61°** (bajando θ1) y «J1 fin» a **196,78°** (subiendo θ1), frente a
>     153,6° / 196,7°. La ventana de J1 y los límites blandos no cambian;
>   - **a vigilar:** si J1 pasa más de unos 5° de la conmutación, el centro del faldón (r 133,5) empuja la palanca unos 0,7 mm más
>     allá del tope del modelo (r 134,2). La palanca real no está en el CAD (TODO(verificar)): girando J1 a mano, comprobar que la
>     palanca no se clava ni se dobla y que el microinterruptor no llega a su tope.
> - El tornillo de cierre sigue siendo el M3 × 30 + tuerca (agujero Ø3,3, detectado por `tornilleria.py`).
> - Comparación de los dos faldones: `docs/cad/tapa_base/faldon_rediseno_2026-11-08.png`.
>   - Entre −7° y +4° la cara nueva queda por debajo del tope de la palanca (r 134,2).
>   - Hay una **ranura de unos 0,2° (≈ 0,5 mm) a −6,2°**, donde el radio interior salta a 142. Es probablemente una junta o un corte del
>     modelo. Revisarla en Solid Edge: si es real, la punta de la palanca podría engancharse.
> - Las figuras de abajo (`accionamiento_faldon.png`, `isometrica_contexto.png`…) son del accionador paramétrico del 29/10.

Generado con `pc/cad_tools/design/tapa_base.py` y `params.yaml`. Resultados numéricos completos en
`docs/cad/tapa_base/resultados.json`; barrido de J1 grado a grado en `docs/cad/tapa_base/barrido_j1.json`.
Figuras en `docs/cad/tapa_base/`:
- `accionamiento_faldon.png`: planta de la palanca y el faldón, y hueco de la palanca en el barrido de J1.
- `planta_tapa.png`, `isometrica_contexto.png` y `zonas_y_holguras.png`.
- `seccion_accionamiento.png` (sector de leva del primer diseño, obsoleta) está apartada en `_para_borrar/`.

**Para imprimir en la P1S (cama de 256 × 256):** usa `cad/Tapa_Base/Impresion_P1S/`. La mitad A lleva un **taladro pasante Ø15 en (152,9; 34,9)** para cables, que añadió el equipo y que recogen el ensamblaje final y el plano ACR-SCARA-202. Montaje de los finales: plano ACR-SCARA-111. Contiene la tapa en dos
mitades (`Tapa_Base_mitad_A.stp`, `Tapa_Base_mitad_B.stp`) y el accionador boca abajo
(`Accionador_J1_faldon_imprimir.stp`), orientados y centrados. La tapa entera no cabe: pisa la zona de purga
de la P1S. `tapa_base.py --export` sigue generando los `*_impresion.stl` antiguos, pero esos son para camas más
grandes.

> **Avisos importantes**
> 1. El modelo del final de carrera del CAD es **simplificado**: no tiene palanca. **Corrección del
>    29/10/2026:** la palanca del módulo es un **alambre articulado que gira en el plano de la PCB**, no hacia
>    ella. El sector de leva que pasaba por encima a z = 28 no la accionaba y se ha sustituido por un **faldón en
>    arco** que baja hasta el plano de la palanca y la empuja de lado hacia el cuerpo (§4.4). La palanca está
>    modelada con parámetros `TODO(verificar con calibre)`: bisagra, longitud, altura del plano, diámetro y
>    huecos de reposo, conmutación y tope. El accionamiento (1,0 mm pasado de la conmutación y 1,0 mm antes del
>    tope) depende de ellos. **La tapa no cambia.**
> 2. Los agujeros de la base son **M6** (Ø6,5 con alojamiento para tuerca M6 de entrecaras 10), una métrica
>    que no está en `cad/Tornilleria_M3_M4_M5`.
> 3. Con un único accionador y los finales fuera del alcance del motor de J3, la **ventana útil de J1 entre
>    las conmutaciones de HOME y FIN es de ≈ 43° (ajustable de ≈ 13° a 73°)**, de θ1 ≈ 153,6° a 196,7°
>    (brazo hacia −X, donde está la pose del CAD, 163,8°). Si necesitas un rango mayor, hace falta una
>    decisión tuya (ver §4.3).

## 1. Piezas y archivos del CAD usados

- **Ensamblaje**: `cad/As_Base_STEP.stp` (Solid Edge, AP214, **unidades mm**, 44 instancias, 30 productos, incluye
  `pinza_assembly`). Árbol con transformaciones 4×4 y cajas envolventes: `docs/cad/arbol_ensamblaje_tapa.json`.
- **Clasificación de lo que gira con J1** (comprobada en el CAD con `pc/config/link_map.yaml` y secciones):
  - **Fijo**: Base, PlatoBase, Pinion_Base, motor_dc#3 (motor de J1) y SoporteMotor#3.
  - **Gira con J1**:
    - PlatoSuperior_Base_0: corona de 64 dientes y bloques de las columnas.
    - PlatoInferior_Base, las 4 columnas, el husillo y el acoplador.
    - motor_dc#1 (motor de Z) con su soporte, LimiteSuperoior y los finales de Z.
    - El carro (codo, motor del codo motor_dc#2, poleas), el antebrazo y la pinza.
  - **Coincide con el contexto**, con un detalle: los rodamientos axiales tienen una pista fija y otra móvil.
- **Piezas relevantes junto a la base** (inventario):

| Pieza | Gira con J1 | Zona / cota clave (CAD) |
|---|---|---|
| Base#1 | no | caja abierta 250 × 230 × 80 (x −72,5…177,5, y ±115, z −68…12), paredes ~12 mm, borde superior z = 12 |
| PlatoBase#1 | no | r ≤ 80,7, z −12…14 |
| Pinion_Base#1 | no | eje (85, 0), r cabeza 23,05, dientes z 12…20, cubo hasta z 24 |
| motor_dc#3 + SoporteMotor#3 | no | x 71,7…120,9, por debajo de z = 2,5 (el eje sube dentro del piñón) |
| PlatoSuperior_Base_0#1 | sí | corona r 65,86 (z 14…20); encima, 4 bloques 20×20 (z 20…40) que abrazan las columnas |
| Columna#1…4 | sí | Ø12 a r = 50, z 19…419 |
| motor_dc#2 (motor del codo) | sí (carro) | r ≤ 113,6 del eje J1; **z mín. 15,4 con d2 = 0** |
| Barra_150mm (eje de J3) | sí (carro) | r = 200; z mín. 18,1 con d2 = 0 |
| Codo#1 | sí (carro) | z mín. 46,4 (d2 = 0) para r < 80 |
| FinalCarrera#1…4 | sí | modelo del módulo de final (J3: #1, #2; Z: #3, #4) |

## 2. Medidas extraídas (procedencia y confianza)

| Magnitud | Valor | Origen (pieza/cara) | Confianza |
|---|---|---|---|
| Borde superior de la base (plano de la tapa) | z = 12,0 | Base#1, bbox z máx. y secciones | alta |
| Contorno exterior | 250 × 230, esquinas r 10 | Base#1, caras cilíndricas r = 10 | alta |
| Agujeros de esquina | 4 × Ø6,5 en (−62,5; ±105) y (167,5; ±105) | Base#1, caras cilíndricas r = 3,25 (z 12 → −23) | alta |
| Alojamiento de tuerca de esquina | entrecaras 10 (r inscrito 5,0), z −1…5 | Base#1, sección z = 0…4,5 | alta → tuerca M6 |
| Corona (gira) | r cabeza 65,86, dientes z 14…20 | PlatoSuperior_Base_0 | alta |
| Piñón (fijo) | (85, 0), r 23,05, cubo hasta z 24,0 | Pinion_Base | alta |
| Bloque de la columna 3 (detrás del eslabón) | 20 × 20, esquinas r 5, prisma limpio z 20…30; orejas de apriete en −v desde z 30 (u ±6,7) | PlatoSuperior_Base_0, secciones en el marco de la columna | alta |
| Motor del codo con Z abajo | r ≤ 113,6, z ≥ 15,4 | motor_dc#2 desplazado a d2 = 0 | alta |
| Eje de J3 con Z abajo | r 194…206, z ≥ 18,1 | Barra_150mm | alta |
| Módulo de final | placa 39,6 × 16,4; agujeros Ø4,5 a 19,5; bloque del interruptor 12,7 × 7,1, cara superior a 7,0 | FinalCarrera (modelo) | media (modelo simplificado) |
| Palanca del final | alambre Ø1,0 que gira en el plano de la PCB, por fuera de la cara del cuerpo que da al borde de la PCB; bisagra en (1,1; 8,7) local, tramo recto de 15 mm hacia +x, punta doblada r 1,5; eje a 5,0 mm sobre la cara inferior de la PCB; huecos con el cuerpo de 4,0 en reposo, 2,0 al conmutar y 0 en el tope | — (no está en el CAD) | **baja, TODO(verificar con calibre)** |

Detalle del final: `docs/cad/final_carrera_medidas.md`.

## 3. Agujeros libres y tornillería

| Agujero | Base | Tapa | Error de eje | Tornillo | Punta | Bajo cabeza |
|---|---|---|---|---|---|---|
| A1 (−62,5; −105) | Ø6,5 ciego, tuerca M6 lateral | Ø6,8 + avellanado 90° Ø12,6 | 0,00 mm (mismo valor medido) | ISO 10642 M6×20 | z −4 (atraviesa la tuerca, 19 mm de agujero libre) | cabeza enrasada a z 16 |
| A2 (−62,5; 105) | ídem | ídem | 0,00 | ídem | ídem | ídem |
| A3 (167,5; −105) | ídem | ídem | 0,00 | ídem | ídem | ídem |
| A4 (167,5; 105) | ídem | ídem | 0,00 | ídem | ídem | ídem |

- Los **4 agujeros están libres**: ninguna pieza del ensamblaje está alineada con ellos.
- **Avellanados** porque, con Z abajo, el eje de J3 pasa a z = 18,1 sobre las esquinas +X. Una cabeza
  cilíndrica (hasta z 22) chocaría; enrasada quedan **2,1 mm**.

**BOM a añadir**

| Cant. | Elemento | Uso |
|---|---|---|
| 4 | Tornillo avellanado ISO 10642 M6×20 | tapa → base (no está en la librería M3/M4/M5) |
| 4 | Tuerca ISO 4032 M6 | en los alojamientos laterales de la base |
| 4 | Tornillo ISO 4762 M3×12 (o M3×10 si la PCB es de 1,6 mm) | módulos de final → peanas |
| 4 | Tuerca ISO 4032 M3 | en los canales en arco bajo las peanas (deslizan para el ajuste) |
| 4 | Arandela M3 (opcional) | sobre la PCB |
| 1 | Tornillo ISO 4762 M3×30 | cierre transversal del accionador |
| 1 | Tuerca ISO 4032 M3 | alojamiento hexagonal del accionador |
| 2 | Módulo final de carrera RAMPS 1.4 (S/GND/VCC) | J1 inicio (GPIO 23) y J1 fin (GPIO 22) |
| 2 | Bridas de ≤ 3,6 mm | sujeción de los cables en la tapa |
| 1 + 1 | Tapa_Base y Accionador_J1 impresos | PETG o PLA |
| 1 | Probeta (peana + tramo de faldón), impresa | ensayo previo del accionamiento en los dos sentidos |

El cambio a faldón no añade tornillería: el accionador se sigue cerrando con el mismo M3×30 y su tuerca.

## 4. Diseño

### 4.1 Tapa

- **Placa general de 2,0 mm** (z 12 → 14): el motor del codo baja a z = 15,4 con Z abajo y barre el anillo
  r 77…113,6. Con la tapa a 14 quedan **1,4 mm**.
- **Zona gruesa de 4,0 mm** (z 12 → 16) por fuera de r = 115,5, donde no llega el motor del codo.
- **Hueco central**: corona (r 68,0) y piñón (r 25,0 alrededor de (85, 0)), unidos por su envolvente convexa
  para que no queden cúspides finas.
- **Dos peanas en arco** (z 16 → 20) a ±32° de acimut y r = 124 (borde interior 113,8, fuera del alcance del
  motor del codo):
  - El módulo va **plano** (PCB horizontal), con el cuerpo del interruptor y la palanca en el borde **exterior**
    (radial hacia fuera, §4.5). Se fija con 2 × M3 por **agujeros alargados en arco de ±15°** centrados en el
    eje J1.
  - Debajo, un **canal en arco para la tuerca M3** (entrecaras 5,9) en el que la tuerca no gira y desliza
    al ajustar.
- **Pasacables** de 9 × 4,5 mm por fuera de cada peana y **dos ranuras para brida** a los lados.
- **Grabado** "J1 HOME" / "J1 FIN" de 0,6 mm.
- **Tamaño**: 250 × 230 × 8 mm, en una pieza (`MAX_PRINT_XY` = 250).
- **`--split`**: genera `Tapa_Base_partida.stp`, cortada en x = 52,5. **Pendiente: las pestañas de
  alineación y los tornillos de unión del modo partido no están implementados**; solo se usaría si tu
  impresora no admite 250 mm.

### 4.2 Accionador_J1: estrategia de enganche

| Opción | Rigidez | Repetibilidad angular | Montaje | Holguras | No obstaculiza | Total /25 |
|---|---|---|---|---|---|---|
| a) Agujeros libres de una pieza que gira (taladros Ø10 ciegos de PlatoSuperior, z 19…39) | 3 | 2 (pasadores en agujeros de aligeramiento que se juntan con las ranuras de apriete) | 3 | 2 (sale por arriba hacia el codo, a 46,4 con Z abajo) | 3 | 13 |
| b) Tornillo existente más largo (M5 de los platos a r 28,8, o tornillo de apriete de una columna) | 4 | 4 | 2 (los M5 quedan en el centro, inaccesibles; el de la columna afloja la columna al ajustar) | 2 | 3 | 15 |
| **c) Abrazadera en U sobre el prisma 20×20 del bloque de la columna 3** | 4 | **5** (prisma: no puede girar) | **5** (entra radialmente desde fuera, sin desmontar nada) | 4 | 5 | **23** |
| d) Encaje a presión / brida sobre una columna Ø12 | 2 | 2 (puede girar sobre el redondo) | 3 | 1 (el carro baja por las columnas) | 2 | 10 |

**Elegida: c).** La U rodea el bloque de la columna 3, el que queda **detrás del eslabón 1** (φ = 180°,
opuesto al motor del codo), entre z 21 y 33:
- Entra **radialmente desde fuera** por debajo de las orejas de apriete del bloque.
- Se cierra con un **M3×30 transversal** que pasa por detrás del bloque, a 0,6 mm de su cara interior: aprieta
  las patas contra el bloque y además impide que la U salga hacia fuera.
- El giro queda bloqueado por el propio prisma, sin depender de la fricción.

**No se modifica ninguna pieza.**

**Geometría:**
- Brazo radial de 12 mm de ancho a z 28…33, por encima del cubo del piñón (z 24, holgura 4 mm).
- Termina en el **faldón en arco** de §4.4, que sustituye al sector de leva del primer diseño.
- **Con un solo faldón** se accionan HOME y FIN.
- **Sobrerrecorrido sin soltar**: el final sigue pulsado unos 21° después de conmutar, hasta que pasa el otro
  extremo del faldón. Así la secuencia de homing del firmware (aproximación, suelta y 2.ª aproximación lenta)
  no atraviesa el faldón.

### 4.3 Ángulos de J1 (referencia en el CAD)

**Pose del CAD:** θ1 = 163,8°. El accionador está a −16,2° de acimut (bloque de la columna 3).

| Final | Ajuste | θ1 al conmutar (llegando desde abajo / desde arriba) | Centro |
|---|---|---|---|
| HOME (J1 inicio, GPIO 23), acimut −32° | −15° | 117,7° / 138,6° | 128,1° |
| | 0° | **132,7° / 153,6°** | 143,1° |
| | +15° | 147,7° / 168,6° | 158,1° |
| FIN (J1 fin, GPIO 22), acimut +32° | −15° | 181,7° / 202,6° | 192,1° |
| | 0° | **196,7° / 217,6°** | 207,1° |
| | +15° | 211,7° / 232,6° | 222,1° |

- **Ventana útil entre HOME y FIN**, vista desde dentro: se llega a HOME bajando θ1 (conmuta a 153,6°) y a FIN
  subiendo (conmuta a 196,7°). Son ≈ 43° con los finales centrados, ajustable de ≈ 13° a 73°, con el brazo
  hacia −X (el lado contrario a la base). Entre centros hay 64°; la diferencia la consume el faldón (23,3° de
  arco), que da el sobrerrecorrido del homing.
- **Con el faldón, la tabla no cambia**: sus dos extremos se calculan para que, con los finales centrados,
  HOME conmute bajando θ1 a 153,6° y FIN subiendo a 196,7° (decisión D17, `pc/config/geometry.yaml`). Por eso
  ni el firmware ni los simuladores cambian. Los valores dependen de la palanca TODO; con la palanca medida se
  regenera y se recalculan los extremos para mantener la ventana.
- **Lo que limita el rango**: los finales tienen que quedar fuera del alcance del motor del codo (r > 113,6),
  y en la tapa eso solo cabe en el lado +X, hasta unos ±57° de acimut.
- **Si necesitas más rango** (por ejemplo ±90°), elige una de estas dos:
  1. **Usar solo el final HOME** y limitar el otro extremo por software (límites blandos).
  2. **Garantizar** (por el rango de J1 decidido) que el motor del codo nunca pasa por el lado +X. Entonces los
     finales podrían ir a menor radio y en otro acimut.
- **En el firmware**, tras el homing: `set j1 homeoff <θ1 en el borde de suelta>` (≈ 153,6° si el final queda
  centrado), y `cal j1 <recorrido entre bordes>`.

### 4.4 Faldón y palanca (corrección del 29/10/2026)

**Palanca modelada** (`params.yaml`, bloque `switch`; todo `TODO(verificar con calibre)`):
- Alambre de Ø1,0 en un plano horizontal a 5,0 mm sobre la cara inferior de la PCB (z = 25,0 en la tapa).
- Bisagra en (1,1; 8,7) del marco local del módulo; tramo recto de 15 mm hacia +x; punta doblada hacia el
  cuerpo (r 1,5, 90°).
- Huecos entre la cara del cuerpo y el alambre, al final del tramo recto: **4,0 en reposo, 2,0 al conmutar y
  0 en el tope** (a ras del cuerpo).
- `pc/cad_tools/design/tapa_base.py` la representa en 2D (`LeverTable`): en cada θ1, el muelle la deja en el
  mayor hueco que no choca con el faldón.

**Faldón** (`skirt_*` en `params.yaml`; lo que vale `null` se calcula a partir de la palanca):

| Cota | Valor | De dónde sale |
|---|---|---|
| Radio interior (meseta) | 135,19 mm | palanca con hueco 1,0 (mitad entre conmutación y tope) |
| Grosor radial | 5,01 mm | chaflán de 3,51 + pared de 1,5 en la punta |
| Chaflán en planta | 30° con la tangente, 3,51 mm de fondo (2,57° de arco) | el borde de ataque pasa 0,5 mm por fuera de la palanca en reposo |
| Altura | z 23,0…33,0 | baja 1,5 mm por debajo del alambre; arriba se une al brazo |
| Arco | de −13,26° a +10,04° respecto al brazo (23,3°) | extremos calculados para conmutar en 153,6° y 196,7° |

- El faldón es **concéntrico con J1**: en toda la meseta la palanca queda con el mismo hueco (1,0 mm), sea
  cual sea el ángulo. Tampoco cambia al mover los módulos por sus agujeros en arco, también concéntricos.
- **Sobrerrecorrido limitado**: queda 1,0 mm hasta el punto de conmutación y 1,0 mm hasta el tope (se pedían
  ≥ 0,5). Con el juego radial del M3 en el agujero en arco (±0,15 mm) quedan 0,85 mm por cada lado.
- **Sin engancharse en la punta curvada**: los extremos achaflanados llegan a la palanca por fuera de su
  posición de reposo y la empujan hacia el cuerpo.
- **Ángulo de transmisión** al conmutar, con la normal del chaflán y un rozamiento de peor caso μ = 0,5 (26,6°):
  - Entrando por la bisagra: 48,9°.
  - Entrando por la punta: 64,2°.
  
  Los dos quedan por debajo de 90°, así que el empuje hace girar la palanca y no la clava.

### 4.5 Orientación de los módulos

- **Los dos módulos van igual, sin girar ni espejar**: PCB plana, con el cuerpo del interruptor en el borde
  exterior (+y local, radial hacia fuera) y la palanca por fuera de él. El faldón pasa por fuera y la empuja
  hacia J1. Así está ya en la tapa: la peana, los agujeros y el pasacables no cambian.
- **No se pueden espejar** porque las dos PCB son iguales. Girar una 180° dejaría su palanca mirando hacia J1,
  dentro del alcance del motor del codo, donde el faldón no puede llegar.
- Con la bisagra hacia −x local (TODO), el faldón entra en cada final de una manera:
  - **HOME** (llegando bajando θ1): entra **por la bisagra**. Es el sentido del homing.
  - **FIN** (llegando subiendo θ1): entra **por la punta**.
  
  Los chaflanes hacen que funcione en los dos casos. Si al medir la bisagra está en el otro extremo, basta con
  `lever_dir: -1` en `params.yaml` y regenerar: se intercambian los sentidos y no hay que cambiar la tapa.

### 4.6 Alternativa B: PCB de canto con la leva por arriba

| Criterio | **A: PCB plana + faldón lateral (implementada)** | B: PCB de canto + leva por arriba |
|---|---|---|
| Cambios en la tapa | ninguno | peanas nuevas con una escuadra vertical y agujeros en otra dirección (rehacer la tapa) |
| Altura sobre la tapa | módulo a z ≤ 27, faldón a z 23…33 | PCB de canto (16,4 mm): módulo hasta z ≈ 37 y leva por encima, a z ≈ 38…43. Hay que subir el brazo y la U por encima de las orejas del bloque (z ≥ 30), y la zona prohibida a `keepz` ≥ 55 |
| Profundidad de pulsación | constante (faldón concéntrico), 1,0 mm de margen | constante (meseta horizontal) |
| Ajuste ±15° | se conserva | habría que rehacer los agujeros en arco en la escuadra |
| Rigidez del soporte | PCB apoyada en toda su cara | PCB en voladizo sobre la escuadra: flecha al pulsar |
| Cable y conector | a la altura de siempre | el conector queda alto, en la zona por donde barre la leva |
| Pieza que gira | faldón de 5 × 10 mm de sección | leva y brazo más altos y largos, a más de 40 mm de la U |

**Se implementa A.** B no es imposible, pero obliga a rehacer la tapa (justo lo que se pedía evitar), sube
todo unos 10 mm y deja la PCB en voladizo.

## 5. Validaciones

| Prueba | Resultado | Valor |
|---|---|---|
| Sólidos válidos (BRepCheck) | **aprobado** | Tapa 131,4 cm³; Accionador 11,0 cm³ |
| Interferencias estáticas con las 43 piezas | **aprobado** | volumen de intersección 0,000 mm³ en todos los pares. Contactos previstos: tapa sobre el borde de la base (0 mm) y U sobre el bloque (holgura 0,19…0,2 mm) |
| Accionador frente a todo lo fijo, J1 de 0° a 359° cada 1° | **aprobado** | mínimo **1,00 mm** (el brazo, a z 28, sobre el bloque del interruptor a z 27; la palanca es el contacto previsto y no cuenta) |
| **Faldón** frente a todo lo fijo, 0°…359° cada 1° | **aprobado** (≥ 1 mm) | mínimo **1,51 mm** con la PCB del módulo (distancia exacta OCC: 1,511 mm); con la tapa y la peana **3,16 mm** |
| **Accionamiento de la palanca** (finales centrados, ambos sentidos) | **aprobado (con palanca TODO)** | HOME: contacto / conmutación / meseta a 155,47° / 153,59° / 151,76° bajando θ1 y a 131,44° / 132,71° / 133,52° subiendo. FIN: 196,71° conmuta subiendo (contacto 195,44°, meseta 197,52°) y 217,59° bajando (contacto 219,47°, meseta 215,76°) |
| Palanca en la meseta | **aprobado** | hueco 1,000 mm en toda la meseta: 1,0 mm pasado de la conmutación y 1,0 mm antes del tope (≥ 0,5 exigido); 0,85 mm con el juego radial del M3. Nunca llega al tope |
| Extremos de las ranuras (±15°) | **aprobado** | la conmutación se desplaza exactamente ±15,00° (HOME 138,59° / 168,59°, FIN 181,71° / 211,71°); mismo hueco de meseta y misma pendiente |
| Repetibilidad | **estimada** | pendiente al conmutar: 0,65 mm/° entrando por la bisagra (HOME, homing) y 1,50 mm/° entrando por la punta (FIN). Con 0,05 mm de repetibilidad del microinterruptor (TODO): 0,08° / 0,03°. El juego radial del M3 (±0,15 mm) desplaza la conmutación 0,23° / 0,10° (se corrige con el ajuste del home) |
| Ángulo de transmisión (μ = 0,5) | **aprobado** | 48,9° (bisagra primero) y 64,2° (punta primero), < 90° |
| Faldón en el sólido | **aprobado** | radio interior 135,185 en la meseta (diseño 135,186), arco −13,26°…+10,04°, cara inferior a z 23,0 |
| Brazo sobre el módulo HOME | **pendiente de medir** | pasa por encima (z ≥ 28) con θ1 ≤ 160,0°, dentro de la ventana; el conector enchufado debe quedar a z ≤ 27 (medida 24) |
| Tapa y módulos frente a todo lo que gira, Z abajo (d2 = 0), 0°…359° | **aprobado** | mínimo **1,40 mm** (motor del codo); confirmado con distancia exacta OCC: 1,400 mm |
| Ídem en el límite blando (d2 = 12) | **aprobado** | mínimo **2,09 mm** (corona) |
| Eje de J3 con Z abajo sobre las esquinas | **aprobado** | 2,10 mm (cabezas avellanadas enrasadas) |
| Agujeros tapa ↔ base | **aprobado** | 4/4 coinciden (error 0,00 mm; valores medidos en el CAD) |
| Pared mínima | **aprobado** | tapa 2,0 mm (sin el grabado, que tiene tabiques de 0,7 mm entre letras); accionador 4,0 mm |
| Tamaño de impresión | **aprobado** | tapa 250 × 230 × 8 (límite 250); accionador 112 × 73 × 12 |
| Voladizos > 45° | **aprobado** | solo puentes horizontales: tapa 923 mm² (techos de los canales de tuerca, 5,9 mm de luz); accionador 85 mm² (escotadura de las orejas y alojamiento hexagonal; el faldón y sus chaflanes son caras verticales) |
| Masa estimada (PLA, relleno 20 %) | — | tapa ≈ 78 g; accionador ≈ 6,5 g |
| STEP reimportado | **aprobado** | diferencia de volumen < 1·10⁻¹² y la misma caja envolvente |

## 6. Recomendaciones de impresión

**Material:**
- **PETG** si puedes: es más tenaz, y el accionador trabaja a flexión y con un tornillo de apriete.
- **PLA**, válido para la tapa.

**Parámetros:** capa 0,2 mm, 4 perímetros (paredes ≥ 1,6 mm macizas), 4 capas superiores e inferiores,
relleno del 20 % en la tapa y del 40 % en el accionador.

**Orientación:**
- **Tapa**: tal cual (`Tapa_Base_impresion.stl`), con la cara inferior plana (z = 12) sobre la cama. Todo
  crece hacia arriba (placa, zona gruesa, peanas). Los canales de tuerca abiertos por abajo se cierran con
  puentes de 5,9 mm. **Sin soportes.**
- **Accionador**: boca abajo (`Accionador_J1_impresion.stl`), con la cara superior del brazo y del faldón
  (z = 33) sobre la cama. El faldón y la U crecen hacia arriba, y los chaflanes son caras verticales, sin
  voladizo. Solo hay puentes cortos. **Sin soportes.** El brazo largo trabaja a lo largo de las capas, que es
  la dirección resistente.

**Antes de nada, imprime la probeta** `Probeta_Soporte_Final.stl` (≈ 23 cm³, dos piezas):
- **Peana**: un tramo de tapa con la peana, sus agujeros en arco, el canal de tuerca y una franja de tapa por
  fuera, cuyo borde exterior es un arco concéntrico con J1 (r 145,2).
- **Tramo de faldón**: la sección real con los **dos chaflanes** y 3° de meseta a cada lado, colgado de una
  placa con un **labio** que apoya en la mesa y se guía por ese borde (holgura 0,2 mm). Se imprime boca abajo.

**Cómo se usa:**
1. Atornilla un módulo a la peana y pon las dos piezas sobre una mesa plana. El faldón queda a su altura
   (z 23…33) y a su radio.
2. Desliza el faldón a mano en un sentido y en el otro. Comprueba que:
   - entra sin engancharse en la punta;
   - el clic llega antes de la meseta;
   - en la meseta la palanca no toca el cuerpo;
   - no roza la PCB.
3. Comprueba también el ajuste de la PCB y el deslizamiento de la tuerca.

## 7. Montaje y ajuste del ángulo de home

**Montaje:**
1. Mete las 4 tuercas M6 en los alojamientos laterales de las esquinas de la base.
2. Mete 2 tuercas M3 en cada canal en arco de la tapa, por debajo.
3. Pasa los cables de los finales por los pasacables. Atornilla los módulos (M3×10 con PCB de 1,6 mm, o M3×12) sin apretar y ajústalos
   en el centro de su arco.
4. Coloca la tapa sobre la base: los huecos dejan pasar la corona y el piñón. Atornilla las 4 × M6×20
   avellanadas.
5. Sube Z por encima del límite blando antes de girar J1 a mano.
6. Mete el accionador en U radialmente desde fuera sobre el bloque de la columna que queda **detrás** del
   brazo, por debajo de las orejas de su apriete. Mete la tuerca M3 en el alojamiento hexagonal, pasa el
   M3×30 por detrás del bloque y aprieta con moderación.
7. Gira J1 a mano (motores libres) por toda la ventana y comprueba que el faldón pasa por fuera de los
   módulos y empuja las palancas hacia el cuerpo sin rozar nada más. El primer arranque, con `lim` (o
   `t03_limits`).

**Cables y conector:**
- El faldón barre por encima del pasacables (r 137…142, z ≥ 23): **lleva el cable plano sobre la tapa**
  (queda a 7 mm del faldón) hasta el conector, sujeto con las bridas.
- El **brazo** del accionador (z ≥ 28) pasa por encima del módulo:
  - **HOME**: con θ1 entre 136,0° y 160,0°. Esto incluye el tramo de la ventana de 157,6° a 160,0°, y el
    extremo de la PCB que queda en ese lado es el del conector (TODO).
  - **FIN**: con θ1 de 200,0° en adelante, ya fuera de la ventana.
  
  **El conector con el cable enchufado no debe pasar de z = 27** (7 mm sobre la cara inferior de la PCB).
  Si es más alto (un Dupont recto suele serlo), sube el brazo (`tab_bottom`/`act_top`) o usa un conector
  acodado. Es la medida 24 de la checklist.

**Ajuste del home** (animación paso a paso: `tapa_base/ajuste_finales_J1.gif`; resumen en
`tapa_base/ajuste_finales_J1_pasos.png`; generador `pc/cad_tools/design/animacion_finales_j1.py`):
1. Lleva J1 a mano (`dis j1`) al ángulo donde quieres el HOME.
2. Afloja los 2 M3 del módulo HOME, deslízalo por su arco hasta que el LED se encienda justo al llegar, y
   aprieta. Girar el módulo 1° mueve la conmutación 1° de J1, que son 2,25 mm en los tornillos (r = 129,2 mm).
   Ejemplo: para que HOME conmute a 158,0° en vez de 153,6°, hay que desplazarlo +4,4° (9,9 mm) hacia el faldón.
3. Haz lo mismo con FIN.
4. `set j1 homeoff <θ1 de HOME>`, `set j1 softmargin 4`, `cal j1 <recorrido>` y `save`. `cal` pone los límites
   blandos a `softmargin` de cada final, y su valor por defecto es 2°: sin la segunda orden no se conservan los
   4° de D17.
5. Haz `home j1` varias veces (`t06_homing`) para comprobar la repetibilidad.

**En el firmware:**
- **Zona prohibida sobre la base**: el TCP debe pasar por encima de los módulos y del accionador (hasta
  z 33). Con el ensamblaje final como referencia, `keepz` ya es **37** por defecto (finales hasta z 27 + 10, D19). El accionador queda siempre detrás del brazo y el TCP no llega a él.
- **Límite blando inferior de Z**: mantenlo (12 mm). Con Z abajo, el motor del codo pasa a 1,4 mm de la tapa.

## 8. Importar en Solid Edge

- **Archivo**: `cad/Tapa_Base/Tapa_Base_y_Accionador_J1.stp`, que tiene los dos cuerpos con nombre. También
  están `Tapa_Base.stp` y `Accionador_J1.stp` por separado.
- **Posición**: están en **las coordenadas del ensamblaje** (origen en el eje J1, en el centro de PlatoBase,
  68 mm sobre el apoyo).
- **Cómo insertarlos**: en `As_Base_1.0.asm`, *Insertar componente → archivo STEP*. Fíjalos con
  "Fijar/Coincidir con el origen del ensamblaje" (sin desplazamiento ni giro). La tapa queda apoyada en el
  borde de la base y el accionador sobre el bloque de la columna 3 en la pose actual (θ1 = 163,8°).
- **Accionador**: si cambias la pose de J1 en el ensamblaje, va con el subconjunto que gira con J1.
- **Para regenerar**: `pc\.venv\Scripts\python.exe pc\cad_tools\design\tapa_base.py --export`.
