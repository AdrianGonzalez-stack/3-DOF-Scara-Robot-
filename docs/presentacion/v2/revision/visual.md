# Revisión visual final (14/12)

Revisadas una por una las 60 capturas a 1366x768 y las 8 de la charla a 1920x1080. Construcción `--strict` limpia;
`verificar.py` termina en «TODO CORRECTO» (1920x1080 y 1366x768, consola limpia, sin desbordes, navegación completa).
Solo forma y maquetación: ningún número ni afirmación cambiado. Archivos tocados: `motor/motor.css`,
`motor/plantilla.html`, fragmentos `m03, m05, m07, m08, a01, a01b, a03, a04, a05b, a07, a07b, a08b, a08c, a09b, a10,
a11, a13, a13e, a14b, a15, a15b, a16, a17, a19c`.

| Diapositiva | Problema | Arreglo |
|---|---|---|
| Todas | La ayuda superior anunciaba «E extras», tecla que ya no hace nada | Quitado de `plantilla.html` |
| m05 | «text, USB» tocaba los bordes de las dos zonas; «ok / err · events · telemetry» y el rótulo «ESP32 · control task, 200 Hz» y el texto «encoder → PID + FF → protections» tocaban el borde de su caja | «text, USB» en dos líneas dentro del hueco, y esos textos del esquema a 11-11,5 px |
| Charla (HUD) | Título del cajetín cortado con «…» a 22 caracteres («Control loop · PID +…», «Extras · teach penda…») | `max-width` del título a 30 ch (caben casi todos; los más largos de los anexos siguen recortados, sin tapar nada) |
| m03, m05, m07, m08 | Columna de texto de la derecha pequeña, con un hueco enorme debajo | Zoom 1,25-1,35 en esa columna (tabla, viñetas, registro y botones) |
| Anexos con figura (A1c, A2b, A3b/c, A5, A8, A9, A11b, A12, A12b/c, A13b-d, A13f, A14, A14c/d, A19, A19b, A20, A20b) | Texto lateral pequeño con hueco debajo | Zoom 1,18 en la columna de texto (`.st[data-g="a"]`) |
| A1, A1b, A3, A5b, A7, A7b, A8b, A8c, A9b, A10, A11, A13, A13e, A14b, A15, A15b, A16, A17, A19c, A4 | Diapositivas de solo tabla con la mitad inferior vacía y tabla pequeña | Clase `zf` (zoom 1,1-1,45 según la anchura de cada tabla); probado y rebajado donde envolvía celdas (A4 1,15; A9b 1,15; A14b 1,1; A7 1,35) |
| A2 | Con zoom la ecuación se partía («11 / 880») y las celdas envolvían | Dejada como estaba (sin zoom) |
| A8b, A12b, A13, A19c… | Código en línea (`home all`) más grande que el texto vecino | `code { font-size: .88em }` |
| A10 y otras tablas no `t2` | Cabeceras numéricas («OVERSHOOT», «RUNS») más grandes que las de texto | `.tbl:not(.t2) th.n` al mismo tamaño |
| A20, A20b, A19, A19b | Etiqueta roja/azul con dos líneas apretadas (interlineado 1,15) | Interlineado 1,3 y algo más de relleno (`.x2-flag`, `.tag`) |
| A15b | «(119 / s)» partido en dos líneas | Espacio duro en «119 s» |

## Sin arreglar (viene dentro de imágenes o es de diseño)

- Letras pequeñas dentro de las figuras PNG: diagrama de cableado (m03, A5), curva J3 de m04, capturas de la consola
  (m06, m07, A19, A19b), esquema cinemático A14 y ejes de las gráficas. Habría que regenerar las imágenes (fuera de `v2\`).
- Las figuras PNG llevan márgenes blancos propios, por eso quedan huecos dentro de la caja en m03, m04, m06, m07 y m08.
- A14b: la tabla tiene celdas sin salto de línea; no admite más zoom y queda hueco debajo.
- A4 y A3: queda algo de hueco inferior porque más zoom envolvía celdas.
- Los títulos de anexos muy largos siguen recortados con «…» en el cajetín (el título completo está en la diapositiva).
- El inglés revisado no tiene erratas visibles; «nombre=…, pulsado=…» en A6c y los nombres «cogida1/pila/reposo» son
  literales del robot.
