# Registro de decisiones

Cada entrada: **decisión**, alternativas consideradas y motivo. Criterio general ante la duda: la opción más segura y conservadora.

## D01 · STEP del ensamblaje
- **Decisión:** se usa `cad/As_Base_STEP.stp` (exportado el 2026-10-27 20:57, Solid Edge, AP214, unidades mm). Es el único STEP con `NEXT_ASSEMBLY_USAGE_OCCURRENCE` (44 instancias, 30 productos, incluye el subensamblaje `pinza_assembly`).
- **Alternativas:** STEP de piezas sueltas (`cad/Part/STP`…), que no dan posiciones relativas.
- **Motivo:** es el ensamblaje completo y el más reciente. Los `.asm/.par/.x_t` no se leen.

## D02 · Lectura del CAD: OpenCASCADE + parser de texto
- **Decisión:** `cadquery` 2.8 (OCP) se instala en el venv principal `pc/.venv` (Python 3.11.9; no hace falta `pc/.venv-cad`). Además existe un parser de texto propio (`pc/cad_tools/step_parser.py`) que no depende de OCC y que usan los tests con STEP sintético.
- **Motivo:** OCC da teselado, distancias mínimas y propiedades de masa; el parser de texto da el árbol y las transformaciones aunque OCC falte.

## D03 · Pinout
- **Decisión:** la tabla del enunciado coincide al 100 % con la página 7 de `Pinout_completo_robot.pdf`; no hay discrepancias. `Conexionado_robot.pdf` se mueve a `docs/electronica/obsoleto/`.

## D04 · Convenciones cinemáticas
- **Decisión:** origen en el centro de PlatoBase (eje J1), Z hacia arriba, mm y grados en la interfaz.
  θ1 = ángulo del vector J1→J3 respecto a +X (antihorario visto desde arriba, positivo).
  θ3 = ángulo del vector J3→TCP respecto al eslabón 1 (antihorario positivo).
  d2 = altura del carro Z sobre su posición geométrica más baja del CAD.
- **Alternativas:** usar el eje del cuerpo del antebrazo para θ3 (difiere ~0,3° del vector J3→TCP).
- **Motivo:** con el TCP definido así, la tabla DH no necesita desfases angulares y FK/IK son las del SCARA de libro.

## D05 · TCP y L3
- **Decisión:** TCP = eje del piñón de la pinza (centro entre las dos cremalleras), a la altura de la punta de los dedos. **L3 = 184,98 mm** (CAD), no 215 mm.
- **Alternativas:** L3 = 215 mm (punto más lejano del antebrazo, valor provisional del enunciado).
- **Motivo:** la pinza ya está en el ensamblaje; 215 mm sigue siendo correcto como radio de la envolvente del antebrazo (se valida aparte) pero no es el punto de agarre. Confianza media: si cambia el diseño de los dedos, se vuelve a extraer.

## D06 · Carrera de Z
- **Decisión:** prevalece el CAD: **246,6 mm** entre los cuerpos de los finales de carrera de Z (Codo contra FinalCarrera#3 abajo; Codo_superior contra FinalCarrera#4 arriba). El valor conocido ≈253 mm discrepa en −6,4 mm.
- **Motivo probable de la discrepancia:** el valor de 253 mm no tenía en cuenta los cuerpos de los finales de carrera (que ya están modelados en el CAD actual) o se midió en una versión anterior. Los finales actúan antes del tope, así que la carrera útil real la da `cal j2`.

## D07 · Zona de choque del motor del codo con el motor de J1
- **Hallazgo (CAD):** con θ1 entre −16° y +24° (eslabón 1 apuntando hacia el motor de J1, en +X), el motor de J3 choca con el motor/piñón de J1 si d2 < 8,6 mm.
- **Decisión:** límite blando de Z por defecto `softmin j2 = 12 mm` (8,6 + 3,4 de margen) y secuencia de `home all` segura (ver D08).

## D08 · Orden y seguridad del `home all`
- **Decisión:** 1) si J2 está calibrado, subir Z +20 mm en relativo (sin homing, con el encoder); 2) homing de J1; 3) homing de J3; 4) llevar J1 a `homesafe` y J3 a `homesafe3` (θ1 fuera de la zona de choque; 175° y −30° por defecto, D17, TODO(HW)); 5) homing de J2 (hacia abajo); 6) subir Z hasta `softmin`.
- **Alternativas:** el orden del README antiguo (J1, J3, J2) sin precauciones.
- **Motivo:** hacer el homing de J1 con Z abajo puede chocar los motores (D07), y bajar Z en la zona de choque también.

## D09 · Capa de abstracción de hardware (HAL)
- **Decisión:** todo el control (Axis, Pid, Kinematics, Trajectory, Robot, Shell, PointStore, ProgramRunner) es C++ puro contra las interfaces de `firmware/include/Hal.h`. Dos implementaciones: ESP32 (`Motor`, `Encoder`, `Esp32Hal`, `Esp32Transport`) y simulada (`SimHal` + `SimPlant`).
- **Alternativas:** firmware Arduino directo y un simulador aparte solo en Python.
- **Motivo:** el mismo código se prueba con Unity (`native`) y como simulador SIL (`sim_native`) antes de tocar el robot; el simulador Python queda como respaldo y referencia (transcripción golden común).

## D10 · Ganancias PID por defecto
- **Decisión:** las optimizadas por ITAE sobre la planta ESTIMADA (`pc/analysis/identify_pid.py`, `informe/tablas/pid_comparacion.md`): J1 0,0612/0,0419/0,00379 · J2 0,371/0,919/0,0146 · J3 0,0378/0,0486/0,00116.
- **Alternativas:** las manuales iniciales, SIMC/λ o Ziegler-Nichols (más sobreoscilación en la simulación).
- **Motivo:** mejor ITAE sin sobreoscilación en la simulación. Se reajustan con t08 en el robot real (la planta es estimada). `run_all` ejecuta siempre la optimización completa para que la tabla siga coincidiendo con `Params.cpp`.

## D11 · Zona prohibida sobre la base
- **Decisión:** prisma x ∈ (−134,17; 239,17), y ∈ (−176,67; 176,67) mm, por debajo de z = 34 mm: la huella de la base inflada con el radio de la pinza (61,67 mm) y 10 mm sobre la parte alta de la base (24 mm). Se comprueba en IK, movej (muestreo), movel y jog cartesiano.
- **Alternativas:** comprobar colisiones con el CAD en el firmware (demasiado coste) o no proteger.
- **Motivo:** conservador y barato (4 comparaciones).
- **Actualización (D19):** con el ensamblaje final como referencia, la zona prohibida queda en x ∈ (−134,13; 239,13),
  y ∈ (−176,63; 176,63) y **z < 37**. Es la huella de la base con el radio de la pinza v2 abierta (61,63) y 10 mm sobre
  los finales de J1 de la tapa (z 27).

## D12 · Postura segura de `home all`
- **Decisión:** θ1 = 80°, θ3 = 30° antes del homing de Z (`homesafe`, `homesafe3`): TCP en (−93, 357) mm, fuera de la huella de la base y lejos de la zona de choque de D07.
- **Sustituida por D17:** con la tapa de la base la postura segura pasa a θ1 = 175°, θ3 = −30°.

## D13 · Márgenes del mapa de colisiones
- **Decisión:** margen por par de grupos en el gemelo: brazo-base 2 mm, brazo-estructura 2 mm, **brazo-codo 0,5 mm**, carro-base 2 mm; las palancas de los finales de J3 no cuentan como obstáculo.
- **Motivo:** por diseño, el antebrazo pasa a 2–5 mm del codo; con 2 mm todo el rango de θ3 saldría «en colisión». La resolución de las nubes es ≈ 4 mm, así que el mapa es orientativo; los límites de J3 se toman del análisis exacto con OCC (`theta3_geom_min/max` de `docs/cad/medidas_cad.md`: [−121°, +119°]).
- **Actualización (08/11/2026):** esos [−121°, +119°] eran los del ensamblaje anterior a D19. Con el ensamblaje final, el
  análisis exacto da **[−116,99°; +117,01°]** (`geometry.h`, `geometry.yaml`, `medidas_cad.md`), y esa es la referencia.
  No era una decisión deliberada: la cifra quedó desfasada. El mapa de colisiones (rejilla de 10°, ±120°) es solo orientativo.

## D14 · Tapa de la base con los finales de J1
- **Decisión:** tapa atornillada a los 4 agujeros libres de la base (ISO 10642 M6 avellanados para no chocar con el eje de J3) con dos peanas para los módulos de final RAMPS y colisos de ±15°; accionador en U abrazando el bloque de la columna 3 con un M3×30 transversal, sin modificar ninguna pieza (`docs/cad/tapa_base_diseno.md`, puntuación 23/25).
- **Motivo:** el motor del codo barre hasta r = 113,6 mm a z 15,4 con Z abajo; los finales solo caben fuera de ese radio, en el lado +X.

## D15 · Elección del STEP del ensamblaje
- **Decisión:** `find_assembly_step()` ordena por número de `NEXT_ASSEMBLY_USAGE_OCCURRENCE` (y después por fecha).
- **Motivo:** al añadir los STEP de `cad/Tapa_Base` (también ensamblajes, más recientes) el gemelo exportaba la tapa en lugar del robot. Hay una prueba (`test_find_assembly_prefers_most_parts`).

## D16 · Valores por defecto de J1 frente a la tapa (cerrada por D17)
- **Situación:** el firmware tiene `homeoff j1 = −90°` y límites ±88° de EJEMPLO; con la tapa, los finales conmutan en ≈ 153,6° (inicio) y ≈ 196,7° (fin).
- **Decisión provisional:** no cambiar los valores por defecto hasta medir en el robot y decidir el rango (`docs/PENDIENTES_HW.md` §1). Los puntos de `points.csv`, la postura segura y la planta del simulador siguen el EJEMPLO.
- **Motivo:** cambiar ahora rompería la coherencia simulador/firmware/puntos con valores que aún no son medidas; la ventana de 43° puede no bastar para la tarea y es una decisión del equipo.
## D17 · J1 trabaja en la ventana entre los finales de la tapa (opción 1)
- **Decisión (del equipo, 2026-10-28):** J1 se limita a la ventana entre los dos finales de `cad/Tapa_Base`, con los finales centrados en sus colisos:
  - Finales: «J1 inicio» (GPIO 23, home) conmuta en θ1 = 153,6° y «J1 fin» (GPIO 22) en 196,7° (`docs/cad/tapa_base/resultados.json`).
  - Constantes en `GEOM_J1_SW_HOME`, `GEOM_J1_SW_END` y `GEOM_J1_SW_MARGIN` (`geometry.h` y `geometry.yaml`).
  - Valores derivados: `homeoff` = 153,6°, `travel` = 43,1°, límites blandos = 157,6°–192,7° (4° de margen respecto a cada final).
  - Postura segura de `home all`: θ1 = 175°, θ3 = −30°.
  - Las plantas simuladas (`plant.yaml` y `SimPlant.cpp`) tienen los finales en esos ángulos y J1 arranca en 175°.
- **Convención de signo, comprobada:** el diseño de la tapa calcula θ1 sumando a `theta1_cad` (163,801°, atan2 del vector J1→J3 en el marco del CAD) el giro del accionador alrededor de +Z. Es el mismo marco y el mismo sentido que la FK del firmware y de `robotctl` (x = L1 cos θ1 + …, positivo antihorario visto desde arriba). La FK coincide con el TCP del CAD a 0,0001 mm. La IK ya suma o resta 360° para caer dentro de los límites, y la ventana cruza ±180° sin problema. En el robot real falta comprobar con t04 que `move j1 +` gira antihorario (`motdir`/`encdir`).
- **Postura segura:** con θ3 = +30° (simétrica de la anterior) Z bajaría sobre la zona de cubos (TCP en (−367, −61)). Con −30° el TCP queda en (−351, 124) mm: fuera de la zona prohibida, a 110 mm del cubo más cercano y con 4,6 mm de holgura con el CAD a d2 = 0. El barrido de J3 durante el homing con θ1 = 153,6°–157,6° no entra en la zona prohibida; la holgura mínima es 1,2 mm en el final de J3 (par antebrazo–codo, la misma que antes).
- **Zona de cubos:** franja en arco al lado −X de la base, unos 250–385 mm del eje J1, con el codo +. Puntos de EJEMPLO (IK con codo +, d2 = 20):

  | Punto | TCP (x, y) [mm] | θ1 [°] | θ3 [°] |
  |---|---|---|---|
  | c1 | (−370, 15) | 162,43 | 31,77 |
  | pila | (−350, −70) | 170,19 | 44,05 |
  | c2 | (−305, −145) | 177,94 | 57,43 |
  | c3 | (−245, −205) | 187,47 | 67,90 |
  | park | — | 175 | −30 (d2 = 100) |

  Separación mínima 85 mm. La holgura con el CAD es ≥ 1,9 mm en la bajada (d2 = 12–130).
- **Verificación:** `task_sim` con Monte Carlo corto (12 ejecuciones) da 12/12, ciclo de 128,0 ± 0,4 s y error del TCP al coger de 1,79 mm (p95). No hay muestras en la zona prohibida. θ1 se mueve entre 162,4° y 187,4°.
- **Motivo:** es la opción con la mecánica ya diseñada, sin piezas nuevas. Los dos finales protegen el eje, y la tarea cabe con margen.
- **Consecuencias:**
  - Sobre la huella de la base solo se llega por una franja en y ≈ ±176 mm.
  - Si se mueven los finales con el ajuste de ±15°, hay que repetir `homeoff`, `cal` y los límites (`docs/CALIBRACION.md` §5).
  - Las pruebas que usaban θ1 de la configuración anterior se han movido a la ventana. `test_coherence.py::test_j1_window_from_lid` comprueba toda la cadena: tapa → geometry.h → yaml → Params.cpp → simuladores → puntos.

## D18 · Ensamblaje de referencia y fuente de diseño explícitos (sustituyen a la elección automática de D15)
- **Situación (29/10/2026):** en `cad/` hay varios ensamblajes con más piezas que el original:
  - el ensamblaje final generado;
  - `cad/As_Base_1.0.stp`, la exportación en curso desde Solid Edge.

  Con D15, cualquiera de ellos habría cambiado sin avisar lo que cargan el gemelo, la extracción y los generadores.
- **Decisión:** dos referencias explícitas en `step_parser`:
  - `reference_assembly()`: el **robot del diseño final**. Orden de búsqueda:
    1. la variable de entorno `SCARA_STEP`;
    2. `cad/Ensamblaje_Final/SCARA_ensamblaje_final.stp`;
    3. `cad/As_Base_STEP.stp`;
    4. el de más piezas.

    Lo usan `extract_kinematics.py` (→ `link_map.yaml`, `geometry.yaml`, nubes del gemelo), `sim/twin.py` y
    `docs/presentacion/export_parts.py`.
  - `design_source()`: el **CAD original** (`SCARA_SOURCE_STEP` o `cad/As_Base_STEP.stp`). Lo usan `cadutil` y los
    generadores de diseño (pinza, tapa, ensamblaje final), que parten de él: el piñón y el servo antiguos, entre otros.

  Prueba: `test_reference_assembly_is_explicit`.
- **El ensamblaje final** (`pc/cad_tools/planos/ensamblaje_final.py`) se escribe con XCAF y la estructura del original, para
  que las herramientas sigan funcionando:
  - todo cuelga de `SCARA_final`;
  - `FinalCarrera#1…#4` son los de antes y `#5`/`#6`, los de J1;
  - la pinza va en el subconjunto `pinza_v2`, con `Carcasa_v2`, `Pinon_v2`, `Cremallera_v2`, `Mordaza_v2` y `Servomotor`.
- **Al cambiar de referencia:** regenerar con `scripts/extract_cad.ps1`. Si `test_coherence` falla, copiar a
  `firmware/include/geometry.h` los valores nuevos de `geometry.yaml`.

## D19 · Diseño final como referencia: geometría, finales de J3 y puntos de ejemplo (29/10/2026)
- **Geometría extraída del ensamblaje final:**
  - Cinemática **sin cambios**: L1, L3, TCP, límites de θ3 y d2_min_safe. z0 pasa a −40,597 (redondeo de 0,003 mm en la punta de los dedos).
  - `base_top_z` sube de 24 a **27** (finales de J1 sobre la tapa), así que `keep_z` pasa de 34 a **37**.
  - `gripper_radius` = **61,63** mm con la pinza abierta. El extractor añade la carrera de las mordazas v2
    (18 mm por el eje de las cremalleras); con la pinza cerrada del CAD saldría 45,5.
  - El accionador no entra en la zona prohibida: gira con J1 detrás del brazo y el TCP no pasa a menos de 55° de su lado
    con los límites de J3.
  - `geometry.h` actualizado. Firmware 49/49 y pytest sin fallos.
- **Finales de J3** (`FinalCarrera#1/#2`): pasan del grupo j2 al **j3**. En el CAD están apoyados en el antebrazo
  (distancia 0) y a 14,7 mm del codo; su palanca toca el codo. Siguen siendo sensores y no obstáculos: el gemelo los pone en
  `j3_sensors` y el barrido de θ3 los excluye.
- **Puntos de ejemplo** (`firmware/data/points.csv`): con la pinza v2 a 94,85° del antebrazo, los cubos de los puntos
  anteriores había que girarlos de 19° a 27°. Ahora c1–c3 están en la franja q1 + q3 = 265,15° (codo +) y la pila en
  q1 + q3 = 85,15° (codo −), con los cubos a escuadra con la mesa (`docs/cad/pinza_v2.md` §3). `task_sim` (12 ejecuciones):
  12/12, error al coger 1,37 mm, 0 muestras en la zona prohibida y holgura con el CAD ≥ 1,5 mm. El ciclo pasa de
  128 a **202 s** porque el codo cambia de lado entre los cubos y la pila. La pila no cabe en la franja de los cubos: la
  carcasa de la pinza (±25 mm) rozaría la pila al coger los cubos de al lado.

## D20. Tensor de la correa de J3 (30/10/2026)

- La zona dentada de las poleas mide Ø12 y Ø37,5: 16 y 44 son las pestañas. Con GT2 20/60 el recorrido mide 291,2 mm y la correa,
  300 mm. La distancia entre ejes no se puede cambiar porque las piezas ya están impresas.
- Descartado el rodamiento 17 × 30 por dentro del ramal superior: recorta J3 a unos −102°.
- Elegidos 2 rodamientos 8 × 22 en S sobre el ramal inferior: el superior no se toca y el inferior se aleja del antebrazo, así que J3
  conserva −117° … +115°. Contacto de la correa: −118° y +116,5°.
- Los soportes usan los agujeros Ø4,3 existentes, sin taladrar, y se unen solo por los ejes porque las parejas de arriba y abajo están
  desplazadas ≈ 1,8 mm. Se rebajan a r = 54,8 mm de J3 donde pasan las columnas del antebrazo.
- La correa no fija el rango geométrico de θ3 (`extract_kinematics.py`): es flexible y su holgura se valida en `tensor_j3_v2.py`.
- `j3_ratio` sigue en 2,75 hasta contar los dientes: cambiarlo sin confirmar sería inventar el dato.

## D23. Piñón de la pinza v2.2: brazo del SG90 encajado y sin tornillos (08/11/2026)

- **Solo cambia el piñón** (`pc/cad_tools/design/pinon_pinza_v2_2.py`, `cad/Pinza/Rediseno_v2_2/`). Carcasa, tapa, cremalleras y
  mordazas siguen siendo las de la v2.1, ya impresas.
- **Inserción:** el piñón entra en la carcasa con 0,6 mm de holgura radial (antes 0,3). Con 0,3 mm no entraba una vez impreso
  en PETG.
- **Brazo del servo:** se usa el brazo en cruz del SG90 tal como viene, metido a presión en un bolsillo alineado con las orejas.
  - No hay un plano estándar de los brazos (cambian entre fabricantes), así que el ajuste se elige con una galga impresa de
    4 holguras.
  - La altura del brazo real difiere unos 2 mm del CAD según la hoja de datos: se resuelve con el fondo del bolsillo en la cota
    baja y suplementos de 0,4 a 2,4 mm, elegidos midiendo D.
- **Sin tornillos:** la tapa retiene el piñón (anillo a 0,2 mm) y el piñón retiene el brazo. Se descarta usar M3 (el eje es M2)
  y no se imprime el estriado de 21 dientes (Ø4,8: demasiado fino para FDM).
- **Juego entre flancos del piñón:** sube de 0,10 a 0,30 para compensar los dientes FDM, más gruesos. La holgura queda en
  0,094 mm por flanco.
- **La fuerza no cambia:** 6,5 N por mordaza, fijada por el par del servo y el radio de 13,5 mm. Para más fuerza, un MG90S.

## D22. Piñón de la pinza montable y tornillería modelada (30/10/2026)

- El cubo Ø42 del piñón no pasaba por la boca Ø31,2 de la cámara: la validación solo miraba las piezas en su sitio. Ahora es un disco
  Ø30,6 con 2 orejas que pasan por las guías; la carcasa no cambia. Falta validar también la inserción de cada pieza nueva.
- `pc/cad_tools/design/tornilleria.py` coloca la tornillería sobre los agujeros reales y el ensamblaje tiene 203 elementos.
- Límite blando negativo de J3: −116,5°. Finales simulados de J3: −117,5° y +116°, antes del contacto de la correa.
  Los soportes del tensor tocan el antebrazo pasado −119° y +118°: no se puede evitar sin perder los agujeros, y la correa toca antes.

## D21. Diseño desde cero y presentación (30/10/2026)

- El enunciado propone adaptar un modelo existente; el robot se ha diseñado desde cero. Se dice en el informe y en la presentación.
- La presentación pasa a 5 partes: diseño y montaje, hardware, herramientas, programación y resultados. Sigue en inglés.
- **08/11/2026: sigue sin confirmar con el profesor** (abierta).

## D24. Accionador de J1 reexportado desde Solid Edge (08/11/2026)

- **Qué hay:** `cad/Tapa_Base/Accionador_J1.stp` (+ `.log`) y `Accionador_J1_faldon_imprimir.par`, exportados desde Solid Edge
  el 08/11 a las 18:32. Sustituyen al `Accionador_J1.stp` generado por `tapa_base.py` (OpenCASCADE).
- **Qué cambia, medido con cadquery** (comparado con `Impresion_P1S/Accionador_J1_faldon_imprimir.stp`, la versión del 29/10):
  - volumen 17 115 mm³ frente a 10 955 mm³ (+56 %);
  - caja envolvente 16,0 × 77,9 × 114,7 mm frente a 12,0 × 73,2 × 112,2 mm (4 mm más alto);
  - mismos agujeros (Ø3,3, Ø4,0, Ø10,4) y arcos nuevos de Ø90,05, Ø94,9 y Ø529,8 mm;
  - está en la pose del ensamblaje (z 21–37 mm); la versión de impresión del 29/10 no se ha actualizado.
- **Motivo: ask the student.** Encaja con «modificar una pieza de J1» de `SESION_2026-11-08.md`, pero no hay nada escrito.
- **Consecuencias:**
  - `planos/ensamblaje_final.py` y `animacion_finales_j1.py` leen `cad/Tapa_Base/Accionador_J1.stp`: si se regeneran,
    usarán la geometría nueva.
  - Para imprimirla hay que exportarla orientada para impresión (la de `Impresion_P1S/` es la antigua).
  - Hay que comprobar con t06 que el faldón sigue accionando los finales en 153,6° y 196,7° (PENDING:t06).

## D25. Decisiones de entrega (08/11/2026, del alumno)

- **Todos los entregables en inglés:** informe, presentación (con notas del orador), guiones del vídeo y de la demo,
  `README.md` y lo que se lee en el repositorio. Los documentos internos (sesiones, decisiones…) pueden seguir en español.
- **No hay plantilla del profesor** para el vídeo ni el código: deja de ser un pendiente.
- **Confirmado por el profesor** (según el alumno):
  - el servo de la pinza es válido;
  - el anexo de planos **no cuenta** en las 10 páginas;
  - los extras no necesitan su aprobación.
- **Siguen abiertos:**
  - el diseño desde cero (D21, sin confirmar);
  - el número y el tamaño de los cubos: no bloquea; la simulación los toma como parámetros;
  - las fechas: no hay, pero queda al menos un mes.
- **Reglas de trabajo:**
  - Lo que dependa de una medida real se marca `PENDING:<prueba>`.
  - Las figuras llevan una etiqueta visible: SIMULATION, SYNTHETIC, REAL o CAD.
  - Los cambios de firmware que afecten al movimiento o a la seguridad no se aplican: van a `docs/PROPUESTAS_FIRMWARE.md`.

## D26. Optimización ITAE con varios puntos de partida (08/11/2026)

- **Situación:** con la planta actual, la fila «optimizada (ITAE)» de J1 (0,0551 / 0,0466 / 0,00496; ITAE 0,098) era
  **peor** que las ganancias que ya tiene el firmware (0,0612 / 0,0419 / 0,00379; ITAE 0,072). Nelder-Mead es local y
  arrancaba solo desde SIMC.
- **Decisión:** `identify_pid.py` optimiza desde SIMC, desde el ajuste manual y desde los valores del firmware, y se queda
  con el de menor coste. Es determinista.
- Se añade la fila `firmware` (las ganancias de `Params.cpp` en la misma planta) a `pid_comparacion.csv`.
- Las diferencias que quedan con `Params.cpp` son pequeñas: van a `PROPUESTAS_FIRMWARE.md` (P7) y se cierran con t08.

## D27. Piezas editadas en Solid Edge, ensamblaje regenerado, impresión y montaje (09/11/2026)

- **Las ediciones del equipo en Solid Edge mandan.**
  - Carcasa de la pinza (paso del cable en el extremo del eje): `pinza_v2.py` la reproduce exactamente.
  - Accionador de J1 (D24: faldón de cara interior recta, z hasta 37): el STEP es la pieza vigente y se valida con
    `validar_accionador_j1.py`, que mide el faldón en el sólido. Sin interferencias y la conmutación sigue en 153,6° / 196,8°;
    la prueba en el robot (t06) sigue pendiente. El STL de impresión sale ya del STEP nuevo (`cad/Impresion/STL`).
- **Ensamblaje final regenerado** con la pinza v2.1 + piñón v2.2 + brazo del SG90 y el accionador nuevo. Al servo del CAD se le quita
  su brazo modelado, que quedaba en la orientación antigua y chocaba con el bolsillo. El anterior está en
  `_obsoletos/cad/Ensamblaje_Final_2026-10-30`.
- **Fallo encontrado al regenerar:** `extract_kinematics.py` buscaba el TCP en un taladro Ø10 del piñón. El de la v2.2 es Ø6, así que
  daba L3 = 214,1. Corregido: la geometría queda idéntica (L3 = 184,98) y `geometry.h` no cambia.
- **Impresión:** perfiles por función (A estructural, B platos y soportes, C engranajes, D pequeñas) y platos laminados con la CLI de
  Bambu Studio, ordenados según el montaje (`docs/impresion`).
  - El codo y su tapa (310 mm) no caben en la P1S.
  - La orientación automática de Bambu se descarta: dejaba mal el antebrazo, cuya malla no es estanca. Se usa un criterio propio
    (voladizo, altura y apoyo).
- **Montaje:** instrucciones tipo LEGO generadas desde el ensamblaje (`docs/montaje`). La tornillería se reparte sola por contacto
  (con tuercas cautivas y 3 casos fijados a mano) y los totales cuadran con la lista de compra.
