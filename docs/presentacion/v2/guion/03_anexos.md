# Guion de los anexos de la presentación (v2, 14/12/2026)

Diapositivas de respaldo, fuera de la charla de 5 minutos (`01_principal.md`). Se abren desde una diapositiva índice interactiva para contestar
preguntas. Texto en pantalla en inglés; notas del orador en español. Rutas relativas a la raíz del proyecto.

Convenciones de este guion:

- Cada número lleva su fuente en la línea «Fuentes» del anexo; todos se han leído en el archivo citado (no en `HECHOS.md`).
- «CAD» = render o dibujo del modelo, no foto. «Simulation» = estudio anterior con la planta 1:30, no el robot.
- Las gráficas de datos se citan en su versión de diapositiva (16:9, inglés, pie con el registro y la etiqueta
  `MEASURED`): `docs\presentacion\v2\assets\graficas\` (doce PNG; ver su `INDICE.md`). Las figuras que solo
  existen en formato de informe (`informe\report_v2\fig\…`) se usan tal cual y se avisa.
- Etiquetas de procedencia en los pies, las mismas que en la charla: **MEASURED**, **SIMULATOR**, **SIMULATION**
  (estudio teórico anterior), **CAD**, **COMPUTED**, **DIAGRAM**. Las vistas añadidas el 14/12 ya las llevan; en los pies de
  A1–A16 escritos antes, «Source: measured on the robot» equivale a MEASURED y «Source: simulation» a SIMULATION:
  unificar al construir.
- Versión anterior de este guion (charla de 10 minutos, 16 anexos): `docs\presentacion\v2\guion\03_anexos_v1.md`.
  En esta versión la charla dura 5 minutos y todo el detalle recae aquí: se mantienen los ids A1–A16, se añaden
  vistas «b/c/d…» y los anexos A17–A20.
- No se usa ninguna foto con GPS (`a_robot_completo_1.jpg`, `a_robot_completo_2.jpg`, `h_final_carrera_z_3.jpg`) ni
  con personas u objetos domésticos (`b_tapa_base_finales_carrera_1.jpg`, `d_codo_abierto_3.png`,
  `b_accionador_j1_antiguo_3.jpg` sin recortar), ni el recorte dudoso `i_modulo_mb102_1.png`.
- No se usa `informe\report_v2\fig\diagram_electronics.png`: es el diagrama antiguo (finales de J3 como 13/18 y
  «5 V (source under revision)»). El vigente es `diagram_wiring.png`.

---

## Índice propuesto (diapositiva índice interactiva)

20 anexos en 6 familias (A1–A16 conservan su id; A17–A20 son nuevos). Cada anexo es una diapositiva con una o
varias vistas («a», «b», «c»…); cada vista lleva un solo elemento principal: una tabla, o una figura con tres viñetas,
o un esquema. Total: 20 anexos, 44 vistas. Los títulos de A1–A16 no cambian (los usan los botones de `01_principal.md`).

En la diapositiva índice van el id y el título en inglés, agrupados por familia, y debajo de cada título sus vistas
como subentradas pulsables (columna «Views»: sin ellas el contenido nuevo no se encuentra). Las columnas «Pregunta que
responde» y «Por qué hace falta» son para el orador y para quien construya la presentación; no van en pantalla.

### Family 1 — Design and cost
| Id | Title (EN) | Views (EN; sub-entries on screen) | Pregunta que responde | Por qué hace falta (una línea) |
|---|---|---|---|---|
| A1 | Full bill of materials | a Actuators, electronics, Z drive · b Bearings, coupling, total | «¿Qué habéis comprado exactamente y qué no está en el presupuesto?» | El presupuesto es requisito; la charla solo da el total. |
| A2 | Transmissions: speed and resolution, calculated and measured | a Calculated against measured · b Speed against PWM and scale checks | «¿De dónde salen las cuentas por grado y por qué Z es tan lento?» | Cálculo que justifica la selección y el punto débil (velocidad). |
| A3 | Design iterations: what failed and what we changed | a (single view) | «¿Qué no funcionó a la primera?» | La charla ya no cuenta ninguna iteración. |
| A4 | 3D printing plan | a (single view) | «¿Cuánto se tarda en imprimir y con qué ajustes?» | Fabricación; dato fuera de la charla. |

### Family 2 — Electronics and firmware
| Id | Title (EN) | Views (EN; sub-entries on screen) | Pregunta que responde | Por qué hace falta |
|---|---|---|---|---|
| A5 | Power architecture and pin map | a Power architecture · b Pin map | «¿Cómo está cableado y por qué hay una fuente aparte?» | Pines y avería de alimentación. |
| A6 | Firmware structure and safety checks | a Two tasks and what stops the robot · b One code base, three targets · c Protections and how each one was checked | «¿Qué código es vuestro, cómo se prueba y qué pasa si algo falla?» | PID propio (requisito); mismo C++ en placa, tests y simulador; protecciones con su estado de prueba. |

### Family 3 — Calibration and homing
| Id | Title (EN) | Views (EN; sub-entries on screen) | Pregunta que responde | Por qué hace falta |
|---|---|---|---|---|
| A7 | Stored parameters and where each one comes from | a Scale, zero and limits · b Motion and control | «¿De dónde sale cada número guardado en el robot?» | Trazabilidad de escalas, límites, ganancias y anticipación. |
| A8 | Homing sequence and repeatability | a Sequence and repeatability · b Zero shift between consecutive homings · c Zero shifts outside the repeatability series | «¿Cuánto repite el cero? ¿Se ha movido alguna vez?» | Homing (requisito), cambio del final de Z y los cuatro desplazamientos fuera de la serie. |

### Family 4 — Control
| Id | Title (EN) | Views (EN; sub-entries on screen) | Pregunta que responde | Por qué hace falta |
|---|---|---|---|---|
| A9 | PID study in simulation against the robot | a Model, tunings and criterion · b What the simulation promised and what the robot did | «¿Hicisteis un estudio teórico? ¿Sirvió?» | Origen de las ganancias iniciales (extra citado en el enunciado). |
| A10 | PID gains before and after: step tests | a (single view) | «¿Qué ganancias había y cuáles hay ahora?» | Ajuste del PID con números por eje. |
| A11 | Feedforward, term by term | a Feedforward, term by term · b The tuning method that worked, in three steps | «¿Cómo se ajustó y qué aporta cada término?» | La charla da solo el resultado (8,9° → 0,5°). |
| A12 | Speed limits and three joints at once | a Where each speed limit comes from · b Three joints at once · c Z and J1 following the profile at full speed | «¿Por qué 40 °/s, 4 mm/s y 49 °/s? ¿Cómo siguen Z y J1?» | Límites del perfil, saturación de J3 y seguimiento de Z y J1. |
| A17 | Measured results at a glance | a (single view) | «Dame todos los resultados en una tabla.» | Tabla única por eje: escalón, seguimiento, tres ejes y apilado. |

### Family 5 — The stacking task
| Id | Title (EN) | Views (EN; sub-entries on screen) | Pregunta que responde | Por qué hace falta |
|---|---|---|---|---|
| A13 | Stacking time, phase by phase | a Time by phase · b Z sets the pace · c How the stacking path is built · d Tracking error during the stacking run · e The stacking runs of 13 December · f 60 % against 100 % speed | «¿En qué se van los 119 s? ¿Con qué error? ¿Cuántas pasadas salieron bien?» | La tarea ya no está en la charla más que como transición a la demo. |
| A14 | Kinematics, singularity and task points | a Forward and inverse kinematics · b Task points · c Straight-line move over 363 mm · d A triangle with straight sides | «¿Cómo pasa de x, y a ángulos? ¿Cuánto se desvía una recta?» | Ecuaciones, puntos, recta y triángulo con `movel`. |
| A20 | Proposed table layout (not tested) | a Same task, more visible motion of J1 and J3 · b What would and would not shorten the task | «¿Se podría hacer más vistoso o más rápido?» | Propuesta calculada, sin probar; hay que decirlo así. |

### Family 6 — Extras and project record
| Id | Title (EN) | Views (EN; sub-entries on screen) | Pregunta que responde | Por qué hace falta |
|---|---|---|---|---|
| A18 | Extras and their status | a (single view) | «¿Qué extras hay y cuáles están probados en el robot?» | Inventario con etiqueta robot / simulador / solo implementado. |
| A19 | Teach pendant: points, programs and telemetry | a Points tab · b Programs tab · c Points stored on the robot, and the telemetry line | «¿Qué más hace la consola? ¿Qué se guarda en la placa?» | Pestañas Puntos y Programas (capturas de simulador), cinco puntos, telemetría. |
| A15 | Project timeline and the commissioning day | a From the first parts to the task · b 13 December, hour by hour | «¿Cuándo se hizo cada cosa?» | Sitúa las medidas (casi todas del 13/12) y las averías. |
| A16 | Limitations and open issues | a (single view) | «¿Qué no está comprobado o resuelto?» | Incluye punta por encoders y apilado lanzado desde el PC. |

### Dónde queda cada hueco señalado por `01_principal.md`

| Hueco | Vista |
|---|---|
| (1) Errores en la pasada de apilado | A13d |
| (2) Tabla de pasadas, 60 % frente a 100 %, 119 s frente a 127 s | A13e, A13f |
| (3) Tablero de extras con su estado | A18 |
| (4) Teach pendant: Puntos, Programas, cinco puntos, telemetría | A19a, A19b, A19c |
| (5) Razonamiento de la trayectoria de la tarea | A13c |
| (6) Método de ajuste y recta velocidad–PWM | A11b |
| (7) Seguimiento de Z y J1 | A12c |
| (8) Tabla única de resultados por eje | A17 |
| (9) Desplazamientos del cero de J1 y J3 | A8c (y fila de A16) |
| (10) Recta y triángulo con `movel` | A14c, A14d |
| (11) Mismo C++ en ESP32, tests y simulador; tests por carpeta | A6b |
| (12) Protecciones con su estado de prueba y el suceso de calado | A6c |
| (13) Punta por encoders; apilado lanzado desde el PC | A16 (filas 2 y 8) |
| Propuesta de disposición de la mesa | A20a, A20b |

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

**Diapositiva A2a (tabla, 3 filas; la fórmula va como subtítulo): Calculated against measured**

Counts per unit = 44 counts per motor turn × 270 (gearbox) ÷ travel per output turn = 11 880 ÷ travel per turn

| Joint | Transmission | Counts per unit | Speed at 37 rpm (no load) | Measured at duty 0.95 | Resolution at the tool |
|---|---|---|---|---|---|
| J1 base | printed ring gear 64/21 | 100.57 per degree | 73 °/s | 48–49 °/s | 0.07 mm at 385 mm |
| J2 column (Z) | lead screw, 8 mm per turn | 1485 per mm | 4.9 mm/s | 4.1 up, 4.5 down mm/s | 0.7 µm |
| J3 elbow | GT2 belt 20/60 | 99.0 per degree | 74 °/s | 57–60 °/s | 0.03 mm at 185 mm |

**Diapositiva A2b (figura + 3 viñetas): Speed against PWM and scale checks**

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

**Diapositiva A5a (esquema + 3 viñetas): Power architecture**

Esquema: `informe\report_v2\fig\diagram_wiring.png` (12 V directo a los drivers; MB102 con regleta de 3,3 V para lógica, encoders y finales, y de 5 V solo para el servo; ESP32 por USB con masa común).

- Why a separate logic supply: with the sensors connected, the board's 5 V pin measured 3.8 V and its 3V3 pin 2.4 V; the servo did not move and the USB link dropped.
- Motor PWM 20 kHz, 10 bits. Switches read HIGH at rest and LOW when pressed. No useful pins are left free.
- STBY of both drivers is tied to VCC: software can release the motors, not cut their power.

**Diapositiva A5b (tabla, 4 filas): pin map**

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

**Diapositiva A6a (un esquema: dos columnas y una franja inferior): Two tasks and what stops the robot**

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

Línea de cierre: The same C++ runs on the ESP32, in the unit tests and in the PC simulator. Automated tests: 54 (firmware) and more than 300 (PC tools).

**Elemento visual:** esquema nuevo de dos tareas (ver «Figuras por generar», G3). Mientras no exista: `informe\report_v2\fig\diagram_loop.png` (lazo de un eje con el supervisor de seguridad; **no dibuja la anticipación**, hay que decirlo o usar G4).

**Pie con la fuente:** Source: firmware structure (`docs/GUIA_CODIGO.md`, `firmware/include/config.h`); report, Sections 4 and 6.

**Notas del orador (ES):** Lo descargado solo da acceso al hardware: el núcleo de Arduino y una librería para contar los encoders. Todo lo que decide es nuestro: PID, anticipación, homing, protecciones, trayectorias y cinemática. Hay dos tareas: la de control, periódica a 200 hercios, y la de fondo, que atiende las órdenes de texto. Si preguntan por la parada de emergencia: por software se sueltan los motores; cortar los 12 voltios es manual.

**Fuentes:** `docs\GUIA_CODIGO.md` §2–§4 (dos tareas, jerarquía de llamadas, qué es descargado), `firmware\include\config.h`
(`CONTROL_HZ` 200, `CONTROL_TASK_CORE` 1, `DEADMAN_MS` 300, `HARD_MAX_DUTY` 0,95, antirrebote de 3 muestras = 15 ms),
`informe\report_v2\sections\06_extras.tex` (párrafo «Safety»: 0,4 s, 300 ms, 37 mm en el pie de la figura, sin corte por hardware).
Tests: 54 `RUN_TEST` contados hoy en `firmware\test\` y 314 recogidos hoy con `pytest --collect-only` en `pc\` (sin ejecutarlos);
`docs\ESTADO_2026-12-13.md` da 54 y 314 pasados el 13/12. El informe (Sección 6, corregido) dice ya 54 y «more than 300».
No se han usado `docs\SEGURIDAD.md` ni `docs\PROTOCOLO.md` para valores: conservan los de fábrica anteriores a la calibración.

### Vistas añadidas a A6

**Diapositiva A6b (esquema): One code base, three targets**

Esquema (un solo dibujo):
- Caja central: «Control code in C++ — Robot, Axis, Pid, Trajectory, Kinematics, Shell — written against a small hardware interface»
- Tres flechas de salida: «ESP32 firmware: the robot» · «Unit tests on the PC: 54 tests» · «PC simulator: the teach pendant connects to it exactly as to the robot»
- Banda lateral, «Firmware tests by folder»: integration 13 · kinematics 9 · parsing 7 · pid 8 · pointstore 5 · programrunner 6 · trajectory 6
- Línea inferior: PC tools: more than 300 tests. Stored programs: the stacking program was run in the simulator; on the robot the three were only read back.

**Elemento visual:** esquema por dibujar (ver «Figuras por generar», G11). Reserva: `docs\imagenes_2026-12-13\interfaz\05_apilar_secuencia_2x4.png` con el rótulo visible **«SIMULATOR (same firmware built for the PC)»** (la charla la usa en su diapositiva 7; aquí solo si hace falta).

**Pie con la fuente:** DIAGRAM drawn from the firmware structure (`docs/GUIA_CODIGO.md`). Test counts: repository, 14/12.

**Notas del orador (ES):** El control está escrito contra una interfaz de hardware pequeña, así que el mismo C++ se compila para la placa, los tests y un simulador al que la consola se conecta igual que al robot. Los arreglos del día 13 pasaron antes por los tests. Hay 54 de firmware; los del PC son 314 recogidos, no ejecutados hoy, por eso en pantalla va «más de 300».

**Fuentes:** recuento propio de hoy de `RUN_TEST` por carpeta en `firmware\test\` (13 + 9 + 7 + 8 + 5 + 6 + 6 = 54; coincide con `02_extras.md` E4); `pytest --collect-only` de hoy en `pc\`: 314 recogidos, no ejecutados; `informe\report_v2\sections\06_extras.tex` l.39 (ya dice 54 y «more than 300») y párrafo «Simulator and digital twin»; `docs\GUIA_CODIGO.md` §5 (`Hal.h` separa el control del hardware); `informe\report_v2\MISSING.md` §2 (programas solo leídos de vuelta en el robot).

**Diapositiva A6c (tabla, 8 filas): Protections and how each one was checked**

| Protection | What it does | Checked on |
|---|---|---|
| Stall detection | duty applied and no encoder motion for 0.4 s → fault, motors released | **ROBOT** — it fired on 13/12 at 19:26 |
| Software limits | out-of-range targets refused; warning near a limit | **ROBOT** — active (limits and warning in the real screenshot); no log of a refused target |
| Homing direction check | homing fails if the opposite switch is met first | **ROBOT** — it fired when Z homing started on its top switch (13/12, 19:50); the firmware was then changed to tolerate that start, checked in the **SIMULATOR** only |
| Start disabled, STOP and Esc, jog dead-man (300 ms) | nothing moves without enable; stop from any channel | **SIMULATOR** — no log of STOP pressed on the robot |
| No homing without a switch | homing is not started if the home switch reads as unplugged | **SIMULATOR** — added after the fault of 19:26, not provoked on the robot |
| Keep-out zone over the base (below 37 mm); singularity (3°) | Cartesian targets refused | **SIMULATOR** — unit tests |
| Following error; watchdog on the control task | fault or stop | **IMPLEMENTED**, not tested |
| Hardware emergency stop | — | **none**: the 12 V supply is cut by hand |

Línea al pie (tipografía de consola, rotulada «robot log, 13/12»): `19:26:21 evt j1 stall -121.7 -0.25` · `evt j1 fault reason=stall` · `19:28:40 # j1 min gpio=23 "J1 inicio" … conectado=NO`

**Elemento visual:** solo tabla. Reserva: `docs\imagenes_2026-12-13\interfaz\06c_mover_parada_emergencia.png` y `docs\imagenes_2026-12-13\interfaz\06d_consola_parada_emergencia.png`, ambas con el rótulo visible **«SIMULATOR»**.

**Pie con la fuente:** Stall event: MEASURED, robot log `home_all.log`, 13/12 19:26. Status column: robot logs of 13/12 and the simulator; screenshots, if shown: SIMULATOR.

**Notas del orador (ES):** La derecha dice dónde se ha visto actuar cada protección. El calado actuó de verdad: al montar la pinza, el final de inicio de J1 quedó sin señal, el homing no paró, la base giró unos 121 grados y fue el calado quien soltó el motor. Después añadimos la comprobación de final desconectado, probada solo en simulador. El vigilante y el error de seguimiento están programados, sin prueba.

**Fuentes:** `datos\raw\2026-12-13_pruebas\home_all.log` l.317–318 (evento de calado) y l.331 (`lim`: «J1 inicio … conectado=NO», 19:28:40), leídos hoy; l.117 (`stallms=400`). Causa: `docs\ESTADO_2026-12-13.md`, bloque 19:20–19:52 («final J1 inicio sin señal: el homing de J1 no paró, giró 121° y solo lo detuvo el calado»; `wrong_dir` de Z al empezar pisando el final superior) y bloque 20:30 (`no_switch` y los otros arreglos «solo probados en el simulador»). Estado de las filas 2, 4, 6 y 7: `docs\presentacion\v2\guion\02_extras.md` §1, filas 12, 13, 15 y 16 (no lo he vuelto a comprobar en el código). 37 mm y 3°: `informe\report_v2\sections\06_extras.tex`. El mismo registro tiene otro calado de J1 a las 19:21:15 (`stall -0 -0.4`), sin giro; su causa no consta de forma expresa y no se cita en pantalla.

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

**Diapositiva A8a (figura + 3 viñetas): Sequence and repeatability**

Figura: `docs\presentacion\v2\assets\graficas\homing_repetibilidad.png` (desplazamiento del cero entre homings consecutivos).

- Each joint: approach the switch, back off until it releases, approach again slowly, take the zero at that edge.
- `home all`: lift Z 20 mm with the encoder alone → home J1, then J3, go to 180° and 0° → home Z upwards, come down to 125 mm. 62 s starting with Z near the top.
- Z zero: up to 3.15 mm of shift on the bottom switch, 0.20 mm on the top one. The change was one parameter; the switch position (253.9 mm) was read in the existing coordinates, so every stored height kept its value.

**Diapositiva A8b (tabla, 4 filas): zero shift between consecutive homings**

| Axis and home switch | Runs | Zero shifts | Largest |
|---|---|---|---|
| J1, start switch | 5 | 0.00, 0.00, 0.00, 0.04, 0.01° | 0.04° |
| J3, start switch | 5 | −0.02, 0.03, −0.04, 0.00, −0.01° | 0.04° |
| Z, bottom switch (before) | 5 | 3.06, −1.40, −1.26, 3.15, −2.17 mm | 3.15 mm |
| Z, top switch (now) | 6 | 0.20, 0.02, −0.20, 0.14, −0.05, 0.02 mm | 0.20 mm |

**Elemento visual:** A8a: `docs\presentacion\v2\assets\graficas\homing_repetibilidad.png`; A8b: solo tabla. Reserva (CAD): `docs\imagenes_2026-12-13\cad\02e_limit_switch_z_top.png`. Foto real utilizable (sin GPS, sin personas): `docs\imagenes_2026-12-13\fotos_robot\h_final_carrera_j3_1.png` (módulo de J3, 13/12).

**Pie con la fuente:** Source: measured on the robot, 13/12; logs `home_all_repetibilidad.log` and `home_j2_arriba_repetibilidad.log`.

**Notas del orador (ES):** Con el final inferior, el cero de Z se movía hasta 3 milímetros entre un homing y otro; con el superior, 0,2. El encoder era el mismo, así que el fallo estaba en el final inferior, y no hemos investigado por qué. Si preguntan por el tiempo: 62 segundos con Z cerca de arriba; las cinco pasadas de repetibilidad, con Z aún referenciando abajo, duraron unos 91 cada una.

**Fuentes:** `docs\imagenes_2026-12-13\graficas\numeros_homing.json` (los cuatro juegos de desplazamientos, máximos, 89,9–91,5 s),
`informe\report_v2\sections\03_sensors.tex` (secuencia, 62 s con `home_all_z_arriba.log`, 253,9 mm, tiempo límite de 30 s y de 180 s en Z,
calado en 0,4 s), `docs\ESTADO_2026-12-13.md` (62 s saliendo de Z 230). Aviso: en las primeras dos pasadas del día el cero de J1 se
movió −2,2° y +0,7°, y más tarde +1,15° (22:04) y el de J3 −5,87° (tras la pasada fallida): van en A16, no aquí.

### Vista añadida a A8

**Diapositiva A8c (tabla, 5 filas): Zero shifts outside the repeatability series**

| When (13/12) | Joint | Zero shift at homing | Context |
|---|---|---|---|
| 18:19 | J1 | −2.23° | first `home all` of the day |
| 18:21 | J1 | +0.71° | second `home all` |
| 20:30–21:10 | J1 and J3 | at most 0.04° | five consecutive `home all` (A8b) |
| 21:54 | J3 | −5.87° | after the failed stacking run of 21:51 (a cube stayed stuck to the gripper); about one tooth of the 60-tooth pulley; belt jump suspected, not confirmed |
| 22:04 | J1 | +1.15° | before the last stacking run; cause not found |

Línea al pie: The shift is the value the firmware reports at each homing, relative to the previous zero. The task places were marked with the robot, so they depend on this repeatability and not on the accuracy of the model.

**Elemento visual:** solo tabla.

**Pie con la fuente:** MEASURED on the robot, 13/12; logs `home_all.log` and `puntos_ensenados.log`.

**Notas del orador (ES):** La serie de cinco homings repite cuatro centésimas de grado, pero ese día vimos cuatro desplazamientos mayores. Los dos primeros de J1 son de la primera puesta en marcha. El de J3 vino tras la pasada en la que un cubo se quedó pegado; equivale a un diente de la polea, y sospechamos de la correa sin haberlo confirmado. El último de J1 no tiene causa conocida.

**Fuentes:** `datos\raw\2026-12-13_pruebas\home_all.log` l.27 (`shift=-2.2273`, 18:19:00) y l.75 (`shift=0.7060`, 18:21:22); `puntos_ensenados.log` l.154 (`evt j3 home_done … shift=-5.8687`, 21:54:36) y l.229 (`evt j1 home_done … shift=1.1534`, 22:04:30), leídos hoy; `informe\report_v2\sections\07_task.tex` (párrafo «Result»: hipótesis de la correa, causa de J1 no encontrada); `graficas\numeros_homing.json` (0,04°). Comprobación propia: 360°/60 = 6° por diente.

---

## A9 — PID study in simulation against the robot

**Título en pantalla:** PID study in simulation (earlier model) against the robot

**Diapositiva A9a (figura + 3 viñetas): Model, tunings and criterion**

Figura: `informe\report_v2\fig\sim_pid_j1.png` — rotular en la diapositiva **«Simulation, earlier model (1:30 gearbox)»** (la imagen ya trae la marca de agua «SIMULATION» y los rótulos en inglés; comprobado abriéndola).

- Model of a joint in position: integrator, first-order lag and delay, G(s) = K·e^(−Ls) / (s(τs + 1)), with the saturation, dead band and minimum duty of the firmware.
- Four tunings compared: by hand, SIMC, Ziegler–Nichols and an optimisation of ITAE. Criterion: overshoot ≤ 2 %, tip error ≤ 1 mm, then lowest ITAE.
- The plant used catalogue values (1:30 gearbox; the real one is 1:270). The study gave the starting gains and the method, not the response of this robot, and it was not repeated with the measured plant.

**Diapositiva A9b (tabla, 3 filas): what the simulation promised and what the robot did**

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

**Elemento visual:** solo tabla. Reserva (segunda vista): `docs\presentacion\v2\assets\graficas\j1_z_step.png` (escalones de J1 y Z con tres juegos de ganancias), `informe\report_v2\fig\j3_step.png` (J3, 08/12) y `informe\report_v2\fig\annex_j1_pid.png` (rampas de J1 con Z a 230 mm y pinza montada: 0,81° → 0,31°).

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

**Diapositiva A11a (tabla, 6 filas; la ecuación va como subtítulo y la figura queda como reserva): Feedforward, term by term**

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

**Elemento visual:** solo tabla. Reserva (segunda vista): `docs\presentacion\v2\assets\graficas\j3_feedforward.png` (error de seguimiento de J3 en las cuatro etapas), `informe\report_v2\fig\annex_j1_feedforward.png` (J1 con la primera anticipación y con la final).

**Pie con la fuente:** Source: measured on the robot, 13/12; logs `j3_ajuste/01_base`, `03_kv`, `04_ff`, `05_fino`; `j1_lazo_cerrado.log` and `j1_lazo_cerrado_kv0.022.log`.

**Notas del orador (ES):** Empezamos por el PID y escalones, y al pedirle al codo que siguiera una referencia en movimiento el error era de varios grados con cualquier PID. Solo desapareció al completar la anticipación término a término: velocidad, rozamiento y aceleración. Por eso Z y J1 se ajustaron al revés, primero la anticipación. Con Z moviéndose a la vez a PWM 0,95, el error de J3 fue el mismo.

**Fuentes:** `informe\report_v2\fig\figure_data.json` (`j3_ff`: 8,87/2,06; 3,06/1,58; 1,81/0,93; 0,52/0,18; kv 0,0123, 0,0163, 0,0158, ka 0,0012;
amplitud 36,8°, pico 46,4 °/s; `j1_ff`: 2,909 y 0,673), `sections\04_pid.tex` (ecuación, método en tres pasos, kv 0,019 → 0,022 y ka,
Tabla `tab:gains` con el ajuste de la recta: J1 0,0196/0,00; Z 0,225/0,03; J3 0,0149/0,075), `sections\05_curves.tex` (descripción de las
cuatro etapas y factor 1,22). La etapa 3 se identifica como «término de rozamiento» por el texto del informe; el resumen de la placa de
ese registro solo muestra `minduty` 0 (no imprime `kf`).

### Vista añadida a A11

**Diapositiva A11b (figura + 3 viñetas): The tuning method that worked, in three steps**

Figura: `informe\report_v2\fig\speed_pwm.png` (velocidad en régimen frente a PWM en lazo abierto, los tres ejes y los dos sentidos).

- Step 1 — open loop: a constant duty in both directions; the steady speed is read from the encoder.
- Step 2 — feedforward from that line: its slope is kv and its intercept is the dry friction kf (fit: J1 0.0196 and 0.00; Z going up 0.225 and 0.03; J3 0.0149 and 0.075). The profile speed and acceleration are set to what the axis follows below the duty limit.
- Step 3 — PID on what is left, looking at the tracking error and at the stop; kv, kf and ka are trimmed on the same plot (stored: J1 0.022 / 0.02 / 0.0015; Z 0.22 / 0.04 / 0; J3 0.0193 / 0.06 / 0.00147).

**Elemento visual:** `informe\report_v2\fig\speed_pwm.png` (formato de informe; la versión 16:9 está en «Figuras por generar», G9).

**Pie con la fuente:** MEASURED on the robot; logs `z_velocidades.log`, `j1_finales.log`, `j1_velocidades.log` (13/12) and `j3_dinamica_095.log` (08/12). J3 angles rescaled to the calibrated scale.

**Notas del orador (ES):** El método que funcionó tiene tres pasos por eje. Primero, velocidad frente a PWM en lazo abierto. Segundo, de esa recta salen la ganancia de velocidad y el rozamiento de la anticipación, y también hasta qué velocidad puede seguir el eje. Tercero, el PID corrige lo que queda. Z baja más rápido que sube por la gravedad, y J3 necesita un PWM mínimo para arrancar.

**Fuentes:** `informe\report_v2\sections\04_pid.tex` (método en tres pasos; Tabla `tab:gains`: ajuste de la recta y valores guardados; pie de la Figura `fig:speedpwm` con los registros), `informe\report_v2\fig\figure_data.json` (`z_speed.fit_up` 0,2248 / 0,034; `j1_speed.fit` 0,0196 / −0,004; `j3_speed.fit` 0,0149 / 0,075), `docs\CALIBRACION.md` §0.

---

## A12 — Speed limits and three joints at once

**Título en pantalla:** Why 40 °/s, 4 mm/s and 49 °/s — and the three joints at once

**Diapositiva A12a (figura + 3 viñetas): where each speed limit comes from**

Figura: `informe\report_v2\fig\annex_j3_speeds.png` (J3: error y PWM frente a la velocidad de pico).

- Z: at duty 0.95 it reaches 4.07 mm/s going up and 4.46 going down, hence 4.0 mm/s. In closed loop (simulation PID gains) it runs its working stroke in 58.7 s each way at a mean duty of 0.87 up and 0.82 down, with 0.34 mm of maximum error: little margin left.
- J3: the error stays near 0.4–0.5° up to 57 °/s, but from about 49 °/s the duty reaches the 0.95 limit; hence 49 °/s.
- J1: 48–49 °/s at duty 0.95 in open loop; the profile is set to 40 °/s.

**Diapositiva A12b (tabla de 3 filas): three joints at once**

| Speed | Max error J1 | Max error Z | Max error J3 | Max duty J1 / Z / J3 | Moving time |
|---|---|---|---|---|---|
| 30 % | 0.55° | 0.20 mm | 0.74° | 0.17 / 0.39 / 0.54 | 136.6 s |
| 60 % | 0.73° | 0.23 mm | 0.71° | 0.33 / 0.65 / 0.95 | 69.0 s |
| 100 % | 0.65° | 0.42 mm | 2.24° | 0.60 / 0.95 / 0.95 | 42.1 s |

Línea al pie: Lap of eight synchronised joint moves with the gripper opening and closing; no move failed. The 2.24° of J3 appear only in the two moves without Z travel, where J3 runs at its top speed with its duty saturated. Measured with the simulation PID gains of J1 and Z, before the tuned ones were stored.

Reserva de A12a (tabla, si piden el detalle de Z): open-loop speed of Z at duty 0.45 / 0.55 / 0.65 / 0.80 / 0.95 — up 1.85 / 2.30 / 2.73 / 3.42 / 4.07 mm/s; down 1.96 / 2.45 / 2.92 / 3.69 / 4.46 mm/s.

**Elemento visual:** A12a: `informe\report_v2\fig\annex_j3_speeds.png`; reserva `docs\presentacion\v2\assets\graficas\tracking.png` y `informe\report_v2\fig\annex_j3_profile.png`. A12b: `docs\presentacion\v2\assets\graficas\trio.png`.

**Pie con la fuente:** Source: measured on the robot, 13/12; logs `z_velocidades.log`, `z_recorrido_completo_vmax4b.log`, `j3_ajuste/06_velocidades.log`, `trio_largo.log`.

**Notas del orador (ES):** Los límites del perfil son lo que cada eje sigue sin pasar del 95 por ciento de PWM. Z va casi al límite todo el recorrido. En la prueba de tres ejes, el error grande de J3 sale solo cuando no hay recorrido de Z y el codo va a su velocidad máxima. Esa prueba es con las ganancias de simulación en J1 y Z.

**Fuentes:** `informe\report_v2\annexes\d_curves.tex` (Tabla `tab:zspeed`; pie de `fig:j3speeds`: 0,4–0,5° hasta 57 °/s, 0,95 desde unos 49 °/s),
`fig\figure_data.json` (`z_speed`; `z_track`: 58,7 s, 0,338 mm, 0,87 y 0,82; `j3_speeds`: PWM 0,70 a 32,7 °/s, 0,85–0,86 a 41,1, 0,95 desde
49,05; `j1_speed`: 47,6 y 49,2 °/s a 0,95; `trio`: las tres filas completas), `sections\05_curves.tex` (ocho movimientos, sin fallos, dónde
aparecen los 2,2°; qué ganancias se usaron).

### Vista añadida a A12

**Diapositiva A12c (figura + 3 viñetas): Z and J1 following the profile at full speed**

Figura: `docs\presentacion\v2\assets\graficas\tracking.png` (Z y J1: referencia, posición y error).

- Z: 12 ↔ 246.6 mm at 4.0 mm/s, 58.7 s each way. Maximum error 0.34 mm going up and 0.20 mm going down, at a mean duty of 0.87 and 0.82.
- J1: 152 ↔ 199° at 40 °/s, about 1.3 s per crossing. Maximum error 0.67°; at rest it stays 0.18° from the target, inside its 0.2° dead band (about 1.2 mm at the tip of the stretched arm).
- Both measured with the final feedforward and the simulation PID gains. The same J1 ramps, repeated with Z at 230 mm and the gripper mounted, gave 0.81° with those gains and 0.31° with the gains stored later; the Z stroke was not repeated.

**Elemento visual:** `docs\presentacion\v2\assets\graficas\tracking.png`.

**Pie con la fuente:** MEASURED on the robot, 13/12; logs `z_recorrido_completo_vmax4b.log` and `j1_lazo_cerrado_kv0.022.log`.

**Notas del orador (ES):** Z recorre su carrera útil a velocidad máxima y J1 cruza su ventana a 40 grados por segundo. El error de Z no pasa de un tercio de milímetro. J1 se queda a 0,18 grados del destino al parar porque su zona muerta es de 0,2. Son con las ganancias de simulación; repetidas con la pinza montada, las rampas de J1 dieron 0,81 grados con esas y 0,31 con las guardadas después.

**Fuentes:** `informe\report_v2\fig\figure_data.json` (`z_track`: 0,338 y 0,199 mm, 58,7 s, 0,87 y 0,82; `j1_track`: 0,673°; `j1_pid`: 0,81° y 0,31°), `informe\report_v2\sections\05_curves.tex` (47° en unos 1,3 s, 0,18°, zona muerta 0,2° ≈ 1,2 mm en la punta; qué ganancias se usaron), `docs\presentacion\v2\assets\graficas\INDICE.md` (qué muestra `tracking.png`).

---

## A13 — Stacking time, phase by phase

**Título en pantalla:** Stacking at 100 %: where the 119 s go

**Diapositiva A13a (tabla, 7 filas): Time by phase**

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

**Diapositiva A13b (figura + 3 viñetas): Z sets the pace**

Figura: `docs\presentacion\v2\assets\graficas\apilado_velocidades.png` (velocidad de cada eje frente a su límite).

- Z is moving during 92 % of the run and at 95 % or more of its speed limit during 59 %.
- J1 never exceeds 2.8 °/s, 7 % of its limit; J3 reaches its limit during 6 % of the run.
- The three phases that move only Z (lower, place, retreat) add up to 67.0 s, 58 % of the 116.2 s.

**Elemento visual:** A13a: solo tabla (reserva: `docs\presentacion\v2\assets\graficas\apilado_xy_fases.png`, que trae las mismas barras por fase y la trayectoria en planta). A13b: `docs\presentacion\v2\assets\graficas\apilado_velocidades.png`.

**Pie con la fuente:** Source: measured on the robot, 13/12; log `apilar_2206.log`, robot clock, samples every 20 ms. Tip positions and speeds come from the encoders.

**Notas del orador (ES):** Las fases que solo mueven Z, bajar, posar y retirar, suman 67 segundos de 116. Además el transporte crece de 5 a 16 segundos porque el cubo se suelta cada vez más alto y es Z quien marca la duración del movimiento conjunto. J1 no pasa del 7 por ciento de su velocidad. Para ir más rápido habría que cambiar el husillo o la reductora de Z, no el control.

**Fuentes:** `docs\imagenes_2026-12-13\graficas\apilado_tiempos.md` (tabla de fases, definición de cada fase, ±0,06 s, 116,2 / 1,9 / 118,8 s),
`graficas\numeros_apilado.json` (`phases_100`; `speed`: Z 91,8 % y 58,5 %, J1 pico 2,75 °/s, J3 5,9 %), `graficas\INDICE.md` (redondeos 92 %, 59 %,
7 %, 6 %). Cálculo propio, mostrado: 23,5 + 23,3 + 20,2 = 67,0 s; 67,0 / 116,2 = 57,7 %. Alturas de suelta 25, 50 y 75 mm:
`informe\report_v2\sections\07_task.tex`. La frase «habría que cambiar el husillo o la reductora» es una conclusión del guion a partir de
la Tabla 1 del informe (velocidad sin carga 4,9 mm/s), no una prueba hecha.

### Vistas añadidas a A13

**Diapositiva A13c (figura + 3 viñetas): How the stacking path is built**

Figura: `docs\presentacion\v2\assets\graficas\apilado_ejes.png` (J1, Z y J3 frente al tiempo en la pasada de 22:06, con la banda de fases y sombreado el tramo con el cubo en la pinza).

- Order 3, 2, 1: the farthest cube first, so that a carried cube never passes over one still waiting.
- Between points, one joint move of the three axes at full speed, straight to a point just above the target. No common travel height: every millimetre of Z costs 0.25 s.
- Only four short segments move Z alone: 23 mm down over the cube (the last 6 mm at reduced speed), 8 mm to lift it off its support, 12 mm onto the pile at half speed, 26 mm to take the fingers out. The gripper opens in 3° steps over about 1 s so as not to disturb the pile.

**Elemento visual:** `docs\presentacion\v2\assets\graficas\apilado_ejes.png`. Reserva: `docs\presentacion\v2\assets\graficas\apilado_xy_fases.png` (trayectoria en planta; la charla la usa en su diapositiva 8).

**Pie con la fuente:** MEASURED on the robot, 13/12, run of 22:06; log `apilar_2206.log`. The run was launched from the PC (`scripts/consola/apilar.py`).

**Notas del orador (ES):** La trayectoria está pensada alrededor de Z, el eje lento. No hay altura de paso común: cada traslado va directo a un punto justo encima del destino, con los tres ejes a la vez. Z solo se mueve sola en cuatro tramos cortos por cubo. Se empieza por el cubo más lejano para no pasar con un cubo sobre otro. La pinza abre despacio para no mover la pila.

**Fuentes:** `informe\report_v2\sections\07_task.tex` (párrafo «Trajectory»: orden, 0,25 s por mm, 23 / 8 / 12 / 26 mm, media velocidad, pasos de 3° en 1 s), `scripts\consola\apilar.py` l.30–39 (`PICK_APP` 23, `LIFT` 8, `PILE_APP` 12, `RETREAT` 26, `FINE` 6), `docs\imagenes_2026-12-13\graficas\apilado_tiempos.md` (Z 48 → 31 a la velocidad de la pasada y 31 → 25 al 50 %).

**Diapositiva A13d (figura + 3 viñetas): Tracking error during the stacking run**

Figura: `docs\presentacion\v2\assets\graficas\apilado_error.png` (error de seguimiento de los tres ejes, con el máximo marcado).

- Maximum error in the whole run: J1 0.38°, Z 0.37 mm, J3 1.51° (at the start of the joint move with the first cube; the duty of J3 reaches the 0.95 limit during the run).
- At the six instants where the gripper closes or opens: at most 0.20° in J1, 0.16 mm in Z and 0.16° in J3.
- With the robot stopped: J1 within 0.33°, Z within 0.29 mm, J3 within 0.19°. Error means reference minus encoder; nothing was measured from outside.

**Elemento visual:** `docs\presentacion\v2\assets\graficas\apilado_error.png`.

**Pie con la fuente:** MEASURED on the robot, 13/12, run of 22:06 at 100 % speed; log `apilar_2206.log`. Made with the J1 and Z gains stored at 21:59.

**Notas del orador (ES):** El error que importa para apilar es el de coger y soltar, y ahí los tres ejes están dentro de dos décimas de grado y de milímetro. El grado y medio de J3 aparece al arrancar un traslado. J1 conserva unas dos décimas de grado en parado, que es su zona muerta. Todo es error respecto de la referencia, medido con los encoders.

**Fuentes:** `docs\imagenes_2026-12-13\graficas\numeros_apilado.json` (`max_err`: 0,38° en t = 36,94 s; 0,368 mm en 70,86 s; 1,507° en 17,8 s; `max_abs_state_READY` 0,334 / 0,291 / 0,192; `err_at_grip`: máximos en valor absoluto 0,197° / 0,155 mm / 0,157°; `logs.max_abs_duty` 0,12 / 0,95 / 0,95), `docs\imagenes_2026-12-13\graficas\INDICE.md` (el máximo de J3 es el arranque del `movej` con el primer cubo; error fijo de J1 de unos 0,2°), `informe\report_v2\annexes\d_curves.tex` (ganancias de las 21:59).

**Diapositiva A13e (tabla, 5 filas): The stacking runs of 13 December**

| Run (start) | Speed | Z at the start | Total time | Result |
|---|---|---|---|---|
| 21:45 | 60 % | 70 mm | 169 s | three cubes stacked |
| 21:51 | 100 % | 101 mm | 127 s | failed: a cube stayed stuck to the gripper |
| 21:55 | 100 % | 101 mm | 127 s | completed; result not recorded |
| 22:01, 22:05 | 100 % | — | — | cancelled |
| 22:06 | 100 % | 70 mm | 119 s | three cubes stacked |

Línea al pie: 119 s against 127 s is the starting height, not the gains: the 127 s runs started with Z 31 mm higher, and 31 mm at 4 mm/s is about 8 s. All runs were launched from the PC with `scripts/consola/apilar.py`. The J1 and Z gains tuned on the robot were stored at 21:59; which gains the earlier runs used is not recorded.

**Elemento visual:** solo tabla.

**Pie con la fuente:** MEASURED on the robot, 13/12; logs `apilar_2145.log` to `apilar_2206.log`; results as seen by the team.

**Notas del orador (ES):** Hubo dos pasadas buenas confirmadas: una al 60 por ciento y la última al cien. La de las 21:51 falló porque un cubo se quedó pegado a la pinza; de la de 21:55 no apuntamos el resultado y no decimos ni que fue buena ni mala. Los ocho segundos entre 119 y 127 no son mérito de las ganancias: esas pasadas salieron con Z 31 milímetros más alta.

**Fuentes:** `informe\report_v2\sections\07_task.tex` (Tabla `tab:task` y su pie: «The 127 s runs started with Z 31 mm higher»), `datos\raw\2026-12-13_pruebas\apilar_2145.log`, `apilar_2151.log`, `apilar_2155.log`, `apilar_2206.log` (primera muestra de cada uno, leída hoy: Z = 69,9 / 100,9 / 100,9 / 70,1 mm; mensajes «hecho en 169.3 / 126.9 / 127.0 / 119.2 s»), `informe\report_v2\MISSING.md` §2 y §8 (resultado de 21:55 y ganancias de las primeras pasadas sin registrar; causa de la diferencia), `docs\ESTADO_2026-12-13.md`. Cálculo propio: 31 mm ÷ 4 mm/s = 7,75 s.

**Diapositiva A13f (figura + 3 viñetas): 60 % against 100 % speed**

Figura: `docs\presentacion\v2\assets\graficas\apilado_comparacion.png` (Z frente al tiempo en las dos pasadas buenas y tiempo por cubo).

- Per cube: 46.9, 50.4 and 67.7 s at 60 %; 33.9, 35.9 and 46.4 s at 100 %. Three cubes: 165.1 s against 116.2 s, 30 % less.
- The saving is smaller than the change of speed because the gripper times are fixed and the placing segment runs at half speed in both (7.0 and 7.8 s per cube).
- Largest errors at 60 %: 0.92°, 0.24 mm and 0.50°; at 100 %: 0.38°, 0.37 mm and 1.51°. The gains of J1 and Z in the 60 % run are not recorded.

**Elemento visual:** `docs\presentacion\v2\assets\graficas\apilado_comparacion.png`.

**Pie con la fuente:** MEASURED on the robot, 13/12; logs `apilar_2145.log` (60 %) and `apilar_2206.log` (100 %).

**Notas del orador (ES):** Pasar del 60 al 100 por ciento ahorra un 30 por ciento, no un 40, porque hay tramos que no dependen de la velocidad pedida: la pinza y el posado a media velocidad. Si preguntan por qué J1 tiene más error al 60: no sabemos con qué ganancias se hizo esa pasada, porque las nuevas se guardaron después, así que no sacamos conclusiones de esa diferencia.

**Fuentes:** `docs\imagenes_2026-12-13\graficas\numeros_apilado.json` (`compare`: por cubo y totales; `max_err_60`: 0,915 / 0,238 / 0,503; `phases_60` y `phases_100`: `place` 6,98–7,0 s y 7,76–7,78 s), `docs\imagenes_2026-12-13\graficas\apilado_tiempos.md`. Cálculo propio: 1 − 116,2/165,1 = 29,6 %. La segunda viñeta (por qué el ahorro es menor que el cambio de velocidad) es una lectura del guion a partir de las fases, no un análisis hecho. Aviso: `graficas\INDICE.md` dice que las bajadas finales «duran lo mismo» en las dos pasadas; los datos dan 7,0 y 7,8 s (ver dudas).

---

## A14 — Kinematics, singularity and task points

**Título en pantalla:** Kinematics on the microcontroller

**Diapositiva A14a (figura + 3 viñetas; las ecuaciones van como subtítulo bajo la figura): Forward and inverse kinematics**

Figura: `docs\imagenes_2026-12-13\cad\04_task_layout_plan.png` (dibujo 2D en planta, rótulos en inglés: brazo en la cogida 3 con codo + y en la pila con codo −).

Forward: x = L1·cos θ1 + L3·cos(θ1 + θ3) · y = L1·sin θ1 + L3·sin(θ1 + θ3) · z = d2 + z0
Inverse: θ3 = ± arccos[(x² + y² − L1² − L3²) / (2·L1·L3)] · θ1 = atan2(y, x) − atan2(L3·sin θ3, L1 + L3·cos θ3)
L1 = 200 mm, L3 = 184.98 mm (joint 3 to the centre of the gripper)

- The two signs of θ3 are the two elbow sides: the picks use one and the pile the other; a Cartesian move keeps the current side.
- Singularity: det J = L1·L3·sin θ3 vanishes with the arm stretched; Cartesian moves are refused within 3° of that pose.
- Solved at every control tick (200 Hz) on the ESP32, which is what allows straight-line moves and Cartesian jog.

**Diapositiva A14b (tabla de 4 filas): task points**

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

### Vistas añadidas a A14

**Diapositiva A14c (figura + 3 viñetas): Straight-line move over 363 mm**

Figura: `docs\presentacion\v2\assets\graficas\movel_recta.png` (trayectoria en planta con `movel` y con `movej`, y desviación perpendicular a lo largo de la recta).

- Longest line that fits inside the joint limits: 363 mm, from (−376, 80) to (−222, −249) mm and back.
- With `movel` the tip stays within 2.9 mm of the line (2.0 mm on the way out; about 1.0 mm RMS). The path the planner asks for is within 0.03 mm: the deviation is tracking error of the joints.
- Between the same two points with `movej` the tip leaves the line by 60 mm. The price is time: 13.9 and 14.1 s per leg against about 1.4 s.

**Elemento visual:** `docs\presentacion\v2\assets\graficas\movel_recta.png` (la charla la enseña en su diapositiva 6; aquí está con el detalle).

**Pie con la fuente:** MEASURED on the robot, 13/12; log `movel_demo_2215.log`. Tip position computed from the encoders, not measured from outside.

**Notas del orador (ES):** Con el movimiento articular la punta hace un arco de seis centímetros. Con el lineal, la placa resuelve la cinemática inversa en cada ciclo y la punta queda a menos de tres milímetros de la recta. La trayectoria pedida es recta a tres centésimas; lo demás es error de seguimiento. Es diez veces más lento. La desviación sale de los encoders, no incluye holguras ni flexión.

**Fuentes:** `docs\imagenes_2026-12-13\graficas\numeros_movel.json` (`movel_demo_2215.log`: `line_mm` 363,2; A y B; `legs`: 1,97 y 2,86 mm, eficaz 0,99 y 1,08 mm, referencia ≤ 0,03 mm, 13,88 y 14,08 s; `movej` 59,74 y 58,70 mm, 1,36 y 1,46 s), `informe\report_v2\sections\06_extras.tex` l.33 (13,9 s y 1,4 s, ya corregido), `docs\imagenes_2026-12-13\graficas\INDICE.md` (la desviación es error de seguimiento proyectado en la punta; no incluye holguras ni flexión).

**Diapositiva A14d (figura + 3 viñetas): A triangle with straight sides**

Figura: `docs\presentacion\v2\assets\graficas\movel_triangulo.png` (triángulo con `movel` y con `movej`, y desviación en cada lado).

- Vertices at (−350, −100), (−250, −200) and (−345, −160) mm; sides of 141, 103 and 60 mm.
- With `movel`: at most 2.75 mm off the sides (0.90, 2.75 and 0.60 mm per side), in 4.0, 3.1 and 2.0 s.
- With `movej` between the same vertices: up to 13.0 mm off (11.5, 13.0 and 2.8 mm), in 0.9, 1.3 and 0.6 s.

**Elemento visual:** `docs\presentacion\v2\assets\graficas\movel_triangulo.png`.

**Pie con la fuente:** MEASURED on the robot, 13/12; log `movel_demo_2213.log`. Tip position computed from the encoders, not measured from outside.

**Notas del orador (ES):** Es la misma prueba con una figura cerrada. Dos de los vértices son puntos de cogida de la tarea. Con el movimiento lineal los tres lados salen rectos dentro de menos de tres milímetros; con el articular, el lado largo se comba más de un centímetro. Cuanto más corto es el lado, menos se nota la diferencia: en el de seis centímetros el articular solo se desvía 2,8 milímetros.

**Fuentes:** `docs\imagenes_2026-12-13\graficas\numeros_movel.json` (`movel_demo_2213.log`: `vertices`, `side_lengths_mm` 141,4 / 103,1 / 60,2; `legs`: `max_abs_dev_mm` y `moving_s` de los seis tramos; `movel_max_abs_dev_mm` 2,75; `movej_max_abs_dev_mm` 12,99). Los vértices (−350, −100) y (−250, −200) coinciden con las cogidas 3 y 1 de la tabla de A14b.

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
| Tip positions come from the encoders | forward kinematics of the joint readings; nothing was measured from outside | measure the tip on the table with a ruler or a printed grid |
| Z is slow (4 mm/s) and works near the duty limit | set by the 8 mm screw and the 1:270 gearbox | a faster screw or a lower gear ratio |
| Lower Z switch does not repeat (up to 3.15 mm) | Z homes on the upper switch; cause not investigated | inspect the switch and its lever |
| Zero shifts outside the series (A8c) | J3 −5.87° after a failed run (belt jump suspected, not confirmed); J1 +1.15° once (cause not found) | check the belt tension; repeat the homing series with the gripper mounted |
| No hardware emergency stop | drivers always enabled; 12 V cut by hand | switch in series with the 12 V line |
| Tests made before the final gains; simulation study | tracking and three-joint tests used the simulation gains of J1 and Z; the study used the earlier 1:30 model | repeat with the stored gains; refit the plant and redo the study |
| Not run on the robot | the measured stacking was launched from the PC; the programs stored on the board were only read back; Bluetooth not tested | run the stored program on the robot; test the Bluetooth link |

**Elemento visual:** solo tabla.

**Pie con la fuente:** Source: report, Section 7 («Limitations») and list of open items of the project.

**Notas del orador (ES):** Son las limitaciones del informe y lo que sigue abierto. La derecha son propuestas, no trabajo hecho. Dos cosas para decir sin que pregunten: la escala de J1 no está comprobada con una medida exterior y las posiciones de la punta salen de los encoders. El apilado medido se lanzó desde el PC; los programas de la placa solo se leyeron de vuelta. No hay parada de emergencia física.

**Fuentes:** `informe\report_v2\sections\07_task.tex` (párrafos «Result» y «Limitations»: −5,87°, +1,15°, sin parada por hardware, Bluetooth, estudio sin repetir), `informe\report_v2\annexes\d_curves.tex` (la posición de la punta se calcula con los encoders), `docs\PENDIENTES_HW.md` §0 (lista «sigue abierto» y «cerrado por decisión»), `informe\report_v2\MISSING.md` §2 y §6 (programas guardados no ejecutados en el robot; apilado medido con `scripts/consola/apilar.py`; qué haría falta para repetir el estudio), `graficas\numeros_homing.json` (3,15 mm), `docs\BOM.csv` línea E10 (seta en serie con los 12 V, recomendada). La columna «What we would do next» es propuesta del guion; ninguna acción está hecha.

---

## A17 — Measured results at a glance

**Título en pantalla:** Measured results at a glance

**Contenido en pantalla (tabla, 8 filas):**

| Test | J1 base | J2 column (Z) | J3 elbow |
|---|---|---|---|
| Profile speed | 40 °/s | 4.0 mm/s | 49 °/s |
| Step, simulation gains: overshoot / settling | 13 % / 3.8 s | 8 % / 2.2 s | 20 % / 2.9 s |
| Step, gains tuned on the robot | 0 % / 0.60 s | 0 % / 1.0 s | 0 % / 0.85 s |
| Maximum tracking error, first settings → final settings | 2.9° → 0.67° | — → 0.34 mm | 8.9° → 0.5° |
| Error at rest after a move | 0.18° | 0.09 mm | 0.4–0.6° |
| Three joints at once, maximum error from 30 to 100 % | 0.73° | 0.42 mm | 2.2° |
| Stacking run at 100 %, maximum error | 0.38° | 0.37 mm | 1.51° |
| Stacking run, error when gripping and releasing | ≤ 0.20° | ≤ 0.16 mm | ≤ 0.16° |

Línea al pie: A dash is a test not recorded. Tracking, rest and three-joint rows: J1 and Z with the simulation PID gains (the tuned ones were stored later, at 21:59, and those tests were not repeated). Stacking rows: stored gains. All errors are reference minus encoder.

**Elemento visual:** solo tabla.

**Pie con la fuente:** MEASURED on the robot, 08/12 (J3 steps) and 13/12; report, Table 7, and log `apilar_2206.log`.

**Notas del orador (ES):** Es la tabla de resultados del informe con dos filas más del apilado. Para leerla bien hay que saber con qué ganancias se midió cada fila: los escalones comparan las de simulación con las ajustadas; el seguimiento y los tres ejes a la vez son anteriores al guardado de las nuevas; el apilado ya las lleva. El dato más útil para la tarea es la última fila.

**Fuentes:** `informe\report_v2\sections\05_curves.tex` (Tabla `tab:results` completa y su pie), `informe\report_v2\fig\figure_data.json` (`j1_ff` 2,909 y 0,673; `z_track` 0,338; `j3_ff` 8,87 y 0,52; `trio`: máximos 0,73° / 0,42 mm / 2,24°; `j1_z_step`; `j3_step`), `docs\imagenes_2026-12-13\graficas\numeros_apilado.json` (`max_err` y `err_at_grip`).

---

## A18 — Extras and their status

**Título en pantalla:** Extras, each with its label: robot, simulator, or implemented only

**Contenido en pantalla (esquema: tablero de tres columnas):**

| Measured or used on the robot | Simulator or tests only | Implemented, not tested |
|---|---|---|
| Third closed-loop DC axis (two required) | Stored stacking program running (on the robot: read back only) | Bluetooth link |
| Feedforward and trapezoidal profiles | STOP button, dead-man jog | Cartesian jog |
| Synchronised joint moves and straight lines (`movej`, `movel`) | Check for an unplugged home switch | Watchdog and following-error check |
| Teach pendant with live twin | Keep-out zone and singularity checks | |
| Named points stored in flash (stored and read back) | 54 firmware tests, more than 300 PC tests | |
| Text protocol and telemetry | PID study by identification and optimisation | |
| Stall detection (it fired on 13/12); software limits | | |

Línea al pie: The assignment asks for 3 degrees of freedom, two closed-loop DC axes, homing and an own PID; it names a visual interface, a remote control and a detailed PID estimate as examples of extras.

**Elemento visual:** tablero dibujado en la propia diapositiva (tres columnas de fichas; ver «Figuras por generar», G12). Opcional, pequeña: `informe\report_v2\fig\photo_robot.jpg` (foto real, ya recortada y sin GPS).

**Pie con la fuente:** Source: assignment slides (Robot Control Architectures, pp. 11–13); status from the robot logs of 13/12 and from the simulator.

**Notas del orador (ES):** Cada extra lleva su etiqueta para no presumir de lo que no está probado. A la izquierda, lo que se ha medido o usado en el robot. En el centro, lo que solo ha corrido en el simulador o en los tests, como ejecutar el programa de apilado guardado. A la derecha, lo programado sin probar: el Bluetooth, que era el mando remoto del enunciado, no lo contamos como extra.

**Fuentes:** `docs\presentacion\v2\guion\02_extras.md` §0 (enunciado, pp. 11–13) y §1 (inventario de 21 filas con estado y evidencia; tablero de E1). Comprobado hoy por mi parte: el suceso de calado (`home_all.log` l.317), los cinco puntos (`puntos_y_programas.log` l.64–70, `ok n=5`), los 54 tests y que el informe declara el Bluetooth sin probar (`sections\06_extras.tex`). El resto de estados procede de `02_extras.md` y no se ha vuelto a comprobar en el código.

---

## A19 — Teach pendant: points, programs and telemetry

**Título en pantalla:** Teach pendant: points, programs and telemetry

**Diapositiva A19a (figura + 3 viñetas): Points tab**

Figura: `docs\imagenes_2026-12-13\interfaz\03_puntos.png`, con el rótulo visible **«SIMULATOR»** (interfaz en español).

- Save the current pose under a name; go back to it with a joint move or with a straight line.
- Points live in the flash of the ESP32 and survive a power cycle.
- The robot holds five: three picks, the pile and the rest pose.

**Diapositiva A19b (figura + 3 viñetas): Programs tab**

Figura: `docs\imagenes_2026-12-13\interfaz\04_programas_apilar.png`, con el rótulo visible **«SIMULATOR»**.

- A program is a text file on the board: one console command per line, plus loops, waits and calls to other programs.
- Three are stored: stacking (63 lines), a straight line and a gripper test.
- Status: the stacking program was run in the simulator (the straight-line one was not); on the robot the three were checked by reading them back, not run. The measured stacking was launched from the PC.

**Diapositiva A19c (tabla, 5 filas + una línea): Points stored on the robot, and the telemetry line**

| Point | J1 | Z | J3 |
|---|---|---|---|
| cogida1 (pick 1) | 186.39° | 25 mm | 67.53° |
| cogida2 (pick 2) | 178.40° | 25 mm | 58.84° |
| cogida3 (pick 3) | 177.70° | 25 mm | 38.03° |
| pila (pile) | 175.69° | 25 mm | −85.52° |
| reposo (rest) | 180.00° | 125 mm | 0.00° |

Línea al pie (tipografía de consola): `D,t_ms,q1,q2,q3,r1,r2,r3,u1,u2,u3,x,y,z,state` — time, three positions, three references, three duties, tip position from the forward kinematics, state. One line every 20 ms in the tests (every 100 ms in the log of 22:22): the stacking, three-joint and straight-line curves are drawn from these lines.

**Elemento visual:** A19a: `docs\imagenes_2026-12-13\interfaz\03_puntos.png`; A19b: `docs\imagenes_2026-12-13\interfaz\04_programas_apilar.png`; reservas: `docs\imagenes_2026-12-13\interfaz\04c_consola_apilar_ejecutando.png` (pestaña Consola con los eventos del programa) y `docs\imagenes_2026-12-13\interfaz\06b_mover_destino_fantasma.png` (destino fantasma en el gemelo). **Todas son del simulador y llevan el rótulo «SIMULATOR».** La única captura real es `informe\report_v2\fig\gui_mover.png` (pestaña Mover), que usa la charla.

**Pie con la fuente:** Screenshots: SIMULATOR, 13/12 — not the real robot (UI in Spanish). Points and telemetry: read from the robot, log of 13/12 22:22.

**Notas del orador (ES):** La charla enseña la pestaña Mover con una captura real; estas dos son del simulador, con la misma consola. Los cinco puntos sí están leídos del robot. Los programas están guardados en la placa y comprobados leyéndolos, pero no los hemos ejecutado en el robot. De la línea de telemetría salen las gráficas del apilado y de las rectas: posición, referencia y PWM de cada eje.

**Fuentes:** `datos\raw\2026-12-13_pruebas\puntos_y_programas.log` l.64–70 (`p list`: los cinco puntos y `ok n=5`, 22:22:09; las líneas `D,…` de ese registro van cada 100 ms), `apilar_2206.log` (cabecera `ok cols=D,t_ms,q1,q2,q3,r1,r2,r3,u1,u2,u3,x,y,z,state`), leídos hoy; `docs\imagenes_2026-12-13\graficas\INDICE.md` (muestras cada 20 ms); `docs\imagenes_2026-12-13\interfaz\INDICE.md` (todas las capturas son del simulador; `apilar` tiene 63 líneas; `recta` no se ejecutó en el simulador; la pinza del simulador va de 30° a 90°, no de 59° a 92°); `informe\report_v2\sections\06_extras.tex` (párrafos «Teach pendant» y «Programs and points on the board»); `docs\GUIA_CODIGO.md` §5 (`ProgramRunner`: secuencias, bucles, esperas, llamadas; `PointStore`). «Ir a un punto» desde la pestaña Puntos no consta en ningún registro del robot (`02_extras.md` §3, D1).

---

## A20 — Proposed table layout (not tested)

**Título en pantalla:** Proposed table layout — computed, not tested on the robot

**Diapositiva A20a (figura + 3 viñetas): Same task, more visible motion of J1 and J3**

Figura: `docs\mapa_mesa_v2\comparativa_actual_nueva.png` (planta de la disposición actual y de la propuesta, y recorrido de J1 y J3 por traslado). **Rótulos en español**: versión en inglés en «Figuras por generar», G10.

- Proposal: picks at (−335, −160), (−275, −225) and (−190, −245) mm, pile at (−80, 245) mm; same order and same program.
- J1 would travel 250° over the whole task instead of 35°, using 43.9° of its 50.1° window; J3 874° instead of 842°.
- Nothing here was run: the points, the marks on the table and every measured result belong to the current layout.

**Diapositiva A20b (figura + 3 viñetas): What would and would not shorten the task**

Figura: `docs\mapa_mesa_v2\tiempos_palancas.png` (tiempo estimado de la tarea en cada caso, repartido por tipo de tramo). **Rótulos en español**: G10.

- Moving the points changes what is seen, not the time: 119.4 s estimated against 119.1 s, because Z travels the same 347 mm.
- The timing model reproduces the measured run: 119.1 s computed against 118.8 s measured.
- Estimated with changes to the PC script, none applied: shorter approaches with Z split from the joint moves, 101 s; pick supports at three heights (two new parts to print), 106 s; all together, 94 s.

**Elemento visual:** A20a: `docs\mapa_mesa_v2\comparativa_actual_nueva.png`; A20b: `docs\mapa_mesa_v2\tiempos_palancas.png`. Reserva: `docs\mapa_mesa_v2\Mapa_mesa_vista.png` (vista previa del mapa propuesto; no la he abierto).

**Pie con la fuente:** COMPUTED on 14/12 from the kinematic model and the stored speed limits (`docs/mapa_mesa_v2/`). Not tested on the robot.

**Notas del orador (ES):** Es una propuesta calculada, no probada. Con los puntos actuales la base casi no gira; recolocándolos, J1 usaría casi toda su ventana. El tiempo no cambia, porque lo marca Z. Para bajarlo habría que tocar el programa del PC o imprimir soportes escalonados; el cálculo da unos 94 segundos con todo. Antes de usarlo hay que llevar el robot a los puntos y hacer una pasada de prueba.

**Fuentes:** `docs\mapa_mesa_v2\LEEME.md` (primera línea: «propuesta calculada, no una disposición probada»; tabla «Disposición elegida»; totales 35,4° → 249,9° y 841,9° → 873,9°; ventana de J1 10,7° → 43,9° de 50,1°; validación del modelo 119,1 frente a 118,8 s; reparto 119,1 / 119,4 s y 347 mm de Z; tabla de palancas: A + B 101,0 s, C 105,9 s, A + B + C 94,4 s; «ninguna está aplicada ni probada»; lista «lo que hay que hacer con el robot encendido»). Las dos figuras se han abierto hoy: títulos, leyendas y ejes en español.

---

## Descartado como anexo, y por qué

- **Planos (36 hojas A3):** en español y con dos hojas anteriores a la última revisión; ilegibles proyectados. Si los piden, se abre el PDF.
- **Mapa del repositorio:** no responde a ninguna pregunta previsible del tribunal; está en el anexo F del informe.
- **Lista completa de órdenes del protocolo:** solo consta en un documento con valores anteriores a la calibración; A6a da tres órdenes de ejemplo y A19c el formato de telemetría.
- **Anexo de fotos del robot:** solo hay dos fotos reales utilizables; faltan el accionador v3, el tensor, el MB102 y las calibraciones.
- **Guía de recableado (dos hojas):** en español; A5 usa el diagrama vigente.
- **Colisiones, Monte Carlo de la tarea y demás resultados de simulación antiguos:** hechos con puntos de ejemplo y la planta 1:30; no describen el robot.
- **Demos en directo de los extras (D1–D5 de `02_extras.md`):** no son anexos; queda por decidir si la recta con `movel` se hace tras el apilado.

Lo que la versión anterior descartaba y ahora sí está, porque la charla de 5 minutos ya no lo cuenta: tabla de pasadas y
comparación 60 % / 100 % (A13e, A13f), `movel` (A14c, A14d), consola y programas guardados (A19), tests y simulador (A6b).

---

## Figuras por generar (no generadas)

Las gráficas 16:9 en inglés que pedía la versión anterior (G5) ya existen en `docs\presentacion\v2\assets\graficas\` y se citan allí.

| Id | Para | Qué es | Datos de origen | Ejes y formato |
|---|---|---|---|---|
| G1 | A1 (opcional) | Barras horizontales del presupuesto por grupo | `informe\report_v2\generated\tab_bom_summary.tex`: actuators 40.25, control electronics 20.07, Z axis 76.98, bearings and J3 shaft 25.17; total 162.47 | Eje X: cost [€], 0–80; una barra por grupo con el valor rotulado; texto «assignment window 150–180 €». 16:9, inglés |
| G2 | A4 (opcional) | Mosaico 4 × 3 de los doce platos | Miniaturas de `docs\impresion\img\*.png` (12 archivos) y la tabla «Orden de los platos» de `docs\impresion\plan_impresion.md` | Sin ejes; bajo cada miniatura: plate, profile, hours, grams. Rótulo «slicer preview (plan)» |
| G3 | A6a (y diapositiva 5 de la charla) | Esquema de las dos tareas del firmware y el camino de una orden | `docs\GUIA_CODIGO.md` §3 y `firmware\include\config.h` (200 Hz, núcleo 1, 300 ms) | Dos cajas (Control task 200 Hz · Background task) unidas por «shared state (lock)»; franja «what stops the robot». Sin ejes. Se dibuja en HTML en la propia diapositiva |
| G4 | A11 (y diapositiva 4 de la charla) | Lazo de control de un eje **con** la rama de anticipación | Ecuación de `informe\report_v2\sections\04_pid.tex`; `fig\diagram_loop.png` no la dibuja | Rama profile → kv·ṙ + kf·sign(ṙ) + ka·r̈ sumada a la salida del PID. Sin ejes |
| G6 | A15 (opcional) | Línea de tiempo del 13/12 | Horas y resultados de `docs\ESTADO_2026-12-13.md` (los de A15b) | Eje X: hora, 17:00–22:30; bloques por actividad con el resultado rotulado |
| G7 | A9 (opcional) | Escalón simulado frente a escalón medido de J1, normalizados | Simulación: curva ITAE de `fig\sim_pid_j1.png` (datos de `pc\analysis\identify_pid.py`); robot: `datos\raw\2026-12-13_pruebas\escalones\j1_sim.log` | X: time [s], 0–5; Y: position / step amplitude, 0–1,2; curvas «simulation, earlier model» y «robot, same gains» |
| G8 | A3 (opcional) | Recorte de la foto del accionador antiguo | `docs\imagenes_2026-12-13\fotos_robot\b_accionador_j1_antiguo_3.jpg` (29/10, sin GPS; al fondo hay un libro y un peluche) | Recortar a accionador, piñón y corona; rotular «earlier actuator, 29 Oct» |
| G9 | A11b, A2b, A9, A12a | Versión de diapositiva (16:9, letra mayor, pie `MEASURED` o `SIMULATION`) de las figuras que solo existen en formato de informe: `speed_pwm.png` (la que más falta hace: es la figura principal de A11b), `annex_j3_speeds.png`, `annex_j1_feedforward.png`, `annex_j1_pid.png`, `sim_pid_j1.png` | Mismos registros que `informe\report_v2\make_figures.py`; patrón ya hecho en `docs\presentacion\v2\assets\graficas\scripts\s_informe.py` (comprueba contra `figure_data.json`) | Mismos ejes que las del informe (`speed_pwm`: X PWM duty 0–1, Y steady speed en °/s o mm/s, un panel por eje, los dos sentidos y la recta ajustada). Las figuras ya están en inglés |
| G10 | A20a, A20b | Versión en inglés de `docs\mapa_mesa_v2\comparativa_actual_nueva.png` y `tiempos_palancas.png` | Script `docs\mapa_mesa_v2\mapa_v2.py` (genera las dos; hoy con rótulos en español) y `docs\mapa_mesa_v2\puntos.csv` | Traducir título («Current layout against the proposal (computed; the proposal is not tested on the robot)»), subtítulos, «J1 travel per move [°]», «J3 travel per move [°]», leyenda current / proposed, «travel between software limits», etiquetas de traslado (rest → pick 1 …); en la segunda: «estimated task time [s]», leyenda «Z alone · move stretched by Z · move at J1/J3 pace · gripper and commands», casos «current / proposal · A · B · C», «[fails the clearance check]». Añadir en ambas la marca visible «COMPUTED — NOT TESTED». 16:9 |
| G11 | A6b | Esquema «one code base, three targets» | `docs\GUIA_CODIGO.md` §5 (`Hal.h`), recuento de tests por carpeta (A6b) | Caja central y tres flechas (ESP32 · unit tests · PC simulator); banda con los siete recuentos. Sin ejes |
| G12 | A18 | Tablero de extras de tres columnas | Tabla de A18 (de `02_extras.md` §1) | Tres columnas de fichas con color por estado (robot / simulator / implemented). Sin ejes; se dibuja en la propia diapositiva |

---

## Dudas y datos no confirmados

1. **Solapes con la charla.** La charla de 5 minutos usa `j3_feedforward.png` (diap. 4), `gui_mover.png` y `movel_recta.png` (diap. 6), el mosaico del
   simulador y el suceso de calado (diap. 7) y `apilado_xy_fases.png` (diap. 8). Los anexos que repiten figura (A11a como reserva, A14c, A6c, A13a)
   lo hacen con más detalle; no hay otra duplicación.
2. **Tests del PC.** 314 recogidos hoy con `pytest --collect-only`, no ejecutados; el informe dice «more than 300» y así va en pantalla. Los 54 de
   firmware ya coinciden con el informe.
3. **Fase «place» al 60 %.** `graficas\INDICE.md` dice que las bajadas finales «duran lo mismo» en las dos pasadas, pero los datos dan 7,0 s al 60 % y
   7,8 s al 100 %. A13f da los dos números sin explicar la diferencia.
4. **Ganancias de las pasadas de 21:45, 21:51 y 21:55.** No constan. Por eso A13f no interpreta que J1 tenga más error al 60 % (0,92°) que al 100 % (0,38°).
5. **Duración del apilado.** 118,8 s (registro), 119,2 s (mensaje del programa) y 116,2 s (tres cubos sin la vuelta a reposo). A13a da 116,2 + 1,9 y
   aclara los 118,8; las tablas dicen 119 s como el informe.
6. **Tiempo de `home all`.** 62 s (Z referenciando arriba, saliendo de 230 mm), 79 s y unos 91 s (referenciando abajo). No hay tiempo medido saliendo
   del reposo (125 mm).
7. **Ganancias de simulación.** Las que llevaron J1 y Z difieren un poco de la fila ITAE del estudio; motivo no encontrado. A9 muestra las del estudio
   y A10 las realmente usadas.
8. **Etapa 3 de J3 en A11.** El informe la describe como «añadir el término de rozamiento»; el resumen de la placa de ese registro solo refleja
   `minduty` 0. El valor de `kf` de esa etapa no consta en `figure_data.json`.
9. **Estados de A6c y A18.** Las etiquetas robot / simulador / implementado de límites blandos, parada y hombre muerto, zona prohibida, singularidad,
   error de seguimiento, vigilante y jog cartesiano proceden de `02_extras.md`; no las he vuelto a comprobar en el código ni en los tests.
10. **Primer calado de J1 (19:21:15, `stall -0 -0.4`).** Está en el registro cinco minutos antes del que se cita. `ESTADO` habla ese rato de la fuente
    de 12 V apagada, pero no une de forma expresa ese evento con esa causa: no se afirma.
11. **Causa del calado de las 19:26.** La afirma `docs\ESTADO_2026-12-13.md`; el registro la apoya (el `lim` de las 19:28:40 da «J1 inicio … conectado=NO»),
    pero es una lectura dos minutos posterior al evento.
12. **Capturas de A19.** Son del simulador (pinza de 30° a 90°, límites tecleados a mano) y la interfaz está en español; `Mapa_mesa_vista.png` (reserva
    de A20) no la he abierto. `03_puntos.png` y `04_programas_apilar.png` sí, hoy: el programa `apilar` guardado abre la pinza con
    `grip 70`, `grip 80`, `grip open` y esperas, no en pasos de 3° como el script del PC (otro motivo para no decir que son la misma pasada).
13. **A20.** Todo es cálculo del 14/12 (`docs\mapa_mesa_v2\LEEME.md`); no he repetido la búsqueda ni el modelo de tiempos, solo he copiado sus resultados.
    El propio documento avisa de que el cero de J1 se movió 1,15° entre homings y de que la altura del antebrazo sale del CAD.
14. **Ganancias en las pruebas de `movel` (22:13 y 22:15).** Posteriores al guardado de las 21:59, así que se supone que llevan las nuevas; ningún
    registro lo afirma.
15. **Impresión real.** Platos, horas y gramos son del plan de laminado (09/11); impresora, material y tiempos reales sin confirmar.
16. **Presupuesto.** No consta si finales de carrera, fuente, correa y poleas, tornillería, filamento y MB102 los puso el laboratorio. La hoja tiene 2 ejes
    huecos de 12 mm y el CAD 4 varillas; 2 rodamientos 608 frente a 5; placa ESP32 de 30 pines en la hoja y de 38 en `PINOUT.md`. A1 reproduce la hoja.
17. **Corriente de los motores.** Una nota del 08/11 menciona «≈ 0,1 A» y `MISSING.md` dice que no hay ninguna medida. No se usa; si preguntan, no está medido.
18. **Origen del `softmin` de Z (12 mm).** Solo en documentos anteriores a la calibración; en A7 se deja genérico.
19. **Fotos.** No hay foto del accionador v3, del tensor con la correa, del MB102 montado ni de las calibraciones. Las únicas fotos reales citadas son
    `fig\photo_robot.jpg` y `fotos_robot\h_final_carrera_j3_1.png` (esta, sin comprobar a la vista).
20. **Fila «27–29 Oct» de A15.** Solo se apoya en fechas EXIF de dos fotos. El índice de fotos dice que en la del 27/10 se ve una correa y la sesión del
    01/12 que las correas llegaron ese día: sin aclarar.
21. **Diferencias sin explicar que pueden preguntar:** recorrido de J3 del CAD (241°) frente al medido (191,3°); recorrido de Z 11 mm mayor que el del CAD;
    ráfagas ocasionales de basura por el puerto serie (`PENDIENTES_HW.md` §0).
