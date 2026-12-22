# Revisión crítica del informe v2 (14/12/2026)

Construcción final: `pages: body 10, annexes 21 … OK; overfull boxes … 0; undefined refs: 0`. La página 10 queda con
margen de ~1 línea: cualquier palabra más en el cuerpo puede pasarla a 11. No se ha tocado código, `report.tex`,
`github_repo\`, `docs\presentacion\` ni el puerto serie. `make_figures.py` NO se ha ejecutado (build sin `--figures`).

Números de línea = los de los `.tex` actuales (aprox.; han cambiado un poco por las ediciones).

## 1. Hallazgos y qué se hizo

Gravedad: A = el texto contradecía la fuente o inducía a error; M = impreciso o incompleto; B = forma.

| # | G | Archivo | Decía | Dice la fuente | Hecho |
|---|---|---|---|---|---|
| 1 | A | `sections/02_cad.tex` fila «Gripper housing v2.1→v2.3» | «mouth 0.6→1.5 mm» | `pc/cad_tools/pinza_carcasa_v2_3.py`: cámara única de r 22,5 «sin boca ni cono»; pared 0,6→1,6 | «narrow mouth and cone removed» |
| 2 | A | `fig/cad_gripper_v23.png` (Fig. 3) | dibujaba la v2.3 como un recorte fino (boca 1,5 mm, cono 1,22 mm): un diseño intermedio, no el que se imprimió | el generador actual quita todo el cilindro; `05_gripper_housing_v23_sections_EN.png` es la figura vigente | Fig. 3 sustituida por `fig/cad_gripper_v23_en.png` (fila superior del 05 + leyenda; se pierden las letras A–F y las cotas E/F, que el texto no citaba). Pie sin «boca/pared/techo» y «red»→«green» |
| 3 | M | `05_curves.tex` ramas de J1 | «0.8 to 1.2° … (Figure annex D)» | `j1_ajuste/01_ganancias_sim.csv` 1,16°; `z230_sim.csv` 0,81° (la figura solo muestra esta) | «1.2° with the simulation gains (0.8° with Z at 230 mm, Figure)»; 0,3° con las nuevas (0,31–0,34) |
| 4 | M | `03_sensors.tex` «Homing» | 62 s (sin más) | 62 s con Z arriba (`home_all_z_arriba.log`, 21:21); 87 s con Z abajo y homing arriba (`home_all_puntos.log`, 21:35); 79 s y 91 s son con el final inferior (config. antigua) | «62 s … Z starting near the top, 87 s from the bottom». MISSING.md corregido |
| 5 | A | `04_pid.tex` y `05_curves.tex` (J3 ff) | «error was a feedforward problem, not a PID problem»; 8,9→0,5° por el ff | `j3_ajuste/*.log`: de la etapa 1 a la 2 cambian a la vez PID (0,0378/0,0486/0,00116→0,055/0,02/0,004) y kv; de la 2 a la 5 el PID no cambia y 3,1→0,5° es solo ff (kf, ka, kv). El pico 51,3 °/s de la etapa 1 es una muestra aislada (mismo `w 45 5 5`; percentil 98 = 46,2 °/s en las dos): no es otra referencia | Texto: «PID retuned, kv changed together» y «with the PID unchanged it fell from 3.1 to 0.5°… mostly a feedforward problem». El «46 °/s» del texto sigue siendo correcto |
| 6 | A | `05_curves.tex` Tabla 7 y párrafo J3 | escalones de J3 y de J1/Z en la misma tabla, sin condiciones | `j3_pid_*.log` (08/12): `maxduty` 0,35 («PWM máx. pruebas 0.35»); escalones J1/Z (13/12): 0,95 | Pie de la Tabla 7 y párrafo de J3: «J3 with duty limit 0.35, J1 and Z 0.95» (el texto antes solo lo decía de los escalones grandes) |
| 7 | M | `05_curves.tex` zona muerta de J1 | «about 1.2 mm at the tip» | 0,2° × 384,98 mm = 1,34 mm (brazo extendido, que es lo que dice el texto) | «about 1.3 mm» |
| 8 | M | `03_sensors.tex` Tabla 5 | «largest zero shift in 5 runs», con Z 0,20 mm | Z: 6 `home j2` (`home_j2_arriba_repetibilidad.log`); J1/J3: 5 | «Largest zero shift in 5 runs (Z: 6)» |
| 9 | M | `03_sensors.tex` calibración | Z: 1482 medido, sin decir lo guardado | `CALIBRACION.md` §0: metro 1482, guardado 1485; folio 99,5, guardado 99,0 | Z: «we stored 1485». J3 ya decía «we stored 99.0». Tabla 5 distingue «Scale in the firmware» de «How it was checked» |
| 10 | M | `02_cad.tex` «Where the CAD was wrong» | «258 mm between switches» | Tabla 5: 257,4 mm (382 299/1485); 258 mm es la medida con metro | «257.4 mm» (la viñeta de Z sigue diciendo 258 mm: es el metro) |
| 11 | A | `06_extras.tex` «Programs…» | «checked by reading them back» | solo `prog cat recta` (`datos/raw/consola/sesion.log`, 22:22:32); de `apilar`/`pinza` no hay lectura registrada | «the programs were uploaded, not run from the board». No hay otra frase que diga que se ejecutaron en el robot |
| 12 | M | `06_extras.tex` movel | «13.9 s each way» | `numeros_movel.json`: 13,88 y 14,08 s | «about 14 s» (1,4 s del movej ya era correcto) |
| 13 | M | `03_sensors.tex` «What went wrong» | solo el encoder suelto de J1 | `home_all.log` 19:26:21: con «J1 inicio» sin señal (`conectado=NO`, 19:28:40) el homing giró 121,7° y paró por calado; luego se añadió `no_switch` (solo probado en simulador) | Frase añadida (compensada recortando texto) |
| 14 | M | `annexes/c_pid_study.tex` | J3: sin mención; Tabla 12 Kd 0,00115 | `Params.cpp` y el 01_base de J3: 0,0378/0,0486/**0,00116**; el CSV del estudio 0,001155 (redondeado a 0,00115) | Párrafo reescrito: da las ganancias cargadas de J1, Z y J3 y el 0,00116 frente a 0,00115 |
| 15 | A | `annexes/f_repository.tex` (Anexo F) | `firmware_final/`, `docs/SESION_*.md`, `docs/presentacion/`, «logs de todas las sesiones» | `github_repo\` (ver `_PREPARACION.md` §2): no están; solo `datos/raw` de 08/12 y 13/12, y un único `ESTADO_2026-12-13.md`; pinza v2.1–v2.4; hay STL y platos; hay `docs/BOM*` | Filas quitadas/ajustadas; añadida `docs/BOM/`, `docs/BOM.csv` y «STL files and sliced plates». **Si el alumno decide publicar `firmware_final/` o `SESION_*`, hay que volver a poner la fila** |
| 16 | M | `annexes/a_bom.tex` | solo la hoja de precios | hoja: 2×608ZZ, 2 ejes huecos, 4 LMF12UU, ESP32 de 30 pines (CH340C), servo en paquete de 2; `BOM.csv`: 5×608 (3 + 2 del tensor), 4 varillas lisas, DevKitC de 38 pines (CP2102) | Párrafo «Where the two lists disagree»: lo cuenta sin resolver. El cuerpo dice solo «ESP32-WROOM-32 board» |
| 17 | B | Figs. 2 (accionador) | rótulos en español (`brazo`) | `05_actuator_*_EN.png` | `fig/cad_actuator_problem_en.png` (mitad derecha del 05_rubbing, recorte propio) y `fig/cad_actuator_v3_en.png` (la planta 05_plan, tal cual). Pie sin «Labels in Spanish» |
| 18 | B | `MISSING.md` | «Home All desde arriba 79 s»; programas «leídos de vuelta»; Figs. 2–3 en español | ver 4, 11, 2 | actualizado |
| 19 | B | `06_extras.tex`, `07_task.tex` | — | — | Recortes de relleno para no pasar de 10 páginas: frase del gemelo 3D («used to check collisions and clearances», sin fuente), «(warning "near limit…")» del pie de la Fig. 14, «Z is the slow axis…» (repetida en §1 y §7), «the Bluetooth link was not tested on the robot»→«Bluetooth was not tested», «to the gripper» |

Comprobado y correcto (sin cambios): 1:270 y 11 880 cuentas/vuelta; Tabla 1 (73/74 °/s teóricos, 48–49 / 4,1–4,5 / 57–60 medidos, 0,07 mm, 0,7 µm, 0,03 mm); 1,6 kN; 59 s del recorrido de Z; límites blandos y de finales (Tabla 5); 5829–5882 cuentas de J1; 5,87° ≈ un diente de 60; Tabla 6 (ajuste de ff y valores guardados); Tabla 7 (sobrepasos y asentamientos de `figure_data.json`); trío (0,73/0,42/2,2); Tabla 8 (169,3 / 126,9 / 127,0 / 119,2 s del propio `hecho en`); 118,8 s y errores 0,38°/0,37 mm/1,5°; Tabla 13 (puntos); movel 2,86 y 59,7 mm, 363 mm; pines del Anexo E contra `config.h`; plan de impresión (12 platos, 69 h, 2,02 kg, perfiles); 3,7→6,5 N por mordaza; correa 291,2/300/200 mm; 3,8 V y 2,4 V del ESP32; Anexo C (Tabla 12 contra `pid_comparacion.csv`).

## 2. Decisiones tomadas (para que el alumno las confirme)

1. **Figuras CAD.** `make_figures.py` (`cad_images()`, solo con `--figures`) regenera `fig/cad_actuator_v3.png`, `cad_actuator_problem.png` y `cad_gripper_v23.png` desde `docs/cad/…` (versiones en español). Por eso NO se pisaron: se crearon los tres `*_en.png` con otro nombre (el script no los toca) y los `.tex` apuntan a ellos. Los archivos españoles quedan sin uso.
2. **Anexo G (uso de IA).** Se incluye desde `../report/annexes/h_ai.tex` por `report.tex` (fuera de lo que podía editar). Sigue con su nota de borrador, dos «to be completed by the team», y la frase «Limits» dice que la calibración, las curvas reales del PID y la tarea están pendientes, lo que ya no es cierto. Lo tiene que rehacer el equipo (o permitir copiarlo a `annexes/g_ai.tex` y cambiar `report.tex`).
3. **Anexo F y GitHub.** El anexo ya coincide con `github_repo\` tal como está hoy. `_PREPARACION.md` §8 deja abiertas dudas (`firmware_final/`, presentación, `SESION_*`): si cambian, cambia el anexo.
4. **Recortes del cuerpo** (punto 19): se eligió quitar lo repetido o sin fuente; el alumno puede preferir otros.

## 3. No comprobado

- «Survive a power cycle» de los puntos/programas en flash (§6): no hay prueba registrada.
- «54 tests de firmware / más de 300 de PC»: cifras de las notas del 13/12; no se han vuelto a ejecutar (en `github_repo` salen 54 y 275+32 saltados).
- Dimensiones de las iteraciones de CAD (10,4 mm, 0,3/0,6 mm de holgura, 20°, 5 mm de calzo, 42 mm de cubo del piñón v2…): tomadas de `docs/cad/*.md` y de los generadores, no medidas en piezas reales. Nadie ha confirmado que lo impreso coincida.
- «3.4 mm lower» y «14.7 mm higher» del final inferior de Z: solo de las notas (`ESTADO_2026-12-13.md`); no recalculado del log.
- Fig. 7 (lazo de control): imagen antigua; no dibuja el ff (el pie lo dice).
- Que la pasada de 21:55 acabara bien (consta solo «completed; result not recorded») y qué ganancias de J1/Z tuvieron 21:45–21:55.
- Planos del Anexo B: son PDF originales, no revisados uno a uno (los 208 y 228 son anteriores a v3 y v2.3, y el Anexo B lo dice).

## 4. Huecos de foto que quedan (lista exacta)

- Figura 5 (`02_cad.tex`): 4 recuadros grises: accionador J1 v3 sobre la tapa; pinza v2.3 con cubo; codo abierto con correa y tensor; calzo bajo una esquina.
- Figura 6 (`03_sensors.tex`): 2 recuadros grises (calibración de Z con metro; prueba del ángulo recto de J3 con el folio). El tercero es foto real (`photo_switch_j3.jpg`).
- Figura 1 derecha y Figura 14 izquierda: cubiertas (foto del 13/12 y captura real).
- Opcionales sin hacer: placa de pruebas con el MB102 (Anexo E); tres cubos apilados (Anexo D).
- Páginas de anexos con mucho espacio en blanco (solo estético): 12 (Anexo B), 26, 27 (la figura de movel sola) y 29.

## 5. Decisiones/datos que solo puede dar el alumno

Las de `MISSING.md` §3 y §4, y además: fecha y `\repourl` (`report.tex`); qué ESP32 es (30 pines CH340C según la hoja o DevKitC 38 pines CP2102 según `BOM.csv` y README); reconciliar 608ZZ, guías de Z y LMF12UU; confirmar con el profesor el diseño desde cero; la frase del Anexo F sobre IA; autoría y texto del Anexo G.
