# Lo que falta en el informe (report_v2)

> 14/12: quitado el anexo de uso de IA (lo redacta el equipo) y la frase que lo citaba en el anexo F. Portada en página
> propia con la foto del robot; el anexo F describe ya el repositorio limpio (`robot_esp32/` y `pc/`). PDF compilado con
> XeLaTeX fuera del PC (misma maqueta); `build.py` con LuaLaTeX sigue siendo la forma normal de compilar.

Lista de todo lo que no se ha encontrado en la carpeta del proyecto y que, por tanto, no está en el informe como dato.
En el PDF cada hueco es neutro: una raya gris en las tablas o un recuadro gris donde va una foto. En los `.tex` los huecos
se encuentran buscando `\photo`, `\tbm` (raya gris) y `\todo{...}` (nota que no imprime nada; no todos los huecos la
llevan, esta lista es la referencia).

Los números de figura y tabla son los del PDF actual (`build/Report.pdf`).

## 1. Fotos y capturas (no hay ninguna foto del robot real en el proyecto)

Guardar cada imagen en `fig/` y sustituir el `\photo{...}{...}{...}` correspondiente por un `\includegraphics`.

- [x] Robot montado completo sobre la mesa → Figura 1 (`fig/photo_robot.jpg`, recorte sin datos de posición de
      `docs/imagenes_2026-12-13/fotos_robot/a_robot_completo_1.jpg`, 13/12). La pinza queda recogida y la placa de
      pruebas no se ve: si se hace una foto mejor, sustituir el archivo.
- [x] (14/12) Las fotos que faltaban se han sustituido por renders del CAD (`fig/render_*.png`, recortes de
      `docs/imagenes_2026-12-13/cad/`), rotulados «CAD renders». La foto real del robot va solo en la portada (página propia).
- [x] Accionador J1 v3 sobre la tapa de la base → Figura 5, render `render_j1_actuator_v3.png`
- [x] Pinza con la carcasa v2.3 sujetando un cubo → Figura 5, render
- [x] Codo abierto, con la correa y el tensor → Figura 5, render
- [x] Suplemento (calzo) bajo una esquina de la base → Figura 5, render
- [x] Figura 6: ya no muestra la calibración con cinta y folio (no se puede renderizar); muestra dos finales de carrera
      (superior de Z y de J3) en render. La calibración sigue explicada en el texto.
- [x] Captura de la interfaz (pestaña Mover) conectada al robot → Figura 14, `sections/06_extras.tex`. Hecha el
      13/12: `fig/gui_mover.png`, copia sin cambios de `informe/Capturas/Interfaz Grafica.png`.
- [x] Figura de la demostración de movimiento lineal: última figura del anexo D (`fig/annex_movel.png`, copia de
      `docs/imagenes_2026-12-13/graficas/en/movel_recta.png`; se regenera con
      `docs/imagenes_2026-12-13/graficas/scripts/g_movel.py`, no con `make_figures.py`). La Sección 6 la cita.
- [ ] Opcional: foto de la placa de pruebas con el MB102 → anexo E, `annexes/e_wiring.tex`
- [ ] Opcional: foto de los tres cubos apilados → Sección 7 (no hay ninguna imagen de la tarea; el cuerpo está en
      10 páginas, así que iría en el anexo D junto a la Figura 20).

## 2. Pruebas en el robot que faltan

- [x] Repetibilidad del homing (13/12): J1 y J3 0,04° en 5 Home All (`home_all_repetibilidad.log`); Z 0,20 mm en
      6 `home j2` con el homing ya en el final superior (`home_j2_arriba_repetibilidad.log`). Con el final
      inferior eran de −2,2 a +3,1 mm.
- [x] Escala de J1 (100,57 cuentas/°, teórica): **decisión del alumno (13/12): no se comprueba** contra un ángulo
      medido. Ya no es un pendiente: el informe lo declara como limitación (Tabla 5 y párrafo «Limitations»).
- [x] Escalón de J1 y de Z con las ganancias de simulación y con otras dos (13/12, `escalones/`) → Figura 12 y
      Tabla 7. Las ganancias ajustadas (J1 0,12 / 0,01 / 0,008; Z 0,8 / 0,1 / 0,03) **se guardaron en la flash el
      13/12 a las 21:59** (`ganancias_guardadas.log`). **Decisión del alumno: el trío no se repite.** La Tabla 6
      muestra las guardadas y su pie dice qué ganancias se usaron en cada medida; la Figura 11, la Figura 13 y la
      Tabla 7 (salvo las filas de escalón) siguen siendo con las de simulación, y el informe lo dice.
- [x] Prueba con los tres ejes a la vez (13/12, `trio_largo.log`, 30/60/100 % con pinza) → Figura 13 y última
      fila de la Tabla 7.
- [x] Resultado de la tarea de apilar (13/12, `apilar_2145.log` a `apilar_2206.log`) → Sección 7, Tabla 8
      (pasadas, velocidad, tiempo, resultado), Figura 20 y Tabla 13 (puntos) en el anexo D. Buenas: 21:45 al 60 %
      (169 s) y 22:06 al 100 % (119 s, 40 s por cubo).
- [ ] Pasada de las 21:55 (100 %, 127 s): el programa terminó, pero no consta si los tres cubos quedaron apilados.
      La Tabla 8 dice «result not recorded». Si el equipo lo recuerda, corregir la fila.
- [ ] Con qué ganancias de J1 y Z se hicieron las pasadas de 21:45, 21:51 y 21:55: no consta en ningún registro
      (las nuevas se guardaron a las 21:59). El informe solo afirma que la de 22:06 usó las guardadas.
- [ ] Las Figuras 17 y 18 del anexo D (Z y J1 en lazo cerrado) son con el PID de simulación; la introducción del
      anexo lo dice. No se han repetido con las ganancias guardadas.
- [ ] Desplazamiento del cero de J3 de −5,87° tras la pasada fallida de 21:51 (`puntos_ensenados.log`): el informe
      da como hipótesis sin confirmar que saltó un diente de la correa. Sin comprobar en el robot.
- [x] Desplazamiento del cero de J1 de +1,15° a las 22:04: causa sin determinar. **Decisión del alumno: no se
      investiga más.** El informe lo cuenta tal cual (Sección 7, «Result»).
- [x] Bluetooth: **decisión del alumno (13/12): no se usa ni se prueba.** La Sección 6, la Tabla 2 y «Limitations»
      dicen que el enlace está en el firmware pero el robot final va solo por USB y no se ha probado en él.
- [x] Final de carrera inferior de Z: no repite (±3 mm); el homing de Z pasó al final superior el 13/12
      (`homedir` 1, `homeoff` 253,9). No se ha investigado por qué falla el inferior.
- [ ] Programas guardados en la placa (`apilar`, `recta`, `pinza`, subidos con `scripts/consola/subir_programas.py`):
      **no ejecutados en el robot**. En los registros solo consta la lectura de vuelta de `recta` (`prog cat recta`,
      `datos/raw/consola/sesion.log`, 22:22:32); de `apilar` y `pinza` no hay lectura registrada. La Sección 6 dice
      solo «uploaded, not run from the board». El apilado medido se hizo con el programa del PC
      (`scripts/consola/apilar.py`).
- [ ] Corriente de los motores y temperatura de los drivers: no hay ninguna medida; el informe no dice nada de ello.

## 3. Datos y razones que solo sabe el equipo

- [ ] Fecha de entrega y enlace al repositorio → `\reportdate` y `\repourl` al principio de `report.tex` (vacíos: la
      línea no se imprime).
- [ ] Por qué se diseñó el robot desde cero en lugar de adaptar uno existente, y confirmar con el profesor que se
      acepta (DECISIONES D21 lo deja pendiente) → primer párrafo de la Sección 2.
- [ ] Alternativas que el equipo consideró de verdad para motores, drivers y controlador → párrafo «What we
      discarded» de la Sección 1. Ahora solo cuenta descartes documentados (tensor, correa, 5 V del ESP32, estriado).
- [ ] Revisar la columna «Reason» de la Tabla 2 (componentes): las razones se han redactado a partir de los documentos
      del proyecto, no son palabras del equipo.
- [ ] Motivo del rediseño del accionador v2 (08/11): no consta en ningún documento → Tabla 4.
- [ ] Datos reales de impresión: impresora, material y tiempos. El informe da los del plan de laminado (12 placas,
      69 h, 2,0 kg de PETG); confirmar que se imprimió así → párrafo «Printing» de la Sección 2.
- [ ] Confirmar que todas las piezas rediseñadas están impresas y montadas (ESTADO_2026-12-13 dice primero «sin
      imprimir» y después que todo está impreso).
- [ ] Diferencia de unos 50° entre el recorrido de J3 del CAD (241°) y el medido (191,3°): sin explicar → Sección 2.

## 4. Presupuesto (`docs/BOM/BOM.xlsx`, usado tal cual)

El informe toma la hoja del equipo como única fuente: 12 líneas, 162,47 €. No se han añadido precios.

- [ ] Hay una fila con solo cantidad 1 y sin pieza: por eso la hoja dice 23 piezas y el informe 22. Rellenarla o borrarla.
- [ ] La fila AXK80105 tiene la descripción de la AXK2542 (copia). Corregir en la hoja.
- [ ] La hoja no tiene proveedor ni enlace (la columna «MANUFACTURER» es la marca); el anexo A la muestra como «Brand».
- [ ] Confirmar si estos elementos los puso el laboratorio o hay que añadirlos al presupuesto (están en
      `docs/BOM.csv` y no en la hoja; el anexo A los lista sin precio, Tabla 10): 6 finales de carrera, fuente de 12 V,
      placa de pruebas, cables Dupont, cable USB, seta de emergencia (opcional), poleas GT2 de J3 (motriz y conducida),
      correa GT2 de 300 mm, filamento PETG (2,02 kg), 21 líneas de tornillería y el módulo MB102.
- [ ] ESP32: la hoja dice placa de 30 pines con CH340C y USB-C; `docs/PINOUT.md` y `docs/BOM.csv` dicen DevKitC de
      38 pines con CP2102. El informe dice solo «ESP32-WROOM-32 board». Decir cuál es.
- [ ] Guías de Z: la hoja tiene 2 ejes huecos HS12-6-400; el CAD y `BOM.csv` tienen 4 varillas lisas de 12 × 400.
- [ ] Rodamientos 608: 2 en la hoja, 5 en `BOM.csv` (J3 y tensor).
- [ ] 4 × LMF12UU solo aparecen en la hoja, no en `BOM.csv`.
- [ ] El servo es un paquete de 2 («2 Micro Servomotors», cantidad 1); el robot usa uno.

## 5. Figuras y planos que conviene rehacer

- [x] Las Figuras 2 y 3 (accionador y carcasa de la pinza) ya van en inglés y sin rojo (14/12): usan
      `fig/cad_actuator_problem_en.png`, `fig/cad_actuator_v3_en.png` y `fig/cad_gripper_v23_en.png`, recortes de
      `docs/imagenes_2026-12-13/cad/05_*_EN.png` (la pinza: fila superior + leyenda, sin las letras A–F). Esos nombres
      NO los regenera `make_figures.py`; los `fig/cad_actuator_*.png` y `cad_gripper_v23.png` en español siguen ahí
      (los regenera `--figures`) pero ya no se usan. La figura antigua de la pinza dibujaba un diseño intermedio de la
      v2.3 (boca de 1,5 mm); la nueva es la del generador actual (cámara única de r 22,5 sin boca).
- [ ] La parte derecha de la Figura 4 (suplemento) tiene rótulos en español (`cad_shim.png`).
- [ ] En las Figuras 9 y 10 las ganancias de J3 de los rótulos son las tecleadas ese día (por grado provisional);
      el pie dice que hay que multiplicar por 1,22 para compararlas con la Tabla 6.
- [ ] Los planos del anexo B están en español (cajetín y notas).
- [ ] Los planos 208 (accionador J1) y 228 (carcasa de la pinza) son anteriores a la última revisión (v3 y v2.3);
      el anexo lo dice. Regenerar esas dos hojas si se quiere el plano final.
- [ ] Los PDF de electrónica de `docs/electronica/` y `diagrama_electronica.png` son anteriores al MB102 y tienen
      los finales de J3 al revés (13/18). El anexo E usa un diagrama nuevo (`diagram_wiring.png`) y dos hojas de la
      guía de recableado; revisar que esas dos hojas siguen siendo válidas.
- [ ] La Figura 7 (lazo de control) es el diagrama que ya existía; no dibuja el feedforward (el pie lo dice).

## 6. Estudio teórico del PID (anexo C)

- [ ] El estudio de simulación usa el modelo antiguo (reductora 1:30). Está etiquetado como simulación y «earlier
      model», y el informe dice que no se ha repetido con la planta medida. **No es un cambio de parámetros:**
      `pc/analysis/identify_pid.py` lee siempre `pc/config/plant.yaml` (modelo físico del motor: R, Ke, inercias y
      rozamientos estimados, no `kv`/`kf`) y escribe siempre en `informe/tablas/` e `informe/figuras/`. Ese YAML y
      esas tablas los comparten el simulador de Python, su copia en `firmware/src/SimPlant.cpp`, los tests
      (`test_doc_consistency.py`, `test_coherence.py`), la presentación y el informe antiguo. Haría falta: (1) una
      planta aparte con 1:270, relación 3,00 de J3 y rozamientos e inercias ajustados a los ensayos reales
      (`analysis/fit_plant.py` con los escalones en lazo abierto); (2) que `identify_pid.py` admita esa planta y otra
      carpeta de salida; (3) regenerar la Tabla 12 y las Figuras 15 y 16.
- [ ] Las ganancias de simulación que llevaron J1 y Z hasta el 13/12 difieren un poco de la fila ITAE de la
      Tabla 12; no se ha encontrado el motivo. El anexo C da los dos juegos y dice que difieren.

## 7. Redacción que debe revisar el equipo

- [ ] Frase del anexo F sobre los materiales que van más allá de lo pedido y se hicieron como extras con ayuda de IA
      (`annexes/f_repository.tex`).
- [ ] Anexo G (uso de IA): quitado del informe el 14/12 a petición del equipo, que lo va a redactar. Al tenerlo, añadirlo
      como `annexes/g_ai.tex` e incluirlo al final de `report.tex`.
- [ ] El anexo G, al no poder editarse, tiene frases que ya no encajan con este informe: «Limits» dice que la
      calibración y las curvas reales del PID están pendientes (aquí ya están medidas); habla de figuras de
      «Z measurements, simulations of the task» que este informe no tiene; y cita «Tables 4 and 5» (aquí son las
      iteraciones de CAD y los sensores, que es a lo que se refería) y «the voltage readings».
- [ ] Nombres de los autores y título: copiados del informe anterior.
- [ ] Primera persona: solo se usa en problemas y decisiones; revisar que cada «we» es algo que el equipo hizo.

## 8. Contradicciones entre documentos del proyecto (el informe usa el valor indicado)

- Tiempo de Z de extremo a extremo: las notas del día dicen 60 s subir y 56 s bajar; las líneas de resumen de
  `z_final_a_final_095_b.log` dan 64 s y 59 s. El informe no usa ninguno de los dos; da 58,7 s para el recorrido útil
  en lazo cerrado, calculado del log `z_recorrido_completo_vmax4b.log`.
- Duración de `home all`: depende de dónde empieza Z y de qué final usa. 62 s con Z cerca de arriba y homing en el
  final superior (`home_all_z_arriba.log`); 87 s con Z abajo y homing arriba (`home_all_puntos.log`); 79 s (la
  segunda del día, final inferior) y 91 s (cinco seguidas con el inferior, `numeros_homing.json`). El informe da
  62 s (Z arriba) y 87 s (Z abajo), las dos con la configuración final.
- Error máximo de Z a 3,6 mm/s: 0,26 mm en las notas, 0,277 mm calculado del log. El informe dice 0,28 mm.
- Recorrido de Z: 246,6 mm en el CAD y en el firmware (`GEOM_Z_TRAVEL`), 257,4–258 mm medido. El informe da los dos.
- `docs/CALIBRACION.md`, `docs/PENDIENTES_HW.md` y `docs/PINOUT.md` se pusieron al día el 13/12 por la noche (copias
  anteriores en `_obsoletos/docs/2026-12-13/`). Conservan, rotulados como valores por defecto del firmware o del
  simulador, los nominales antiguos que comprueban los tests (1:30, relación 2,75, ganancias de `Params.cpp`).
- Tiempo de la pasada buena de apilado: 119 s en el mensaje del programa (`hecho en 119.2 s`); las pasadas de 127 s
  salieron de Z 101 mm y las otras de Z 70 mm (primera fila de cada registro), de ahí la diferencia.
- Casillas de cogida: las diseñadas (A3, B4, C5) piden J3 de 85,5°, 81,6° y 69,6° según `docs/mapa_mesa/casillas.csv`;
  solo las dos primeras pasan del límite de +76,9°. El informe dice «up to 85.5°».
- Al marcar los puntos el robot fue a los ángulos nominales de las casillas con `movej` (`puntos_ensenados.log`); no
  se guardaron puntos con la interfaz. El informe lo cuenta así y da las coordenadas x, y como valores del modelo.
- Finales de J3: `PINOUT.md` dice inicio 18 / fin 13 y el diagrama antiguo los tiene al revés. El informe usa 18 / 13.
- Los logs de J3 anteriores al 13/12 a las 17:30 están en grados de la escala provisional (80,93 cuentas/°). Las
  figuras los pasan a grados reales (× 80,93/99,0) y lo dicen en el pie.
