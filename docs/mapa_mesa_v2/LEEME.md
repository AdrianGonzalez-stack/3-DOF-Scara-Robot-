# Mapa de mesa v2: propuesta de disposición para que se vean moverse J1 y J3

**Esto es una propuesta calculada, no una disposición probada.** Los puntos y el programa guardados en el robot, las marcas de la mesa y todos los resultados medidos (pasada de 118,8 s) corresponden a A4, B5, C6 y F3. Para usar este mapa en la demo hay que volver a llevar el robot a los puntos, colocar los soportes y hacer una pasada de prueba (lista al final).

Generado por `mapa_v2.py` (copia en esta carpeta) el 14/12/2026. No modifica `docs/mapa_mesa/` ni ningún otro archivo.

## Disposición elegida

| punto | x [mm] | y [mm] | codo | J1 [°] | J3 [°] | giro del cubo [°] |
|---|---|---|---|---|---|---|
| R1 | -190 | -245 | + | 197,46 | 72,78 | 5,1 |
| R2 | -275 | -225 | + | 197,57 | 45,31 | -22,3 |
| R3 | -335 | -160 | + | 190,78 | 30,72 | -43,6 |
| PILA | -80 | 245 | - | 153,62 | -96,05 | -27,6 |

Se coge en el orden R3, R2, R1 (el `--orden 3,2,1` que ya usa `apilar.py`). Las tres cogidas llegan a la pila con la pinza en la misma orientación, así que los tres cubos quedan alineados entre sí; la pila queda girada -27,6° respecto de los ejes del mapa. Cada cubo se coloca en su pedestal con el giro dibujado (columna «giro del cubo»), igual que en el mapa original.

Disposición actual, con la misma cinemática:

| punto | x [mm] | y [mm] | codo | J1 [°] | J3 [°] | giro del cubo [°] |
|---|---|---|---|---|---|---|
| A4 | -250 | -200 | + | 186,39 | 67,53 | -11,2 |
| B5 | -300 | -150 | + | 178,40 | 58,84 | -27,9 |
| C6 | -350 | -100 | + | 177,70 | 38,03 | 40,6 |
| F3 | -200 | 200 | - | 175,69 | -85,52 | 5,0 |

## Criterio de puntuación

Búsqueda exhaustiva sobre una rejilla de 5 mm con los dos signos de codo: 1563 posturas admisibles; para cada pila candidata se busca el mejor trío de cogidas (1563 pilas con trío válido).

Nota de una disposición = media, sobre las tres cogidas, de `0,4·|ΔJ1|/44,1° + 0,4·|ΔJ3|/181,3° + 0,2·d/500 mm`, donde Δ es la diferencia entre la cogida y la pila (cada cubo recorre ese tramo dos veces: ida con la pinza vacía y vuelta con el cubo) y `d` la distancia en planta. Los divisores son la carrera útil de cada eje con el margen.

Restricciones duras:

- Límites blandos medidos (J1 150,6–200,7°, J3 -110,4…+76,9°) con 3° de margen: J1 en 153,6–197,7°, J3 en -107,4…+73,9°; |J3| ≥ 30° (singularidad).
- Pie del pedestal (círculo de Ø48) entero dentro de la hoja A2 con 5 mm de borde, con la base donde está en el mapa original; fuera de la zona prohibida para el TCP a baja altura (base más radio de la pinza), del círculo HOME y de los cajetines (x ≤ −80).
- Pedestales separados ≥ 84,3 mm entre sí y de la pila (radio del cuerpo de la pinza 61,6 + media diagonal del cubo 17,7 + 5): el cuerpo de la pinza nunca queda encima de un vecino, lo que además deja sitio para los pedestales escalonados.
- El programa actual, sin tocar alturas, pasa la comprobación de `apilar.py` (≥ 4 mm libres sobre cubos, pedestales y pila en cada `movej`, con el cubo llevado, las puntas de los dedos y el cuerpo de la pinza) con algún orden de cogida; se elige el orden más rápido.
- Brazo: la cara inferior del eslabón 1 y del antebrazo quedan 77 y 95 mm por encima de la punta de los dedos (nubes de puntos del CAD). Con Z ≥ 25 pasan a ≥ 102 mm (en «Z de pinza»), por encima de la pila de tres cubos (90) y del cubo más alto de los pedestales escalonados (90): el antebrazo puede barrer sobre cualquier soporte.

Pasar de codo + a codo − atraviesa J3 = 0 dentro de un `movej` (interpolación articular, sin cinemática inversa): es lo que ya hace el programa actual entre las cogidas y F3.

## Las mejores disposiciones

La mejor de cada familia de codos (pila | cogidas), con el orden de cogida ya comprobado:

| # | codos pila / cogidas | nota | pila (x; y) | cogidas en orden (x; y) | ΣJ1 [°] | ΣJ3 [°] | t programa actual [s] |
|---|---|---|---|---|---|---|---|
| 1 | + / --- | 0,904 | (-190; -245) | (-260; 255), (-165; 265), (-80; 245) | 258 | 848 | 118,6 |
| 2 | - / +++ | 0,898 | (-80; 245) | (-335; -160), (-275; -225), (-190; -245) | 250 | 874 | 119,4 |
| 3 | + / +-- | 0,674 | (-360; 35) | (-260; 115), (-180; 145), (-190; -245) | 239 | 608 | 118,3 |
| – | actual (- / +++) | 0,503 | (−200; 200) | C6, B5, A4 | 35 | 842 | 119,1 |

ΣJ1 y ΣJ3 son el recorrido total de cada eje en la tarea (siete traslados, del reposo al reposo). Las dos primeras son casi simétricas y su diferencia de nota (menos de 0,01) no es significativa; se elige la n.º 2 porque deja las cogidas en el lado −Y con codo + y la pila en el lado +Y con codo −, como la disposición ya enseñada. Si para la demo conviene más el otro lado de la mesa, la otra vale igual (habría que regenerar el mapa con ella).

Cuánto pesa cada restricción (mejor nota alcanzable si se relaja, sin comprobar el orden de cogida):

| restricción relajada | mejor nota |
|---|---|
| ninguna (búsqueda entregada) | 0,904 |
| separación entre pedestales de 50 mm en vez de 84 | 0,933 |
| sin excluir el círculo HOME | 0,904 |
| J3 a 15° o más de la postura estirada, en vez de 30° | 0,906 |

## Recorridos por traslado

| traslado | ΔJ1 actual [°] | ΔJ1 nueva [°] | ΔJ3 actual [°] | ΔJ3 nueva [°] | punta actual [mm] | punta nueva [mm] |
|---|---|---|---|---|---|---|
| reposo → 1.ª cogida | 2,3 | 10,8 | 38,0 | 30,7 | 106 | 168 |
| 1.ª cogida → pila | 2,0 | 37,2 | 123,5 | 126,8 | 335 | 479 |
| pila → 2.ª cogida | 2,7 | 43,9 | 144,4 | 141,4 | 364 | 509 |
| 2.ª cogida → pila | 2,7 | 43,9 | 144,4 | 141,4 | 364 | 509 |
| pila → 3.ª cogida | 10,7 | 43,8 | 153,1 | 168,8 | 403 | 502 |
| 3.ª cogida → pila | 10,7 | 43,8 | 153,1 | 168,8 | 403 | 502 |
| pila → reposo | 4,3 | 26,4 | 85,5 | 96,0 | 272 | 391 |
| **total** | **35,4** | **249,9** | **841,9** | **873,9** | **2248** | **3060** |

Ventana de J1 usada por los cuatro puntos: 10,7° ahora, 43,9° en la propuesta, de 50,1° entre límites (44,1° con el margen). Ventana de J3: 153,1° ahora, 168,8° en la propuesta, de 187,3°.

Figura: `comparativa_actual_nueva.png`.

## J2 manda en el tiempo: lo que las posiciones no arreglan

Modelo de tiempos: el mismo perfil trapezoidal sincronizado del firmware (`Trajectory.cpp`: un `movej` dura lo que su eje más lento), velocidades y aceleraciones de `docs/CALIBRACION.md` (J1 40 °/s y 300 °/s², Z 4 mm/s y 20 mm/s², J3 49 °/s y 490 °/s²), más 0,062 s por orden, 0,69 s por cierre de pinza y 1,47 s por la apertura lenta.

Validación contra la pasada de las 22:06 (100 %):

| | medido [s] | modelo [s] |
|---|---|---|
| ir (3 cubos) | 16,1 | 16,2 |
| bajar (3 cubos) | 23,5 | 23,5 |
| coger (3 cubos) | 2,2 | 2,1 |
| transportar (3 cubos) | 30,8 | 30,9 |
| posar (3 cubos) | 23,3 | 23,4 |
| retirar (3 cubos) | 20,2 | 20,5 |
| registro completo | 118,8 | 119,1 |

Las 22 duraciones de movimiento que anuncia el firmware (`ok t=`) coinciden con las del modelo con un error máximo de 0,005 s. El modelo da a J1 una velocidad máxima de 2,47 °/s (referencia medida: 2,48 °/s).

Reparto del tiempo con el programa actual (sin cambiar nada más que los puntos):

| | actual [s] | propuesta [s] |
|---|---|---|
| Z sola: bajar, despegar, posar, retirar | 68,3 | 68,3 |
| traslados alargados por Z (J1/J3 frenados) | 34,0 | 34,0 |
| traslados al ritmo de J1/J3 | 7,5 | 7,7 |
| pinza y órdenes | 9,3 | 9,3 |
| **total** | **119,1** | **119,4** |
| tiempo con Z en movimiento | 108,0 (91 %) | 108,0 (90 %) |
| recorrido de Z [mm] | 347 | 347 |
| velocidad máxima de J1 [°/s] (de 40) | 2,5 | 15,2 |
| velocidad máxima de J3 [°/s] (de 49) | 49,0 | 49,0 |

Es decir: mover los puntos cambia lo que se ve, no lo que se tarda. Z recorre los mismos milímetros (los tres cubos hay que subirlos 0, 25 y 50 mm y la pinza tiene que volver a bajar), y ese recorrido a 4 mm/s es casi todo el tiempo. Además, en los traslados que Z alarga, `movej` reparte el giro de J1 y J3 en toda la duración de Z y los brazos se ven ir despacio.

Traslados del programa actual en cada disposición (duración, eje que la fija y velocidad de crucero de J1/J3):

| traslado | actual: T [s] | manda | J1 [°/s] | J3 [°/s] | propuesta: T [s] | manda | J1 [°/s] | J3 [°/s] |
|---|---|---|---|---|---|---|---|---|
| reposo → 1.ª cogida | 5,7 | Z | 0,4 | 6,9 | 5,7 | Z | 2,0 | 5,6 |
| 1.ª cogida → pila | 2,6 | J3 | 0,8 | 49,0 | 2,7 | J3 | 14,4 | 49,0 |
| pila → 2.ª cogida | 3,0 | J3 | 0,9 | 49,0 | 3,0 | J3 | 15,2 | 49,0 |
| 2.ª cogida → pila | 7,5 | Z | 0,4 | 19,9 | 7,5 | Z | 6,1 | 19,5 |
| pila → 3.ª cogida | 7,2 | Z | 1,5 | 21,9 | 7,2 | Z | 6,3 | 24,1 |
| 3.ª cogida → pila | 13,7 | Z | 0,8 | 11,3 | 13,7 | Z | 3,2 | 12,5 |
| pila → reposo | 1,8 | J3 | 2,5 | 49,0 | 2,1 | J3 | 13,5 | 49,0 |

## Palancas que sí tocan el tiempo de Z o la velocidad visible (sin cambiar el firmware)

Ninguna está aplicada ni probada: son cambios de `scripts/consola/apilar.py` (o piezas nuevas) que habría que hacer y ensayar.

| caso | actual [s] | propuesta [s] | Z sola + traslados alargados por Z, propuesta [s] | J1 en los traslados, propuesta [°/s] | J3 en los traslados, propuesta [°/s] |
|---|---|---|---|---|---|
| programa actual | 119,1 | 119,4 | 102,3 | 3–15 | 13–49 |
| A · traslados a velocidad plena de J1/J3 (Z aparte) | 119,5 | 119,7 | 91,5 | 13–15 | 49 |
| B · aproximaciones cortas | 97,1 (no pasa la comprobación) | 97,4 (no pasa la comprobación) | 80,3 | 4–15 | 14–49 |
| A + B | 100,4 | 101,0 | 72,8 | 13–15 | 49 |
| C · pedestales escalonados 0/25/50 (imprimir) | 105,4 | 105,9 | 85,4 | 8–15 | 26–49 |
| A + B + C | 93,6 (no pasa la comprobación) | 94,4 | 66,5 | 13–15 | 49 |
| (referencia) traslado entero a Z constante y Z entera aparte | 132,0 | 132,7 | | | |

- **A · Traslados a velocidad plena, Z aparte** (+0,3 s respecto del programa actual: no ahorra, cambia lo que se ve: los `movej` entre cogidas y pila pasan de J1 a 3–15 °/s y J3 a 13–49 °/s, a J1 a 13–15 °/s y J3 a 49 °/s). En cada traslado que Z alarga, Z hace sola la parte que no cabe en el tiempo que necesitan J1/J3: al subir, antes del traslado (junto con el despegue); al bajar, después (junto con la bajada sobre el cubo). El `movej` dura entonces lo que piden J1/J3 y al menos uno de los dos va a su velocidad máxima. Si en vez de eso se hace el traslado entero a Z constante y toda la Z aparte, se pierde tiempo (fila de referencia). Cambio: en `build()`, partir cada `movej` en `("z", …)` + `("movej", …)` según el signo de ΔZ; la cantidad de Z que acompaña al traslado es `4·(t_xy − 0,2)` mm. La comprobación de alturas ya incluida en este script limita esa parte cuando el cubo llegaría bajo a la pila.
  J1 no pasa de unos 15 °/s de sus 40 porque en estos traslados manda J3: recorre 110–170° (2,3–3,5 s a 49 °/s) mientras J1 hace sus 40° en ese mismo tiempo. Es el precio de pedir a la vez mucho recorrido de J3 (el cruce por la postura estirada) y de J1; J1 solo iría a 40 °/s en traslados con ΔJ3 por debajo de unos 54°, que no cruzan de codo.
- **B · Aproximaciones cortas, junto con A** (ahorro de A + B: 18,4 s). B sola, con los `movej` de ahora, no pasa la comprobación: el traslado sale de la pila o llega a ella con Z todavía cambiando y quedan menos de 4 mm; con A el planificador de este script deja para el traslado solo la Z que respeta los 4 mm. PICK_APP 23 → 19 (las puntas libran el cubo por 4 mm en vez de 8), LIFT 8 → 6 (guías de 2 mm + 4), PILE_APP 12 → 6 (el tramo al 50 % sobre la pila pasa de 12 a 6 mm), RETREAT 26 → 19 (las puntas libran el cubo puesto por 4 mm en vez de 11), FINE 6 → 4. Son 4 mm de holgura vertical frente a un error de Z medido de 0,4 mm; lo que hay que vigilar en la prueba es el error en planta al llegar (J3 llegó a 1,5° en movimiento).
- **C · Pedestales de cogida escalonados 0/25/50 mm** (ahorro 13,4 s por sí sola; exige imprimir dos pedestales de recogida más altos, 72,4 y 97,4 mm). R3 en el pedestal actual, R2 en uno 25 mm más alto y R1 en uno 50 mm más alto: cada cubo se coge a la altura a la que se deja y desaparecen las subidas de 25 y 50 mm con el cubo y las bajadas de vuelta. Cambio en `apilar.py`: Z de cogida `Z_GRIP + n·CUBE` para el n-ésimo cubo. En `utillaje.py` la altura del pedestal sale de `Par.H` (habría que parametrizarla por pieza). La separación de 84 mm entre pedestales de esta disposición ya deja que la pinza baje a R3 y R2 sin tocar los cubos más altos; con A4/B5/C6 (a 71 mm) A + B + C no pasa la comprobación.
- **Altura de tránsito**. El programa no usa una altura de paso común y esta disposición no la necesita: con el orden R3, R2, R1 ningún traslado pasa a menos de 45 mm en planta de un cubo en espera por debajo de 4 mm libres. Alturas libres mínimas del programa actual con la propuesta: 6,0 mm sobre cogida R1 (pedestal) (transportar); 6,0 mm sobre cogida R2 (pedestal) (transportar); 6,0 mm sobre cogida R3 (pedestal) (transportar).
- **Todo junto (A + B + C)**: 94,4 s estimados frente a los 118,8 s medidos.

Lo que no cambia con nada de esto: Z va a 4 mm/s con el ciclo de trabajo al límite (0,95), así que cada milímetro vertical cuesta 0,25 s. Figura: `tiempos_palancas.png`.

## Archivos

| archivo | contenido |
|---|---|
| `Mapa_mesa_A2.pdf` | hoja A2 apaisada a escala 1:1 |
| `Mapa_mesa_A3_mosaico.pdf`, `Mapa_mesa_A4_mosaico.pdf` | la misma hoja en 2 × 2 A3 y 4 × 2 A4 para pegar |
| `Mapa_mesa_vista.png` | vista previa |
| `puntos.csv`, `casillas.csv` | puntos elegidos (y los actuales) con x, y, codo, J1, J3 y giro del cubo |
| `comparativa_actual_nueva.png` | planta con los barridos y barras de recorrido de J1/J3 por traslado |
| `tiempos_palancas.png` | reparto del tiempo estimado en cada caso |
| `mapa_v2.py` | script que regenera todo |

## Comprobaciones hechas

- Página del PDF A2: 594,00 × 420,00 mm (A2 apaisado: 594 × 420).
- Reglas de 100 mm leídas del contenido del PDF: 100,000 mm (horizontal) y 100,000 mm (vertical).
- Cinemática directa con los ángulos redondeados a dos decimales: R3 a 0,024 mm de su cruz, R2 a 0,017 mm de su cruz, R1 a 0,017 mm de su cruz, PILA a 0,026 mm de su cruz.
- Al imprimir: al 100 %, sin «ajustar a la página», y medir las dos reglas con una regla de verdad.

## Lo que hay que hacer con el robot encendido

1. Fijar la hoja con la base en su rectángulo (esquinas rojas) y comprobar las reglas de 100 mm.
2. `home all` y, con Z alta, llevar el robot a cada punto con `movej <J1> <Z> <J3>` de la tabla; comprobar que la pinza cae sobre su cruz. El cero de J1 no está calibrado en absoluto y se movió 1,15° entre homings: si la punta no cae en la cruz, manda la posición real del robot; marcar la mesa donde cae, como se hizo el 13/12.
3. Comprobar los extremos antes de nada: cogidas con J3 hasta 72,8° y pila con J3 -96,0°, J1 entre 153,6° y 197,6° (límites medidos: J1 150,6–200,7°, J3 -110,4…+76,9°). Si algún punto no llega, es el margen de 3° el que hay que revisar.
4. Colocar los pedestales en las cruces con su giro y bajar despacio sobre un cubo en cada cogida y en la pila para confirmar Z = 25 y el giro.
5. Cambiar `PICK` y `PILE` en una copia de `apilar.py`, ejecutar `--plan` y después una pasada al 60 % con una mano en el `stop`.
6. Solo si esa pasada sale bien, ensayar las palancas de una en una (primero A, después B).
7. Las marcas y los puntos actuales (A4, B5, C6, F3) no se tocan hasta que la propuesta funcione: son los de los resultados del informe.

## Dudas abiertas

- El círculo HOME se ha respetado como en el mapa original; si el homing de Z ya no baja ahí, deja de ser una restricción (ver tabla de restricciones).
- La altura del antebrazo y del eslabón 1 sobre la punta sale del CAD, no de una medida.
- El cruce de J3 por 0° con el cubo cogido lleva la punta a 385 mm del eje: la mesa tiene que estar libre hasta ahí (cabe en la hoja).
