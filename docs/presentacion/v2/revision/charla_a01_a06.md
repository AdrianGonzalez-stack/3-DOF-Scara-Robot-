# Revisión de datos · charla (m01–m08) y anexos A1–A6 (14/12/2026)

Alcance: `slides/m01_*.html … m08_*.html` y `a01*.html … a06*.html` (15 vistas: a01, a01b, a01c, a02, a02b, a03, a03b, a03c,
a04, a04b, a05, a05b, a06, a06b, a06c). Construcción comprobada con `construir.py --out <scratchpad>\rev1\prueba.html` (sin
errores). A6c, además, renderizada en Chrome sin ventana a 1920×1080 tras el cambio: cabe (tabla, bloque de registro y pie).

## Resumen
- Hallazgos corregidos: 4 (todos en anexos). Pendientes / decisiones: 2 sobre la charla, 4 sobre el informe y fuentes.
- Charla: todos los números y afirmaciones coinciden con la fuente primaria. No se ha tocado ningún texto de m01–m08.
- Notas del orador de la charla (español), contadas con un script sobre `<aside class="notes">`: m01 62, m02 66, m03 65,
  m04 69, m05 70, m06 67, m07 66, m08 55 = **520 palabras** (justo en el límite ~520; no se ha añadido ni quitado nada).
- Verificado en el repositorio el 14/12: **54** `RUN_TEST` en `firmware/test/*/test_main.cpp` (13+9+7+8+5+6+6) y **314** tests de PC
  (`pytest pc/tests --collect-only`: «314 tests collected»), por lo que «54 firmware tests; more than 300 for the PC tools» es correcto.

## Correcciones hechas

| Diapositiva | Qué decía | Qué dice la fuente | Qué hice |
|---|---|---|---|
| A6c, fila «Software limits» | «no log of a refused target» | `datos/raw/2026-12-13_pruebas/z_final_a_final_095.log` l.15, 205, 468: `evt j2 soft_min 10.98`, `evt j2 soft_max 242.6`, `evt j2 soft_min 11` (13/12 17:07–17:12): el límite blando actuó en el robot (corte de PWM en `Axis.cpp` l.570–581). Hay además `err OUT_OF_RANGE` en `z_recorrido_completo_vmax4.log` l.33 y `j1_finales.log` l.285, pero son los casos de «una décima fuera» que se arreglaron después, no se citan | Evidencia cambiada a «Z held at its limits in robot logs (soft_min / soft_max, 13/12 17:07 to 17:12); warning in the real screenshot». La etiqueta Robot se mantiene |
| A6c, fila «Start disabled, STOP and Esc, jog dead-man», etiqueta Simulator, «no log of STOP pressed on the robot» | Fila mezclada, toda como solo simulador | «Motors start disabled»: `state=DISABLED` en cada arranque del robot (`fw_nuevo_arranque.log` l.135, `home_all.log` l.210, 352, 496, 509; el aviso de arranque «Ejes DESHABILITADOS» en `Esp32App.cpp` printBanner). La orden `stop` se envió al robot y contestó `ok` (`j1_finales.log` l.23–24, `home_all.log` l.466). No hay `estop` (el botón/Esc de la consola envía `estop`, `pc/gui/teach_pendant.py` l.247, 564–568) ni `jog_timeout` en ningún registro; el hombre muerto solo tiene test (`firmware/test/test_integration` `test_deadman_stops_jog`) | Fila dividida en dos: «Motors start disabled» (Robot, «state DISABLED at every power-up in the robot logs») y «STOP and Esc, jog dead-man (300 ms)» (Simulator, «stop command answered ok on the robot; no log of the pendant STOP or of the dead-man») |
| A6c, fila «Homing direction check» | «fired when Z homing started on its top switch» (ambiguo: en esa fecha Z se referenciaba en el final INFERIOR) | `home_all.log` l.532 `19:48:38 evt j2 home_fail reason=wrong_dir step=0` y, justo después, el `status` de las 19:50:04 con `j2 ... min=0 max=1`; `docs/ESTADO_2026-12-13.md` l.223 («Z falla con wrong_dir si empieza pisando el final superior») | Texto aclarado: «fired when Z homing began with Z resting on its top switch (13/12, 19:48)» |
| A5, viñeta «Why a separate logic supply» | «the servo did not move and the USB link dropped» | Informe `sections/01_selection.tex` l.52–54: «did not work: the pin measured only 3.8 V and the USB link dropped». «No se movía» no está en ninguna fuente (`docs/SESION_2026-12-08.md` l.11: el servo giraba 2–3° también con los 5 V del MB102, causa sin encontrar) | «the servo did not work from that pin and the USB link dropped» |
| A3 (notas del orador) | «Ninguna pieza falló por resistencia» | No consta en `sections/02_cad.tex` (dice: «No part worked first time in the places where the CAD did not contain something real») | Reescrita la frase para decir lo que dice el informe. Mismo número de palabras |
| A6c, comentario de cabecera | «Estado de las filas 2, 4, 6 y 7 … no recomprobado en el código» | Recomprobado (ver tabla de estado más abajo) | Comentario actualizado (no se ve en pantalla) |

## Estado de cada protección en A6c, comprobado en código y registros

| Protección | Código | Registro del robot | Test | Etiqueta en A6c |
|---|---|---|---|---|
| Calado 0,4 s | `Axis.cpp` l.600–612, `stallms` 400 en `params_finales_2217.log` l.25 | `home_all.log` l.317–318 (19:26:21) | `test_stall_detected_on_hard_stop` | Robot (correcto) |
| Límites blandos | `Axis.cpp` l.570–581 | `soft_min/soft_max` (ver arriba) | sí | Robot (correcto, evidencia corregida) |
| Sentido de homing (`wrong_dir`) | `Axis.cpp` l.318–321 | `home_all.log` l.532 (19:48:38) | sí | Robot (correcto) |
| Homing tolera empezar en el final contrario (`leavingOther_`) | `Axis.cpp` l.237–240 | no provocado | `test_integration` l.240–250 | Simulador (correcto; cargado en la placa desde ~21:00 según `ESTADO` l.244–246 y no provocado) |
| Sin homing con el final de home al aire (`no_switch`) | `Axis.cpp` l.231–236 | no provocado (el final de J1 al aire fue el 19:26, antes del arreglo) | `test_integration` l.235 | Simulador (correcto) |
| Zona prohibida sobre la base (37 mm) y singularidad (3°) | `Robot.cpp` l.654, 773; `keepz 37` y `singular 3` en `params_finales_2217.log` l.107, 114 | ninguno | `test_integration` l.63, `test_kinematics`, `test_trajectory` | Simulador (correcto) |
| Error de seguimiento (15°/10 mm/15°, 0,5 s) | `Axis.cpp` l.10–11, 585–595 | ninguno (`grep follow` sin resultados en `datos/raw`) | ninguno | Implementada (correcto) |
| Watchdog de la tarea de control (100 ms) | `Esp32App.cpp` l.116–122; `config.h` l.111–112 | ninguno | ninguno | Implementada (correcto) |
| Arranque deshabilitado | `Robot.cpp` l.98 | todos los arranques | sí | Robot |
| STOP / Esc / `estop`, hombre muerto 300 ms | `Robot.cpp` l.239; `config.h` l.109 | `stop` sí; `estop` y `jog_timeout` no | `test_deadman_stops_jog`, `pc/tests/test_fake_robot.py` | Simulador |
| Final pulsado bloquea el movimiento hacia él | `Axis.cpp` | `err LIMIT` / `evt j1 limit_min` en `j1_finales.log` l.20–21 | – | no figura en A6c (solo está en A6a); opcional añadirla como fila «Robot» |

## Lo comprobado y correcto (sin cambios)

| Diapositiva | Comprobado contra |
|---|---|
| m01 | 3 ejes de CC y 200 Hz: `sections/00_introduction.tex` l.4–10, `config.h` l.64. 162,47 EUR, ventana 150–180: `generated/values.tex`, `docs/BOM/BOM.xlsx` (SUM = 162,47 recalculado leyendo el xlsx). Foto de `photo_robot.jpg` rotulada como foto y modelo 3D como CAD |
| m02 | Transmisiones 64/21, T8 de 8 mm, GT2 20/60 y límites 150,6–200,7° / 12–246,6 mm / −110,4…+76,9°: `sections/03_sensors.tex` Tabla `tab:sensors`; L1 = 200, L3 = 185 (184,98): `sections/06_extras.tex` l.23 y `docs/imagenes_2026-12-13/cad/INDICE.md`. PETG y Solid Edge: `sections/02_cad.tex` l.3, 8. Imagen de alcance: zona azul (COMPUTED) verificada a la vista |
| m03 | Componentes y funciones: `sections/01_selection.tex` Tabla `tab:components`; MB102 3,3 V / 5 V / USB: `annexes/e_wiring.tex` l.4–9; el diagrama (`diagram_wiring.png`) coincide con `config.h` l.41–45 |
| m04 | Fórmula `kv·ṙ + kf·sign(ṙ) + ka·r̈`: `sections/04_pid.tex` l.5–9; 5 ms y PWM 20 kHz: `config.h` l.64, 66; J3 8,9° → 0,5°: `figure_data.json` `j3_ff` (8,87 y 0,52); la gráfica muestra 8,9 / 3,1 / 1,8 / 0,5 |
| m05 | Dos tareas, núcleo 1, `loop()` con Shell, `Robot::service` y eventos: `Esp32App.cpp` l.46–60, 90–122; `docs/GUIA_CODIGO.md` l.60–97 |
| m06 | Cuatro pestañas y cinemática en cada ciclo: `sections/06_extras.tex` l.12–16, 29–30; recta de 363,2 mm, movel 2,86 mm, movej 59,74 mm, ~13,9 s frente a 1,4 s: `numeros_movel.json` y `sections/06` l.32–34. «Diez veces más» = 13,9 / 1,4 = 9,9 |
| m07 | 54 y >300 tests (ver arriba); 0,4 s y arranque deshabilitado: `sections/06` l.43–45; suceso 19:26:21: `home_all.log` l.317–318 (las dos líneas del bloque de código son literales); «con un final desconectado»: l.331 y `ESTADO_2026-12-13.md` l.220; sin paro de emergencia: `sections/06` l.47–48. Captura del simulador rotulada SIMULATOR |
| m08 | 33,9 / 35,9 / 46,4 s: `numeros_apilado.json` `compare.per_cube_s_100`; 118,8 s (≈119): `figure_data.json` `stacking.duration_s`; Z en movimiento 91,8 % (`speed.z.moving_pct`); orden 3, 2, 1: `sections/07_task.tex` l.13–15. No afirma nada de la pasada de las 21:55 |
| A1, A1b | Las 12 líneas, cantidades, precios unitarios y totales parciales (108,73 + 53,74 = 162,47), 22 piezas: `generated/tab_bom_full.tex` y `docs/BOM/BOM.xlsx` |
| A1c | Grupos 40,25 / 20,07 / 76,98 / 25,17 = 162,47 (`tab_bom_summary.tex`; recalculados a mano); 76,98 / 162,47 = 47 %; elementos sin precio: `tab_bom_absent.tex`; gráfica `budget_groups.png` coincide |
| A2, A2b | Todas las celdas de `tab:calc` (`sections/01_selection.tex` l.15–18); 4,07 / 4,46 mm/s y 47,6–49,2 / 56,7–60,2 °/s: `figure_data.json`; resolución 0,07 mm / 0,7 µm / 0,03 mm y velocidades en vacío 73 / 4,9 / 74 recalculadas; 382 299 cuentas, 258 mm, 1482, 99,5: `sections/03` l.8–13; 235 mm en 59 s y 1,6 kN (2π·2,06 N·m / 8 mm = 1,62 kN): `sections/01` l.22–26 |
| A3, A3b, A3c | Las siete filas y las tres predicciones del CAD: `sections/02_cad.tex` l.14–43, 78–82; imágenes (`cad_actuator_v3_plan_en.png`: rampas de 20° «at both ends», `cad_gripper_housing…`: pared 0,6 → 1,6, techo 0,6 → 1,0 mm, material quitado en verde) vistas una a una |
| A4, A4b | Sumas por perfil y total (46,9 + 12,9 + 6,0 + 3,1 = 68,9 h; 1418 + 365 + 146 + 86 = 2015 g; 6 + 4 + 1 + 1 = 12 platos), tiempos y gramos de cada plato en el mosaico: `docs/impresion/plan_impresion.md`; perfiles y paredes/relleno: igual y `sections/02_cad.tex` l.8–12 |
| A5b | Todas las celdas de `tab:pins` (`annexes/e_wiring.tex`) y `config.h` l.41–49; GPIO 34/35/36/39 solo entrada, 2/5/15 de arranque, J3 cruzado el 01/12 y 08/12, Z en el final superior: `e_wiring.tex` l.27–32 |
| A6, A6b | 200 Hz, núcleo 1, 300 ms, 0,95, 0,4 s, 37 mm, 3°: `config.h`, `params_finales_2217.log`; «lo descargado solo da acceso al hardware»: `platformio.ini` (`lib_deps` = ESP32Encoder) y `Encoder.cpp`; 54 tests por carpeta; «los arreglos del 13/12 pasaron por los tests»: `sections/06` l.38–40; «programas leídos de vuelta»: `sections/06` l.50–52 |

## Pendiente o no comprobado
- **Charla y «fallos»**: m07 muestra el calado que paró la base del J1 con el final desconectado (bloque de registro y viñeta). Es un hecho
  exacto, pero cuenta una avería de cableado y `HECHOS.md` pide «sin detalles de CAD, iteraciones ni fallos en la charla». Decide el alumno:
  quitar el bloque de registro y la última viñeta, o dejarlos como demostración de la protección. No lo he tocado.
- **Charla, longitud**: las notas suman 520 palabras; cualquier añadido las pasa del límite.
- Etiquetas de procedencia fuera de la lista del encargo: «PURCHASE PRICES» (A1, A1b, A1c) y «PLAN (slicer estimate…)» (A4, A4b). Son honestas y
  aclaratorias; si se exige solo MEASURED/SIMULATION/CAD/COMPUTED/DIAGRAM, habría que cambiarlas (p. ej. «COMPUTED» para sumas del BOM). No cambiado.
- No recalculé desde los registros brutos las velocidades de A2/A2b ni los números de apilado: me apoyé en `figure_data.json` y `numeros_apilado.json`
  (que son los datos de las figuras del informe). `docs/CALIBRACION.md` no se ha consultado (los números de calibración salen de `sections/03` y de la
  memoria del proyecto/`ESTADO`).
- Las líneas citadas en los comentarios HTML de m01–m07 usan nombres de archivo antiguos (`sections/01_design.tex`, `sections/03`, etc.; hoy son
  `01_selection.tex`, `03_sensors.tex`…): no afectan a lo que se ve, pero las referencias de línea no valen.
- No pude ejecutar `verificar.py` (no hay entorno con Playwright); solo se renderizó A6c con Chrome sin ventana. Las demás vistas editadas cambian
  unas pocas palabras sin cambiar el tamaño del texto apreciablemente.

## Errores o dudas en el INFORME (no editado)
1. `sections/03_sensors.tex`: recorrido de Z entre finales «257.4 mm» (tabla) frente a «258 mm» (texto, l.9 y 25) y `sections/02_cad.tex` l.80 («258 mm … 11 mm
   more than the 246.6 mm of the model»). Coherente con la memoria (258 mm medidos con cinta; 257,4 mm en `travel`), pero el mismo dato aparece con dos valores.
2. `sections/03_sensors.tex` «What went wrong» cuenta la avería del encoder de J1 (cuentas fijas en 2194) pero no el calado del 19:26 por el final «J1 inicio» sin señal
   (que es el que usa la presentación). Conviene que el informe lo recoja o que la charla/A6c lo cite como suceso aparte (así lo hace A6c, con su registro).
3. `docs/BOM/BOM.xlsx` y Anexo A: la hoja trae 2 × 608ZZ y `docs/BOM.csv` pide 5 (3 del CAD original + 2 del tensor de J3 v2). El Anexo A no lo menciona entre los
   «items without a price»; puede ser una compra pendiente o un 608 que viene en otro paquete.
4. `firmware/include/config.h` l.48 («Pinza SG90 (solo señal; 5 V desde VIN)») está desfasado: hoy los 5 V del servo vienen del MB102 (no afecta a las diapositivas; es código, no se toca).
