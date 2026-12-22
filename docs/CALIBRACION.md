# Calibración

Qué hay que medir o ajustar en el robot real, en qué orden y dónde se guarda. Lo que no viene del CAD es
`TODO(HW)` (lista completa en `docs/PENDIENTES_HW.md`). Cada paso se anota en `docs/pruebas/registro_pruebas.md`.

Todos los parámetros se cambian con `set <eje|grip|geom> <clave> <valor>`, se comprueban con `get` y se
guardan en flash con `save`. Copia de seguridad en el PC: `python -m robotctl params pull`.

**Actualizado el 13/12/2026 (noche).** El robot está calibrado: los valores vigentes están en la sección 0. El resto
del documento es el procedimiento; donde cita valores por defecto del firmware (`Params.cpp`) o del simulador
(1:30, relación 2,75, 43,1° de J1), son los nominales anteriores a la medida y **no** los del robot. Versión
anterior de este archivo: `_obsoletos/docs/2026-12-13/CALIBRACION.md`. Detalle y registros: `docs/ESTADO_2026-12-13.md`.

## 0. Valores vigentes en la flash del robot (13/12/2026)

Están solo en la flash, no en los valores por defecto de `firmware/src/Params.cpp`: si se borra la flash hay que
volver a ponerlos con `set ...` y `save`.

| Parámetro | J1 (base) | J2 (Z) | J3 (codo) |
|---|---|---|---|
| `cpu` (cuentas por unidad) | 100,57 /° (teórica: 1:270 × 64/21; **sin comprobar contra un ángulo medido, por decisión del alumno**) | 1485 /mm (1:270, husillo de 8 mm; medido con metro: 1482) | 99,0 /° (1:270, poleas 20/60; medido con el folio: 99,5) |
| Cuentas entre finales | ≈ 5 847 | 382 299 | 18 937 |
| `homedir` / final de referencia | final de inicio (GPIO 23) | **`homedir` 1: final superior (GPIO 19)** desde el 13/12 | final de inicio (GPIO 18, horario) |
| `homeoff` | 146,6° | 253,9 mm | −112,4° |
| `travel` | 58,1° (146,6° → 204,7°) | 253,9 mm (257,4 mm entre finales) | 191,3° (−112,4° → +78,9°) |
| `softmin` / `softmax` | 150,6° / 200,7° (`softmargin` 4) | 12 mm / 246,6 mm | −110,4° / +76,9° |
| `maxduty` | 0,95 | 0,95 | 0,95 |
| `vmax` / `amax` | 40 °/s / 300 °/s² | 4,0 mm/s / 20 mm/s² | 49 °/s / 490 °/s² |
| `kv` / `kf` / `ka` | 0,022 / 0,02 / 0,0015 | 0,22 / 0,04 / 0 | 0,0193 / 0,06 / 0,00147 |
| `kp` / `ki` / `kd` | **0,12 / 0,01 / 0,008** (guardadas el 13/12 a las 21:59) | **0,8 / 0,1 / 0,03** (guardadas el 13/12 a las 21:59) | 0,0673 / 0,0245 / 0,00489 |
| `homeduty` / `homeslow` | 0,4 / 0,25 | 0,95 / 0,4 | 0,18 / 0,1 (por defecto) |
| `motdir` / `encdir` | −1 / −1 | −1 / −1 | 1 / 1 |

- **Pinza** (servo en GPIO 2, 5 V del MB102): `us0`/`us180` 500/2500 µs · `min`/`max` 20°/95° · `open` 92° (1522 µs) ·
  `close` 59° (1156 µs, cubo de 25 mm). A 64° las mordazas tocan el cubo; a 57° o menos el servo zumba.
- **`home all`**: termina en 180° / 125 mm / 0° (`homesafe` 180, `homesafe3` 0, `HOME_ALL_Z_REST` 125 en `config.h`).
- **Repetibilidad del homing**: J1 y J3 ≤ 0,04° en 5 Home All; Z ±0,20 mm en 6 `home j2` con el final superior
  (con el inferior eran de −2,2 a +3,1 mm). El 13/12 por la noche, tras una pasada de apilado fallida, `home j3`
  dio un desplazamiento de −5,87° (≈ un diente de la polea de 60; hipótesis sin confirmar: saltó la correa) y más
  tarde `home j1` dio +1,15° (causa sin determinar; el alumno ha decidido no investigarlo).
- **Ganancias de J1 y Z antes de las 21:59** (las de simulación, con las que se midieron el seguimiento y el trío del
  informe): J1 0,0612 / 0,0419 / 0,00379 · Z 0,371 / 0,919 / 0,0146.
- **Cómo se midió**: Z con metro entre marcas (258 mm); J3 con la esquina de un folio (90°); J1 alineando el
  eslabón 1 con el eje largo de la base (180°). Velocidad frente a PWM en lazo abierto → `kv`, `kf` → `vmax`, `amax` →
  PID con escalones (`scripts/consola/ensayos.py`, `j1_ajuste.py`, `z_velocidades.py`).

## 1. Orden

| # | Qué | Prueba | Parámetros que salen |
|---|---|---|---|
| 1 | Placa, USB, Bluetooth, motivo de reset | t00 | — |
| 2 | Cada motor y canal del driver (eje libre) | t01 | — |
| 3 | Encoders (a mano) | t02 | — |
| 4 | Finales de carrera y su polaridad | t03 | `LIMIT_ACTIVE_LOW` en `config.h` (recompilar) |
| 5 | Sentido motor ↔ encoder | t04 | `motdir`, `encdir` |
| 6 | Pinza | t05 | `gripcal <us0> <us180>`, `gripcfg <min> <max>`, `set grip open/close` |
| 7 | PWM mínimo de arranque | t01 / `pwm` | `minduty` |
| 8 | Calibración MIN↔MAX de cada eje | t07 / `cal` | `cpu`, `encdir`, `travel`, `softmin`, `softmax` |
| 9 | Homing y repetibilidad del cero | t06 | `homeoff`, `homeduty`, `homeslow` |
| 10 | PID (escalón) | t08 / `robotctl tune` | `kp ki kd` (+ `ff` en J2 si el husillo no es autoblocante) |
| 11 | Postura segura de `home all` | — | `set geom homesafe`, `homesafe3` |
| 12 | Cinemática real frente a la regla | t10 | (comprobación de `L1`, `L3`, `z0`) |
| 13 | Trayectorias y error de seguimiento | t11 | `vmax`, `amax`, `speed` |
| 14 | Puntos de la tarea | GUI / `p save` | `points.csv` |

## 2. Calibración MIN↔MAX (`cal <eje> <recorrido>`)

El eje va despacio hasta el final MIN, después hasta el MAX, y calcula:

- `cpu = |cuentas_MAX − cuentas_MIN| / recorrido` (cuentas por grado o por mm), lo que incluye la reducción
  real del JGB37-520 (no se fía del catálogo) y la transmisión;
- el signo del encoder;
- el cero en el borde del final MIN (`homeoff`) y los límites blandos dentro del recorrido.

El **recorrido entre los bordes de los finales** hay que conocerlo:

| Eje | Recorrido | Procedencia |
|---|---|---|
| J1 | **58,1° medidos** (146,6° → 204,7°, con los finales abiertos al máximo y el accionador v3). El CAD daba 43,1° (153,6° → 196,7°) con los finales centrados (§5) | 5 847 cuentas entre finales con la escala teórica; cero por alineación (13/12) |
| J2 | **257,4 mm medidos** (258 mm con metro entre marcas). El CAD daba ≤ 246,6 mm, que sigue siendo el `softmax` y el máximo que admite el firmware (`GEOM_Z_TRAVEL`) | metro (13/12) |
| J3 | **191,3° medidos** (−112,4° → +78,9°). El valor de EJEMPLO de `Params.cpp` era 236° (`homeoff` −117,5° → +118,5°) y el CAD daba 241° | prueba del folio (13/12). El rango geométrico del CAD [−116,99°; +117,01°] (`geometry.h`) no es el del robot: el final de fin salta en +78,9°; la diferencia con el CAD está sin explicar (`docs/PROPUESTAS_FIRMWARE.md` P1) |

Comprobación: tras `cal`, mover a dos posiciones conocidas (`move j1 160`, `move j1 190`) y medir el ángulo real.

**Relación nominal frente a `cal`.** `cal` mide las cuentas entre los dos finales y las divide por el recorrido
medido, así que la relación efectiva (encoder × reductora × transmisión) sale de la medida y **la nominal deja de
importar**. Solo se usa antes de calibrar y en el simulador. Los nominales del simulador siguen como estaban
(las etiquetas PENDING son las del simulador); al lado, lo medido en el robot el 13/12:
- Relación de J3: 2,75 provisional (pestañas 44/16); 3,00 esperada (GT2 20/60). PENDING:t07
  **Medido: 3,00** (99,0 cuentas/°).
- Reducción del JGB37-520: 1:30 de EJEMPLO. PENDING:t07 **Medido: 1:270** en los tres motores.
- Encoder: 44 cuentas ×4 por vuelta de motor (11 PPR típicos). PENDING:t07 **Coincide con lo medido** (44 × 270 / 8 = 1485).
- Husillo de J2: 8 mm/vuelta en el código. **Confirmado: 8 mm/vuelta** (1482 cuentas/mm medidas; no es TR8x2).

En el robot no se usó `cal` para fijar las escalas: se guardaron las teóricas (1:270) tras comprobarlas con el metro
(Z) y el folio (J3). `cal j2` necesita el tiempo límite de 180 s del firmware del 13/12.

## 3. PID

1. Planta: `python -m analysis.fit_plant datos/raw/<ensayo>.csv --axis j1 --write` ajusta `pc/config/plant.yaml`
   con un escalón en lazo abierto real (t01/t08).
2. Ganancias: `python -m analysis.identify_pid` (SIMC, Ziegler-Nichols y optimizado ITAE sobre la planta).
3. En el robot: `robotctl tune --axis j1 --amp 10 --pid "kp ki kd"` registra el escalón y da las métricas;
   ajustar a mano si hace falta y `save`.

**Lo que funcionó en el robot (13/12)** no fue ese orden, sino: (1) velocidad frente a PWM en lazo abierto; (2) `kv` y
`kf` de esa recta, y `ka`, como anticipación; (3) PID mirando el error de seguimiento y el escalón. Las ganancias
vigentes están en la sección 0. El estudio de simulación (planta ESTIMADA con reductora 1:30) no se ha repetido con
la planta medida.

Ganancias por defecto del firmware (`Params.cpp`, optimizadas sobre la planta ESTIMADA; **no son las del robot**):
J1 0,0612 / 0,0419 / 0,00379 · J2 0,371 / 0,919 / 0,0146 · J3 0,0378 / 0,0486 / 0,00116.
La comparación vigente (filas `itae` y `firmware`) está en `informe/tablas/pid_comparacion.csv`, generada por
`identify_pid.py`; las diferencias con el firmware son una propuesta (`docs/PROPUESTAS_FIRMWARE.md` P7). PENDING:t08

## 4. Pinza

1. `gripus` con pulsos crecientes hasta los topes mecánicos → `gripcal <us0> <us180>` (0° y 180°).
2. Ángulos de los topes → `gripcfg <min> <max>` (el firmware nunca los supera).
3. Ángulo abierto y cerrado sobre el cubo → `set grip open <deg>`, `set grip close <deg>`.

Hecho el 13/12 con un cubo de 25 mm (`datos/raw/2026-12-13_pruebas/pinza.log`): valores en la sección 0.

## 5. J1 con la tapa de la base (`cad/Tapa_Base`)

Los finales de J1 van en la tapa, con ajuste de ±15° (`docs/cad/tapa_base_diseno.md`). J1 trabaja **solo en la
ventana entre los dos finales** (D17). **En el robot (13/12), con los finales abiertos al máximo y el accionador v3,
la ventana medida es 146,6° → 204,7° (58,1°)** y los valores guardados son los de la sección 0. Lo que sigue son
los valores de diseño del CAD, con el ajuste centrado:

| Final | Conmuta en θ1 ≈ | Rango con el ajuste |
|---|---|---|
| J1 inicio (MIN, GPIO23, home) | 153,6° llegando desde arriba | 138,6–168,6° |
| J1 fin (MAX, GPIO22) | 196,7° llegando desde abajo | 181,7–211,7° |

**Valores por defecto del firmware** (salen de `GEOM_J1_SW_*` en `include/geometry.h`; en la flash del robot hay
otros: `homeoff` 146,6°, `travel` 58,1°, límites 150,6° / 200,7°, postura de `home all` 180° / 0°):

| Parámetro | Valor | Orden para cambiarlo |
|---|---|---|
| `homeoff` | 153,6° (borde de suelta del final de inicio) | `set j1 homeoff <θ1>` |
| `travel` | 43,1° | lo mide `cal j1 43.1` |
| `softmin` / `softmax` | 157,6° / 192,7° (4° dentro de cada final) | `set j1 softmin` / `softmax` |
| postura segura de `home all` | θ1 = 175°, θ3 = −30° (TCP en (−351, 124) mm) | `set geom homesafe` / `homesafe3` |

θ1 sigue la convención del CAD y de la cinemática: medido desde +X de la base, positivo antihorario visto desde
arriba (+Z). La ventana está con el brazo hacia −X, el lado opuesto a la caja de la base.

Tras montar la tapa:

1. **Sentido (t04):** con `move j1` en positivo, el brazo gira **antihorario** visto desde arriba y se acerca al
   final «J1 fin» (GPIO 22). Si no, corrige `motdir`/`encdir` antes de hacer el homing.
2. **Homing (t06):** el homing va en negativo hacia «J1 inicio». Mide θ1 en el borde de suelta con un
   transportador respecto a +X. Si difiere de 153,6°, aplica `set j1 homeoff <θ1>`.
3. **Recorrido:** ejecuta `cal j1 <ángulo entre conmutaciones>` (≈ 43,1° si los finales están centrados).
4. **Límites:** `cal` pone `softmin` y `softmax` a `softmargin` de cada final, y su valor por defecto es 2°. Para
   mantener los 4° de D17, aplica `set j1 softmargin 4` antes de `cal`. Después aplica `save`. Cómo se mueven los
   finales: `docs/cad/tapa_base/ajuste_finales_J1.gif`.
   *Por qué difieren:* los límites iniciales de J1 salen de `GEOM_J1_SW_MARGIN` (4°, `geometry.h`), pero `cal`
   usa `softmargin`, un parámetro común a los tres ejes que vale 2° en `Params.cpp`. No se cambia el código: la
   propuesta de poner 4° por defecto en J1 está en `docs/PROPUESTAS_FIRMWARE.md` (P6).
5. **Puntos:** vuelve a enseñar los puntos. Los de `points.csv` son de EJEMPLO, aunque ya están dentro de la
   ventana. Los puntos reales de la tarea (13/12) están en `scripts/consola/apilar.py` y en
   `docs/ESTADO_2026-12-13.md`.

Ver `docs/PENDIENTES_HW.md` §1.

## 6. Geometría

Si al medir con regla (t10) el TCP difiere más de 2 mm de la FK, revisar el CAD y volver a extraer
(`scripts/extract_cad.ps1`). Los valores de `geometry.h` se cambian solo así, para mantener la coherencia
CAD ↔ YAML ↔ firmware.
