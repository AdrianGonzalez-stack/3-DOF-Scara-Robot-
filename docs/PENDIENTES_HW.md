# Pendientes de hardware

Lo que no se puede sacar del CAD ni de la simulación y hay que medir o decidir con el robot real.
En el código va marcado `TODO(HW)` o `EJEMPLO`. Tacha cada punto al cerrarlo y anota el valor en
`docs/pruebas/registro_pruebas.md`.

**08/12/2026:** estado y pendientes al día en `docs/SESION_2026-12-08.md`. Resuelto respecto a lo de abajo: la alimentación baja del
ESP32 (la lógica va ahora con un convertidor MB102), «J1 fin» pulsado en reposo y los finales de J3 (GPIO 18 = inicio, 13 = fin).

## 0. Estado a 13/12/2026 (noche)

El robot está calibrado, referenciado y ha hecho la tarea de apilar (tres cubos, 119 s al 100 %). Valores vigentes:
`docs/CALIBRACION.md` §0. Historia del día y registros: `docs/ESTADO_2026-12-13.md`. Versión anterior de este archivo:
`_obsoletos/docs/2026-12-13/PENDIENTES_HW.md`. En las secciones 1 a 4 se han cerrado los puntos resueltos; los valores
de EJEMPLO que aún citan son los de `Params.cpp` y del simulador, no los del robot.

**Sigue abierto en el robot:**

- [ ] **Final inferior de Z:** no repite (de −2,2 a +3,1 mm en 5 Home All). Sin investigar; el homing de Z usa el
  final superior (`homedir` 1, `homeoff` 253,9) y ahí repite ±0,20 mm.
- [ ] **Cero de J3:** tras una pasada de apilado fallida (un cubo se quedó pegado a la pinza), `home j3` dio un
  desplazamiento de −5,87°, más o menos un diente de la polea de 60. Hipótesis sin confirmar: saltó la correa.
- [ ] **Pinza:** según el alumno, los fallos del apilado fueron «por problemas de la pinza» (un cubo pegado).
- [ ] **Parada de emergencia física:** no hay; los 12 V se cortan a mano.
- [ ] **Valores solo en la flash:** los parámetros del robot no están en `Params.cpp`. Si se borra la flash hay que
  volver a escribirlos (`docs/CALIBRACION.md` §0).
- [ ] **`GEOM_Z_TRAVEL` = 246,6 mm:** el firmware no admite destinos de Z por encima; el final superior real está en
  253,9 mm.
- [ ] **Arreglos del firmware del 13/12** (`OUT_OF_RANGE` por una décima, `no_switch`, `home j2` pisando el final
  superior): cargados, pero solo probados en el simulador. El primero, al menos, está sin aplicar en `firmware_final/`.
- [ ] **Sin explicar:** ráfagas ocasionales de basura por el puerto serie; diferencia de unos 50° entre el recorrido
  de J3 del CAD (241°) y el medido (191,3°); por qué el recorrido de Z es 11 mm mayor que en el CAD.
- [ ] **Corriente de los motores y temperatura de los drivers:** sin ninguna medida.

**Cerrado por decisión del alumno (13/12), sin hacer:**

- **Escala de J1** (100,57 cuentas/°, teórica): no se comprueba contra un ángulo medido. Queda como limitación.
- **Desplazamiento del cero de J1 de +1,15°** (22:04): causa sin determinar; no se investiga más.
- **Bluetooth:** está en el firmware, pero no se usa en el robot final ni se prueba en él.
- **Prueba de los tres ejes a la vez con las ganancias nuevas de J1 y Z:** no se repite; la medida del informe es con
  las de simulación.

## 1. Decisiones que bloquean (prioridad alta)

- [x] **Rango de J1 con la tapa de la base: decidido (D17).** J1 trabaja en la ventana entre los finales de
  la tapa (`cad/Tapa_Base`): θ1 ≈ 153,6° (inicio, home) a ≈ 196,7° (fin), con el brazo hacia −X. Valores por
  defecto: `homeoff` 153,6°, límites blandos 157,6–192,7°, postura segura de `home all` θ1 = 175°, θ3 = −30°.
  Los puntos de EJEMPLO también están dentro de la ventana. **Medido el 13/12:** con los finales abiertos al
  máximo y el accionador v3 la ventana real es 146,6° → 204,7° (58,1°); en la flash, `homeoff` 146,6°, límites
  150,6–200,7°, postura de `home all` 180° / 0°.
- [x] **Avance del husillo de Z: 8 mm/vuelta (medido el 13/12).** 382 299 cuentas en 258 mm = 1 482 cuentas/mm
  (teórico con 1:270 y 8 mm: 1 485, que es lo guardado). Z no cae con el motor libre aunque el avance sea de 8 mm.
  Lo que sigue es el planteamiento anterior:
  **Avance del husillo de Z** (`HW_SCREW_LEAD`): TR8x8 (8 mm/vuelta, reversible: Z cae sin par y hace
  falta `ff`) o TR8x2 (2 mm/vuelta, autoblocante). Cambia `cpu` de J2 ×4 y la planta.
  08/11/2026: **recorrido entre finales ≈ 383 000 cuentas** (`t12_z_ciclo`). Z no cae con el motor libre, lo que apunta a TR8x2.
  La estimación con pie de rey (≈ 1 mm por cada 1 000 cuentas) no cuadra con el CAD, así que **hay que medir el recorrido con metro**.
  Máximo con 12 V y PWM 0,95: unas 6 000 c/s (unos 65 s de final a final). Para ir más rápido haría falta más avance o menos
  reducción (el motor gasta ≈ 0,1 A: le sobra par).
- [ ] **J2 con un solo canal del TB6612** (08/11/2026: J2 pasó al canal B del driver 1 y J3 al driver 2 en
  paralelo; `docs/PINOUT.md`). 1,2 A continuos / 3,2 A de pico. Vigilar en t07/t08 que el driver no se caliente
  ni corte con Z cargado; si pasa, volver a poner J2 en el driver 2 en paralelo.
- [ ] **Holgura de Z**: el soporte de plástico de J2 se deforma con la fuerza del motor (observado el 08/11/2026).
  No se corrige por ahora; habrá error de posición en Z. Medir su tamaño en t07/t10.
- [x] **Accionador de J1: resuelto con el v3 (13/12).** Montado; los dos finales saltan en todos los recorridos
  (7 de final a final, ±3 cuentas). Lo de abajo se refiere al accionador anterior.
  **Accionador de J1 rediseñado** (08/11/2026, `docs/cad/tapa_base_diseno.md`):
  - girando J1 a mano a los dos lados de la ventana, comprobar que el faldón conmuta los finales (calculado: 153,6° / 196,8°);
  - comprobar que la palanca no se clava ni se dobla si J1 se pasa unos 5°: el centro del faldón la empuja unos 0,7 mm más que el
    diseño anterior;
  - revisar en Solid Edge la ranura de ≈ 0,5 mm del faldón a −6,2° del accionador (figura `faldon_rediseno_2026-11-08.png`).
- [x] **Impresión:** según el alumno (13/12) está todo impreso. El codo y su tapa miden 310 mm y no caben en la P1S. Hace falta una impresora de cama ≥ 320 mm o un servicio de
  impresión (`docs/impresion/plan_impresion.md`).
- [x] **Pinza: montada y calibrada el 13/12** con la carcasa v2.3 reimpresa (abierta 92°, cerrada 59° sobre el
  cubo de 25 mm). Pasos que se siguieron para el piñón v2.2 (08/11/2026, `docs/cad/pinza_v2.md` § 9):
  1. imprimir la galga y elegir la holgura del bolsillo;
  2. imprimir el piñón y los suplementos;
  3. medir D (cara inferior de la carcasa → cara del brazo) y elegir el suplemento (D − 7,63 mm);
  4. montar sin tornillo: la tapa retiene el piñón.
- [x] **Piezas por rediseñar** (08/11/2026): hechas (accionador de J1 v3 y carcasa de la pinza v2.3); J1 se calibró
  el 13/12.
- [x] **Alimentación del ESP32 baja (01/12/2026): resuelta el 08/12** con el convertidor MB102 para la lógica y el
  servo (`docs/PINOUT.md`). Diagnóstico original: Con el polímetro: patilla **5V = 3,8 V** (también sin el servo) y **3V3 = 2,4 V**
  (debería dar 3,3 V; 2,4 V roza el umbral de brownout). Síntomas: bytes basura en la consola y el SG90 no se mueve (ni el de la pinza ni
  uno suelto). Diagnóstico: (1) no encender los 12 V; (2) desconectar de la protoboard todo lo que cuelga del 3V3 y medir el 3V3 solo con el
  USB: si da 3,3 V hay sobrecarga o corto en el rail; si sigue bajo, cambiar de puerto/cable/hub con alimentación; (3) alimentar el servo con
  una fuente de 5 V aparte (GND común, +5 V solo al rojo); (4) repetir `t05_gripper` y `t03b_identificar` (el J1 fin a nivel bajo puede ser un
  síntoma). Hasta resolverlo, las pruebas con motores no son fiables.
- [x] **J3: calibrado el 13/12.** Finales desde el 08/12: **GPIO 18 = J3 inicio (límite horario, home), GPIO 13 = J3 fin**
  (el 01/12 estaban al revés). Poleas 20/60 (dato del alumno) y 99,0 cuentas/° comprobadas con el folio; recorrido
  −112,4° → +78,9°.
- [x] **J1 fin (GPIO 22) lee «pulsado» en reposo** (01/12/2026; resuelto el 08/12): con el resto en reposo, el 22 se quedó en nivel BAJO durante toda la
  escucha. Mover J1 a mano al centro de su ventana y volver a mirar con `t03b_identificar`; si sigue, revisar palanca, cable S y módulo.
- [x] **J2 sube con el codo montado solo a PWM alto** (01/12/2026): a PWM 0,35 cala a ~225 000 cuentas; con rampa hasta 0,95
  llega al final «J2 arriba». App `t13_z_tope`. Revisar `homeduty`/`minduty`/`stallduty` de J2 antes del homing.
- [ ] **Parada de emergencia física**: STBY de los TB6612 está a VCC (sin corte por software). Seta en serie con los 12 V.
- [x] **Plataforma para los cubos**: con d2 = 0 la punta de los dedos queda a z = −40,6 mm, 27,4 mm sobre el
  apoyo de la base; los cubos no se pueden coger del suelo. **Resuelto el 13/12** con los soportes impresos: la pinza
  coge el cubo con Z = 25 mm (a 20 mm chocaba con el soporte).

## 2. Medidas del robot

| Qué | Valor provisional | Cómo | Dónde se pone |
|---|---|---|---|
| ~~Polaridad de los finales~~ | **Medida (08/11/2026, J1 y J2): reposo = ALTO, pulsado = BAJO → `LIMIT_ACTIVE_LOW 1`** (puesto en `config.h`). Ojo: un cable S suelto se lee como NO pulsado | t03b / t03 | `config.h` |
| Recorrido de Z en cuentas | **382 299 cuentas y 258 mm con metro (13/12)** → `cpu` 1485, `travel` 253,9 con el homing arriba | `t12_z_ciclo` / `cal j2` | `cpu j2`, `travel j2` |
| Sentidos motor/encoder | `motdir = encdir = 1` · **J1 y J2 medidos: −1/−1** (NVS) · J3 funcionando desde el 08/12 (valor en la flash) | t04 | `set <eje> motdir/encdir` |
| ~~Sentido de J2 (positivo = Z hacia arriba)~~ | **Medido (t04, 08/11/2026): `motdir = −1`, `encdir = −1`**, guardado en NVS | t04 | `set j2 motdir/encdir` |
| PWM de arranque de J2 | No arranca con 0,25 (0,3 s); sí con 0,35 | t01/t04, después t07 | `minduty j2`; pulsos de prueba de J2 a 0,35 |
| Reducción real del JGB37-520 | 1:30 (EJEMPLO). PENDING:t07 · **medido el 13/12: 1:270** en los tres motores | `cal` (t07) | `cpu` (lo calcula `cal`) |
| Cuentas del encoder por vuelta de motor | 44 (x4, 11 PPR típicos) | `cal` / t02 | `HW_ENCODER_CPR` |
| PWM mínimo de arranque | 0,06 | t01 | `minduty` |
| PWM y velocidad del homing | 0,18 / 0,10 por defecto · **en la flash: J1 0,4 / 0,25 · J2 0,95 / 0,4** | t06 | `homeduty`, `homeslow` |
| ~~Sentido de J1 (θ1 positivo = antihorario visto desde arriba, hacia «J1 fin»)~~ | **Medido (t04, 02/11/2026): `motdir = −1`, `encdir = −1`**, guardado en NVS | t04 | `set j1 motdir/encdir` |
| θ1 en el final de inicio de J1 y recorrido hasta el de fin | **146,6° y 58,1° medidos (13/12)**; el CAD daba 153,6° y 43,1° | t06/t07 + transportador | `homeoff j1`, `cal j1`; límites a 4° de cada final |
| d2 en el final «J2 abajo» | 0 mm (unos mm sobre el tope). **No repite (±3 mm): desde el 13/12 Z se referencia en «J2 arriba», a 253,9 mm** | t06 + calibre | `homeoff j2` |
| θ3 en el final «J3 inicio» y recorrido | **−112,4° y 191,3° medidos (13/12)** · `homeoff` −117,5°, 236° (EJEMPLO, `Params.cpp`). PENDING:t07 | transportador; **deben actuar dentro del rango geométrico del CAD [−116,99°; +117,01°]** (`geometry.h`); el EJEMPLO queda fuera por los dos lados (`PROPUESTAS_FIRMWARE.md` P1) | `homeoff j3`, `travel` |
| Recorrido real de Z entre conmutaciones | **257,4 mm medidos (13/12)**; ≤ 246,6 mm en el CAD | `cal j2` | `travel j2` |
| Feedforward de gravedad de Z | 0 | t08 (si TR8x8) | `ff j2` |
| Pinza: pulsos 0°/180°, topes, abierta/cerrada | **500/2500 µs, 20–95°, 92°/59° (13/12)** | t05 | `gripcal`, `gripcfg`, `set grip` |
| Altura del cubo | 25 mm (cubos impresos; se sueltan a Z 25, 50 y 75 mm) | calibre | `demo_stack.rbt`, `stack` |
| Postura segura de `home all` | **en la flash: θ1 = 180°, θ3 = 0°, Z termina en 125 mm** · por defecto θ1 = 175°, θ3 = −30° | comprobar que no hay nada debajo del TCP (−351, 124) | `set geom homesafe/homesafe3` |
| Puntos de la tarea | **Marcados el 13/12** (J1 / Z / J3): cogidas 186,39° / 25 / 67,53° · 178,40° / 25 / 58,84° · 177,70° / 25 / 38,03°; pila 175,69° / 25 / −85,52° (`scripts/consola/apilar.py`) | GUI / `p save` | `points.csv` |
| Latencia Bluetooth | 30 ± 15 ms (EST en `plant.yaml`). **No se mide: el Bluetooth no se usa en el robot final (decisión del 13/12)** | t09 | `plant.yaml` (`bluetooth`) |
| Planta del motor (R, Ke, rozamientos, inercias) | ESTIMADA (`plant.yaml`) | escalón en lazo abierto + `analysis.fit_plant` | `pc/config/plant.yaml` |

## 3. Comprobaciones antes de mover

- [ ] Antes de `home all`, si Z está baja y J2 sin calibrar, **subir Z a mano** (zona de choque motor codo / motor J1 con θ1 entre −16° y +24° y d2 < 8,6 mm, D07; con la ventana de J1 de la tapa esa zona no se alcanza, salvo que el brazo se haya girado a mano fuera de ella).
- [ ] Antes del primer `home all` con la tapa, **girar J1 a mano dentro de la ventana** (brazo hacia −X, entre los dos finales): el homing busca «J1 inicio» girando en negativo y no sabe volver si arranca fuera.
- [ ] Holgura real entre el fondo del motor del codo y el borde de la base con Z abajo: 3,4 mm en el CAD.
- [x] **Tapa de la base montada** con los cables pasados (08/11/2026). Finales de J1 identificados (23/22). Falta comprobar en la
  ventana real que conmutan donde dice el CAD (t06/t07, después de rediseñar la pieza de J1).
- [ ] Tapa de la base: las 26 medidas de `docs/cad/tapa_base_checklist_antes_de_imprimir.md` (sobre todo la palanca del final de carrera, que no está en el CAD) e imprimir antes la probeta.
- [ ] Zona prohibida con la tapa: `keepz` ya es **37** por defecto (finales de J1 hasta z = 27 + 10 mm, D19). Comprobar en
  el robot que la pinza pasa por encima de los módulos con margen.
- [ ] **Antebrazo:** sus 6 rebajes para los tornillos de la pinza son de Ø5 y no cabe la cabeza de un M3 Allen (Ø5,5). Hay
  que abrirlos a **Ø6** (8,5 mm de profundidad) o reimprimirlos así (`docs/cad/pinza_v2.md` §6).
- [x] **Correa de J3:** la relación real es **3,00** (99,0 cuentas/° comprobadas con el folio el 13/12; poleas 20/60
  según el alumno). `j3_ratio` y `GEOM_J3_BELT_RATIO` aún valen 2,75 en el simulador y en `geometry.h`.
  Relación de J3: 2,75 provisional (pestañas 44/16); 3,00 esperada (GT2 20/60). PENDING:t07 — tras `cal j3` la
  relación nominal deja de importar (`cal` mide la efectiva entre los dos finales).
- [x] **Finales de J3:** medidos el 13/12: disparan en **−112,4°** (MIN) y **+78,9°** (MAX). El CAD esperaba
  −118° y +116,5° y no modela la palanca; la diferencia en el lado MAX está sin explicar.
- [ ] **Tensor de J3** (`docs/cad/tensor_j3.md`): medir el ancho de los rodamientos 8 × 22 (7 mm supuestos), comprobar que
  los agujeros de `Codo` y `Codo_superior` coinciden con el CAD y el acceso de la llave a los M4 × 30.
- [ ] **Tornillería que falta** (solo hay M3 × 10, M4 × 10, M4 × 15 y tuercas M3):
  - Tensor de J3: **2 × M4 × 30, 6 tuercas M4 y 4 arandelas M4** (los 4 M4 × 15 ya están).
  - Tapa → base: **4 × M6 × 20 avellanado ISO 10642 + 4 tuercas M6**.
  - Cierre del accionador de J1: **1 × M3 × 30**.

  Lo demás funciona con M3 × 10 + tuerca: la pinza (12 + 12), los finales de J1 (4, con PCB de 1,6 mm) y las pestañas de
  las mitades de la tapa (2).

## 4. Hallazgos de la simulación que conviene confirmar

- Mapa de colisiones (`informe/tablas/mapa_colisiones.md`): con d2 = 0, 607 de 625 configuraciones quedan a
  menos de 5 mm de la base; d2 mínimo seguro en el peor caso = 20 mm (`softmin j2` actual = 12 mm, válido
  fuera de la zona de choque). Valorar subir `softmin j2` si el brazo trabaja sobre la base.
- Tarea de apilado con los puntos de EJEMPLO de D19 (`informe/tablas/montecarlo_tarea.md`): 40/40, holgura mínima con el
  CAD de 1,5 mm y ciclo de 202,4 ± 0,7 s. **En el robot (13/12), con los puntos reales: 119 s al 100 % y 169 s al
  60 %**; la simulación no se ha repetido con esos puntos.
- **Zona de cubos** (pinza v2 a 94,85° del antebrazo, `docs/cad/pinza_v2.md` §3): un cubo a escuadra con la mesa se coge
  sin girarlo en dos franjas simétricas:
  - c1–c3, con codo +: x ≈ −206…−215, y −122…−205;
  - la pila, con codo −: alrededor de (−184; 202).

  En el resto de la ventana hay que girar el cubo `wrap90(q1 + q3 + 94,85°)`. La plataforma de los cubos va fuera de la
  caja de la base.
- Con la ventana, sobre la huella de la base solo se llega por una franja estrecha en y ≈ ±176 mm (θ3 ≈ ±110°).
