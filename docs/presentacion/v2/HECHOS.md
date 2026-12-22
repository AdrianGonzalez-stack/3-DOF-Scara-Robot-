# Hoja de hechos para la presentación (14/12/2026)

Fuente de verdad: `informe/report_v2/` (secciones `sections/*.tex`, anexos `annexes/*.tex`, `figure_data.json`,
`MISSING.md`, PDF en `build/Report.pdf`) y `docs/imagenes_2026-12-13/` (cada subcarpeta tiene `INDICE.md`; números en
`graficas/numeros_*.json` y `graficas/apilado_tiempos.md`). La presentación de noviembre (`docs/presentacion/*.html|js|py`,
`informe/tablas/`, `informe/report/`) está DESFASADA: sirve solo como referencia de estilo, ningún dato suyo se reutiliza
sin comprobarlo en el informe v2.

## Encargo del alumno
- Presentación para acompañar la demo en directo del robot. Explica brevemente lo que dice el informe, explica los
  extras y añade anexos (diapositivas aparte) con más información.
- Mismo estilo visual que la presentación hecha hasta ahora, pero TODO el contenido nuevo: no reutilizar ningún punto;
  revalorar todo.
- El diseño completo hecho desde cero es el protagonista (no una pieza concreta). Bloques: mecánica, eléctrica, BOM,
  programación (ciclo, PID, trayectoria). Anexos accesibles desde una diapositiva índice interactiva.
- Texto de las diapositivas en INGLÉS (el informe es en inglés); notas del orador en español.
- Duración (alumno, 14/12): 5 MINUTOS de charla sin contar la demo. Charla general, ≤ 7 diapositivas: qué es el robot,
  mecánica/CAD, electrónica, programación, estructura del programa y dos de extras. Sin detalles de CAD, iteraciones ni
  fallos en la charla: todo el detalle va a los anexos, por si preguntan.

## Robot
- SCARA R-P-R: J1 gira la base, J2 = columna Z con husillo, J3 = codo; pinza de piñón-cremallera con servo SG90.
- Tres ejes de CC en lazo cerrado (uno más de lo exigido), mismos motorreductores JGB37-520 12 V 1:270 con encoder.
- ESP32, PID propio con feedforward a 200 Hz, cinemática, homing y seguridades; consola de enseñanza en el PC.
- Presupuesto 162,47 EUR (ventana del enunciado 150–180 EUR).
- Límites medidos: J1 150,6–200,7°; Z 12–246,6 mm; J3 −110,4…+76,9°. L1 = 200 mm, L3 = 184,98 mm.
- Velocidades de perfil: J1 40 °/s, Z 4 mm/s, J3 49 °/s. Z es el eje lento.

## Correcciones que hay que respetar (errores ya detectados)
1. 119 s frente a 127 s al 100 % se debe a la altura de salida (Z 70 frente a 101 mm), NO a las ganancias.
2. Los puntos de cogida no se «enseñaron a mano»: el robot fue a los ángulos nominales de las casillas y los soportes se
   colocaron debajo.
3. Casillas usadas: cogidas A4 (−250,−200), B5 (−300,−150), C6 (−350,−100); pila F3 (−200, 200). De las diseñadas
   (A3, B4, C5) solo A3 y B4 quedaban fuera del recorrido de J3.
4. El servo de la pinza FUNCIONA (59° cerrada con cubo, 92° abierta). Bluetooth: implementado en el firmware, NO usado
   ni probado en el robot final (solo USB).
5. Seguimiento y «trío» se midieron con las ganancias de simulación; las ganancias nuevas (J1 0,12/0,01/0,008;
   Z 0,8/0,1/0,03) se guardaron después y se usaron en la pasada buena de apilado (22:06).
6. Homing de Z: ahora en el final SUPERIOR (repite ≤ 0,20 mm; con el inferior, hasta 3,15 mm). J1 y J3 ≤ 0,04°.
7. Escala de J1: no comprobada con medida exterior; es una limitación declarada.
8. Las posiciones de la punta salen de los encoders (cinemática directa), no de una medida exterior.
9. Capturas de `docs/imagenes_2026-12-13/interfaz/` son del SIMULADOR y deben rotularse así; la captura real es
   `informe/report_v2/fig/gui_mover.png`.
10. Renders de `docs/imagenes_2026-12-13/cad/` son CAD, no fotos. En las escenas de tarea la Z es nominal.
11. Fotos reales: usar solo copias recortadas y sin GPS (`informe/report_v2/fig/photo_robot.jpg` ya lo está). No usar
    `b_tapa_base_finales_carrera_1.jpg` sin recortar (se ven piernas). Fotogramas del vídeo: 832×464.
12. Pasada de apilado de 21:55: resultado no registrado; no decir que fue buena ni mala.
13. Programas guardados en el robot (apilar, recta, pinza): comprobados leyéndolos de vuelta, NO ejecutados en el robot;
    el apilado medido se lanzó desde el PC con `scripts/consola/apilar.py`.

## Números clave (comprobar siempre en la fuente antes de usarlos)
- Apilado 100 % (22:06): 33,9 / 35,9 / 46,4 s por cubo; 118,8 s en total. Al 60 %: 165,1 s los tres cubos.
- Errores máximos en el apilado: J1 0,38°, Z 0,37 mm, J3 1,51° (arranque); al coger/soltar ≤ 0,20° / 0,16 mm / 0,16°.
- Z se mueve el 92 % de la pasada; J1 no pasa del 7 % de su velocidad máxima.
- movel, recta de 363 mm: desviación máxima 2,86 mm (movel) frente a 59,7 mm (movej); ~14 s frente a ~1,4 s por tramo.
- Tests automáticos: 54 de firmware y 314 de PC (13/12); volver a contarlos si se citan.

## Reglas de trabajo
- Prohibido: tocar firmware/, pc/, scripts/, el puerto serie o la placa; modificar archivos existentes fuera de
  `docs/presentacion/v2/` y de la carpeta de salida propia. La presentación de noviembre no se modifica (hay copia en
  `_obsoletos/docs/2026-12-14_presentacion_noviembre/`).
- En heredocs de Git Bash `\\` se convierte en `\`: escribir archivos con la herramienta Write.
- Python: `<proyecto>/pc\.venv\Scripts\python.exe -X utf8`; no instalar
  nada en ese venv.
- No inventar: cada número lleva su fuente (archivo). Si falta un dato, se dice.
