# Guion de la charla principal — versión de 5 minutos (v2, 14/12/2026)

Sustituye al guion de 10 minutos, guardado sin cambios en `docs/presentacion/v2/guion/01_principal_v1_10min.md`.
Encargo del alumno: 5 minutos sin contar la demo; visión general del robot (mecánica/CAD, electrónica, programación,
estructura del programa) y dos diapositivas de extras; nada de iteraciones, fallos ni detalle de CAD: eso va a los anexos.

Fuentes: `informe/report_v2/` (secciones, anexos, `fig/figure_data.json`), `docs/GUIA_CODIGO.md`,
`firmware/include/config.h`, `docs/imagenes_2026-12-13/graficas/numeros_*.json` y los registros de
`datos/raw/2026-12-13_pruebas/`. No se ha usado la presentación de noviembre.
Abreviaturas: `S0`…`S7` = `informe/report_v2/sections/00_introduction.tex` … `07_task.tex`; `AnxD`, `AnxE` =
`informe/report_v2/annexes/d_curves.tex`, `e_wiring.tex`; `FD` = `informe/report_v2/fig/figure_data.json`;
`NA`, `NM` = `docs/imagenes_2026-12-13/graficas/numeros_apilado.json`, `numeros_movel.json`;
`GC` = `docs/GUIA_CODIGO.md`; `l.` = línea. Rutas relativas a la raíz del proyecto.
Gráficas 16:9 en inglés: `docs/presentacion/v2/assets/graficas/`.

Etiquetas de procedencia de los pies: **MEASURED** (registro del robot), **SIMULATOR**, **CAD**, **COMPUTED**
(calculado a partir de medidas y CAD), **DIAGRAM** (esquema dibujado a partir del código).

## Tabla resumen

| N.º | id | Título | Minuto aprox. | Palabras de notas |
|---|---|---|---|---|
| 1 | `title` | Three closed-loop DC axes, designed from scratch | 0:00 | 62 |
| 2 | `mech` | Gravity loads only the vertical axis | 0:35 | 66 |
| 3 | `elec` | One motor model, two drivers, separate supplies | 1:15 | 65 |
| 4 | `ctrl` | Feedforward does the work; PID corrects the rest | 1:55 | 69 |
| 5 | `prog` | Two tasks: one talks, one controls | 2:35 | 70 |
| 6 | `x1` | A teach pendant, and straight lines by firmware | 3:15 | 67 |
| 7 | `x2` | Tested in simulation, protected on the robot | 3:55 | 66 |
| 8 (opcional) | `demo` | Live: three cubes in about two minutes | 4:30 | 55 |

Total de notas: 520 palabras (465 sin la diapositiva 8), unos 4–4,5 min a ritmo normal. La diapositiva 8 es la
transición a la demo: se dice en unos 25 s y el robot se lanza al terminarla; si el tiempo aprieta, se suprime y sus
dos ideas (el cubo más lejano primero, Z marca el ritmo) se dicen de viva voz durante la demo. El homing se supone hecho
antes de empezar a hablar.

## Hilo de la historia (5 líneas)

1. Qué es: un SCARA propio con tres ejes de CC en lazo cerrado, uno más de lo pedido, dentro del presupuesto.
2. Mecánica: arquitectura R-P-R elegida para apilar, una transmisión distinta por eje y el alcance que da.
3. Electrónica: un solo modelo de motor, dos drivers, un ESP32 y alimentaciones separadas.
4. Programación: lazo de 200 Hz con PID y feedforward, homing en cada arranque, y un firmware de dos tareas que lleva una orden de texto hasta el motor.
5. Extras: consola con gemelo y rectas cartesianas; simulador, tests y seguridades. Después, la demo.

---

## 1 · `title` — Three closed-loop DC axes, designed from scratch

- **Por qué está:** dice en medio minuto qué es el robot, qué va más allá del enunciado y que cumple el presupuesto
  (el único sitio de la charla donde aparece).
- **Texto en pantalla (EN):**
  - SCARA R-P-R: rotating base, lead-screw column, elbow, servo gripper
  - Three identical DC gearmotors in closed loop; assignment asks two
  - Own PID with feedforward at 200 Hz on an ESP32
  - Priced parts: 162.47 EUR, inside the 150–180 EUR window
- **Visual principal:** modelo 3D del robot completo en la pose de reposo (J1 180°, Z 125 mm, J3 0°, los dos eslabones
  en línea), giro lento, sin resaltar piezas. Al lado, pequeña, la foto real `informe/report_v2/fig/photo_robot.jpg`
  (ya recortada y sin GPS). Reserva CAD: `docs/imagenes_2026-12-13/cad/01_robot_iso.png`.
- **Pie:** `3D model: CAD (final assembly). Photo: the built robot, 13/12. Budget: the team's priced sheet, docs/BOM/BOM.xlsx.`
- **Notas del orador (ES):** Este es nuestro robot: un SCARA con base giratoria, columna vertical con husillo, codo y
  pinza. El enunciado pedía dos ejes de corriente continua en lazo cerrado; aquí hay tres, con el mismo motor. Lo
  diseñamos desde cero y el control es nuestro: un PID con feedforward en un ESP32. Las piezas compradas suman ciento
  sesenta y dos euros, dentro del presupuesto.
- **Números y fuentes:**
  - Tres ejes de CC en lazo cerrado, uno más de lo pedido; 200 Hz: S0 l.8–9; `firmware/include/config.h` l.64 (`CONTROL_HZ = 200`).
  - 162,47 EUR, ventana 150–180: `informe/report_v2/generated/values.tex` l.1; S1 l.58–59. Es la hoja con precio (12 líneas); no incluye finales de carrera, fuente, correa, filamento ni MB102: `informe/report_v2/MISSING.md` l.93–96 → anexo A1.
  - Pose de reposo (180°, 0°, 125 mm): S3 l.50–51.

## 2 · `mech` — Gravity loads only the vertical axis

- **Por qué está:** bloque de mecánica/CAD a vista de pájaro: por qué un SCARA, qué transmisión lleva cada eje y hasta
  dónde llega.
- **Texto en pantalla (EN):** tabla.

  | Joint | Transmission | Range (software limits) |
  |---|---|---|
  | J1 base | printed ring gear 64/21 | 150.6 to 200.7° |
  | J2 column (Z) | T8 lead screw, 8 mm per turn | 12 to 246.6 mm |
  | J3 elbow | GT2 belt 20/60 | −110.4 to +76.9° |

- **Visual principal:** modelo 3D en la pose de reposo (J1 180°, Z 125 mm, J3 0°), vista lateral; resaltar en tres
  pasos, uno por fila: (1) `Pinion_Base` y la corona de J1, (2) `Tornillo_sin_fin` y las cuatro `Columna`,
  (3) `Polea_16mm`, `Polea44mm` y `Correa_J3` dentro del `Codo` (ocultar `Codo_superior` y `Cobertura_Codo`). Nombres de
  pieza según `docs/presentacion/v2/assets/robot_parts_nombres.txt`. Imagen secundaria pequeña:
  `informe/report_v2/fig/workspace_measured.png` (alcance en planta).
  Reservas CAD: `docs/imagenes_2026-12-13/cad/01_robot_side.png` y `docs/imagenes_2026-12-13/cad/02c_elbow_belt_tensioner.png`.
- **Pie:** `3D model: CAD. Limits: MEASURED on the robot, 13/12. Reach: COMPUTED from the measured limits and the CAD link lengths (L1 = 200 mm, L3 = 185 mm).`
- **Notas del orador (ES):** Elegimos un SCARA porque la gravedad solo carga el eje vertical: base y codo se mueven en
  horizontal y nunca sostienen el brazo. Y apilar es, sobre todo, subir y bajar. Cada eje tiene su transmisión: corona
  impresa en la base, husillo en la columna y correa en el codo. Está diseñado en Solid Edge e impreso en PETG. La
  zona azul es el alcance calculado.
- **Números y fuentes:**
  - Transmisiones: S1 l.16–18. Límites de software: S3 l.26; `datos/raw/2026-12-13_pruebas/params_finales_2217.log` l.22–23, 52–53, 82–83.
  - «Gravedad solo en Z», «apilar es subir y bajar»: S1 l.3–5. Solid Edge y PETG: S2 l.3 y l.8.
  - L1 = 200 mm, L3 = 185 mm (184,98): S6 l.23; `docs/imagenes_2026-12-13/cad/INDICE.md` l.76. Alcance calculado, con la zona prohibida sobre la base: S6 l.7–9.

## 3 · `elec` — One motor model, two drivers, separate supplies

- **Por qué está:** bloque de electrónica: qué componentes hay y cómo se conectan, en una tabla y un esquema.
- **Texto en pantalla (EN):** tabla.

  | Component | Role |
  |---|---|
  | 3 × JGB37-520, 12 V, 1:270, Hall encoder | the three joints; one model, one driver type |
  | ESP32-WROOM-32 board | control; counts the encoders in hardware |
  | 2 × TB6612FNG | H-bridges; J3 uses two channels in parallel |
  | MB102 supply module | 3.3 V for logic and sensors, 5 V for the servo |
  | 6 limit switches, SG90 servo | homing references; gripper |

- **Visual principal:** `informe/report_v2/fig/diagram_wiring.png` (potencia y señal tal como está cableado el 13/12).
  No usar `informe/report_v2/fig/diagram_electronics.png` (anterior al MB102).
- **Pie:** `DIAGRAM drawn from docs/PINOUT.md, as wired on 13/12.`
- **Notas del orador (ES):** La electrónica es corta a propósito. Los tres ejes llevan el mismo motorreductor con
  encoder: un solo tipo de driver y un solo juego de parámetros. El ESP32 cuenta los encoders por hardware. Los doce
  voltios van directos a los drivers; lógica, sensores y servo tienen su propia fuente. Seis finales de carrera, dos
  por eje, dan la referencia. El PC se conecta por USB.
- **Números y fuentes:**
  - Componentes y su función: S1 l.34–47 (tabla `tab:components`). 1:270 confirmado en el robot: S1 l.7–8; S3 l.9–10.
  - TB6612FNG, J3 con dos canales en paralelo: S1 l.38–39. Dos finales por eje: S1 l.44–45.
  - 12 V directos a los drivers; MB102 con raíles de 3,3 V y 5 V; ESP32 por USB con masa común: AnxE l.4–7.

## 4 · `ctrl` — Feedforward does the work; PID corrects the rest

- **Por qué está:** bloque de programación a alto nivel: el lazo, la ley de control propia y el homing, con un único
  resultado medido que lo justifica.
- **Texto en pantalla (EN):**
  - Every 5 ms, per joint: trapezoid reference → PID + feedforward → PWM
  - Feedforward gains come from a measured speed-against-PWM line
  - Homing on every start: zero taken at a limit-switch edge
  - J3 tracking error: 8.9° with first gains, 0.5° with full feedforward
- **Visual principal:** esquema del lazo dibujado en la propia diapositiva (no hay imagen válida:
  `informe/report_v2/fig/diagram_loop.png` no dibuja el feedforward). Cajas, de izquierda a derecha:
  `Trapezoid profile (r, ṙ, r̈)` → sumador `e = r − y` → `PID` → sumador → `PWM, 20 kHz` → `TB6612` → `Motor + gearbox`
  → `Hall encoder` de vuelta al primer sumador; rama superior `Feedforward: kv·ṙ + kf·sign(ṙ) + ka·r̈` desde el perfil
  al segundo sumador; caja inferior `Homing: limit switch sets the encoder zero`. Al pulsar, a la derecha:
  `docs/presentacion/v2/assets/graficas/j3_feedforward.png`.
- **Pie:** `DIAGRAM drawn from the firmware (Axis, Pid, Trajectory). Curve: MEASURED on the robot, 13/12; logs j3_ajuste/01_base … 05_fino.`
- **Notas del orador (ES):** Cada eje ejecuta nuestro controlador cada cinco milisegundos. La referencia nunca salta:
  sale de un perfil trapezoidal. Al PID se le suma un feedforward cuyas ganancias salen de una recta medida de
  velocidad frente a PWM; así el PID solo corrige lo que queda. En el codo, el error de seguimiento bajó de casi nueve
  grados a medio. Como los encoders son relativos, cada arranque empieza con el homing.
- **Números y fuentes:**
  - Ciclo de 5 ms, perfil trapezoidal, ley de control: S4 l.3–12; `config.h` l.64. PWM de 20 kHz: `config.h` l.66.
  - Ganancias de feedforward a partir de la recta velocidad–PWM: S4 l.22–26.
  - J3: 8,9° (ganancias de simulación) → 0,5° (feedforward completo y PID reajustado): S5 l.22–24; FD `j3_ff[0].max_err_deg` 8,87 y `j3_ff[3].max_err_deg` 0,52. Entre ambas etapas cambió también el PID (3,1° con el PID a mano): no atribuir toda la mejora al feedforward.
  - Homing: se toma el cero en el flanco del final de carrera: S3 l.46–47; GC l.108–109.

## 5 · `prog` — Two tasks: one talks, one controls

- **Por qué está:** estructura del programa, pedida expresamente: tareas y módulos del firmware, protocolo, lado del
  PC y cómo llega una orden hasta el motor.
- **Texto en pantalla (EN):**
  - Control task, 200 Hz: planner, PID + feedforward, protections, PWM
  - Background task: text commands, homing sequence, events, telemetry
  - PC side: Python teach pendant, or scripts, over USB
  - `move j3 45` → Shell → Robot → Planner → Axis → Motor
- **Visual principal:** esquema dibujado en la propia diapositiva. Columna izquierda `PC`: `Teach pendant (Python)` y
  `Scripts` → flecha `text line over USB` (y de vuelta `ok / err, events, telemetry`). Columna central
  `ESP32 — background task`: `Shell + CommandParser` → `Robot (state, home all, programs)` → `Kinematics + Planner`.
  Columna derecha `ESP32 — control task, 200 Hz`: `Planner step` → `3 × Axis: Encoder → PID + feedforward → protections`
  → `Motor (TB6612)`. Entre las dos tareas, `shared state (lock)`. Resaltar en secuencia el camino de `move j3 45`.
  Reserva si no hay esquema: `informe/report_v2/fig/diagram_loop.png` (rotular que no dibuja el feedforward).
- **Pie:** `DIAGRAM drawn from the firmware structure (docs/GUIA_CODIGO.md, firmware/src).`
- **Notas del orador (ES):** El firmware tiene dos tareas. La de control corre doscientas veces por segundo: calcula
  el siguiente punto de la trayectoria y, en cada eje, lee el encoder, aplica el PID y las protecciones y saca el PWM.
  La de fondo atiende las órdenes de texto. Una orden como «move j3 45» sale del PC por USB, la interpreta el Shell,
  el planificador genera el perfil y el eje lo sigue.
- **Números y fuentes:**
  - Dos tareas; control a 200 Hz en el núcleo 1; estado compartido con cerrojo: GC l.64–97; `config.h` l.64 y l.73.
  - Contenido de cada tarea (planificador, `Axis::tick`, `Shell::poll`, `Robot::service`, eventos): GC l.64–92; pasos del ciclo de un eje: GC l.99–118.
  - Camino de una orden (`Shell` → `Robot` → `Kinematics`/`Planner` → `Axis::track` → PID → PWM): GC l.79–82 y l.197–198.
  - Protocolo de líneas de texto con `ok` / `err`, eventos y telemetría: GC l.15–16; S6 l.18–19.
  - Lado del PC (consola en `pc/gui/`, cliente en `pc/robotctl/`, scripts en `scripts/consola/`): GC l.155–171 y l.184.
  - Lo descargado solo da acceso al hardware; única librería añadida, `ESP32Encoder`: GC l.32–36.

## 6 · `x1` — A teach pendant, and straight lines by firmware

- **Por qué está:** primer par de extras, los dos que se ven: el control con interfaz gráfica (extra citado en el
  enunciado) y la cinemática inversa en la placa, con un resultado medido.
- **Texto en pantalla (EN):**
  - Python teach pendant: Move, Points, Programs and Console tabs
  - Live twin drawn from the encoder telemetry
  - Inverse kinematics solved on the ESP32 every 5 ms
  - 363 mm line: 2.9 mm off with `movel`, 60 mm with `movej`
- **Visual principal:** dos imágenes lado a lado. Izquierda: `informe/report_v2/fig/gui_mover.png` (captura REAL de la
  consola conectada al robot el 13/12; interfaz en español). Derecha:
  `docs/presentacion/v2/assets/graficas/movel_recta.png` (recta de 363 mm con `movel` y con `movej`).
  No usar aquí las capturas de `docs/imagenes_2026-12-13/interfaz/` (son del simulador).
- **Pie:** `Screenshot: the teach pendant connected to the robot, 13/12 (UI in Spanish). Line: MEASURED, log movel_demo_2215.log; tip position computed from the encoders, not measured from outside.`
- **Notas del orador (ES):** Dos extras que se ven. La consola es una aplicación nuestra en Python: mueve cada eje,
  guarda puntos y programas y dibuja el brazo en vivo con los encoders. Y el ESP32 resuelve la cinemática inversa en
  cada ciclo, así que la punta puede ir en línea recta: en 363 milímetros se desvía menos de tres; con el movimiento
  articular, sesenta. A cambio, tarda diez veces más.
- **Números y fuentes:**
  - Cuatro pestañas (Mover, Puntos, Programas, Consola): `pc/gui/teach_pendant.py` l.287–290; S6 l.12–16. Gemelo dibujado con la telemetría: GC l.166.
  - Cinemática inversa en cada ciclo de control: S6 l.29–30.
  - Recta de 363,2 mm; `movel` máx. 2,86 mm; `movej` máx. 59,74 mm: NM `movel_demo_2215.log` → `line_mm`, `movel_max_abs_dev_mm`, `movej_max_abs_dev_mm`.
  - «Diez veces más»: 13,88 y 14,08 s con `movel` frente a 1,36 y 1,46 s con `movej`: NM `legs[].moving_s`; S6 l.33 (13,9 s y 1,4 s); AnxD l.82 («ten times faster»).
  - La punta es cinemática directa de los encoders: AnxD l.82–83.

## 7 · `x2` — Tested in simulation, protected on the robot

- **Por qué está:** segundo par de extras, los que no se ven pero sostienen el resto: el mismo firmware como simulador
  con tests, y las protecciones, una de ellas con un suceso real registrado.
- **Texto en pantalla (EN):**
  - Hardware-independent C++: ESP32, unit tests and PC simulator
  - 54 firmware tests; more than 300 for the PC tools
  - Motors start disabled; software limits; stop from any channel
  - Stall check (0.4 s) stopped J1 with a switch unplugged
- **Visual principal:** `docs/imagenes_2026-12-13/interfaz/05_apilar_secuencia_2x4.png` (mosaico del gemelo ejecutando
  `apilar`) con el rótulo visible **«SIMULATOR (same firmware built for the PC)»**. Debajo o al lado, en tipografía de
  consola y rotulada «robot log, 13/12»: `19:26:21 evt j1 stall -121.7 -0.25` / `evt j1 fault reason=stall`.
- **Pie:** `Screenshots: SIMULATOR, 13/12 — not the real robot. Stall event: MEASURED, robot log home_all.log, 13/12 19:26. Test counts: repository, 14/12.`
- **Notas del orador (ES):** Y dos que no se ven. El mismo código de control corre en el ESP32, en los tests y en un
  simulador en el PC; estas imágenes son del simulador. Y las protecciones: arranca deshabilitado, tiene límites por
  software y detección de calado, que paró de verdad la base cuando un final quedó desconectado. No hay seta de
  emergencia: los doce voltios se cortan a mano.
- **Números y fuentes:**
  - Mismo C++ en placa, tests y simulador: S6 l.36–38; GC l.150–151.
  - 54 tests de firmware: S6 l.39; recuento propio de hoy, 54 `RUN_TEST` en `firmware/test/`. PC: S6 l.39 dice «more than 300»; `02_extras.md` cuenta 314 recogidos por `pytest` (no ejecutados hoy), por eso en pantalla va «more than 300».
  - Arranque deshabilitado, límites de software, paro desde cualquier canal: S6 l.19–20 y l.43–45.
  - Calado en 0,4 s: S6 l.44; `params_finales_2217.log` l.25 (`stallms 400`). Suceso real: `datos/raw/2026-12-13_pruebas/home_all.log` l.317–318 (`19:26:21 evt j1 stall -121.7 -0.25`, `fault reason=stall`); que la causa fue un final de J1 sin señal lo dice `docs/ESTADO_2026-12-13.md` (citado en `02_extras.md`, E5), no el registro.
  - Sin parada por hardware: S6 l.46–48; S7 l.47.
  - Capturas de `interfaz/`: todas del simulador: `docs/imagenes_2026-12-13/interfaz/INDICE.md` l.3–4.

## 8 (opcional) · `demo` — Live: three cubes in about two minutes

- **Por qué está:** transición a la demo; le dice al público qué va a ver y qué mirar. Solo si cabe en el tiempo.
- **Texto en pantalla (EN):**
  - Farthest cube first: a carried cube never crosses a waiting one
  - Z is the slow axis: it moves 92 % of the run
  - Measured on 13/12: 33.9, 35.9, 46.4 s per cube; 119 s
- **Visual principal:** `docs/presentacion/v2/assets/graficas/apilado_xy_fases.png` (trayectoria de la punta en planta
  y tiempo de cada fase por cubo); queda en pantalla mientras el robot apila.
- **Pie:** `MEASURED on the robot, 13/12, run of 22:06 at 100 % speed; log apilar_2206.log. Tip path computed from the encoders. Today's time depends on the starting height of Z.`
- **Notas del orador (ES):** Ahora lo vais a ver apilar tres cubos. Fijaos en dos cosas. Coge primero el cubo más
  lejano, para que un cubo en la pinza nunca pase sobre otro que espera. Y mirad la columna: Z es el eje lento y se
  mueve casi todo el tiempo. La pasada que medimos duró ciento diecinueve segundos.
- **Números y fuentes:**
  - Por cubo 33,9 / 35,9 / 46,4 s: NA `compare.per_cube_s_100`; 119 s: S7 l.31 y l.35 (registro 118,8 s: NA `compare.stream_span_s_100`; tres cubos sin la vuelta a reposo 116,2 s).
  - Z en movimiento el 92 % de la pasada: NA `speed.z.moving_pct` 91,8. Z a 4 mm/s: S4 l.49.
  - Orden 3, 2, 1, el más lejano primero: S7 l.13–15.
  - Lanzado desde el PC con `scripts/consola/apilar.py`, no desde el programa guardado en la placa: `MISSING.md` l.64–66.
  - 119 s frente a 127 s por la altura de salida de Z (70 frente a 101 mm): `MISSING.md` l.160–161.

---

## Remisiones a anexos (botones de salto por diapositiva)

Identificadores de `docs/presentacion/v2/guion/03_anexos.md` (A1–A16) y `02_extras.md` (E1–E5), leídos el 14/12.

| Diapositiva | Botón a | Para qué pregunta |
|---|---|---|
| 1 `title` | A1 — Full bill of materials | Qué se compró y qué no tiene precio |
| 1 `title` | A15 — Project timeline | Cuándo se hizo cada cosa |
| 2 `mech` | A2 — Transmissions: speed and resolution | Cuentas por unidad, velocidades, por qué Z es lento |
| 2 `mech` | A3 — Design iterations | Qué no funcionó a la primera |
| 2 `mech` | A4 — 3D printing plan | Perfiles, bandejas, horas |
| 3 `elec` | A5 — Power architecture and pin map | Pines y por qué hay fuente aparte |
| 4 `ctrl` | A11 — Feedforward, term by term | Qué aporta cada término |
| 4 `ctrl` | A10 — PID gains before and after | Ganancias y escalones por eje |
| 4 `ctrl` | A9 — PID study in simulation | Estudio teórico (simulación) |
| 4 `ctrl` | A8 — Homing sequence and repeatability | Secuencia y cuánto repite el cero |
| 4 `ctrl` | A12 — Speed limits and three joints at once | Límites del perfil y los tres ejes a la vez |
| 5 `prog` | A6 — Firmware structure and safety checks | Qué código es propio; dos tareas |
| 5 `prog` | A7 — Stored parameters | De dónde sale cada parámetro guardado |
| 6 `x1` | A14 — Kinematics, singularity and task points | Ecuaciones y singularidad |
| 6 `x1` | E2, E3 (versión completa en `02_extras.md`) | Detalle de la consola y de `movel` |
| 7 `x2` | A6 — Firmware structure and safety checks | Lista de protecciones |
| 7 `x2` | A16 — Limitations and open issues | Lo no probado (Bluetooth, programas en la placa, seta) |
| 8 `demo` | A13 — Stacking time, phase by phase | En qué se van los 119 s |
| 8 `demo` | A14 — Kinematics and task points (A14b) | De dónde salen los puntos |
| Todas | Índice interactivo de anexos | Cinco familias |

## Contenido retirado de la charla → anexo que lo cubre

Estado: **CUBIERTO**, **PARCIAL** (está, pero falta algo que se indica) o **NO CUBIERTO** (hay que añadirlo).

| Contenido retirado (diapositiva del guion de 10 min) | Anexo | Estado | Qué falta |
|---|---|---|---|
| Velocidades medidas a ciclo 0,95, resolución, Z tarda 59 s (`mech`) | A2 | CUBIERTO | — |
| Iteraciones de CAD y predicciones falladas del CAD (`iter`) | A3 | CUBIERTO | — |
| Plan de impresión: PETG, 12 bandejas, 69 h (`iter`) | A4 | CUBIERTO | — |
| Avería de alimentación (3,8 V), pines (`elec`) | A5 | CUBIERTO | — |
| Presupuesto por grupos y elementos sin precio (`bom`) | A1 | CUBIERTO | El gráfico de barras G1 sigue sin generar (opcional) |
| Calibración de escalas con cinta y folio; J1 teórica (`home`) | A2b, A7a | CUBIERTO | A2b es opcional: mantenerla |
| Secuencia de Home All y repetibilidad 0,04° / 0,20 mm (`home`) | A8 | CUBIERTO | Usar la gráfica 16:9 `assets/graficas/homing_repetibilidad.png` |
| Desplazamientos del cero de J1 de −2,2° y +0,7° en los dos primeros Home All (`home`) | A8 (solo en sus fuentes), A16 | PARCIAL | A16 muestra +1,15° y −5,87°, pero los −2,2° / +0,7° no salen en pantalla en ningún anexo |
| Método de ajuste en tres pasos y recta velocidad–PWM (`loop`) | A11, A2b | PARCIAL | A11 lo dice en una línea al pie; `speed_pwm.png` solo está en A2b (opcional) y sin versión 16:9 |
| Etapas del feedforward de J3 y de J1 (`loop`) | A11 | CUBIERTO | — |
| Sobrepaso con ganancias de simulación y ganancias guardadas (`loop`) | A9, A10 | CUBIERTO | Usar `assets/graficas/j1_z_step.png` como figura de reserva de A10 |
| Trayectoria de la tarea: un `movej` sin altura común, cuatro tramos de Z (23, 8, 12, 26 mm), posado a media velocidad, apertura en pasos de 3° (`traj`) | A13 | PARCIAL | A13 da los tiempos por fase, no el razonamiento ni los milímetros de cada tramo; `apilado_ejes.png` no aparece en ningún anexo. Añadir una vista «A13c — How the stacking path is built» |
| Seguimiento de Z y J1 a velocidad de perfil: 0,34 mm y 0,67° (`results`) | A12a, A11 | PARCIAL | Los números están; la figura `assets/graficas/tracking.png` solo es reserva de A12a |
| Tres ejes a la vez, 30/60/100 % (`results`) | A12b | CUBIERTO | Ya no hay solape: A12b puede usar `assets/graficas/trio.png` |
| Errores en la pasada de apilado: 0,38° / 0,37 mm / 1,51°; al coger y soltar ≤ 0,20° / 0,16 mm / 0,16° (`results`) | — | **NO CUBIERTO** | Añadir a A13 una vista con `assets/graficas/apilado_error.png` y esos seis números (`numeros_apilado.json`: `max_err`, `err_at_grip`) |
| Tabla resumen de resultados por eje (escalón, seguimiento, trío, apilado en una sola tabla) (`results`) | A10, A11, A12 | PARCIAL | Está repartida en tres anexos; no hay una tabla única. Opcional: una diapositiva «Measured results at a glance» |
| Tabla de pasadas de apilado (21:45 al 60 %, 21:51 fallida, 21:55 sin resultado anotado, 22:06 buena) y comparación 60 % / 100 % (`demo`) | — | **NO CUBIERTO** | `03_anexos.md` la descartó porque «es de la charla»; ya no lo es. Añadirla a A13 (tabla de S7 l.25–32 y `assets/graficas/apilado_comparacion.png`), con la nota de que 119 s frente a 127 s se debe a la altura de salida |
| Tiempos por fase y por cubo, Z se mueve el 92 % (`demo`) | A13 | CUBIERTO | — |
| Puntos de la tarea, casillas, pinza 92° / 59° (`demo`) | A14b, A7b | CUBIERTO | — |
| El apilado medido se lanzó desde el PC; los programas guardados solo se leyeron de vuelta (`demo`) | A16 (última fila) | PARCIAL | A16 dice «stored programs not tested on the robot», no que el apilado se lanzó con `apilar.py` |
| Limitaciones (`limits`) | A16 | CUBIERTO | Que las posiciones de la punta salen de los encoders solo está en las notas de A16 y en pies de A13/A14: subirlo a una fila |
| Extra E1: tablero de extras con su estado (robot / simulador / solo implementado) | — | **NO CUBIERTO** | Añadir un anexo «Extras and their status» con el inventario de `02_extras.md` §1 |
| Extra E2: pestañas Puntos y Programas, cinco puntos guardados en la flash, telemetría | — | **NO CUBIERTO** | Añadir anexo «Teach pendant» (capturas de `interfaz/`, rotuladas SIMULATOR) y el formato de telemetría `D,t_ms,q1..q3,r1..r3,u1..u3,x,y,z,state` (`docs/PROTOCOLO.md` l.25) |
| Extra E3: triángulo con `movel` (2,75 mm frente a 13,0 mm) y tiempos por tramo | A14 (solo ecuaciones) | PARCIAL | Añadir a A14 una vista con `assets/graficas/movel_triangulo.png` |
| Extra E4: programas guardados (ejecutados en simulador, leídos en el robot), recuento de tests por carpeta | A6 (una línea), A16 | PARCIAL | Falta el esquema «same C++ → ESP32 / tests / simulator» y el recuento por carpeta |
| Extra E5: tabla de seguridades con su estado y el suceso real de calado; captura de PARADA (simulador) | A6 | PARCIAL | A6 lista las protecciones sin decir cuáles se probaron en el robot, cuáles en simulador y cuáles no; falta el suceso del 13/12 a las 19:26 |
| Demos en directo de los extras (D1–D5 de `02_extras.md` §3) | — | fuera de los anexos | Decidir si la recta con `movel` (D2, unos 40 s) se hace junto a la demo de apilado; en 5 min de charla no cabe |

## Dudas y datos sin confirmar

1. **Diapositiva 8.** Con ella las notas suman 520 palabras (límite 520); sin ella, 465. Si se ensaya y pasa de 5 min, es la primera que se quita.
2. **Esquemas por dibujar.** Las diapositivas 4 y 5 necesitan un esquema nuevo en HTML (lazo con feedforward; dos tareas y camino de una orden). `03_anexos.md` los tiene como G4 y G3 «por generar». Sin ellos, la reserva `diagram_loop.png` no dibuja el feedforward.
3. **Modelo 3D.** Los nombres de pieza citados en la diapositiva 2 salen de `assets/robot_parts_nombres.txt`; no he encontrado allí una pieza llamada «corona» (puede ser parte de `PlatoInferior_Base`), ni sé si el motor permite ocultar piezas.
4. **Mejora de J3 (8,9° → 0,5°).** Entre esas dos etapas cambió también el PID; la viñeta dice «first gains» y «full feedforward» para no atribuirlo todo al feedforward.
5. **Tests del PC.** El informe dice «more than 300» y `02_extras.md` 314 recogidos sin ejecutar hoy; en pantalla va «more than 300». Los 54 de firmware los he contado hoy (`RUN_TEST`).
6. **Suceso de calado.** El registro confirma el evento (19:26:21, J1 giró 121,7); que la causa fue el final desconectado sale de `docs/ESTADO_2026-12-13.md` a través de `02_extras.md`, no lo he leído en el original.
7. **Razón de diseñar desde cero.** Sigue sin constar en ninguna fuente; las notas solo dicen que se hizo.
8. **Presupuesto.** 162,47 EUR es la hoja con precio; faltan por valorar finales de carrera, fuente, correa, filamento y MB102 (A1 lo dice).
9. **Tiempo de la demo de hoy.** El reposo deja Z a 125 mm; la pasada de 119 s salió de 70 mm y las de 127 s de 101 mm, así que hoy puede tardar más.
10. **Demos en directo de los extras.** `02_extras.md` proponía D1 (consola) y D2 (recta) en directo; con 5 min no caben en la charla. Queda por decidir si se hacen después del apilado.
