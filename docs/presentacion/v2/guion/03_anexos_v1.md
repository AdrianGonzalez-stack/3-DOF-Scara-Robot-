# Guion de los anexos de la presentación (v2, 14/12/2026)

Diapositivas de respaldo, fuera de la charla. Se abren desde una diapositiva índice interactiva para contestar
preguntas. Texto en pantalla en inglés; notas del orador en español. Rutas relativas a la raíz del proyecto.

Convenciones de este guion:

- Cada número lleva su fuente en la línea «Fuentes» del anexo; todos se han leído en el archivo citado (no en `HECHOS.md`).
- «CAD» = render o dibujo del modelo, no foto. «Simulation» = estudio anterior con la planta 1:30, no el robot.
- Las gráficas de `docs\imagenes_2026-12-13\graficas\en\` están en inglés pero en formato de informe (6,9 in); las de
  `es\` son 16:9 pero en español. Se citan las de `en\`; la versión 16:9 en inglés está en «Figuras por generar».
- No se usa ninguna foto con GPS (`a_robot_completo_1.jpg`, `a_robot_completo_2.jpg`, `h_final_carrera_z_3.jpg`) ni
  con personas u objetos domésticos (`b_tapa_base_finales_carrera_1.jpg`, `d_codo_abierto_3.png`,
  `b_accionador_j1_antiguo_3.jpg` sin recortar), ni el recorte dudoso `i_modulo_mb102_1.png`.
- No se usa `informe\report_v2\fig\diagram_electronics.png`: es el diagrama antiguo (finales de J3 como 13/18 y
  «5 V (source under revision)»). El vigente es `diagram_wiring.png`.

---

## Índice propuesto (diapositiva índice interactiva)

16 anexos en 5 familias. Tres ocupan dos diapositivas (A1, A7, A15); siete tienen una segunda diapositiva opcional, marcada «b» (A2, A5, A8, A9, A12, A13, A14); el resto, una. Cada diapositiva lleva un solo elemento principal: una tabla, o una figura con tres viñetas, o un esquema.

En la diapositiva índice solo van el id y el título en inglés, agrupados por familia. Las columnas «Pregunta que responde» y «Por qué hace falta» son para el orador y para quien construya la presentación; no van en pantalla.

### Family 1 — Design and cost
| Id | Title (EN) | Pregunta que responde | Por qué hace falta (una línea) |
|---|---|---|---|
| A1 | Full bill of materials | «¿Qué habéis comprado exactamente y qué no está en el presupuesto?» | El presupuesto es requisito del enunciado; la charla solo da el total y los grupos. |
| A2 | Transmissions: speed and resolution, calculated and measured | «¿De dónde salen las cuentas por grado y por qué Z es tan lento?» | Es el cálculo que justifica la selección y el punto débil (velocidad). |
| A3 | Design iterations: what failed and what we changed | «¿Qué no funcionó a la primera?» | El diseño propio es el protagonista; aquí están las cotas de cada fallo. |
| A4 | 3D printing plan | «¿Cuánto se tarda en imprimir y con qué ajustes?» | Pregunta típica sobre fabricación; dato fuera de la charla. |

### Family 2 — Electronics and firmware
| Id | Title (EN) | Pregunta que responde | Por qué hace falta |
|---|---|---|---|
| A5 | Power architecture and pin map | «¿Cómo está cableado y por qué hay una fuente aparte para la lógica?» | Respaldo del bloque eléctrico; pines y avería de alimentación. |
| A6 | Firmware structure and safety checks | «¿Qué código es vuestro y qué pasa si algo falla?» | El PID propio es requisito; hay que poder enseñar dónde vive y qué protege. |

### Family 3 — Calibration and homing
| Id | Title (EN) | Pregunta que responde | Por qué hace falta |
|---|---|---|---|
| A7 | Stored parameters and where each one comes from | «¿De dónde sale cada número guardado en el robot?» | Trazabilidad de escalas, límites, ganancias y anticipación. |
| A8 | Homing sequence and repeatability | «¿Cuánto repite el cero y por qué Z se referencia arriba?» | El homing es requisito; el cambio de final de Z necesita su prueba. |

### Family 4 — Control
| Id | Title (EN) | Pregunta que responde | Por qué hace falta |
|---|---|---|---|
| A9 | PID study in simulation against the robot | «¿Hicisteis un estudio teórico? ¿Sirvió?» | Explica de dónde salieron las ganancias iniciales y por qué no valieron. |
| A10 | PID gains before and after: step tests | «¿Qué ganancias había y cuáles hay ahora?» | Pregunta directa sobre el ajuste del PID, con números por eje. |
| A11 | Feedforward, term by term | «¿Qué aporta cada término de la anticipación?» | Es la lección principal del ajuste; la charla solo da el resultado. |
| A12 | Speed limits and three joints at once | «¿Por qué 40 °/s, 4 mm/s y 49 °/s? ¿Y con los tres ejes a la vez?» | Justifica los límites del perfil y la saturación de J3. |

### Family 5 — Task and project record
| Id | Title (EN) | Pregunta que responde | Por qué hace falta |
|---|---|---|---|
| A13 | Stacking time, phase by phase | «¿En qué se van los 119 s?» | Demuestra con datos que Z limita la tarea. |
| A14 | Kinematics, singularity and task points | «¿Cómo pasa de x, y a ángulos y de dónde salen los puntos?» | Respaldo matemático; los resultados de `movel` los cuenta el bloque de extras. |
| A15 | Project timeline and the commissioning day | «¿Cuándo se hizo cada cosa?» | Sitúa las medidas (casi todas del 13/12) y las averías. |
| A16 | Limitations and open issues | «¿Qué no está comprobado o resuelto?» | Mejor enseñarlo ordenado que improvisarlo; incluye lo que haríamos después. |

---

## A1 — Full bill of materials (dos diapositivas)

**Título en pantalla:** Full bill of materials — 162.47 € for 12 lines, 22 parts

**Diapositiva A1a (tabla, 6 filas): actuators, electronics, Z drive**

| Part | Qty | Unit [€] | Total [€] |
|---|---|---|---|
| JGB37-520 DC gearmotor, 12 V, 37 rpm, Hall encoder | 3 | 11.45 | 34.35 |
| Micro servo, SG90 type (pack of 2, one used) | 1 | 5.90 | 5.90 |
| ESP32-WROOM-32 development board | 1 | 9.99 | 9.99 |
| TB6612FNG dual motor driver | 2 | 5.04 | 10.08 |
| T8 lead screw with nut | 1 | 18.43 | 18.43 |
| Hollow linear shaft, 12 mm, 400 mm | 2 | 14.99 | 29.98 |

**Diapositiva A1b (tabla, 7 filas): bearings, coupling, total**

| Part | Qty | Unit [€] | Total [€] |
|---|---|---|---|
| LMF12UU flanged linear bearing | 4 | 5.29 | 21.16 |
| Flexible jaw coupling, 6 to 8 mm | 1 | 7.41 | 7.41 |
| AXK80105 needle thrust bearing (J1) | 2 | 8.59 | 17.18 |
| AXK2542 needle thrust bearing | 2 | 2.09 | 4.18 |
| 608ZZ ball bearing | 2 | 0.75 | 1.50 |
| Smooth shaft, 8 mm × 150 mm (J3) | 1 | 2.31 | 2.31 |
| **Total** | **22** | | **162.47** |

Pie de A1b (texto pequeño en pantalla):
- By group: actuators 40.25 € · control electronics 20.07 € · Z axis (guides, screw, coupling) 76.98 € · bearings and J3 shaft 25.17 €.
- Not in the priced sheet (listed in the design BOM without price): 6 limit-switch modules, 12 V supply, breadboard and wires, USB cable, GT2 pulleys and 300 mm belt for J3, PETG filament (2.02 kg), screws and nuts (21 lines), MB102 module.

**Elemento visual:** solo tablas. Opcional: gráfico de barras por grupo (ver «Figuras por generar», G1).

**Pie con la fuente:** Source: the team's bill of materials (`docs/BOM/BOM.xlsx`), as reproduced in Annex A of the report.

**Notas del orador (ES):** El total, 162,47 euros, está dentro de la ventana de 150 a 180. Casi la mitad es el eje Z: guías, husillo, rodamientos lineales y acoplamiento suman 76,98. Finales de carrera, fuente, correa, filamento y módulo MB102 están en la lista de diseño, pero la hoja no les pone precio y no consta si los puso el laboratorio. El servo es un paquete de dos; usamos uno.

**Fuentes:** `informe\report_v2\generated\tab_bom_full.tex` (12 líneas, precios y total), `tab_bom_summary.tex` (grupos),
`tab_bom_absent.tex` (elementos sin precio), `values.tex` (162,47; 12; 22; la hoja dice 23). Sumas comprobadas a mano:
108,73 (A1a) + 53,74 (A1b) = 162,47. `MISSING.md` §4 (fila AXK80105 con la descripción copiada de la AXK2542; paquete de 2 servos).

---

## A2 — Transmissions: speed and resolution, calculated and measured

**Título en pantalla:** Transmissions: what the numbers predict and what the robot does

**Diapositiva A2a (tabla, 3 filas; la fórmula va como subtítulo):**

Counts per unit = 44 counts per motor turn × 270 (gearbox) ÷ travel per output turn = 11 880 ÷ travel per turn

| Joint | Transmission | Counts per unit | Speed at 37 rpm (no load) | Measured at duty 0.95 | Resolution at the tool |
|---|---|---|---|---|---|
| J1 base | printed ring gear 64/21 | 100.57 per degree | 73 °/s | 48–49 °/s | 0.07 mm at 385 mm |
| J2 column (Z) | lead screw, 8 mm per turn | 1485 per mm | 4.9 mm/s | 4.1 up, 4.5 down mm/s | 0.7 µm |
| J3 elbow | GT2 belt 20/60 | 99.0 per degree | 74 °/s | 57–60 °/s | 0.03 mm at 185 mm |

**Diapositiva A2b (opcional; figura + 3 viñetas):**

Figura: `informe\report_v2\fig\speed_pwm.png` (velocidad en régimen frente a PWM, los tres ejes, medida en el robot).

- Scale checks on the robot: Z with a tape measure, 382 299 counts in 258 mm = 1482 counts/mm (0.2 % from 1485); J3 with the corner of a sheet of paper, 99.5 counts/degree; J1 is the theoretical value, not checked against a measured angle.
- Resolution is not the limit; speed is. At 4 mm/s the 235 mm working stroke of Z takes 59 s, and each millimetre costs 0.25 s.
- Force is not the limit either: ideal (lossless) thrust at the listed 21 kg·cm is about 1.6 kN.

**Elemento visual:** A2a: solo tabla. A2b: `informe\report_v2\fig\speed_pwm.png`.

**Pie con la fuente:** Source: measured on the robot, 13/12 (J3 speed: 08/12); report, Table 1 and Figure 8.

**Notas del orador (ES):** Las cuentas por unidad salen de 44 cuentas por vuelta de motor, la reductora 1:270 y la transmisión de cada eje. Lo comprobamos con metro en Z y con un folio en J3; la de J1 es teórica y lo decimos. La resolución sobra; lo que falta es velocidad en Z, porque el husillo de 8 milímetros con 37 revoluciones por minuto da menos de 5 milímetros por segundo.

**Fuentes:** `informe\report_v2\sections\01_selection.tex` (Tabla `tab:calc`, 235 mm/59 s, 0,25 s por mm en `07_task.tex`, 1,6 kN),
`sections\03_sensors.tex` (382 299 cuentas, 258 mm, 1482, 99,5), `fig\figure_data.json` (`z_speed`: 4,07 y 4,46 mm/s a 0,95;
`j1_speed`: 47,6–49,2 °/s; `j3_speed`: 60,2 y 56,7 °/s). Comprobaciones propias: 11 880 × 64/21/360 = 100,57; 11 880/8 = 1485;
11 880 × 3/360 = 99,0; 37 rpm × 21/64 = 72,8 °/s; 37 × 8/60 = 4,93 mm/s; 2π × 2,06 N·m / 0,008 m ≈ 1,6 kN.

---

## A3 — Design iterations: what failed and what we changed

**Título en pantalla:** Design iterations: where the CAD was missing something real

**Contenido en pantalla (tabla, 7 filas):**

| Part | Problem found on the robot | Change |
|---|---|---|
| Base lid (new part) | J1 had nowhere to mount its two limit switches | Lid in two halves with two switch seats, adjustable by ±15° |
| J1 switch actuator v2 → v3 | Arm passed 10.4 mm above the switch board, less than a plugged connector; skirt rubbed the board corner | Arm goes round the boards on an arc; 20° entry ramps. Both switches trip on every pass |
| Gripper v1 → v2 | Three stops met at once, fingers never closed; about 3.7 N per jaw | New rack and pinion (module 1.5, 18 teeth), 36 mm opening, about 6.5 N per jaw |
| Pinion v2 → v2.2 | 42 mm hub could not pass the 31.2 mm mouth of the housing | Disc with two ears, 0.6 mm clearance; stock servo horn pressed into a pocket |
| Gripper housing v2.1 → v2.3 | Pinion rubbed in its chamber once fixed to the servo; the SG90 could not turn it | Single cylindrical chamber: wall clearance 0.6 → 1.6 mm, mouth 0.6 → 1.5 mm |
| J3 belt tensioner | 300 mm belt on a 291 mm path; a first tensioner limited J3 to −102° | S-shaped tensioner with two 608 bearings on existing holes |
| Base shims | Z motor under the base touched the table (2.5 mm nominal) | Four corner shims lift the base 5 mm (7.5 mm nominal) |

Línea al pie de la tabla: Three CAD predictions did not survive: J3 travel 241° (measured 191.3°), Z stroke 246.6 mm (measured 258 mm), servo angle on a 25 mm cube 72° (measured 59°).

**Elemento visual (CAD, rotulado «CAD»):** la diapositiva es la tabla; las imágenes van en una segunda vista que se abre desde la fila correspondiente (o se omiten si no hay sitio):
- `docs\imagenes_2026-12-13\cad\05_actuator_v3_plan_EN.png` (planta del accionador v3 sobre el v2, rótulos en inglés);
- `docs\imagenes_2026-12-13\cad\05_gripper_housing_v23_sections_EN.png` (carcasa v2.1 frente a v2.3).
Reserva: `docs\imagenes_2026-12-13\cad\02c_elbow_belt_tensioner_top.png` (tensor) y `docs\imagenes_2026-12-13\cad\02d_base_shim_corner.png` (calzo).
No usar `informe\report_v2\fig\cad_actuator_problem.png`, `informe\report_v2\fig\cad_actuator_v3.png` ni `informe\report_v2\fig\cad_gripper_v23.png`: tienen los rótulos en español.

**Pie con la fuente:** Source: report, Table 4 (CAD iterations). Images: CAD, not photographs.

**Notas del orador (ES):** Ninguna pieza falló por resistencia: fallaron donde el CAD no tenía algo real, como un conector, la palanca de un final de carrera o la tolerancia de un ajuste impreso. Si preguntan por una en concreto, las cotas están en la fila. La diferencia de unos 50 grados en el recorrido de J3 entre el CAD y lo medido sigue sin explicar; por eso los límites guardados son los medidos.

**Fuentes:** `informe\report_v2\sections\02_cad.tex` (Tabla `tab:iterations` completa y párrafo «Where the CAD was wrong»),
`docs\imagenes_2026-12-13\cad\INDICE.md` (qué muestra cada imagen y que son CAD). El motivo del rediseño v1 → v2 del
accionador no consta (`MISSING.md` §3): la fila solo cuenta v2 → v3.

---

## A4 — 3D printing plan

**Título en pantalla:** 3D printing plan: 12 plates, 69 h, 2.0 kg of PETG

**Contenido en pantalla (tabla, 4 filas; las tres frases de abajo van como pie de la tabla, en letra pequeña):**

| Profile | Used for | Walls | Infill | Plates | Time | PETG |
|---|---|---|---|---|---|---|
| A, large structural | base, elbow block and covers, forearm, top plate | 3 | 10 % | 6 | 46.9 h | 1418 g |
| B, bearing seats and brackets | fixed plates, base lid, gripper housing, J1 actuator | 4 | 25 % | 4 | 12.9 h | 365 g |
| C, gears | J1 ring gear (64) and pinion (21), gripper pinion and racks | 6 | 60 % | 1 | 6.0 h | 146 g |
| D, small precise parts | tensioner supports, jaws, gripper cover | 4 | 40 % | 1 | 3.1 h | 86 g |

Pie de la tabla (letra pequeña):
- All parts in PETG, 0.20 mm layers, 0.4 mm nozzle. Longest plates: base 15.0 h (550 g), elbow block 11.1 h, forearm 10.5 h.
- The elbow block and its cover are 310 mm long: they do not fit a 256 mm bed and were sliced for a larger printer.
- These are the figures of the slicing plan, not a record of the actual prints.

**Elemento visual:** `docs\impresion\img\perfil_A_P1S_m1_plato1.png` (vista previa del laminador, plato de la base; rotular «slicer preview»). Mejor: mosaico de los 12 platos (ver «Figuras por generar», G2).

**Pie con la fuente:** Source: slicing plan of the project (`docs/impresion/plan_impresion.md`); report, Section 2.

**Notas del orador (ES):** Hay cuatro perfiles según la función: pocas paredes y poco relleno en las piezas grandes, más paredes donde se aprietan rodamientos y tuercas, y seis paredes en los engranajes para que los dientes salgan macizos. Las 69 horas y los 2 kilos son del plan de laminado; no tenemos apuntado el tiempo real de impresión. El codo mide 310 milímetros y necesitó una impresora de cama mayor.

**Fuentes:** `docs\impresion\plan_impresion.md` (perfiles, platos P01–P12, tiempos y gramos), `informe\report_v2\sections\02_cad.tex`
(párrafo «Printing»: 12 platos, 69 h, 2,0 kg, 310 mm, cama de 256 mm). Sumas propias por perfil: A = P02+P08+P09+P10+P11+P12 =
15,0+1,9+11,1+4,8+3,6+10,5 = 46,9 h y 550+62+282+148+133+243 = 1418 g; B = P03+P05+P06+P07 = 3,9+5,3+1,8+1,9 = 12,9 h y
99+140+63+63 = 365 g; total 68,9 h y 2015 g. `MISSING.md` §3: datos reales de impresión sin confirmar.

---

## A5 — Power architecture and pin map

**Título en pantalla:** Power architecture and pin map

**Diapositiva A5a (esquema + 3 viñetas):**

Esquema: `informe\report_v2\fig\diagram_wiring.png` (12 V directo a los drivers; MB102 con regleta de 3,3 V para lógica, encoders y finales, y de 5 V solo para el servo; ESP32 por USB con masa común).

- Why a separate logic supply: with the sensors connected, the board's 5 V pin measured 3.8 V and its 3V3 pin 2.4 V; the servo did not move and the USB link dropped.
- Motor PWM 20 kHz, 10 bits. Switches read HIGH at rest and LOW when pressed. No useful pins are left free.
- STBY of both drivers is tied to VCC: software can release the motors, not cut their power.

**Diapositiva A5b (opcional; tabla, 4 filas): pin map**

| Joint | PWM | IN1 / IN2 | Encoder A / B | Switch min / max | Driver |
|---|---|---|---|---|---|
| J1 base | 32 | 25 / 33 | 36 / 39 | 23 / 22 | no. 1, channel A |
| J2 column (Z) | 14 | 26 / 27 | 4 / 15 | 21 (bottom) / 19 (top, home) | no. 1, channel B |
| J3 elbow | 16 | 5 / 17 | 34 / 35 | 18 (home) / 13 | no. 2, channels A+B in parallel |
| Gripper servo | 2 | | | | 50 Hz, 5 V from the MB102 |

**Elemento visual:** `informe\report_v2\fig\diagram_wiring.png`.

**Pie con la fuente:** Source: `docs/PINOUT.md` and `firmware/include/config.h` (kept consistent by an automated test); report, Annex E.

**Notas del orador (ES):** Los 12 voltios van directos de la fuente a los dos drivers, nunca por la placa de pruebas. La lógica tiene su propia fuente desde el 8 de diciembre porque el ESP32 no daba tensión suficiente: medimos 3,8 y 2,4 voltios. J3 usa los dos canales de su driver en paralelo. Los finales de J3 aparecieron cruzados dos veces y se corrigieron en la configuración, no moviendo cables.

**Fuentes:** `informe\report_v2\annexes\e_wiring.tex` (tabla de pines, 3,8 V y 2,4 V, 20 kHz y 10 bits, STBY, finales de J3 cruzados
el 01/12 y el 08/12), `docs\PINOUT.md` (tabla de ejes, «no quedan pines libres útiles», Z referencia en GPIO 19), `sections\01_selection.tex`
(el servo no funcionaba desde el pin de 5 V y caía el USB). Imagen comprobada abriéndola: es la del MB102, con 18/13.

---

## A6 — Firmware structure and safety checks

**Título en pantalla:** Firmware: two tasks, one text protocol, and what stops the robot

**Contenido en pantalla (un esquema: dos columnas y una franja inferior):**

Columna izquierda, «Control task — 200 Hz, core 1»:
1. Trajectory planner: next reference (position, speed, acceleration) for each joint
2. Per joint: read encoder and switches → PID + feedforward → protections → PWM

Columna derecha, «Background task»:
1. Text commands from the PC (`home all`, `move j3 45`, `grip close`) → reply `ok …` / `err …`
2. Housekeeping: `home all` sequence, jog dead-man, stored programs, events and telemetry

Franja inferior, «What stops the robot» (lista corta):
- Motors disabled at power-up · software limits per joint · keep-out zone over the base (below 37 mm)
- Stall: duty applied and no encoder motion for 0.4 s · following error · a pressed switch blocks motion towards it
- Jog needs a heartbeat every 300 ms · open-loop commands expire · watchdog on the control task · duty never above 0.95
- Not covered: no hardware emergency stop; the 12 V supply is cut by hand

Línea de cierre: The same C++ runs on the ESP32, in the unit tests and in the PC simulator. Automated tests: 54 (firmware) and 314 (PC tools).

**Elemento visual:** esquema nuevo de dos tareas (ver «Figuras por generar», G3). Mientras no exista: `informe\report_v2\fig\diagram_loop.png` (lazo de un eje con el supervisor de seguridad; **no dibuja la anticipación**, hay que decirlo o usar G4).

**Pie con la fuente:** Source: firmware structure (`docs/GUIA_CODIGO.md`, `firmware/include/config.h`); report, Sections 4 and 6.

**Notas del orador (ES):** Lo descargado solo da acceso al hardware: el núcleo de Arduino y una librería para contar los encoders. Todo lo que decide es nuestro: PID, anticipación, homing, protecciones, trayectorias y cinemática. Hay dos tareas: la de control, periódica a 200 hercios, y la de fondo, que atiende las órdenes de texto. Si preguntan por la parada de emergencia: por software se sueltan los motores; cortar los 12 voltios es manual.

**Fuentes:** `docs\GUIA_CODIGO.md` §2–§4 (dos tareas, jerarquía de llamadas, qué es descargado), `firmware\include\config.h`
(`CONTROL_HZ` 200, `CONTROL_TASK_CORE` 1, `DEADMAN_MS` 300, `HARD_MAX_DUTY` 0,95, antirrebote de 3 muestras = 15 ms),
`informe\report_v2\sections\06_extras.tex` (párrafo «Safety»: 0,4 s, 300 ms, 37 mm en el pie de la figura, sin corte por hardware).
Tests: 54 `RUN_TEST` contados hoy en `firmware\test\` y 314 recogidos hoy con `pytest --collect-only` en `pc\` (sin ejecutarlos);
`docs\ESTADO_2026-12-13.md` da 54 y 314 pasados el 13/12. **El informe (Sección 6) dice 52 y «more than 300»**: ver dudas.
No se han usado `docs\SEGURIDAD.md` ni `docs\PROTOCOLO.md` para valores: conservan los de fábrica anteriores a la calibración.

---

## A7 — Stored parameters and where each one comes from (dos diapositivas)

**Título en pantalla:** Parameters stored in flash, and where each one comes from

**Diapositiva A7a (tabla, 6 filas): scale, zero and limits**

| Parameter | J1 base | J2 column (Z) | J3 elbow | How it was obtained |
|---|---|---|---|---|
| Counts per unit | 100.57 /° | 1485 /mm | 99.0 /° | 44 × 270 × transmission; checked with tape (Z, 1482) and paper (J3, 99.5); J1 not checked |
| Counts between switches | 5847 | 382 299 | 18 937 | switch-to-switch runs |
| Travel between switches | 58.1° | 257.4 mm | 191.3° | counts ÷ scale |
| Home switch and its position | start, 146.6° | upper, 253.9 mm | start (clockwise), −112.4° | J1: link 1 aligned with the base = 180°; J3: both links in line = 0°; Z: upper switch read in the existing coordinates |
| Software limits | 150.6 to 200.7° | 12 to 246.6 mm | −110.4 to +76.9° | J1: 4° inside each switch; J3: 2° inside; Z: clearance at the bottom, CAD stroke at the top |
| Rest pose after `home all` | 180° | 125 mm | 0° | both links in line, Z in the middle of the stroke |

**Diapositiva A7b (tabla, 6 filas): motion and control**

| Parameter | J1 base | J2 column (Z) | J3 elbow | How it was obtained |
|---|---|---|---|---|
| Duty limit | 0.95 | 0.95 | 0.95 | absolute cap of the firmware |
| Profile speed / acceleration | 40 °/s / 300 °/s² | 4.0 mm/s / 20 mm/s² | 49 °/s / 490 °/s² | what each axis follows below the duty limit (A12) |
| Feedforward kv / kf / ka | 0.022 / 0.02 / 0.0015 | 0.22 / 0.04 / 0 | 0.0193 / 0.06 / 0.00147 | line fit of speed against PWM, then trimmed on the tracking error (A11) |
| PID Kp / Ki / Kd | 0.12 / 0.01 / 0.008 | 0.8 / 0.1 / 0.03 | 0.0673 / 0.0245 / 0.00489 | step tests on the robot (A10) |
| Homing duty, fast / slow | 0.4 / 0.25 | 0.95 / 0.4 | 0.18 / 0.1 | Z needs high duty to start and about a minute for its stroke |
| Gripper servo | open 92°, closed 59° on a 25 mm cube | | | found on a real cube: jaws touch at 64°, servo buzzes below 57° |

**Elemento visual:** solo tablas (dos diapositivas).

**Pie con la fuente:** Source: values stored in the robot on 13/12 (`docs/CALIBRACION.md`, section 0); report, Tables 5 and 6.

**Notas del orador (ES):** Todo esto vive en la flash y se cambia desde la consola sin recompilar. Z tiene varios números: 258 milímetros con metro, 257,4 entre finales, 253,9 el final superior y 246,6 el límite de software. Las ganancias de J3 son las mismas del ajuste de la mañana, reescaladas por 1,22 al corregir la escala; no es otro ajuste. Las de J1 y Z se guardaron a las 21:59.

**Fuentes:** `docs\CALIBRACION.md` §0 (tabla completa de la flash, pinza, `home all`, cómo se midió), `informe\report_v2\sections\03_sensors.tex`
(Tabla `tab:sensors`: cuentas, recorridos, límites), `sections\04_pid.tex` (Tabla `tab:gains`), `docs\ESTADO_2026-12-13.md`
(J3 reescalado por 99/80,93; `homeoff` 253,9 medido con el `shift` de `home j2`; `softmargin` 4 en J1; quedan 7,3 mm hasta el final
superior). Comprobaciones propias: 146,6 + 4 = 150,6 y 204,7 − 4 = 200,7; −112,4 + 2 = −110,4 y 78,9 − 2 = 76,9.
El origen del `softmin` de Z (12 mm) solo consta en documentos anteriores a la calibración (choque por debajo de 8,6 mm, D07): en pantalla se dice solo «clearance at the bottom».

---

## A8 — Homing sequence and repeatability

**Título en pantalla:** Homing: sequence and repeatability (Z bottom switch against top switch)

**Diapositiva A8a (figura + 3 viñetas):**

Figura: `docs\imagenes_2026-12-13\graficas\en\homing_repetibilidad.png` (desplazamiento del cero entre homings consecutivos).

- Each joint: approach the switch, back off until it releases, approach again slowly, take the zero at that edge.
- `home all`: lift Z 20 mm with the encoder alone → home J1, then J3, go to 180° and 0° → home Z upwards, come down to 125 mm. 62 s starting with Z near the top.
- Z zero: up to 3.15 mm of shift on the bottom switch, 0.20 mm on the top one. The change was one parameter; the switch position (253.9 mm) was read in the existing coordinates, so every stored height kept its value.

**Diapositiva A8b (opcional; tabla, 4 filas): zero shift between consecutive homings**

| Axis and home switch | Runs | Zero shifts | Largest |
|---|---|---|---|
| J1, start switch | 5 | 0.00, 0.00, 0.00, 0.04, 0.01° | 0.04° |
| J3, start switch | 5 | −0.02, 0.03, −0.04, 0.00, −0.01° | 0.04° |
| Z, bottom switch (before) | 5 | 3.06, −1.40, −1.26, 3.15, −2.17 mm | 3.15 mm |
| Z, top switch (now) | 6 | 0.20, 0.02, −0.20, 0.14, −0.05, 0.02 mm | 0.20 mm |

**Elemento visual:** A8a: `docs\imagenes_2026-12-13\graficas\en\homing_repetibilidad.png`; A8b: solo tabla. Reserva (CAD): `docs\imagenes_2026-12-13\cad\02e_limit_switch_z_top.png`. Foto real utilizable (sin GPS, sin personas): `docs\imagenes_2026-12-13\fotos_robot\h_final_carrera_j3_1.png` (módulo de J3, 13/12).

**Pie con la fuente:** Source: measured on the robot, 13/12; logs `home_all_repetibilidad.log` and `home_j2_arriba_repetibilidad.log`.

**Notas del orador (ES):** Con el final inferior, el cero de Z se movía hasta 3 milímetros entre un homing y otro; con el superior, 0,2. El encoder era el mismo, así que el fallo estaba en el final inferior, y no hemos investigado por qué. Si preguntan por el tiempo: 62 segundos con Z cerca de arriba; las cinco pasadas de repetibilidad, con Z aún referenciando abajo, duraron unos 91 cada una.

**Fuentes:** `docs\imagenes_2026-12-13\graficas\numeros_homing.json` (los cuatro juegos de desplazamientos, máximos, 89,9–91,5 s),
`informe\report_v2\sections\03_sensors.tex` (secuencia, 62 s con `home_all_z_arriba.log`, 253,9 mm, tiempo límite de 30 s y de 180 s en Z,
calado en 0,4 s), `docs\ESTADO_2026-12-13.md` (62 s saliendo de Z 230). Aviso: en las primeras dos pasadas del día el cero de J1 se
movió −2,2° y +0,7°, y más tarde +1,15° (22:04) y el de J3 −5,87° (tras la pasada fallida): van en A16, no aquí.

---

## A9 — PID study in simulation against the robot

**Título en pantalla:** PID study in simulation (earlier model) against the robot

**Diapositiva A9a (figura + 3 viñetas):**

Figura: `informe\report_v2\fig\sim_pid_j1.png` — rotular en la diapositiva **«Simulation, earlier model (1:30 gearbox)»** (la imagen ya trae la marca de agua «SIMULATION» y los rótulos en inglés; comprobado abriéndola).

- Model of a joint in position: integrator, first-order lag and delay, G(s) = K·e^(−Ls) / (s(τs + 1)), with the saturation, dead band and minimum duty of the firmware.
- Four tunings compared: by hand, SIMC, Ziegler–Nichols and an optimisation of ITAE. Criterion: overshoot ≤ 2 %, tip error ≤ 1 mm, then lowest ITAE.
- The plant used catalogue values (1:30 gearbox; the real one is 1:270). The study gave the starting gains and the method, not the response of this robot, and it was not repeated with the measured plant.

**Diapositiva A9b (opcional; tabla, 3 filas): what the simulation promised and what the robot did**

| Joint | ITAE gains selected in simulation (Kp / Ki / Kd) | Simulation: overshoot, settling | Robot with the simulation gains: overshoot, settling |
|---|---|---|---|
| J1 | 0.0612 / 0.0418 / 0.0038 | 0 %, 0.26 s | 13 %, 3.8 s |
| J2 (Z) | 0.381 / 0.916 / 0.0152 | 0 %, 0.71 s | 8 %, 2.2 s |
| J3 | 0.0378 / 0.0486 / 0.0012 | 0 %, 0.12 s | 20 %, 2.9 s |

Línea al pie de A9b: Simulated step of 10 units; steps on the robot of 8° (J1, J3) and 3 mm (Z). The gains run on J1 and Z (0.0612 / 0.0419 / 0.00379 and 0.371 / 0.919 / 0.0146) differ slightly from this row. J3 gains are per provisional degree.

**Elemento visual:** `informe\report_v2\fig\sim_pid_j1.png` (simulación). Reserva: `informe\report_v2\fig\sim_pid_j2.png`, `informe\report_v2\fig\sim_pid_j3.png`, `informe\report_v2\fig\sim_ident_j1.png` (todas simulación, mismo rótulo).

**Pie con la fuente:** Source: simulation (earlier model), report Annex C; robot columns measured on 08/12 (J3) and 13/12 (J1, Z).

**Notas del orador (ES):** El estudio es anterior al robot, con una planta de catálogo que tenía mal la reductora. En simulación las ganancias ITAE no sobrepasaban; en el robot sobrepasaron entre el 8 y el 20 por ciento, con demasiada acción integral. Las ganancias que llevaron J1 y Z difieren un poco de esta fila, sin motivo conocido. Los escalones no son idénticos: 10 unidades simuladas frente a 8 grados y 3 milímetros.

**Fuentes:** `informe\report_v2\annexes\c_pid_study.tex` (Tabla `tab:simpid`: ganancias ITAE 0,06118/0,04182/0,00379; 0,381/0,9161/0,0152;
0,03782/0,04864/0,00115; sobrepasos y asentamientos simulados; modelo, criterio; ganancias realmente usadas en J1 y Z: 0,0612/0,0419/0,00379
y 0,371/0,919/0,0146), `sections\05_curves.tex` (Tabla `tab:results`: 13 %/3,8 s, 8 %/2,2 s, 20 %/2,9 s), `fig\figure_data.json`
(`j1_z_step`: amplitudes 8° y 3 mm; `j3_step`: 8,16°, 20,1 %, 2,86 s), `MISSING.md` §6.

---

## A10 — PID gains before and after: step tests

**Título en pantalla:** PID gains before and after: step tests on the robot

**Contenido en pantalla (tabla, 8 filas; la figura queda como reserva, en una segunda vista):**

| Joint (step) | Kp / Ki / Kd | Overshoot | Settling |
|---|---|---|---|
| J1 (8°) | 0.0612 / 0.0419 / 0.00379 — from simulation | 13 % | 3.8 s |
| J1 | 0.09 / 0.015 / 0.006 | 0 % | 0.69 s |
| J1 | **0.12 / 0.01 / 0.008 — stored** | 0 % | 0.60 s |
| Z (3 mm) | 0.371 / 0.919 / 0.0146 — from simulation | 8 % | 2.2 s |
| Z | 0.5 / 0.2 / 0.03 | 6 % | 3.3–5.7 s |
| Z | **0.8 / 0.1 / 0.03 — stored** | 0 % | 1.0 s |
| J3 (8°) | 0.0378 / 0.0486 / 0.00116 — from simulation | 20 % | 2.9 s |
| J3 | **0.055 / 0.02 / 0.004 — stored (as 0.0673 / 0.0245 / 0.00489 after rescaling)** | 0 % | 0.85 s |

Línea al pie: Feedforward switched off in the J1 and Z steps; settling = time to stay inside the dead band (0.2°, 0.1 mm; 2 % band for J3). In all three, less integral and more proportional and derivative action.

**Elemento visual:** solo tabla. Reserva (segunda vista): `informe\report_v2\fig\j1_z_step.png` (escalones de J1 y Z con tres juegos de ganancias), `informe\report_v2\fig\j3_step.png` (J3, 08/12) y `informe\report_v2\fig\annex_j1_pid.png` (rampas de J1 con Z a 230 mm y pinza montada: 0,81° → 0,31°).

**Pie con la fuente:** Source: measured on the robot, 13/12 (J1, Z; logs in `escalones/`) and 08/12 (J3).

**Notas del orador (ES):** En los tres ejes la simulación daba demasiada acción integral. Con menos integral y más proporcional y derivativa, llegan sin sobrepaso en un segundo o menos. Las ganancias nuevas de J1 y Z se guardaron a las 21:59 y con ellas se hizo la pasada buena de apilado; el seguimiento y la prueba de tres ejes son anteriores y no se repitieron. Las de J3 están tecleadas por grado provisional.

**Fuentes:** `docs\ESTADO_2026-12-13.md` (tabla de escalones de J1 y Z con los tres juegos; guardado a las 21:59; rampas 0,81° y 0,31°),
`informe\report_v2\fig\figure_data.json` (`j1_z_step`: 12,8–13,4 % y 3,51–3,79 s; 0,65–0,69 s; 0,53–0,60 s; 8,3–8,7 % y 2,15–2,23 s; 5,8 % y
3,31–5,74 s; 0,88–1,01 s; `j3_step`: 20,1 %/2,86 s y 0 %/0,85 s; `j1_pid`), `sections\05_curves.tex` (pie de la Figura `fig:j1zstep`:
anticipación apagada, zona muerta 0,2° y 0,1 mm; pie de `fig:j3step`: factor 1,22; escalón de J3 con PWM limitado a 0,35),
`docs\CALIBRACION.md` §0. Las ganancias de J3 de 0,055/0,02/0,004 salen del resumen de la placa en `figure_data.json` (`j3_ff`).

---

## A11 — Feedforward, term by term

**Título en pantalla:** Feedforward, term by term: the tracking error was not a PID problem

**Contenido en pantalla (tabla, 6 filas; la ecuación va como subtítulo y la figura queda como reserva):**

u = Kp·e + Ki·∫e dt − Kd·ẏ + kv·ṙ + kf·sign(ṙ) + ka·r̈

| Stage | What changed | Max error | RMS error |
|---|---|---|---|
| J3 · 1 | PID from the simulation, first kv (0.0123) | 8.9° | 2.1° |
| J3 · 2 | PID tuned by hand, better kv (0.0163) | 3.1° | 1.6° |
| J3 · 3 | + friction term kf | 1.8° | 0.9° |
| J3 · 4 | + acceleration term ka (0.0012), kv trimmed (0.0158) | 0.5° | 0.2° |
| J1 · first | kv from the line fit (0.019); simulation PID gains | 2.9° | |
| J1 · final | kv 0.022 + ka 0.0015; simulation PID gains | 0.67° | |

Línea al pie: Same sine-like reference in the four J3 stages (±37°, peak speed about 46 °/s). J3 values as typed that day (per provisional degree; ×1.22 gives the stored ones). kv and kf start from the slope and intercept of the speed-against-PWM line.

**Elemento visual:** solo tabla. Reserva (segunda vista): `informe\report_v2\fig\j3_feedforward.png` (error de seguimiento de J3 en las cuatro etapas), `informe\report_v2\fig\annex_j1_feedforward.png` (J1 con la primera anticipación y con la final).

**Pie con la fuente:** Source: measured on the robot, 13/12; logs `j3_ajuste/01_base`, `03_kv`, `04_ff`, `05_fino`; `j1_lazo_cerrado.log` and `j1_lazo_cerrado_kv0.022.log`.

**Notas del orador (ES):** Empezamos por el PID y escalones, y al pedirle al codo que siguiera una referencia en movimiento el error era de varios grados con cualquier PID. Solo desapareció al completar la anticipación término a término: velocidad, rozamiento y aceleración. Por eso Z y J1 se ajustaron al revés, primero la anticipación. Con Z moviéndose a la vez a PWM 0,95, el error de J3 fue el mismo.

**Fuentes:** `informe\report_v2\fig\figure_data.json` (`j3_ff`: 8,87/2,06; 3,06/1,58; 1,81/0,93; 0,52/0,18; kv 0,0123, 0,0163, 0,0158, ka 0,0012;
amplitud 36,8°, pico 46,4 °/s; `j1_ff`: 2,909 y 0,673), `sections\04_pid.tex` (ecuación, método en tres pasos, kv 0,019 → 0,022 y ka,
Tabla `tab:gains` con el ajuste de la recta: J1 0,0196/0,00; Z 0,225/0,03; J3 0,0149/0,075), `sections\05_curves.tex` (descripción de las
cuatro etapas y factor 1,22). La etapa 3 se identifica como «término de rozamiento» por el texto del informe; el resumen de la placa de
ese registro solo muestra `minduty` 0 (no imprime `kf`).

---

## A12 — Speed limits and three joints at once

**Título en pantalla:** Why 40 °/s, 4 mm/s and 49 °/s — and the three joints at once

**Diapositiva A12a (figura + 3 viñetas): where each speed limit comes from**

Figura: `informe\report_v2\fig\annex_j3_speeds.png` (J3: error y PWM frente a la velocidad de pico).

- Z: at duty 0.95 it reaches 4.07 mm/s going up and 4.46 going down, hence 4.0 mm/s. In closed loop (simulation PID gains) it runs its working stroke in 58.7 s each way at a mean duty of 0.87 up and 0.82 down, with 0.34 mm of maximum error: little margin left.
- J3: the error stays near 0.4–0.5° up to 57 °/s, but from about 49 °/s the duty reaches the 0.95 limit; hence 49 °/s.
- J1: 48–49 °/s at duty 0.95 in open loop; the profile is set to 40 °/s.

**Diapositiva A12b (opcional; tabla de 3 filas): three joints at once**

| Speed | Max error J1 | Max error Z | Max error J3 | Max duty J1 / Z / J3 | Moving time |
|---|---|---|---|---|---|
| 30 % | 0.55° | 0.20 mm | 0.74° | 0.17 / 0.39 / 0.54 | 136.6 s |
| 60 % | 0.73° | 0.23 mm | 0.71° | 0.33 / 0.65 / 0.95 | 69.0 s |
| 100 % | 0.65° | 0.42 mm | 2.24° | 0.60 / 0.95 / 0.95 | 42.1 s |

Línea al pie: Lap of eight synchronised joint moves with the gripper opening and closing; no move failed. The 2.24° of J3 appear only in the two moves without Z travel, where J3 runs at its top speed with its duty saturated. Measured with the simulation PID gains of J1 and Z, before the tuned ones were stored.

Reserva de A12a (tabla, si piden el detalle de Z): open-loop speed of Z at duty 0.45 / 0.55 / 0.65 / 0.80 / 0.95 — up 1.85 / 2.30 / 2.73 / 3.42 / 4.07 mm/s; down 1.96 / 2.45 / 2.92 / 3.69 / 4.46 mm/s.

**Elemento visual:** A12a: `informe\report_v2\fig\annex_j3_speeds.png`; reserva `informe\report_v2\fig\tracking_z_j1.png` y `informe\report_v2\fig\annex_j3_profile.png`. A12b: `informe\report_v2\fig\trio.png` solo si la charla principal no la usa.

**Pie con la fuente:** Source: measured on the robot, 13/12; logs `z_velocidades.log`, `z_recorrido_completo_vmax4b.log`, `j3_ajuste/06_velocidades.log`, `trio_largo.log`.

**Notas del orador (ES):** Los límites del perfil son lo que cada eje sigue sin pasar del 95 por ciento de PWM. Z va casi al límite todo el recorrido. En la prueba de tres ejes, el error grande de J3 sale solo cuando no hay recorrido de Z y el codo va a su velocidad máxima. Esa prueba es con las ganancias de simulación en J1 y Z.

**Fuentes:** `informe\report_v2\annexes\d_curves.tex` (Tabla `tab:zspeed`; pie de `fig:j3speeds`: 0,4–0,5° hasta 57 °/s, 0,95 desde unos 49 °/s),
`fig\figure_data.json` (`z_speed`; `z_track`: 58,7 s, 0,338 mm, 0,87 y 0,82; `j3_speeds`: PWM 0,70 a 32,7 °/s, 0,85–0,86 a 41,1, 0,95 desde
49,05; `j1_speed`: 47,6 y 49,2 °/s a 0,95; `trio`: las tres filas completas), `sections\05_curves.tex` (ocho movimientos, sin fallos, dónde
aparecen los 2,2°; qué ganancias se usaron).

---

## A13 — Stacking time, phase by phase (una diapositiva; segunda opcional)

**Título en pantalla:** Stacking at 100 %: where the 119 s go

**Diapositiva A13a (tabla, 7 filas):**

| Phase [s] | Cube 1 | Cube 2 | Cube 3 | Three cubes |
|---|---|---|---|---|
| Go to the pick (joint move) | 5.8 | 3.1 | 7.2 | 16.1 |
| Lower over the cube (Z only) | 7.8 | 7.8 | 7.8 | 23.5 |
| Grip | 0.7 | 0.7 | 0.8 | 2.2 |
| Carry: lift and joint move to above the pile | 5.0 | 9.8 | 16.0 | 30.8 |
| Place: lower at half speed and open the gripper | 7.8 | 7.8 | 7.8 | 23.3 |
| Retreat (Z only, 26 mm) | 6.7 | 6.7 | 6.8 | 20.2 |
| **Total** | **33.9** | **35.9** | **46.4** | **116.2** |

Línea al pie: Run of 22:06. Three cubes 116.2 s + return to rest 1.9 s; the whole log spans 118.8 s. Phase boundaries ±0.06 s. The carry grows with the pile because the release height grows (25, 50, 75 mm).

**Diapositiva A13b (opcional; figura + 3 viñetas):**

Figura: `docs\imagenes_2026-12-13\graficas\en\apilado_velocidades.png` (velocidad de cada eje frente a su límite).

- Z is moving during 92 % of the run and at 95 % or more of its speed limit during 59 %.
- J1 never exceeds 2.8 °/s, 7 % of its limit; J3 reaches its limit during 6 % of the run.
- The three phases that move only Z (lower, place, retreat) add up to 67.0 s, 58 % of the 116.2 s.

**Elemento visual:** A13a: solo tabla (reserva: `docs\imagenes_2026-12-13\graficas\en\apilado_xy_fases.png`, que trae las mismas barras por fase y la trayectoria en planta). A13b: `docs\imagenes_2026-12-13\graficas\en\apilado_velocidades.png`. Versión 16:9 en inglés: G5.

**Pie con la fuente:** Source: measured on the robot, 13/12; log `apilar_2206.log`, robot clock, samples every 20 ms. Tip positions and speeds come from the encoders.

**Notas del orador (ES):** Las fases que solo mueven Z, bajar, posar y retirar, suman 67 segundos de 116. Además el transporte crece de 5 a 16 segundos porque el cubo se suelta cada vez más alto y es Z quien marca la duración del movimiento conjunto. J1 no pasa del 7 por ciento de su velocidad. Para ir más rápido habría que cambiar el husillo o la reductora de Z, no el control.

**Fuentes:** `docs\imagenes_2026-12-13\graficas\apilado_tiempos.md` (tabla de fases, definición de cada fase, ±0,06 s, 116,2 / 1,9 / 118,8 s),
`graficas\numeros_apilado.json` (`phases_100`; `speed`: Z 91,8 % y 58,5 %, J1 pico 2,75 °/s, J3 5,9 %), `graficas\INDICE.md` (redondeos 92 %, 59 %,
7 %, 6 %). Cálculo propio, mostrado: 23,5 + 23,3 + 20,2 = 67,0 s; 67,0 / 116,2 = 57,7 %. Alturas de suelta 25, 50 y 75 mm:
`informe\report_v2\sections\07_task.tex`. La frase «habría que cambiar el husillo o la reductora» es una conclusión del guion a partir de
la Tabla 1 del informe (velocidad sin carga 4,9 mm/s), no una prueba hecha.

---

## A14 — Kinematics, singularity and task points (una diapositiva; segunda opcional)

**Título en pantalla:** Kinematics on the microcontroller

**Diapositiva A14a (figura + 3 viñetas; las ecuaciones van como subtítulo bajo la figura):**

Figura: `docs\imagenes_2026-12-13\cad\04_task_layout_plan.png` (dibujo 2D en planta, rótulos en inglés: brazo en la cogida 3 con codo + y en la pila con codo −).

Forward: x = L1·cos θ1 + L3·cos(θ1 + θ3) · y = L1·sin θ1 + L3·sin(θ1 + θ3) · z = d2 + z0
Inverse: θ3 = ± arccos[(x² + y² − L1² − L3²) / (2·L1·L3)] · θ1 = atan2(y, x) − atan2(L3·sin θ3, L1 + L3·cos θ3)
L1 = 200 mm, L3 = 184.98 mm (joint 3 to the centre of the gripper)

- The two signs of θ3 are the two elbow sides: the picks use one and the pile the other; a Cartesian move keeps the current side.
- Singularity: det J = L1·L3·sin θ3 vanishes with the arm stretched; Cartesian moves are refused within 3° of that pose.
- Solved at every control tick (200 Hz) on the ESP32, which is what allows straight-line moves and Cartesian jog.

**Diapositiva A14b (opcional; tabla de 4 filas): task points**

| Point | J1 | Z | J3 | x, y (model) | Tip from the encoders when gripping / releasing |
|---|---|---|---|---|---|
| Pick 1 | 186.39° | 25 mm | 67.53° | −250, −200 mm | −250.4, −199.3 mm |
| Pick 2 | 178.40° | 25 mm | 58.84° | −300, −150 mm | −300.7, −148.9 mm |
| Pick 3 | 177.70° | 25 mm | 38.03° | −350, −100 mm | −349.5, −101.5 mm |
| Pile | 175.69° | 25, 50, 75 mm | −85.52° | −200, +200 mm | −200.1 to −200.7, 199.3 to 199.4 mm |

Línea al pie: The robot went to the nominal joint angles of four cells of the table map and the cube supports were placed underneath. The cells first designed needed J3 at 85.5° and 81.6°, beyond the measured limit of +76.9°. Positions are those of the kinematic model and the encoders, not an external measurement.

**Elemento visual:** A14a: `docs\imagenes_2026-12-13\cad\04_task_layout_plan.png` (rotular «drawing from the kinematic model»). Reserva: `informe\report_v2\fig\workspace_measured.png` (espacio alcanzable calculado con los límites medidos). A14b: solo tabla; reserva CAD `docs\imagenes_2026-12-13\cad\04_task_scene_pick3_top.png` (la Z de esa escena es nominal).

**Pie con la fuente:** Source: report, Section 6 and Table 13 (Annex D); `docs/KINEMATICS.md`; log `apilar_2206.log` for the tip positions.

**Notas del orador (ES):** Es la cinemática de un brazo plano de dos eslabones más la altura. El signo del codo elige el lado: cogidas y pila usan codos distintos. Cerca del brazo estirado el determinante se anula y el firmware rechaza el movimiento cartesiano. Los puntos no se enseñaron a mano: el robot fue a los ángulos nominales de las casillas y debajo se colocaron los soportes.

**Fuentes:** `informe\report_v2\sections\06_extras.tex` (ecuaciones, 3°, determinante, cada ciclo de control), `docs\KINEMATICS.md` (L1 200,000;
L3 184,980; z0; codo + y −; singularidad en θ3 = 0), `firmware\include\geometry.h` (`GEOM_L1`, `GEOM_L3`, `GEOM_Z0` −40,597),
`annexes\d_curves.tex` (Tabla `tab:points`), `graficas\numeros_apilado.json` (`tip_at_grip`), `docs\mapa_mesa\casillas.csv` (A3 85,52°, B4 81,62°,
C5 69,61°; A4, B5, C6, F3 con los ángulos de la tabla), `MISSING.md` §8 (fue a los ángulos nominales con `movej`). Diferencias modelo–encoder
≤ 1,5 mm (cálculo propio: −349,47 frente a −350 y −101,46 frente a −100).

---

## A15 — Project timeline and the commissioning day (dos diapositivas)

**Título en pantalla:** Project timeline

**Diapositiva A15a (tabla, 7 filas): from the first parts to the task**

| Date (2026) | What happened |
|---|---|
| 27–29 Oct | First photographs of printed parts on the bench (the two links, J1 gear and pinion) |
| 2 Nov | First session with the wired robot: J1 motor, encoder and direction |
| 8 Nov | J2 and J3 wired, drivers reassigned (J3 on two channels in parallel), base lid mounted, switch polarity fixed, Z cycles end to end |
| 9 Nov | CAD audit, 36 drawings, printing plan and assembly instructions |
| 1 Dec | Belts arrive (the 200 mm one is too short), J3 assembled; Z stalls at low duty with the elbow mounted; board supply found low (3.8 V and 2.4 V) |
| 8 Dec | Logic moved to its own supply (MB102); six switches checked; first PID step tests on J3 |
| 13 Dec | Calibration of the three joints, feedforward, homing, PID gains, three-joint test, stacking and straight-line demo |

**Diapositiva A15b (tabla, 8 filas): 13 December, hour by hour**

| Time | What was done | Result |
|---|---|---|
| 17:00–17:20 | Z calibrated with a tape measure; speed against PWM | 1485 counts/mm; 4.0 mm/s stored |
| 17:30 | J3 calibrated with a sheet of paper; new firmware loaded | 99.0 counts/°; Z homing timeout 180 s, stall check during homing |
| 17:50–18:05 | J1 with actuator v3; zero by alignment with the base | both switches trip in 7 runs; 58.1° window |
| 18:10–18:55 | J1 speeds and feedforward; first `home all`; gripper calibrated on a cube | 0.67° tracking error; open 92°, closed 59° |
| 19:20–20:05 | Gripper mounted: wiring faults (12 V off, J1 home switch without signal); zeros confirmed by eye | all six switches answer at 19:48; first three-joint test |
| 20:30–21:10 | Firmware fixes loaded; long three-joint test; homing repeatability; J1 and Z step tests | Z zero moves ±3 mm on the bottom switch |
| 21:10–21:25 | Z homing moved to the top switch | repeats within 0.20 mm |
| 21:30–22:15 | Points marked; stacking runs 21:45 to 22:06; gains stored 21:59; straight line 22:15 | three cubes stacked at 60 % and at 100 % (119 s) |

**Elemento visual:** solo tablas; opcional una línea de tiempo dibujada (G6). Foto real utilizable para A15a: `informe\report_v2\fig\photo_robot.jpg` (13/12, ya recortada y sin GPS).

**Pie con la fuente:** Source: session notes of the project (`docs/SESION_*.md`, `docs/ESTADO_2026-12-13.md`) and the logs of each day.

**Notas del orador (ES):** Casi todas las medidas del informe son del 13 de diciembre, porque hasta el día 8 la alimentación de la lógica no era fiable y faltaban la pinza y el accionador de J1. Ese día hubo tres averías de cableado o alimentación. El orden importa: las ganancias nuevas se guardaron a las 21:59, después de las gráficas de seguimiento.

**Fuentes:** `docs\SESION_2026-11-02.md`, `SESION_2026-11-08.md`, `SESION_2026-11-09.md`, `SESION_2026-12-01.md`, `SESION_2026-12-08.md`
(cabeceras y resúmenes), `docs\PENDIENTES_HW.md` (3,8 V y 2,4 V el 01/12; Z cala a ~225 000 cuentas a PWM 0,35), `docs\PINOUT.md` (cambios del
08/11 y del 08/12; tres averías del 13/12), `docs\ESTADO_2026-12-13.md` (todas las horas y resultados de A15b), `docs\imagenes_2026-12-13\fotos_robot\INDICE.md`
(fechas EXIF 27/10 y 29/10 de las primeras fotos). La fila «27–29 Oct» se apoya solo en las fechas de esas fotos.

---

## A16 — Limitations and open issues

**Título en pantalla:** Limitations and open issues

**Contenido en pantalla (tabla, 8 filas):**

| Issue | Status | What we would do next |
|---|---|---|
| J1 scale (100.57 counts/°) is theoretical | not checked against a measured angle | measure two known angles, as done for J3 |
| Z is slow (4 mm/s) and works near the duty limit | set by the 8 mm screw and the 1:270 gearbox | a faster screw or a lower gear ratio |
| Lower Z switch does not repeat (up to 3.15 mm) | Z homes on the upper switch; cause not investigated | inspect the switch and its lever |
| J3 zero moved −5.87° after a failed run | about one tooth of the 60-tooth pulley; belt jump suspected, not confirmed | check belt tension, repeat |
| J1 zero moved +1.15° once | cause not found | repeat the homing series with the gripper mounted |
| No hardware emergency stop | drivers always enabled; 12 V cut by hand | switch in series with the 12 V line |
| Tracking and three-joint tests | measured with the simulation gains of J1 and Z, not repeated with the stored ones | repeat with the stored gains |
| Simulation study | earlier model (1:30); Bluetooth and stored programs not tested on the robot | refit the plant to the measured data and redo the study |

**Elemento visual:** solo tabla.

**Pie con la fuente:** Source: report, Section 7 («Limitations») and list of open items of the project.

**Notas del orador (ES):** Son las limitaciones del informe y lo que sigue abierto. La columna de la derecha son propuestas nuestras, no trabajo hecho. Lo más importante para la nota: la escala de J1 no está comprobada con una medida exterior, y las posiciones de la punta salen de los encoders. Lo más importante para la seguridad: no hay parada de emergencia física. El Bluetooth está programado, no probado.

**Fuentes:** `informe\report_v2\sections\07_task.tex` (párrafos «Result» y «Limitations»: −5,87°, +1,15°, sin parada por hardware, Bluetooth, estudio
sin repetir), `docs\PENDIENTES_HW.md` §0 (lista «sigue abierto» y «cerrado por decisión»), `informe\report_v2\MISSING.md` §2 y §6 (programas
guardados no ejecutados; qué haría falta para repetir el estudio), `graficas\numeros_homing.json` (3,15 mm), `docs\BOM.csv` línea E10 (seta en
serie con los 12 V, recomendada). Comprobación propia: 360°/60 dientes = 6° por diente. La columna «What we would do next» es propuesta del
guion apoyada en esos documentos; ninguna acción está hecha.

---

## Descartado como anexo, y por qué

- **Planos (36 hojas A3):** en español y con dos hojas anteriores a la última revisión; ilegibles proyectados. Si los piden, se abre el PDF.
- **Mapa del repositorio:** no responde a ninguna pregunta previsible del tribunal; está en el anexo F del informe.
- **Tests y protocolo de órdenes como anexos propios:** caben en una línea y tres órdenes de ejemplo dentro de A6; la lista completa de órdenes solo consta en un documento con valores anteriores a la calibración.
- **`movel`, consola, simulador, gemelo y programas guardados:** son del guion de extras.
- **Comparación 60 % frente a 100 %:** la tabla de pasadas es de la charla; aquí solo el desglose por fases de la pasada buena (y hay un dato sin cuadrar, duda 3).
- **Anexo de fotos del robot:** solo hay dos fotos reales utilizables; faltan el accionador v3, el tensor, el MB102 y las calibraciones.
- **Guía de recableado (dos hojas):** en español; A5 usa el diagrama vigente.
- **Colisiones, Monte Carlo de la tarea y demás resultados de simulación antiguos:** hechos con puntos de ejemplo y la planta 1:30; no describen el robot.

---

## Figuras por generar (no generadas)

| Id | Para | Qué es | Datos de origen | Ejes y formato |
|---|---|---|---|---|
| G1 | A1 | Barras horizontales del presupuesto por grupo | `informe\report_v2\generated\tab_bom_summary.tex`: actuators 40.25, control electronics 20.07, Z axis 76.98, bearings and J3 shaft 25.17; total 162.47 | Eje X: cost [€], 0–80; una barra por grupo con el valor rotulado; línea de texto «assignment window 150–180 €». 16:9, inglés |
| G2 | A4 | Mosaico 4 × 3 de los doce platos | Miniaturas de `docs\impresion\img\*.png` (12 archivos) y la tabla «Orden de los platos» de `docs\impresion\plan_impresion.md` | Sin ejes; bajo cada miniatura: plate, profile, hours, grams (P01 D 3.1 h 86 g … P12 A 10.5 h 243 g). Rótulo «slicer preview (plan)» |
| G3 | A6 | Esquema de las dos tareas del firmware | `docs\GUIA_CODIGO.md` §3 (jerarquía de llamadas) y `firmware\include\config.h` (200 Hz, núcleo 1, 300 ms) | Dos cajas (Control task 200 Hz · Background task) con sus pasos, unidas por «shared robot state (lock)»; debajo, franja «protections». Sin ejes |
| G4 | A6, A11 | Lazo de control de un eje **con** la rama de anticipación | Ecuación de `informe\report_v2\sections\04_pid.tex`; base: `fig\diagram_loop.png` | Añadir la rama profile → kv·ṙ + kf·sign(ṙ) + ka·r̈ → suma con la salida del PID. Sin ejes |
| G5 | A8, A13 | Versiones 16:9 en inglés de `homing_repetibilidad.png`, `apilado_velocidades.png` y `apilado_xy_fases.png` | Scripts existentes `docs\imagenes_2026-12-13\graficas\scripts\g_homing.py` y `g_apilado.py` (ya generan `en\` a 6,9 in y `es\` a 16:9); registros `home_all_repetibilidad.log`, `home_j2_arriba_repetibilidad.log`, `apilar_2206.log` | Mismos ejes que las actuales (homing: número de homing en X, desplazamiento del cero en ° o mm en Y; velocidades: time [s] en X, speed en Y con el límite a trazos); lienzo 10 × 5,6 in, letra mayor |
| G6 | A15 | Línea de tiempo del 13/12 | Horas y resultados de `docs\ESTADO_2026-12-13.md` (los de A15b) | Eje X: hora del día, 17:00–22:30; bloques por actividad (calibration, homing, tuning, task) con el resultado rotulado |
| G7 | A9 (opcional) | Escalón simulado frente a escalón medido de J1, normalizados | Simulación: la curva ITAE de `fig\sim_pid_j1.png` (datos de `pc\analysis\identify_pid.py`); robot: `datos\raw\2026-12-13_pruebas\escalones\j1_sim.log` | Eje X: time [s], 0–5; eje Y: position / step amplitude, 0–1,2; dos curvas rotuladas «simulation, earlier model» y «robot, same gains» |
| G8 | A3 (opcional) | Recorte de la foto del accionador antiguo | `docs\imagenes_2026-12-13\fotos_robot\b_accionador_j1_antiguo_3.jpg` (29/10, sin GPS; al fondo hay un libro y un peluche) | Recortar al accionador, piñón y corona; rotular «earlier actuator, 29 Oct». No usar sin recortar |

---

## Dudas y datos no confirmados

1. **Solapes con los otros guiones.** No existía ningún otro archivo en `docs\presentacion\v2\guion\` al escribir este. Son fronterizos: A12b (tres ejes
   a la vez, si la charla ya enseña `trio.png`), A11 (si la charla ya enseña `j3_feedforward.png`, usar aquí `annex_j1_feedforward.png`), A14 (cinemática:
   aquí solo ecuaciones y puntos; los resultados de `movel` son del bloque de extras) y A6 (protocolo: aquí solo tres órdenes de ejemplo; consola,
   simulador y programas guardados son de extras). A3 repite la Tabla 4 del informe: si la charla la muestra entera, A3 sobra o se queda con las imágenes.
2. **Número de tests.** El informe (Sección 6) dice 52 de firmware y «more than 300» de PC; hoy se cuentan 54 `RUN_TEST` en `firmware\test\` y `pytest`
   recoge 314 en `pc\`. No se han ejecutado hoy. Si se cita, usar 54 y 314 y saber que el informe dice 52.
3. **Pasada al 60 %.** `graficas\INDICE.md` dice que las bajadas finales «duran lo mismo» en las dos pasadas, pero la fase «place» es 7,0 s al 60 % y
   7,8 s al 100 % (`apilado_tiempos.md`). A13 solo usa la pasada del 100 %. Tampoco consta con qué ganancias de J1 y Z se hizo la de 21:45.
4. **Duración del apilado.** 118,8 s (registro), 119,2 s (mensaje del programa) y 116,2 s (tres cubos sin la vuelta a reposo). A13 da 116,2 + 1,9 y
   aclara los 118,8; el título dice «119 s» como el informe.
5. **Tiempo de `home all`.** 62 s (Z referenciando arriba, saliendo de 230 mm), 79 s (segunda pasada del día, desde arriba y referenciando abajo) y
   unos 91 s (las cinco de repetibilidad). `MISSING.md` §8 aún dice que el informe da 79 s; el informe actual da 62 s. No hay tiempo medido saliendo del reposo (125 mm).
6. **Ganancias de simulación.** Las que llevaron J1 y Z (0,0612/0,0419/0,00379 y 0,371/0,919/0,0146) difieren un poco de la fila ITAE del estudio
   (0,06118/0,04182/0,00379 y 0,381/0,9161/0,0152); motivo no encontrado. A9 muestra las del estudio y A10 las realmente usadas.
7. **Etapa 3 de J3 en A11.** El informe la describe como «añadir el término de rozamiento»; el resumen de la placa de ese registro solo refleja
   `minduty` 0. El valor de `kf` de esa etapa no consta en `figure_data.json`.
8. **Impresión real.** Platos, horas y gramos son del plan de laminado (09/11). Impresora, material y tiempos reales sin confirmar por el equipo; el plan
   nombra dos modelos de impresora que no se citan en pantalla por eso.
9. **Presupuesto.** No consta si finales de carrera, fuente, correa y poleas, tornillería, filamento y MB102 los puso el laboratorio. La hoja tiene 2 ejes
   huecos de 12 mm y el CAD 4 varillas; 2 rodamientos 608 frente a 5 en la lista de diseño; la placa ESP32 figura como de 30 pines en la hoja y de 38 en
   `PINOUT.md`. A1 reproduce la hoja tal cual.
10. **Corriente de los motores.** `PENDIENTES_HW.md` menciona «≈ 0,1 A» en una nota del 08/11 y `MISSING.md` dice que no hay ninguna medida de
    corriente ni de temperatura de los drivers. No se usa en ningún anexo; si preguntan, la respuesta es que no está medido.
11. **Origen del `softmin` de Z (12 mm) y de la zona prohibida (37 mm).** El 37 está en el informe; el motivo del 12 (choque por debajo de 8,6 mm)
    solo en documentos anteriores a la calibración. En A7 se deja genérico.
12. **Fotos.** No hay foto del accionador v3, del tensor con la correa, del MB102 montado ni de las calibraciones (metro, folio). Los fotogramas del vídeo
    son de 832 × 464 y de fecha desconocida; no se usan en los anexos. Las únicas fotos reales citadas son `fig\photo_robot.jpg` y
    `fotos_robot\h_final_carrera_j3_1.png`; conviene comprobar a la vista esta última antes de proyectarla.
13. **Planos.** Hay 36 hojas A3 en `docs\anexo_planos\Anexo_Planos_SCARA.pdf`, en español y con dos hojas anteriores a la última revisión (208 y 228).
    No se propone como anexo; si el profesor pide un plano, abrir el PDF.
14. **Fila «27–29 Oct» de A15.** Solo se apoya en las fechas EXIF de dos fotos; no hay nota de sesión de esos días. El índice de fotos dice que en
    la del 27/10 se ve una correa por la abertura del eslabón, y la sesión del 01/12 dice que las correas llegaron ese día: sin aclarar, por eso la fila
    no menciona la correa.
15. **Diferencias sin explicar que pueden preguntar:** recorrido de J3 del CAD (241°) frente al medido (191,3°); recorrido de Z 11 mm mayor que el del
    CAD; ráfagas ocasionales de basura por el puerto serie. Están en `PENDIENTES_HW.md` §0 y no caben en A16; conviene que el orador las conozca.
