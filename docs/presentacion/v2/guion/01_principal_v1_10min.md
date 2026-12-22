# Guion de la charla principal (v2, 14/12/2026)

Fuente única de contenido: `informe/report_v2/` (secciones, anexos, `fig/figure_data.json`, `MISSING.md`) y
`docs/imagenes_2026-12-13/` (índices y `graficas/numeros_*.json`). No se ha usado la presentación de noviembre.
Abreviaturas de las fuentes: `S0`…`S7` = `informe/report_v2/sections/00_introduction.tex` … `07_task.tex`;
`AnxA`…`AnxE` = `informe/report_v2/annexes/a_bom.tex` … `e_wiring.tex`; `FD` = `informe/report_v2/fig/figure_data.json`;
`NA`, `NH`, `NM` = `docs/imagenes_2026-12-13/graficas/numeros_apilado.json`, `numeros_homing.json`, `numeros_movel.json`;
`l.` = línea del archivo. Las rutas de imagen son relativas a la raíz del proyecto.

Etiquetas de procedencia que debe llevar cada pie: **MEASURED** (registro del robot), **SIMULATION**, **CAD**,
**COMPUTED** (calculado a partir de medidas y CAD), **PLAN** (plan de laminado, no confirmado como impreso).

## Tabla resumen

| N.º | id | Título | Minuto aprox. |
|---|---|---|---|
| 1 | `hook` | Three closed-loop DC axes, designed from scratch | 0:00 |
| 2 | `mech` | Gravity loads only the vertical axis | 0:40 |
| 3 | `iter` | The CAD missed whatever it did not model | 1:30 |
| 4 | `elec` | One motor model, two drivers, separate supplies | 2:20 |
| 5 | `bom` | 162.47 EUR, inside the 150–180 EUR window | 3:05 |
| 6 | `home` | Consecutive homings repeat within 0.04° and 0.20 mm | 3:40 |
| 7 | `loop` | Feedforward does the work; PID corrects the rest | 4:30 |
| 8 | `traj` | Every millimetre of Z costs 0.25 s | 5:25 |
| 9 | `results` | Sub-degree tracking, except J3 at full speed | 6:15 |
| 10 | `demo` | Live: three cubes in about two minutes | 7:05 |
| 11 | `limits` | What we did not check or fix | 9:20–10:00 |

Reparto del tiempo: unas 920 palabras de notas (≈ 7 min hablando) más los cambios de diapositiva. La pasada de apilado
(118,8 s medidos) se lanza AL ENTRAR en la diapositiva 10 y sus notas se dicen mientras el robot trabaja; así la charla
acaba hacia el minuto 10. Si las notas se dicen antes de lanzar, se pasa de los 10 min: en ese caso recortar la
diapositiva 3 o la 5. La pasada de hoy puede durar más de 119 s, porque el reposo deja ahora Z a 125 mm (las pasadas
de 127 s salieron de 101 mm). El homing (62 s con Z cerca de arriba; unos 90 s en los ensayos de repetibilidad) se
supone hecho ANTES de empezar a hablar; si hay que hacerlo en directo, lanzarlo al entrar en la diapositiva 6 y hablar
encima (ver dudas 1, 2 y 3).

## Hilo de la historia (5 líneas)

1. El enunciado pide tres grados de libertad y dos ejes de CC en lazo cerrado; hicimos un SCARA propio con tres, diseñado desde cero.
2. La mecánica se eligió para la tarea (apilar es subir y bajar) y se corrigió allí donde el CAD no contenía algo real.
3. La electrónica y el presupuesto son deliberadamente sencillos: un solo modelo de motor, dos drivers, 162,47 EUR.
4. El control es nuestro: homing que repite, feedforward sacado de una recta medida y un PID que solo corrige el resto; la trayectoria se diseña alrededor del eje lento, Z.
5. Lo medido lo confirma (seguimiento, tres ejes a la vez, apilado en 119 s), la demo lo enseña y cerramos con lo que no se comprobó.

---

## 1 · `hook` — Three closed-loop DC axes, designed from scratch

- **Por qué está:** fija en 30 s qué es el robot y qué va más allá del enunciado; sin ella el resto no tiene marco.
- **Texto en pantalla (EN):**
  - SCARA R-P-R: rotating base, lead-screw column, elbow, servo gripper
  - Three identical DC gearmotors in closed loop; assignment asks two
  - Own PID with feedforward at 200 Hz on an ESP32
  - Stacks three cubes in 119 s (measured, 13/12)
- **Visual principal:** modelo 3D del robot completo en la pose de reposo (J1 180°, Z 125 mm, J3 0°, los dos eslabones
  en línea), giro lento; sin resaltar ninguna pieza. Al lado o como alternativa estática, la foto real
  `informe/report_v2/fig/photo_robot.jpg` (ya recortada y sin GPS).
  Reserva CAD: `docs/imagenes_2026-12-13/cad/01_robot_iso.png` (rotular «CAD»).
- **Pie:** `3D model: CAD (final assembly). Photo: the built robot, 13/12. Time: MEASURED, log apilar_2206.log.`
- **Notas del orador (ES):** Este es nuestro robot: un SCARA con una base que gira, una columna vertical con husillo y
  un codo, más una pinza con un servo. El enunciado pedía dos ejes de corriente continua en lazo cerrado y aquí hay
  tres, con el mismo motor en los tres. Lo hemos diseñado desde cero en lugar de adaptar un brazo existente, y el
  control también es nuestro: un PID con feedforward a doscientos hercios en un ESP32. Apila tres cubos en ciento
  diecinueve segundos; lo veréis en directo.
- **Números y fuentes:**
  - Tres ejes de CC en lazo cerrado, uno más de lo pedido; 200 Hz: S0 l.8–9.
  - 119 s: S7 l.31 y l.35 (el programa anota 119,2 s: `MISSING.md` l.160); duración del registro 118,8 s: FD `stacking.duration_s`.
  - Pose de reposo (180°, 0°, 125 mm): S3 l.50–51.

## 2 · `mech` — Gravity loads only the vertical axis

- **Por qué está:** es la decisión de arquitectura del informe (por qué un SCARA) y reúne transmisiones, velocidades y
  rango de movimiento medidos en una sola tabla.
- **Texto en pantalla (EN):** tabla.

  | Joint | Transmission | Speed at duty 0.95 | Software limits |
  |---|---|---|---|
  | J1 base | printed ring gear 64/21 | 48–49 °/s | 150.6 to 200.7° |
  | J2 column (Z) | T8 lead screw, 8 mm per turn | 4.1 up / 4.5 down mm/s | 12 to 246.6 mm |
  | J3 elbow | GT2 belt 20/60 | 57–60 °/s | −110.4 to +76.9° |

- **Visual principal:** modelo 3D en la pose de reposo (J1 180°, Z 125 mm, J3 0°), vista lateral; resaltar en tres
  pasos, uno por fila de la tabla: (1) corona 64/21 y piñón de J1 en la base, (2) husillo y guías de la columna,
  (3) correa GT2 y poleas dentro del codo (con la tapa del codo oculta). Imagen secundaria pequeña:
  `informe/report_v2/fig/workspace_measured.png` (alcance en planta; rotular «COMPUTED»).
  Reservas CAD si no hay modelo: `docs/imagenes_2026-12-13/cad/01_robot_side.png` y
  `docs/imagenes_2026-12-13/cad/02c_elbow_belt_tensioner.png` (pose del CAD: J1 163,80°, Z 186,97 mm, J3 51,01°).
- **Pie:** `Speeds and limits: MEASURED on the robot, 13/12 (J3 speed: 08/12). Workspace: COMPUTED from the measured limits and the CAD link lengths (L1 = 200 mm, L3 = 185 mm).`
- **Notas del orador (ES):** Elegimos un SCARA porque la gravedad solo carga el eje vertical: la base y el codo se
  mueven en horizontal y nunca sostienen el brazo, así que basta un controlador independiente por eje. Y apilar es
  sobre todo subir y bajar. Cada eje tiene su transmisión: corona impresa en la base, husillo en la columna y correa
  en el codo. La resolución sobra; falta velocidad. Z va a cuatro milímetros por segundo y tarda casi un minuto en su
  carrera: es el eje que manda en todo lo que sigue.
- **Números y fuentes:**
  - Transmisiones y velocidades a ciclo 0,95: S1 l.16–18 (tabla `tab:calc`; J3 medida el 08/12, l.13).
  - Límites de software: S3 l.26; comprobados en `datos/raw/2026-12-13_pruebas/params_finales_2217.log` (softmin/softmax, l.22–23, 52–53, 82–83).
  - «Gravedad solo en Z», «apilar es subir y bajar»: S1 l.3–5.
  - Z: 235 mm de carrera útil en 59 s: S1 l.22–23; medido 58,7 s por sentido: FD `z_track.time_up_s`.
  - L1 = 200 mm, L3 = 185 mm (184,98): S6 l.23; `docs/imagenes_2026-12-13/cad/INDICE.md` l.76.
  - Zona prohibida sobre la base (z < 37 mm) del gráfico: S6 l.8.

## 3 · `iter` — The CAD missed whatever it did not model

- **Por qué está:** el diseño propio es el protagonista y esto es lo que costó de verdad: imprimirlo y corregirlo;
  enseña criterio de ingeniería, no solo el resultado.
- **Texto en pantalla (EN):**
  - PETG, 0.20 mm layers; slicing plan: 12 plates, 69 h, 2.0 kg
  - J1 switch actuator, v3: v2 jammed on the switch connector
  - Gripper v2: single stop; about 3.7 → 6.5 N per jaw
  - J3 travel: 241° in CAD, 191.3° measured; firmware stores measured limits
- **Visual principal:** dos figuras CAD en inglés, lado a lado:
  `docs/imagenes_2026-12-13/cad/05_actuator_v3_plan_EN.png` (accionador v3 sobre v2) y
  `docs/imagenes_2026-12-13/cad/05_gripper_housing_v23_sections_EN.png` (cámara del piñón v2.1 frente a v2.3).
  Alternativa con modelo 3D: pose de reposo, resaltar el accionador de J1 sobre la tapa de la base y la carcasa de la
  pinza. No usar `fig/cad_actuator_*.png` ni `fig/cad_gripper_v23.png` (rótulos en español y trazos rojos).
- **Pie:** `Drawings: CAD. Printing figures: slicing PLAN (not confirmed as printed). J3 travel: MEASURED, 13/12.`
- **Notas del orador (ES):** Todo está impreso en PETG; el plan de laminado da doce bandejas y sesenta y nueve horas.
  Ninguna pieza funcionó a la primera allí donde el CAD no contenía algo real: un conector, un cable, la palanca de un
  interruptor. El accionador de la base se atascaba contra el conector del final de carrera y hubo que rodearlo. La
  pinza tenía tres topes a la vez y no cerraba; la nueva tiene uno. El CAD daba doscientos cuarenta y un grados de
  codo y medimos ciento noventa y uno: el firmware guarda lo medido.
- **Números y fuentes:**
  - PETG, 0,20 mm, 12 bandejas, 69 h, 2,0 kg: S2 l.8; `docs/impresion/plan_impresion.md` l.3 (2,02 kg). Es el plan, no un dato de impresión real: `MISSING.md` l.80–81.
  - Accionador v2 → v3, 10,4 mm libres sobre la placa: S2 l.26–29.
  - Pinza v1 → v2: tres topes, 3,7 N → un tope, 6,5 N por mordaza, apertura 36 mm: S2 l.30–31 (el informe dice «about»; origen del valor sin indicar, ver duda 7).
  - Carcasa v2.1 → v2.3: holgura de pared 0,6 → 1,6 mm (solo en la figura): S2 l.35–38.
  - J3: 241° en CAD, 191,3° medido, diferencia sin explicar: S2 l.78–80; S3 l.25.
  - Otras iteraciones (tapa, piñón v2.2, tensor, calzos) y predicciones falladas (Z 258 frente a 246,6 mm; servo 59° frente a 72°): S2 l.23–43 y l.80–82 → anexo.

## 4 · `elec` — One motor model, two drivers, separate supplies

- **Por qué está:** bloque eléctrico obligatorio; el informe justifica cada componente y aquí cabe en cinco filas con su porqué.
- **Texto en pantalla (EN):** tabla.

  | Component | Why |
  |---|---|
  | 3 × JGB37-520, 12 V, 1:270, Hall encoder | one bracket, one driver type, one parameter set |
  | ESP32-WROOM-32 board | hardware quadrature counters; two cores |
  | 2 × TB6612FNG | 1.2 A per channel; J3 uses two in parallel |
  | MB102 supply module | own 3.3 V and 5 V rails for logic and servo |
  | 6 limit switches, SG90 servo | two switches per axis; servo only on the gripper |

- **Visual principal:** `informe/report_v2/fig/diagram_wiring.png` (arquitectura de potencia y señal tal como está
  cableada el 13/12). No usar `fig/diagram_electronics.png`: es anterior al MB102 (pone «e-stop (proposed)», la
  alimentación del servo «under revision» y Bluetooth).
- **Pie:** `Diagram drawn from docs/PINOUT.md, as wired on 13/12. Supply voltages as measured by the team (report, Annex E).`
- **Notas del orador (ES):** La electrónica es corta a propósito. Los tres ejes llevan el mismo motorreductor con
  encoder: un solo soporte, un solo tipo de driver y un solo juego de parámetros. El ESP32 cuenta los encoders por
  hardware, sin gastar procesador. Los doce voltios van directos a los drivers, nunca por la placa de pruebas. Y una
  lección: al alimentar el servo desde el ESP32, el pin de cinco voltios daba tres coma ocho y se caía el USB; ahora
  lógica y servo tienen su propia fuente.
- **Números y fuentes:**
  - Componentes y razones: S1 l.34–47 (tabla `tab:components`). Las razones están redactadas a partir de los documentos del proyecto, no son palabras del equipo: `MISSING.md` l.77–78.
  - 1:270 confirmado en el robot: S1 l.7–8; S3 l.9–10.
  - TB6612FNG 1,2 A por canal (3,2 A pico), J3 con dos canales en paralelo: S1 l.38–39.
  - Pin de 5 V a 3,8 V y caída del USB: S1 l.53–54; 2,4 V en el pin 3V3: AnxE l.8. MB102 con raíles de 3,3 V y 5 V: AnxE l.4–7.
  - 12 V directos a los drivers: AnxE l.4.

## 5 · `bom` — 162.47 EUR, inside the 150–180 EUR window

- **Por qué está:** el presupuesto es un requisito del enunciado con ventana cerrada; una tabla basta y enseña dónde se va el dinero.
- **Texto en pantalla (EN):** tabla.

  | Group | Cost [EUR] |
  |---|---|
  | Actuators: 3 gearmotors, servo pack | 40.25 |
  | Control electronics: ESP32 board, 2 drivers | 20.07 |
  | Z axis: guides, bearings, screw, coupling | 76.98 |
  | Bearings and J3 shaft | 25.17 |
  | **Total: 12 lines, 22 parts** | **162.47** |

- **Visual principal:** la propia tabla, con una barra horizontal apilada de los cuatro grupos (dibujada por el
  integrador con estas cuatro cifras). Secundario: modelo 3D en reposo resaltando la columna Z (guías, husillo,
  rodamientos lineales y acoplamiento), que es la partida mayor.
- **Pie:** `Source: the team's priced sheet, docs/BOM/BOM.xlsx. Limit switches, 12 V supply, belt and pulleys, filament, fasteners and the MB102 are not priced in it.`
- **Notas del orador (ES):** El presupuesto con precio suma ciento sesenta y dos euros con cuarenta y siete, dentro de
  la ventana de ciento cincuenta a ciento ochenta. Casi la mitad es el eje Z: guías, rodamientos lineales, husillo
  y acoplamiento. Los tres motores con encoder cuestan treinta y cuatro euros y toda la electrónica de control,
  veinte. Hay que decirlo claro: la hoja no pone precio a los finales de carrera, la fuente, la correa, el
  filamento ni la tornillería. La lista completa, línea a línea, está en el anexo.
- **Números y fuentes:**
  - Grupos y total: `informe/report_v2/generated/tab_bom_summary.tex` l.3–8; `generated/values.tex` l.1–3 (162.47, 12 líneas, 22 piezas). Suma comprobada: 40,25 + 20,07 + 76,98 + 25,17 = 162,47.
  - «Casi la mitad»: 76,98 / 162,47 = 47 % (cálculo propio sobre esas cifras).
  - Motores 3 × 11,45 = 34,35 EUR: `generated/tab_bom_full.tex` l.9.
  - Elementos sin precio: `MISSING.md` l.93–96; AnxA l.10–12.
  - Ventana 150–180 EUR: S0 l.5–6.

## 6 · `home` — Consecutive homings repeat within 0.04° and 0.20 mm

- **Por qué está:** los encoders son relativos; sin homing repetible no hay tarea. Es el punto 3 del enunciado y tiene
  un resultado medido con un antes y un después.
- **Texto en pantalla (EN):**
  - Hall encoders: 11 880 counts per gearbox output turn
  - Scales checked with a tape (Z) and a paper right angle (J3)
  - Home All: lift Z 20 mm, home J1, J3, then Z upwards
  - Z homes on its upper switch: zero shift 3.15 → 0.20 mm
- **Visual principal:** `docs/imagenes_2026-12-13/graficas/en/homing_repetibilidad.png` (desplazamiento del cero entre
  homings consecutivos: J1, J3 y Z con el final inferior y con el superior). Secundario opcional (CAD):
  `docs/imagenes_2026-12-13/cad/02e_limit_switch_z_top.png`.
- **Pie:** `MEASURED on the robot, 13/12; logs home_all_repetibilidad.log (5 runs) and home_j2_arriba_repetibilidad.log (6 runs).`
- **Notas del orador (ES):** Los encoders son relativos: cada arranque empieza buscando los finales de carrera. Las
  escalas se calibraron en el robot: Z con una cinta métrica y el codo con la esquina de un folio. La secuencia sube Z
  veinte milímetros, referencia base y codo, y deja Z para el final. Con el final inferior, el cero de Z se movía
  hasta tres milímetros; con el superior, dos décimas. Dos reservas: la escala de la base es la teórica, y ese día su
  cero se movió una vez más de un grado sin causa encontrada.
- **Números y fuentes:**
  - 44 × 270 = 11 880 cuentas por vuelta: S3 l.4–5.
  - Z con cinta: 382 299 cuentas en 258 mm = 1482 cuentas/mm frente a 1485 teóricas: S3 l.8–10. J3 con folio: 99,5 frente a 99,0 cuentas/°: S3 l.11–13. J1 teórica, sin comprobar: S3 l.14–15 y l.23.
  - Secuencia de Home All (subir 20 mm, J1, J3, Z hacia arriba, reposo a 125 mm): S3 l.48–52.
  - Repetibilidad: J1 0,04°, J3 0,04° (5 pasadas): NH `j1.max_abs` 0,0398, `j3.max_abs` 0,0404; Z final inferior 3,15 mm: NH `z_low.max_abs` 3,1495; Z final superior 0,20 mm (6 homings): NH `z_up.max_abs` 0,1993. Texto del informe: S3 l.62–67.
  - Excepciones del mismo día que el título no cubre: los dos primeros Home All movieron el cero de J1 −2,2° y +0,7° (S3 l.61–62; FD `home_all[0..1].shift.j1`), y antes de la última pasada de apilado el cero de J1 se movió +1,15° sin causa encontrada (S7 l.40–41). Se dice en las notas.
  - Duración de Home All (solo para las notas, si se pregunta): 62 s con Z cerca de arriba, S3 l.53, comprobado en `datos/raw/2026-12-13_pruebas/home_all_z_arriba.log` (orden a 21:21:33, fin antes de 21:22:37); 89,9–91,5 s en las pasadas de repetibilidad con el final inferior: NH `logs.home_all_seconds`. Ver duda 2.

## 7 · `loop` — Feedforward does the work; PID corrects the rest

- **Por qué está:** es la lección central del informe sobre el control (ciclo, PID y cómo se ajustó): el error de
  seguimiento era un problema de feedforward, no de PID.
- **Texto en pantalla (EN):**
  - Every 5 ms per joint: trapezoid reference, PID plus feedforward, PWM
  - kv and kf come from the open-loop speed-against-PWM line
  - J3 tracking error: 8.9° → 3° (PID retuned) → 0.5° (full feedforward)
  - Simulation gains overshot 13, 8 and 20 %; robot-tuned gains: 0 %
- **Visual principal:** `informe/report_v2/fig/j3_feedforward.png` (error de seguimiento de J3 en las cuatro etapas del
  ajuste). Secundario, en un paso anterior: `informe/report_v2/fig/speed_pwm.png` (velocidad frente a PWM en lazo
  abierto, de donde salen kv y kf). Si se quiere el esquema del lazo, `informe/report_v2/fig/diagram_loop.png`, pero
  NO dibuja el feedforward: añadir encima una flecha «feedforward: kv·ṙ + kf·sign(ṙ) + ka·r̈» que entre sumando a la
  salida del PID, o no usarlo.
- **Pie:** `MEASURED on the robot, 13/12 (speed line of J3: 08/12); logs j3_ajuste/01_base, 03_kv, 04_ff, 05_fino. kv in the legend is as typed that day (provisional scale).`
- **Notas del orador (ES):** Cada eje ejecuta nuestro controlador cada cinco milisegundos, y la referencia nunca
  salta: sale de un perfil trapezoidal. Empezamos al revés, con ganancias de PID de una simulación: en el robot
  sobrepasaban hasta un veinte por ciento. Reajustar el PID quitó el sobrepaso, pero al seguir una referencia en
  movimiento el error era de varios grados. Solo desapareció al completar el feedforward, cuya pendiente y rozamiento
  salen de una recta medida de velocidad frente a PWM. Así el PID solo corrige lo que queda.
- **Números y fuentes:**
  - Ciclo de 5 ms, perfil trapezoidal, ley de control, derivada sobre la medida, anti-windup, banda muerta: S4 l.3–12.
  - Método en tres pasos (recta velocidad–PWM, feedforward, PID sobre el error): S4 l.20–29; kv, kf ajustados y guardados: S4 l.48–50; FD `z_speed.fit_up`, `j1_speed.fit`, `j3_speed.fit`.
  - J3: 8,9° (ganancias de simulación) → ±3° (PID a mano y mejor kv) → mitad con kf → 0,5° con ka: S5 l.22–24; FD `j3_ff[].max_err_deg` = 8,87 / 3,06 / 1,81 / 0,52.
  - Sobrepaso con ganancias de simulación: J1 13 %, Z 8 %, J3 20 %; ajustadas en el robot 0 %: S5 l.55–56; FD `j1_z_step` (12,8–13,4 %; 8,3–8,7 %; 0,0 %) y `j3_step` (20,1 %; 0,0 %). Ojo: los escalones de J1 y Z se hicieron con el feedforward apagado (S5 l.72).
  - Ganancias guardadas (J1 0,12 / 0,01 / 0,008; Z 0,8 / 0,1 / 0,03; J3 0,0673 / 0,0245 / 0,00489): S4 l.48–50; comprobadas en `datos/raw/2026-12-13_pruebas/ganancias_guardadas.log` (21:59:13–21:59:19).
  - El estudio de simulación usó una planta de catálogo (1:30), no este robot: S4 l.69–70.

## 8 · `traj` — Every millimetre of Z costs 0.25 s

- **Por qué está:** bloque de trayectoria; explica por qué la tarea se mueve como se mueve y prepara al público para
  entender lo que verá en la demo.
- **Texto en pantalla (EN):**
  - Trapezoidal profiles: J1 40 °/s, Z 4 mm/s, J3 49 °/s
  - One joint move of the three axes, straight above each target
  - Only four Z-only segments: 23, 8, 12 and 26 mm
  - Final 12 mm onto the pile at half speed
- **Visual principal:** `docs/imagenes_2026-12-13/graficas/en/apilado_ejes.png` (J1, Z y J3 frente al tiempo en la
  pasada de 22:06, con la banda de fases de cada cubo). Secundario: modelo 3D alternando dos poses de la tarea:
  cogida 3 (J1 177,70°, Z 25 mm, J3 38,03°) y pila (J1 175,69°, Z 25 mm, J3 −85,52°), resaltando la columna Z.
  Reserva 2D: `docs/imagenes_2026-12-13/cad/04_task_layout_plan.png` (dibujo de cinemática, rótulos en inglés).
- **Pie:** `MEASURED on the robot, 13/12; log apilar_2206.log (reference and encoder position). Profile limits: params_finales_2217.log.`
- **Notas del orador (ES):** La trayectoria está diseñada alrededor del eje lento: a cuatro milímetros por segundo,
  cada milímetro de Z cuesta un cuarto de segundo. Por eso no hay altura de viaje común: entre puntos se hace un único
  movimiento articular de los tres ejes a la vez, directo a un punto justo encima del destino. Solo quedan cuatro
  tramos cortos de Z sola: bajar sobre el cubo, despegarlo del soporte, posarlo en la pila a media velocidad y sacar
  los dedos. El movimiento en línea recta cartesiana va en los extras.
- **Números y fuentes:**
  - Velocidades y aceleraciones de perfil (40 °/s, 4 mm/s, 49 °/s): S4 l.48–50; `params_finales_2217.log` l.11, 41, 71.
  - 0,25 s por milímetro; un movimiento articular sin altura común; tramos de 23, 8, 12 (a media velocidad) y 26 mm: S7 l.15–18. Coherente con las órdenes del registro (Z 48 → 31 → 25, subir a 33, retirar 26 mm): `docs/imagenes_2026-12-13/graficas/INDICE.md` l.32; `speed 50` en `apilar_2206.log` (22:07:08 y 22:07:17).
  - Poses de cogida 3 y pila: AnxD l.45–48 (tabla `tab:points`).
  - La posición de la gráfica es referencia y encoder, no una medida exterior: `graficas/INDICE.md` l.12.

## 9 · `results` — Sub-degree tracking, except J3 at full speed

- **Por qué está:** el punto 5 del enunciado (curvas de respuesta) resumido en cuatro filas medidas: escalón,
  seguimiento, los tres ejes a la vez y la tarea.
- **Texto en pantalla (EN):** tabla.

  | Test (maximum error) | J1 | Z | J3 |
  |---|---|---|---|
  | Step, tuned gains: overshoot / settling | 0 % / 0.60 s | 0 % / 1.0 s | 0 % / 0.85 s |
  | Tracking, final feedforward | 0.67° | 0.34 mm | 0.5° |
  | Three joints at once, 100 % speed | 0.65° | 0.42 mm | 2.2° |
  | Stacking run, 22:06 | 0.38° | 0.37 mm | 1.51° |

- **Visual principal:** `informe/report_v2/fig/trio.png` (los tres ejes a la vez, vuelta al 100 %: referencia y
  posición arriba, error abajo). Secundario al pulsar: `docs/imagenes_2026-12-13/graficas/en/apilado_error.png`
  (error de cada eje en la pasada de apilado, con el máximo marcado).
- **Pie:** `MEASURED on the robot, 08/12 and 13/12; logs trio_largo.log and apilar_2206.log. Tracking and three-joint rows: J1 and Z still ran the simulation PID gains; stacking used the gains stored at 21:59. Tracking row: J1 and Z on trapezoids at profile speed; J3 on a sine reference (peak 46 °/s).`
- **Notas del orador (ES):** Todo esto son registros del robot, sin retocar. En escalón, los tres ejes llegan sin
  sobrepaso en un segundo o menos. Siguiendo la referencia, el error se queda en décimas. Con los tres ejes a la vez
  ningún movimiento falló; el codo llega a dos grados solo cuando va a tope y satura el PWM. En el apilado, al coger y
  al soltar, los errores no pasan de dos décimas. Un matiz: seguimiento y trío se midieron con las ganancias de
  simulación en base y Z; las nuevas se guardaron después.
- **Números y fuentes:**
  - Escalón ajustado en el robot (0 % / 0,60 s; 0 % / 1,0 s; 0 % / 0,85 s): S5 l.56; FD `j1_z_step["j1_c.log"]` (0,60 y 0,53 s), `["j2_c.log"]` (1,01 y 0,88 s), `j3_step["j3_pid_kp55_1.log"]` (0,85 s). Asentamiento = entrar en la banda muerta (banda del 2 % en J3): S5 l.47–48.
  - Seguimiento: J1 0,67°: FD `j1_track.max_err_deg` 0,673; Z 0,34 mm: FD `z_track.max_err_mm` 0,338; J3 0,5°: FD `j3_ff[3].max_err_deg` 0,52. Tabla: S5 l.53. Condiciones distintas: J1 y Z son trapecios a la velocidad de perfil (S5 l.33–37); el 0,5° de J3 es con referencia senoidal de ±37° y pico de unos 46 °/s (S5 l.21–24). En trapecios de 49 °/s con Z en marcha J3 llega a 1,36° durante el movimiento: FD `j3_profile[0].max_err_deg`; AnxD l.54–56.
  - Trío al 100 %: J1 0,65°, Z 0,42 mm, J3 2,24°: FD `trio["100"]`; S5 l.79–81. (El 0,73° de J1 de la tabla del informe, S5 l.57, es el máximo entre 30, 60 y 100 % y ocurre al 60 %: FD `trio["60"].max_err_j1_deg`.)
  - Apilado 22:06: 0,38° / 0,37 mm / 1,51°: NA `max_err` (0,38; 0,368; 1,507); FD `stacking`. Al cerrar y al soltar ≤ 0,20° / 0,16 mm / 0,16°: NA `err_at_grip` (máximos 0,197; 0,155; 0,157).
  - Qué ganancias se usaron en cada medida: S4 l.41–43; S5 l.66–68.

## 10 · `demo` — Live: three cubes in about two minutes

- **Por qué está:** la demo va en directo; el público necesita saber qué va a ver, qué mirar y cuánto tarda cada cubo
  para comparar con lo medido.
- **Texto en pantalla (EN):**
  - Farthest cube first: a carried cube never crosses a waiting one
  - Z is moving 92 % of the run
  - Slow release: the gripper opens in 3° steps
  - Measured: 33.9, 35.9, 46.4 s per cube; 119 s whole run
- **Visual principal:** `docs/imagenes_2026-12-13/graficas/en/apilado_xy_fases.png` (izquierda: trayectoria de la punta
  en planta con las tres cogidas y la pila; derecha: tiempo de cada fase por cubo). Queda en pantalla mientras el
  robot apila. No usar como «la pasada medida» los fotogramas del vídeo (`fotos_robot/i_*.png`): fecha de grabación
  desconocida y otra mesa.
- **Pie:** `MEASURED on the robot, 13/12, run of 22:06 at 100 % speed; log apilar_2206.log. Tip path computed from the encoders, not measured from outside. Today's time depends on the starting height of Z.`
- **Notas del orador (ES):** Ahora lo vais a ver; el programa se lanza desde el PC. Fijaos en cuatro cosas. Primero
  coge el cubo más lejano, para que un cubo en la pinza nunca pase sobre otro que espera. Segundo, la columna: Z se
  mueve casi todo el tiempo y la base apenas gira. Tercero, al soltar, la pinza abre despacio para no mover la pila.
  Cuarto, el tercer cubo tarda más: hay que subirlo al tercer piso. La pasada medida duró ciento diecinueve segundos;
  hoy dependerá de la altura de salida.
- **Números y fuentes:**
  - Por cubo 33,9 / 35,9 / 46,4 s; tres cubos 116,2 s; vuelta a reposo 1,9 s; registro completo 118,8 s: `docs/imagenes_2026-12-13/graficas/apilado_tiempos.md` (filas 22:06); NA `compare.per_cube_s_100`, `three_cubes_s_100`, `stream_span_s_100`. El informe redondea a 119 s y «40 s per cube» (total entre tres): S7 l.31 y l.35.
  - Transporte 5,0 / 9,8 / 16,0 s: NA `phases_100[].carry`. Que el tercero tarde más por la subida de Z es una lectura propia (suelta a 75 mm a 4 mm/s), no una frase del informe.
  - Z en movimiento el 92 % de la pasada: NA `speed.z.moving_pct` 91,8. J1 no pasa de 2,75 °/s (7 % de 40 °/s): NA `speed.j1.peak_abs_encoder_speed`.
  - Orden 3, 2, 1 (el más lejano primero): S7 l.13–15; apertura en pasos de 3° durante 1 s: S7 l.18–19.
  - Pinza 92° abierta, 59° cerrada con cubo; coge a Z 25 mm; suelta a 25, 50 y 75 mm: S7 l.9–11.
  - Lanzado desde el PC con `scripts/consola/apilar.py`, no desde el programa guardado en la placa: `MISSING.md` l.64–66; S6 l.50–52.
  - 119 s frente a 127 s por la altura de salida (Z 70 frente a 101 mm), no por las ganancias: `MISSING.md` l.160–161; S7 l.22–23.
  - Al 60 %: tres cubos en 165,1 s (registro 168,9 s; el informe dice 169 s): NA `compare.three_cubes_s_60`, `stream_span_s_60`; S7 l.27.
  - Casillas: cogidas (−250, −200), (−300, −150), (−350, −100) y pila (−200, 200), valores del modelo cinemático: AnxD l.41–48.

## 11 · `limits` — What we did not check or fix

- **Por qué está:** el informe cierra con sus limitaciones y la charla también debe hacerlo; da credibilidad a todo
  lo medido antes.
- **Texto en pantalla (EN):**
  - J1 scale is theoretical; tip positions come from encoders only
  - Z is slow and works close to the duty limit
  - Tracking and three-joint tests not repeated with the stored gains
  - No hardware emergency stop; Bluetooth not tested on the robot
- **Visual principal:** `docs/imagenes_2026-12-13/graficas/en/apilado_velocidades.png` (velocidad de cada eje frente a
  su límite: Z es el eje que limita). Debajo, el botón de salto al índice de anexos.
- **Pie:** `MEASURED on the robot, 13/12; log apilar_2206.log; limits from params_finales_2217.log. Limitations as stated in Section 7 of the report.`
- **Notas del orador (ES):** Para terminar, lo que no está comprobado. La escala de la base es la teórica y las
  posiciones de la punta salen de los encoders, no de una medida exterior. Z es lento y trabaja pegado al límite de
  PWM. Las curvas de seguimiento no se repitieron con las ganancias finales. No hay seta de emergencia: el software
  solo puede soltar los motores. El Bluetooth está en el firmware, sin probar. Y una pasada falló: un cubo se quedó
  pegado a la pinza. El detalle está en los anexos.
- **Números y fuentes:**
  - Limitaciones: S7 l.43–47. Sin corte de 12 V por hardware (los drivers están siempre habilitados): S6 l.46–48; AnxE l.29–30.
  - Posición de la punta por cinemática directa de los encoders: AnxD l.82–83; `graficas/INDICE.md` l.12.
  - Z a 4 mm/s, ciclo medio 0,87 subiendo y 0,82 bajando: S5 l.34–35; FD `z_track.mean_duty_up`, `mean_duty_down`. En el apilado Z va a ≥ 95 % de su límite el 59 % del tiempo: NA `speed.z.at_95pct_vmax_pct` 58,5.
  - Pasada de 21:51 fallida (cubo pegado a la pinza); la de 21:55 terminó sin resultado anotado (no decir que fue buena ni mala): S7 l.28–29.
  - Bluetooth implementado y no probado en el robot: S6 l.20–21.
  - Otras limitaciones que quedan para preguntas o anexos: estudio de simulación sin repetir con la planta medida (S4 l.69–70); cero de J3 desplazado −5,87° tras la pasada fallida, hipótesis sin confirmar de un diente de correa, y cero de J1 +1,15° sin causa (S7 l.38–41); final inferior de Z que no repite (S3 l.59–61).

---

## Remisiones a anexos (botones de salto)

Identificadores tomados de `docs/presentacion/v2/guion/03_anexos.md` (A1–A16) y `02_extras.md` (E1–E5) tal como
estaban el 14/12 al cerrar este guion; si esos archivos cambian de numeración, revisar esta tabla.

| Diapositiva | Remite a | Contenido del destino |
|---|---|---|
| 2 `mech` | A2 — Transmissions: speed and resolution | Velocidad esperada frente a medida, resolución en la punta |
| 3 `iter` | A3 — Design iterations | Las siete iteraciones completas y lo que el CAD predijo mal |
| 3 `iter` | A4 — 3D printing plan | Los cuatro perfiles y las doce bandejas (plan de laminado) |
| 4 `elec` | A5 — Power architecture and pin map | Alimentaciones, tabla de pines |
| 5 `bom` | A1 — Full bill of materials | Las 12 líneas con precio y los elementos sin precio |
| 6 `home` | A8 — Homing sequence and repeatability | Secuencia, repetibilidad, qué falló |
| 6 `home` | A7 — Stored parameters | Escalas y límites guardados y de dónde sale cada uno |
| 7 `loop` | A11 — Feedforward, term by term | Recta velocidad–PWM y las etapas del ajuste |
| 7 `loop` | A9 — PID study in simulation against the robot | Estudio teórico (SIMULACIÓN, modelo antiguo) |
| 7 `loop` | A10 — PID gains before and after: step tests | Escalones de J1, Z y J3 |
| 8 `traj` | E3 — The firmware itself draws straight lines | `movel` frente a `movej` (extra) |
| 8 `traj` | A14 — Kinematics, singularity and task points | Cinemática y puntos de la tarea |
| 9 `results` | A12 — Speed limits and three joints at once | Trío al 30/60/100 %, límites de velocidad |
| 9 `results` | A10 — PID gains before and after: step tests | Fila de escalón de la tabla |
| 10 `demo` | A13 — Stacking time, phase by phase | Fases por cubo, comparación 60 % frente a 100 % |
| 10 `demo` | E2 — A teach pendant runs the real robot | Consola de enseñanza (extra) |
| 11 `limits` | A16 — Limitations and open issues | Lista completa de limitaciones |
| 11 `limits` | E5 — Safety checks stopped a real fault | Seguridades del firmware (extra) |
| 11 `limits` | Índice interactivo de anexos | Todos (cinco familias) |

## Dudas y datos sin confirmar

1. **Encaje de la demo en el tiempo.** He supuesto que la pasada de apilado (≈ 2 min) ocurre DENTRO de los 8–10 min,
   durante la diapositiva 10. Si la demo va aparte, la charla queda en unos 7 min y sobra margen.
2. **Homing en directo.** Duración según la fuente: 62 s con Z cerca de arriba (S3 l.53, `home_all_z_arriba.log`),
   89,9–91,5 s en las pasadas de repetibilidad (`numeros_homing.json`, con el final inferior) y «79 s» en
   `MISSING.md` l.154. No lo pongo en pantalla; hay que decidir si se hace antes de la charla.
3. **Tiempo de hoy.** La pasada medida salió de Z 70 mm; Home All deja ahora Z en 125 mm de reposo, así que el tiempo
   en directo puede no ser 119 s. La diapositiva 10 lo avisa en el pie.
4. **Tiempos del apilado: tres cifras distintas.** 116,2 s (tres cubos), 118,8 s (registro completo) y 119 s (informe,
   119,2 s anotados por el programa). Uso 119 s en la portada, como el informe, y 116,2 s en la demo junto a los tiempos por cubo.
5. **Razón de diseñar desde cero.** No consta en ninguna fuente (`MISSING.md` l.73–74; S2 l.4 lleva un `\todo`). Las
   notas solo dicen que se hizo; si el equipo tiene la razón, añadirla a la diapositiva 1.
6. **Datos reales de impresión.** 12 bandejas, 69 h y 2,0 kg son del plan de laminado; no está confirmado que se
   imprimiera así ni en qué impresora (`MISSING.md` l.80–83). Rotulado como PLAN.
7. **Fuerza de la pinza (3,7 → 6,5 N por mordaza).** El informe la da con «about» y sin decir si es cálculo o medida
   (S2 l.30–31). No hay registro de una medida: tratarla como valor de diseño.
8. **Presupuesto.** La hoja no incluye finales de carrera, fuente, correa y poleas, filamento, tornillería ni MB102
   (`MISSING.md` l.93–96), y tiene discrepancias con el CAD (guías de Z, rodamientos 608, placa ESP32 de 30 o de 38
   pines). Por eso la diapositiva 4 dice solo «ESP32-WROOM-32 board».
9. **Razones de la tabla de componentes.** Redactadas a partir de los documentos del proyecto, no por el equipo
   (`MISSING.md` l.77–78).
10. **Esquema del lazo.** `fig/diagram_loop.png` no dibuja el feedforward, que es el mensaje de la diapositiva 7; hace
    falta una superposición o prescindir de él.
11. **Gráficas `graficas/en/`.** Tienen formato de informe (6,9 in, letra pequeña); las de `es/` son 16:9 con letra
    grande pero rotuladas en español. Si no se leen en pantalla, habría que regenerarlas en inglés a 16:9 (no lo he hecho).
12. **Modelo 3D.** No sé qué ofrece el motor (poses por articulación, resaltado por pieza, ocultar tapas). Las poses
    pedidas están dentro de los límites medidos; cada diapositiva tiene una imagen CAD de reserva.
13. **Fotos.** Solo `fig/photo_robot.jpg` es segura (recortada, sin GPS); en ella la pinza queda recogida. No hay foto
    real del accionador v3, del tensor, de la calibración ni de la pila con fecha conocida.
14. **Ganancias de las pasadas de 21:45, 21:51 y 21:55.** No constan (`MISSING.md` l.52–53); solo se afirma que la de
    22:06 usó las guardadas a las 21:59.
15. **Datos que he dejado fuera por discrepancia** (son de los extras): `movej` de la recta, 1,2 s en S6 l.33 frente a
    1,36 / 1,46 s en `numeros_movel.json`; tests automáticos, 52 y «más de 300» en S6 l.39 frente a 54 y 314 en `HECHOS.md`.
