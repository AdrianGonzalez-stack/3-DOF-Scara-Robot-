# Guion 02 — Bloque de extras (≈ 3 minutos, 5 diapositivas)

Escrito el 14/12/2026. Texto en pantalla en inglés; notas del orador en español. Todo lo que aparece aquí se ha
comprobado en el código (solo lectura), en el informe v2 y en los registros de `datos/raw/2026-12-13_pruebas/`.
No se ha tocado el robot, el puerto serie ni ningún archivo fuera de este.

## 0. Qué pide el enunciado y qué cuenta como extra

Fuente: `Laboratorio/Robot Control Architectures.pptx.pdf`, pp. 11–13 y 15 (texto extraído del PDF).

- Mínimo (p. 11–12): al menos 3 GdL; 2 en lazo cerrado con motores de CC (ni paso a paso ni servos); homing; PID
  programado por el grupo; 150–180 EUR; tarea de apilar cubos.
- Extras (p. 13): «additional capabilities ... will be considered positively, as long as the robot meets the minimum».
  Ejemplos citados: **control con GUI visual**, **control con mando remoto**, **estimación detallada del PID** (cálculo
  u optimización, no solo a mano). Ideas propias «with the professor's approval».

## 1. Inventario de extras (comprobado)

Estados: **ROBOT** = medido o usado en el robot real con registro; **SIM** = probado solo en el simulador o en tests;
**IMPL** = está en el código, sin prueba en el robot ni registro.

| # | Extra | Dónde está en el código | Estado | Evidencia | ¿Diapositiva? |
|---|---|---|---|---|---|
| 1 | Tercer eje de CC en lazo cerrado (se exigen 2) | `firmware/src/Axis.cpp`, `Pid.cpp` (una instancia por eje) | ROBOT | `trio_100.log`, `apilar_2206.log`; `informe/report_v2/fig/trio.png` | Solo se nombra en E1 (lo explica la charla principal) |
| 2 | Feedforward (kv, kf, ka) y perfil trapezoidal | `Axis::motionFf` (`Axis.cpp:414-421`), `Trajectory.cpp` (`Profile::plan`) | ROBOT | `informe/report_v2/fig/j3_feedforward.png`, `annex_j1_feedforward.png` | Solo se nombra en E1 (bloque de programación de la charla principal) |
| 3 | Movimiento articular sincronizado `movej` | `Planner::startJoint` (`Trajectory.cpp:102`), orden en `Shell.cpp:48` | ROBOT | Todo el apilado: `apilar_2206.log` | E3 (como término de comparación) |
| 4 | Cinemática inversa en el ESP32 y recta cartesiana `movel` | `Kinematics.cpp` (`ik`, `jacobian`, `isSingular`), `Planner::startLinear` (`Trajectory.cpp:145`), `Shell.cpp:49` | ROBOT | `movel_demo_2215.log` (recta), `movel_demo_2213.log` (triángulo); `docs/imagenes_2026-12-13/graficas/en/movel_recta.png`; `numeros_movel.json` | **E3** |
| 5 | Jog cartesiano `jogc` | `Planner::jogCart` (`Trajectory.cpp:219`), `Shell.cpp:54` | IMPL (tests) | Ningún registro del robot lo contiene | No. Si se nombra: «implemented» |
| 6 | Consola de enseñanza (GUI) con gemelo 2D en vivo | `pc/gui/teach_pendant.py` (887 líneas), `pc/gui/gemelo.py` (682) | ROBOT | Captura real `informe/report_v2/fig/gui_mover.png` (COM12, 13/12); `datos/raw/consola/sesion.log` | **E2** |
| 7 | Puntos con nombre guardados en la flash | `firmware/src/PointStore.cpp` (LittleFS, `/points.csv`) | ROBOT (guardados y leídos; sin registro de un «ir a punto») | `puntos_y_programas.log`: `p list` → `ok n=5` | E2 (una viñeta) |
| 8 | Programas guardados en la placa (bucles, esperas, subprogramas) | `firmware/src/ProgramRunner.cpp`; `scripts/consola/subir_programas.py` | SIM (ejecutados) / ROBOT (solo leídos de vuelta) | `sesion.log` 22:22:32 `prog cat recta`; captura de simulador `interfaz/04b_programas_apilar_ejecutando.png` | E4 (una viñeta, con la reserva dicha) |
| 9 | Simulador con el mismo firmware (SIL) | `firmware/src/Sim*.cpp`, entorno `sim_native` de `platformio.ini`; `pc/sim/sil.py`; `scripts/run_sim.ps1` | SIM (por definición) | Capturas `docs/imagenes_2026-12-13/interfaz/` (todas del simulador) | **E4** |
| 10 | Tests automáticos | `firmware/test/` (7 carpetas), `pc/tests/` (16 archivos) | SIM | Recuento de hoy: 54 `RUN_TEST` en firmware; 314 tests recogidos por `pytest --collect-only` (no se han ejecutado hoy) | **E4** |
| 11 | Detección de calado | `Axis.cpp:600-612`; `stallms` 400 en `params_finales_2217.log` | ROBOT (saltó de verdad) | `home_all.log` 19:26:21: `evt j1 stall -121.7` con el final de J1 desconectado | **E5** |
| 12 | Límites blandos y rechazo de destinos fuera de rango | `Axis.cpp:192, 426`; `Robot.cpp:644, 701` (`OUT_OF_RANGE`) | ROBOT (activos; aviso visible en la captura) | `gui_mover.png`: rótulo «CERCA DE LÍMITE: J1 J3», deslizadores 150,6–200,7 / 12–246,6 / −110,4–76,9 | E5 |
| 13 | Parada (`stop`, `estop`, tecla Esc), hombre muerto 300 ms, arranque deshabilitado | `Robot::estop` (`Robot.cpp:385`), `DEADMAN_MS` (`config.h:109`), GUI `teach_pendant.py:247` | SIM (captura); en el robot el script manda `stop` al abortar, sin registro de una PARADA pulsada | `interfaz/06c_mover_parada_emergencia.png` (simulador) | E5 (rotulado «simulator») |
| 14 | Fallo de final de carrera: `no_switch` y `wrong_dir` | `Axis.cpp:235, 319-320` | `wrong_dir`: ROBOT (`home_all.log` 19:50, `fault=wrong_dir`). `no_switch`: SIM (añadido después de la avería; no provocado en el robot) | `docs/ESTADO_2026-12-13.md` (20:30) | E5 (en las notas) |
| 15 | Zona prohibida sobre la base (z < 37 mm) y singularidad (3°) | `Kinematics.cpp:56, 82`; `geometry.h:50`; `Kinematics.h:28` | SIM (tests); ningún registro del robot con `KEEP_OUT` o `SINGULAR` | `test_kinematics` | No (anexo) |
| 16 | Error de seguimiento y watchdog | `Axis.cpp:585-595`; `Esp32App.cpp:45-66, 118` | IMPL (sin prueba automática ni registro; `docs/REQUISITOS.md` S4, S7) | — | No |
| 17 | Protocolo de texto y telemetría CSV (`stream <ms>`) | `Shell.cpp` (tabla de órdenes), `CommandParser.cpp`; `docs/PROTOCOLO.md` | ROBOT | Todos los registros: líneas `D,t_ms,q1..q3,r1..r3,u1..u3,x,y,z,state` (cada 20 ms en los ensayos, cada 100 ms con la consola); de ahí salen todas las gráficas | E2 (una viñeta) |
| 18 | Bluetooth (mando remoto del enunciado) | `Esp32Transport.cpp`, árbitro de canal en `Robot.cpp:204-248` | IMPL. La placa arranca con `bt=ready` (`sesion.log` 17:31), pero el enlace nunca se probó | Decisión del alumno (HECHOS n.º 4) | **Descartado como extra presentable**; se dice en E1 con una palabra |
| 19 | Estudio del PID por identificación y optimización (extra citado en el enunciado) | `pc/analysis/identify_pid.py`; anexo C del informe | SIM. Las ganancias finales de J1 y Z se ajustaron a mano en el robot | `informe/report_v2/annexes/c_pid_study.tex` | No aquí: es del bloque de PID de la charla principal |
| 20 | Gemelo 3D del CAD (mapa de colisiones) y herramientas CAD propias | `pc/sim/twin.py`, `pc/cad_tools/` (lector de STEP, generadores del accionador v3 y de la carcasa v2.3, utillaje) | Usado en el diseño (no es una medida del robot) | `informe/report_v2/fig/workspace_measured.png`, `cad_*.png` | No aquí: bloque de mecánica o anexo |
| 21 | Utillaje (pedestales, calzos) y mapa de mesa | `pc/cad_tools/utillaje.py`, `docs/mapa_mesa/` | Utillaje: impreso y usado. **Mapa: no se imprimió**; solo se usaron los ángulos nominales de cuatro casillas | HECHOS n.º 2 y 3; `07_task.tex` | No: el mapa se descarta como extra; el utillaje es de la tarea |

### Descartado y por qué

- **Bluetooth**: implementado, nunca probado en el robot. No se enseña ni se presume; una palabra en E1.
- **Mapa de mesa impreso**: no existió en la demo real.
- **Programas guardados «ejecutados por el robot»**: no se puede afirmar; en el robot solo se leyeron de vuelta.
- **Monte Carlo de la tarea** (`pc/sim/task_sim.py`) e **ISO 9283**: simulación con puntos de ejemplo / no hecho. Fuera.
- **Watchdog, error de seguimiento, jog cartesiano, orden `stack`**: en el código, sin evidencia en el robot. No van a
  diapositiva como logro.
- **Captura de PARADA** y todas las de `interfaz/`: son del simulador; solo se usan rotuladas «Simulator».
- **Cifra «52 tests» del informe (Sección 6)**: desfasada; hoy hay 54 en el código.
- **«1,2 s» del `movej` en el informe (Sección 6)**: los datos dan 1,4–1,5 s (ver dudas). En pantalla se usa «≈ 1.4 s».

---

## 2. Diapositivas

### E1 — We built far more than the brief asked

**Texto en pantalla**
- Brief: 3 DoF, two closed-loop DC axes, own PID, homing
- Built: three closed-loop axes, feedforward, kinematics, pendant, simulator
- Every extra is labelled: robot, simulator, or implemented only

**Elemento visual**: tablero de estado dibujado en la propia diapositiva (no es una imagen): tres columnas
«Measured on the robot» (third axis, feedforward, `movej`/`movel`, teach pendant, stored points, telemetry, stall
detection), «Simulator only» (stored programs run, STOP screenshot, switch-fault check, 54 + 314 tests) e
«Implemented, not tested» (Bluetooth, Cartesian jog, watchdog). Opcional, pequeña a la derecha:
`informe/report_v2/fig/photo_robot.jpg` (foto real, ya recortada y sin GPS).

**Pie**: Source: assignment slides (Robot Control Architectures, pp. 11–13); status from robot logs of 13/12.

**Notas del orador (ES)**: El enunciado pide tres grados de libertad, dos en lazo cerrado, un PID propio y homing, y
dice que los extras suman si lo mínimo se cumple. Nosotros cerramos el lazo en los tres ejes y añadimos lo que veis.
Para no vender humo, cada extra lleva su etiqueta: medido en el robot, probado solo en el simulador o simplemente
programado. El Bluetooth, por ejemplo, está en el firmware pero no lo hemos probado, así que no lo contamos.

**Números y fuentes**: mínimos del enunciado → PDF p. 11–12. 54 y 314 → recuento de hoy (ver E4).

**¿En directo?** No.

---

### E2 — A teach pendant runs the real robot

**Texto en pantalla**
- Python GUI: Move, Points, Programs and Console tabs
- Live twin drawn from encoder telemetry, with the software limits
- Five task points stored in the robot's flash
- One text protocol: `home all`, `move j3 45`, `grip close`

**Elemento visual**: `informe/report_v2/fig/gui_mover.png` (captura REAL, conectada a COM12 el 13/12; interfaz en
español). Resaltar con un marco el botón «PARADA (Esc)», el rótulo «CERCA DE LÍMITE: J1 J3» y el gemelo.

**Pie**: Source: screenshot of the teach pendant connected to the robot, 13/12 (UI in Spanish).

**Notas del orador (ES)**: Esta es la forma normal de usar el robot: una aplicación nuestra en Python. Cada eje tiene
deslizador, pasos y destino escrito; a la derecha, el gemelo dibuja el brazo con lo que dicen los encoders, y la zona
azul es lo que permiten los límites. En la captura, real, el robot avisa de que J1 y J3 están junto a su límite. Los
cinco puntos de la tarea están guardados en la placa. Todo viaja como líneas de texto por USB.

**Números y fuentes**: cuatro pestañas → `pc/gui/teach_pendant.py:287-290`. Cinco puntos → `puntos_y_programas.log`
(`p list`, `ok n=5`). Órdenes de ejemplo → `06_extras.tex` y `Shell.cpp`. La posición del gemelo es cinemática directa
de los encoders, no una medida exterior (HECHOS n.º 8).

**¿En directo? SÍ — D1 (≈ 20 s).** Ver sección 3.

---

### E3 — The firmware itself draws straight lines

**Texto en pantalla**
- Inverse kinematics solved on the ESP32 at every 5 ms tick
- 363 mm line: tip stays within 2.9 mm with `movel`
- Same two points with `movej`: 60 mm off the line
- Price: about 14 s instead of about 1.4 s

**Elemento visual**: `docs/imagenes_2026-12-13/graficas/en/movel_recta.png` (rótulos en inglés; es la misma figura
que `informe/report_v2/fig/annex_movel.png`). Alternativa con rótulos en español y lienzo 16:9:
`docs/imagenes_2026-12-13/graficas/es/movel_recta.png` (no usar: el texto de pantalla va en inglés).

**Pie**: Source: measured on the robot, 13/12, log movel_demo_2215.log. Tip position computed from the encoders, not
measured from outside.

**Notas del orador (ES)**: Con `movej` cada articulación va por su cuenta y la punta traza un arco. Con `movel` el
ESP32 resuelve la cinemática inversa en cada ciclo y la punta va recta. En la recta más larga que cabe, 363 milímetros,
la punta se aparta menos de 3 milímetros; con el movimiento articular, 60. El precio es el tiempo: unos 14 segundos
frente a segundo y medio. Ojo: la posición sale de los encoders, no de una medida exterior. Ahora lo veis.

**Números y fuentes** (`docs/imagenes_2026-12-13/graficas/numeros_movel.json`, registro `movel_demo_2215.log`):
longitud 363,2 mm, A (−376, 80,3) ↔ B (−222,1, −248,7); `movel` máx. 2,86 mm (1,97 mm en la ida; eficaz ≈ 1,0 mm),
13,88 s y 14,08 s; `movej` máx. 59,74 y 58,70 mm, 1,36 s y 1,46 s. 5 ms = 200 Hz → `config.h:64`. Singularidad a 3°
→ `Kinematics.h:28` (solo si preguntan).

**¿En directo? SÍ — D2 (≈ 40–45 s). Es la demo principal del bloque.** Ver sección 3.

---

### E4 — The same firmware runs on the PC

**Texto en pantalla**
- Control code is hardware-independent C++: ESP32, tests, simulator
- 54 firmware tests and 314 PC tests guard every change
- Stored programs: run in the simulator, read back on the robot

**Elemento visual**: `docs/imagenes_2026-12-13/interfaz/05_apilar_secuencia_2x4.png` (mosaico 2×4 del gemelo
ejecutando el programa `apilar`), con el rótulo visible **«SIMULATOR (same firmware built for the PC)»**. Alternativa de
una sola ventana: `docs/imagenes_2026-12-13/interfaz/04b_programas_apilar_ejecutando.png`, con el mismo rótulo.

**Pie**: Source: simulator (SIL) screenshots, 13/12 — not the real robot. Test counts: repository, 14/12.

**Notas del orador (ES)**: El control está escrito contra una interfaz de hardware pequeña, así que el mismo C++ se
compila para el ESP32 y para el PC. La consola se conecta al simulador igual que al robot. Los arreglos de la puesta en
marcha pasaron antes por los tests. Estas imágenes son del simulador, no del robot: aquí el programa de apilado lo
ejecuta el propio firmware. En el robot real los programas están guardados y leídos de vuelta, pero el apilado medido se
lanzó desde el PC.

**Números y fuentes**: 54 → `RUN_TEST` contados hoy en `firmware/test/` (13 + 9 + 7 + 8 + 5 + 6 + 6). 314 →
`pytest --collect-only` de hoy sobre `pc/tests` (recogidos, no ejecutados hoy; `docs/ESTADO_2026-12-13.md` dice que
pasaban el 13/12 a las 20:30). Tres programas (`apilar`, `recta`, `pinza`) → `scripts/consola/subir_programas.py`;
lectura de vuelta → `datos/raw/consola/sesion.log` 22:22:32 (`prog cat recta`); HECHOS n.º 13. Aviso del
`interfaz/INDICE.md`: el ejecutable del simulador es de las 19:55 y `Robot.cpp` cambió a las 20:41; la pinza del
simulador va de 30° a 90°, no de 59° a 92°.

**¿En directo?** Opcional — D4 (programa `pinza` guardado, ≈ 6 s), solo si se ha ensayado antes. Ver sección 3.

---

### E5 — Safety checks stopped a real fault

**Texto en pantalla**
- Motors start disabled; STOP button and Esc key always available
- Software limits: out-of-range targets are refused
- Stall check (0.4 s) stopped J1 when a limit switch was unplugged
- Honest limit: no hardware emergency stop

**Elemento visual**: `docs/imagenes_2026-12-13/interfaz/06c_mover_parada_emergencia.png`, con el rótulo visible
**«SIMULATOR»** (consola en modo ESTOP, filas en rojo). Al lado, como dato real, una línea de registro en tipografía
de consola: `19:26:21 evt j1 stall -121.7` / `evt j1 fault reason=stall` (de `home_all.log`).

**Pie**: Source: STOP screenshot from the simulator; stall event from the robot log home_all.log, 13/12 19:26.

**Notas del orador (ES)**: El robot arranca con los motores deshabilitados y la parada está siempre a mano. Los límites
por software rechazan un destino fuera de rango. Y la detección de calado nos salvó de verdad: el 13 por la tarde un
final de carrera de J1 quedó desconectado, el homing no paró y fue el calado quien cortó el motor. Después añadimos una
comprobación para no empezar el homing sin final; esa solo está probada en simulador. No tenemos seta de emergencia: los
12 voltios se cortan a mano.

**Números y fuentes**: 0,4 s → `stallms 400` en `params_finales_2217.log`. Suceso real → `home_all.log` 19:26:21
(`evt j1 stall -121.7`; `docs/ESTADO_2026-12-13.md`: «giró 121° y solo lo detuvo el calado»). `no_switch` solo en
simulador → `docs/ESTADO_2026-12-13.md` (20:30). Sin parada por hardware → `06_extras.tex` («Safety») y `07_task.tex`
(«Limitations»). Hombre muerto 300 ms → `config.h:109` (solo si preguntan). La captura es del simulador (HECHOS n.º 9).

**¿En directo?** Opcional — D3 (destino fuera de rango rechazado, ≈ 5 s, el robot no se mueve). Ver sección 3.

---

## 3. Lo que se puede enseñar en directo

Condiciones comunes: robot encendido (12 V), `Habilitar` + `Home all` hechos ANTES de la charla (un Home All dura
unos 62–91 s según de dónde salga Z: `home_all_z_arriba.log`, `home_all_repetibilidad.log`; no hacerlo ante el público).
Puerto: COM12 el 13/12 (`docs/ESTADO_2026-12-13.md`); confirmarlo el día de la demo. La consola y los scripts no pueden
tener el puerto a la vez.

| Id | Qué | Orden o gesto exacto | Duración | Qué mirar | Estado previo |
|---|---|---|---|---|---|
| **D1** (con E2) | Consola con gemelo | Consola ya abierta: `scripts\run_gui.ps1 -Port COM12`. Pestaña **Puntos** → seleccionar `reposo` → **Ir (articular)**; o en **Mover**, fila J3, botón **+10** | ≈ 20 s | El gemelo se mueve a la vez que el brazo; barra azul = posición real, tirador naranja = destino; «Modo» pasa a MOVING y vuelve a READY | Probado en el robot el manejo desde Mover (captura real). «Ir a punto» desde la pestaña Puntos no consta en ningún registro del robot: ensayarlo |
| **D2** (con E3) | Recta con `movel` frente a `movej` | **Cerrar la consola** (libera el puerto) y ejecutar desde la raíz del proyecto: `pc\.venv\Scripts\python.exe -X utf8 scripts\consola\movel_demo.py COM12 --recta` | 36 s en el registro del 13/12 (22:15:12 → 22:15:48) con Z ya en 101 mm. Desde el reposo (Z 125 mm) hay que sumar la bajada de 24 mm a 4 mm/s, unos 6 s (calculado, no medido) | Primero ida y vuelta lentas y rectas (≈ 14 s cada una): mirar la punta de la pinza, va en línea. Después los dos mismos tramos «a lo articular» (≈ 1,4 s): la punta hace una barriga de unos 6 cm. Z no se mueve | Hecho en el robot el 13/12 (`movel_demo_2215.log`). El script exige `homed=1,1,1` (si no, aborta con «robot sin referenciar») y manda `stop` ante cualquier `err` o fallo. Deja un `.log` y un `.png` en `datos/raw/<fecha>_pruebas/` |
| **D3** (con E5, opcional) | Límite blando | En la pestaña **Consola** escribir `move j3 90` (el límite es +76,9°) | ≈ 5 s | Respuesta `err OUT_OF_RANGE`; el robot no se mueve | Según el código (`Robot.cpp:701`). No hay un registro del robot con este rechazo: probarlo antes |
| **D4** (con E4, opcional) | Programa guardado en la placa | Pestaña **Programas** → `pinza` → **Ver** (enseña el texto guardado) → **Ejecutar** | Ver: inmediato. Ejecutar: 5 esperas de 0,8 s, unos 4–6 s (según el texto del programa) | La pinza cierra y abre tres veces sin que el PC mande nada más; el brazo no se mueve | **Nunca ejecutado en el robot** (HECHOS n.º 13). Solo «Ver» es seguro sin ensayo. Si se ejecuta, ensayarlo antes y decir en voz alta que es la primera vez fuera del simulador. No lanzar `apilar` ni `recta` desde la placa sin ensayo |
| D5 (no recomendado sin ensayo) | Parada | Durante un movimiento de Z, botón **Parar** (parada con deceleración) | ≈ 5 s | El eje frena y el modo vuelve a READY | Sin registro en el robot. **Esc / PARADA** deja los motores libres y obliga a «Borrar fallo» + «Habilitar» (`Robot.cpp:385-411`): no usarlo en directo salvo emergencia |

Orden sugerido en la charla: E2 con D1 (la consola ya está en pantalla) → E3, cerrar la consola y lanzar D2 mientras se
explica → E4 y E5 sin robot (o D3/D4 si se han ensayado, reabriendo la consola).

Plan B si D2 falla: la figura de E3 es la misma prueba medida el 13/12; se comenta sobre ella.

## 4. Remisiones a anexos que convendría tener

- **Anexo «movel»**: `docs/imagenes_2026-12-13/graficas/en/movel_triangulo.png` (triángulo: 2,75 mm con `movel`
  frente a 13,0 mm con `movej`; `movel_demo_2213.log`) y las ecuaciones de la cinemática inversa (`06_extras.tex`).
- **Anexo «teach pendant»** (todas rotuladas «Simulator»): `interfaz/03_puntos.png`, `04_programas_apilar.png`,
  `06b_mover_destino_fantasma.png`, `04c_consola_apilar_ejecutando.png`.
- **Anexo «safety»**: tabla de comprobaciones con su estado (ROBOT / SIM / IMPL) a partir de las filas 11–16 del
  inventario; `interfaz/06d_consola_parada_emergencia.png` (simulador).
- **Anexo «protocol and telemetry»**: lista de órdenes (`docs/PROTOCOLO.md`) y el formato
  `D,t_ms,q1,q2,q3,r1,r2,r3,u1,u2,u3,x,y,z,state`.
- **Anexo «simulator and tests»**: esquema «same C++ → ESP32 / unit tests / simulator» y el recuento por carpeta
  (firmware: integration 13, kinematics 9, parsing 7, pid 8, pointstore 5, programrunner 6, trajectory 6).
- **Anexo «PID study»** (extra citado en el enunciado; es del autor del bloque de PID): anexo C del informe, diciendo
  que es de simulación y que las ganancias finales de J1 y Z se ajustaron en el robot.
- **Anexo «not tested»**: Bluetooth, jog cartesiano, watchdog, programas ejecutados desde la placa.

## 5. Dudas sin confirmar

1. **Tiempo del `movej` en la recta**: el informe (`06_extras.tex`) dice 1,2 s; `numeros_movel.json` da 1,36 s y
   1,46 s, y HECHOS «~1,4 s». En pantalla va «about 1.4 s». Convendría corregir el informe o saber de dónde sale el 1,2.
2. **Número de tests**: el informe dice 52 de firmware y «more than 300»; hoy se cuentan 54 y 314. Los 314 se han
   recogido, no ejecutado hoy. Si se quiere decir «all pass», ejecutar `scripts\test_all.ps1` antes (lo decide el alumno).
3. **Puerto** el día de la demo (COM12 el 13/12).
4. **«Ir a punto» desde la pestaña Puntos y PARADA/Parar** en el robot real: no hay registro; hay que ensayarlos antes
   de marcarlos como demo segura.
5. **Programas desde la placa**: ¿se quiere estrenar `pinza` en directo? ¿Necesita «Habilitar» o referencia previa?
   No comprobado.
6. **Altura de Z en D2**: el script va a Z 101 mm; saliendo del reposo (125 mm) tarda unos 6 s más. Existe la opción
   `--z 125` para no mover Z, pero no se ha probado en el robot a esa altura.
7. **Ganancias en la prueba de `movel`** (22:15): es posterior al guardado de las 21:59, así que se supone que usa
   las nuevas; ningún registro lo afirma de forma expresa.
8. **Solapes con la charla principal**: el tercer eje, el feedforward/perfiles y el estudio del PID se nombran aquí
   solo en E1; si el autor del bloque de programación no los cubre, habría que añadir una diapositiva.
9. **Aprobación del profesor** para los extras propios: `docs/CUMPLIMIENTO_PRACTICA.md` dice que no hace falta (D25,
   según el alumno); el enunciado dice «with the professor's approval». Sin confirmar por escrito.
