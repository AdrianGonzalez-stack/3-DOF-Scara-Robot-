# Pinza v2.4 — tapa con rebaje para el piñón (13/12/2026)

> Sustituye **solo a la tapa**. Carcasa v2.3, piñón v2.2, cremalleras, mordazas y tornillos no cambian.
> La tapa v2.1 (`cad/Pinza/Rediseno_v2_1/`) queda como histórico; no se ha tocado ningún archivo anterior.

Generador: `pc/cad_tools/pinza_tapa_v2_4.py` (`--barrido`, `--imagenes <carpeta>`, `--export`; no sobrescribe).
Archivos: `cad/Pinza/Rediseno_v2_4/Imprimir/Pinza_v2_4_Tapa_imprimir.stp` (para imprimir) y
`cad/Pinza/Rediseno_v2_4/Ensamblaje/Pinza_v2_4_Tapa_pose_robot.stp` (en la pose del CAD del robot).
Solo STEP, como la carcasa v2.3 y el accionador de J1 v3: no hay STL ni 3MF porque el guion que los generaba está
archivado en `_obsoletos/` (Bambu Studio abre el STEP directamente).

## 1. Qué pasaba

Con la pinza montada, la tapa roza con el piñón y no se puede apretar del todo.

**En el CAD nominal no hay solape.** Medido con la tapa impresa (el STEP de la v2.1 coincide con el generador, 0,00 mm³
de diferencia), el piñón v2.2 y la carcasa v2.3, en toda la carrera (s = 0 a 18 mm por mordaza):

| Lo que gira | Holgura con la tapa v2.1 |
|---|---|
| Anillo de apoyo del piñón (r 4,5 a 9,5; z 196,57) | **0,20 mm** |
| Dientes del piñón (r ≤ 15; z 196,87) | 0,50 mm |
| Brazo del servo (va dentro del piñón) | 7,63 mm (cara baja) / 10,00 mm (altura del CAD): nunca llega a la tapa |

Los 0,20 mm eran a propósito: en la v2.2 la tapa retiene el piñón (`pinza_v2.md` § 9.4). Basta con que el piñón quede
**0,2 mm más bajo** que en el CAD para que toque. Eso ocurre si la cara del brazo del servo queda más baja de lo previsto
(D < 7,43 en la tabla del § 9.6), si el suplemento es más grueso de la cuenta, o por la impresión (la cara del anillo o la
de la tapa salen más gruesas). **Cuál de las tres es no se puede saber con el CAD.**

## 2. Qué cambia

Un rebaje circular en la cara interior de la tapa, centrado en el eje del piñón, con la misma lógica que la cámara de la
carcasa v2.3 (techo a 1,0 mm del piñón y pared a 1,6 mm de lo que más sobresale):

| | Carcasa v2.3 (cámara) | Tapa v2.4 (rebaje) |
|---|---|---|
| Holgura axial | 1,0 mm (techo 209,37 – cubo 208,37) | **1,0 mm** (anillo 196,57 – fondo 195,57); 1,3 mm a los dientes |
| Holgura radial | 1,6 mm (r 22,5 – orejas r 20,9) | **1,6 mm** (r 16,6 en el fondo – puntas de los dientes r 15,0) |
| ¿Atraviesa la pieza? | no | **no: rebaje ciego de 0,8 mm; quedan 3,2 mm de fondo** de los 4,0 |

- **Medidas del rebaje:** Ø33,2 en el fondo y Ø34,8 en la boca (pared a 45°), 0,8 mm de profundidad (4 capas de 0,2).
  Se quitan 686 mm³ (0,9 g).
- **La pared va a 45°** para que la cola de las cremalleras, que con la pinza casi abierta (s > 15,4 mm) entra en la zona del rebaje, suba
  por una rampa y no se enganche en un escalón.
- **No cambia nada más:** contorno 56 × 65,6 × 4, orejetas, 4 taladros Ø3,4 y agujero central Ø8 (concéntrico con el
  rebaje). Material añadido: 0,000 mm³. Del borde del rebaje al taladro más cercano quedan 11,6 mm y al borde largo de la
  tapa, 7,9 mm.

![cortes](pinza_v2_4/tapa_v2_4_seccion.png)

![planta](pinza_v2_4/tapa_v2_4_planta.png)

## 3. Comprobaciones (`pinza_tapa_v2_4.py --barrido`)

Todas son con las cotas nominales del CAD.

| Comprobación | Tapa v2.1 | Tapa v2.4 |
|---|---|---|
| Interferencias en toda la carrera (s = 0; 2; 4,5; 9; 12,5; 15; 18 mm) con piñón, brazo del servo (dos alturas), cremalleras, mordazas, tornillos, servo, carcasa v2.3 y antebrazo | 0 | **0** |
| Holgura mínima piñón–tapa | 0,20 mm | **1,00 mm** |
| Cremalleras–tapa (deslizamiento) | 0,20 mm | 0,20 mm (igual) |
| Mordazas–tapa | 1,29 mm | 1,29 mm (igual) |
| Servo–tapa / antebrazo–tapa | 12,3 / 49,0 mm | 13,1 / 49,0 mm |
| Apoyo de la tapa en la carcasa y en las cabezas de los 4 tornillos | contacto sin solape | contacto sin solape (igual) |
| Piñón descentrado 0,8 y 1,2 mm | — | 1,00 mm |
| Piñón descentrado 0,8 mm y 0,4 mm más bajo | no calculado | 0,60 mm |
| Piñón descentrado 1,2 mm y 0,9 mm más bajo | no calculado | 0,10 mm |

**Piñón más bajo que en el CAD** (holgura mínima en toda la carrera, mm; 0 = toca):

| El piñón baja | Tapa v2.1 | Tapa v2.4 | Piñón–cremalleras |
|---|---|---|---|
| 0,0 | 0,20 | 1,00 | 0,09 (juego entre flancos) |
| 0,1 | 0,10 | 0,90 | 0,09 |
| 0,2 | **toca** | 0,80 | 0,09 |
| 0,3 | toca | 0,70 | 0,09 |
| 0,4 | toca | 0,60 | 0,03 (cubo sobre las cremalleras) |
| 0,43 | toca | 0,57 | **toca** |
| 0,5 | toca | 0,50 | toca |
| 0,8 | toca | 0,20 | toca |
| 1,0 | toca | toca | toca |

La última columna es la distancia mínima entre el piñón y las cremalleras. Hasta 0,3 mm manda el juego entre flancos
(0,09 mm); el hueco vertical entre el cubo del piñón (z 204,00) y la cara superior de las cremalleras (z 203,57) es de
0,43 mm menos lo que baje el piñón.

> **Límite del arreglo.** El rebaje da 1,0 mm, pero a partir de **0,43 mm** de bajada el cubo del piñón (z 204,0) se apoya
> en la cara superior de las cremalleras (z 203,57), y eso la tapa no lo arregla. Comprobación rápida con la tapa actual:
> apretad la tapa hasta que toque el piñón y mirad la rendija que queda entre la tapa y la carcasa.
> - Rendija de hasta **unos 0,2 mm** (una galga, o un folio doblado): el piñón está como mucho 0,4 mm bajo y la tapa v2.4
>   lo resuelve.
> - Rendija mayor: el piñón está demasiado bajo. Hay que corregir la altura del brazo del servo (asentarlo a fondo en el
>   eje y en el bolsillo, y revisar el suplemento del § 9.6 de `pinza_v2.md`); si no, el roce pasa de la tapa a las cremalleras.

**Apoyo de las cremalleras.** El rebaje queda debajo de la zona de dientes de las cremalleras, cerca del piñón. Cada
cremallera pierde entre el 13 % y el 18 % de su apoyo (cerrada: 437 → 381 mm²; abierta: 318 → 260 mm²). La franja de su
cuerpo entre v = 17,4 y 22,0 (4,6 mm de ancho) apoya siempre en toda su longitud, y por arriba la sigue guiando el techo
de la guía (0,3 mm). El rebaje de todo el ancho del engranaje es lo que se pidió (un hueco como el de la carcasa). La alternativa es un
rebaje solo bajo el anillo (r ≤ 11,1): no quita apoyo a las cremalleras y deja los dientes a 0,5 mm de la tapa, que con
el piñón centrado solo importaría a partir de 0,5 mm de bajada, cuando ya rozan las cremalleras. No se ha generado.

**Retención del piñón.** Con la tapa v2.1 el piñón no podía bajar más de 0,2 mm. Con la v2.4, antes que la tapa lo paran
las cremalleras (0,43 mm). El brazo sigue dentro de su bolsillo (4,4 mm de profundo, brazo de 1,5 mm) y el par se
transmite igual. Si el piñón cuelga y roza con las cremalleras, la solución es el tornillo M2 que trae el servo (por el
Ø6 del piñón y el Ø8 de la tapa) o una gota de pegamento en el bolsillo (§ 9.4).

## 4. Impresión

- **Orientación: al revés que la v2.1.** Cara **exterior** sobre la cama y **rebaje hacia arriba** (así viene el STEP).
  Con la cara interior sobre la cama, el fondo del rebaje sería un techo de Ø35 en el aire.
- Sin soportes: no hay voladizos (la pared a 45° mira hacia arriba).
- PETG, boquilla 0,4, capa 0,20, 4 perímetros, 40 % de relleno, como la tapa v2.1. Fondo del rebaje: 3,2 mm = 16 capas.
  Peso: unos 10 g (10,5 g la v2.1, menos 0,9 g).
- La cara por la que deslizan las cremalleras es ahora la superior de la impresión. Si sale rugosa, activad el planchado
  («ironing») de la última capa o pasadle una lija fina.
- Montaje: igual que antes (4 × M3 × 10 desde abajo), con el rebaje hacia el piñón.

## 5. Qué NO se ha comprobado

- **No se ha medido la pinza real**: no se sabe cuánto baja el piñón ni por qué (brazo, suplemento o impresión).
- No se ha laminado ni impreso la pieza. El peso y las capas salen del volumen, no del laminador.
- No se ha probado en el robot que la tapa apriete ni que la pinza abra y cierre con ella.
- El deslizamiento de las cremalleras sobre el borde del rebaje solo se ha comprobado por geometría (holguras y áreas),
  no en movimiento ni con las cremalleras inclinadas.
- El STEP en la pose del robot coincide con la tapa v2.1 menos el rebaje (686,3 mm³ quitados, 0,0 añadidos), pero no se ha
  insertado en ningún ensamblaje.
- No se han actualizado el ensamblaje final (`cad/Ensamblaje_Final/`), el catálogo, los planos (hoja 229) ni el manual de
  montaje: siguen mostrando la tapa v2.1.
