# Guía del integrador — presentación v2

Todo vive en `docs/presentacion/v2/`. El integrador solo escribe en `slides/`, `stations.js` y `assets/`; el motor
(`motor/`) no hace falta tocarlo. Las diapositivas de muestra (`*sample*`, con «PLACEHOLDER») se borran o se
sustituyen: son solo plantillas que funcionan. Al borrar una, borra también su entrada en `stations.js`
(`sample_text3d`, `sample_task`, `sample_gripper`): una estación sin diapositiva da un aviso y `verificar.py` falla.

```
v2/
  construir.py          monta presentacion.html (un solo archivo, sin red)
  verificar.py          lo abre en Chrome, comprueba consola, 3D, desbordes y navegación, y saca capturas
  exportar_modelo.py    regenera assets/robot_parts.json desde el CAD (ya está hecho; no hace falta repetirlo)
  stations.js           cámara / pose / resaltados 3D por diapositiva
  slides/               un fragmento HTML por diapositiva
  assets/               imágenes (assets/graficas/*.png, etc.) y el modelo 3D
  motor/                plantilla.html, motor.css, motor.js, vendor/ (three.js r128, Motion 11.11.13, fuentes)
```

## 1. Construir y verificar (órdenes exactas, desde la raíz del proyecto)

```
pc\.venv\Scripts\python.exe -X utf8 -B docs\presentacion\v2\construir.py
```

Escribe `docs\presentacion\v2\presentacion.html`, lista las diapositivas con su número y avisa de lo que falta
(PLACEHOLDER, notas, títulos largos). Si hay un error no construye y dice el archivo y el motivo. `--strict` falla
también con avisos (úsalo para la entrega final).

Verificación en navegador real (Chrome instalado, sin ventana). Necesita Playwright en un entorno propio, **no** en
`pc\.venv`. Ya existe uno en el scratchpad:

```
<carpeta temporal> -X utf8 docs\presentacion\v2\verificar.py --out <carpeta temporal>
```

Si ese entorno ya no existe, se rehace así (PowerShell):

```
pc\.venv\Scripts\python.exe -m venv $env:TEMP\deck_venv
& $env:TEMP\deck_venv\Scripts\python.exe -m pip install playwright
& $env:TEMP\deck_venv\Scripts\python.exe -X utf8 docs\presentacion\v2\verificar.py --out $env:TEMP\deck_capturas
```

`verificar.py` tarda 1–3 minutos y termina con «TODO CORRECTO» o con la lista de fallos (código de salida 1). Comprueba
a 1920×1080 y a 1366×768, con la red bloqueada: consola sin errores ni avisos, modelo 3D cargado y dibujado, cada
diapositiva sin texto fuera de pantalla, cortado o tapado por el cajetín, imágenes cargadas, posturas dentro del
recorrido medido, y la navegación completa (flechas, E, B, **todas** las entradas del índice de anexos y su vuelta,
la «b», teclear el número, y **todos** los botones «detalle → anexo» con su vuelta). Capturas:
`<out>\1366x768\NN_g_clave.png`, `<out>\1920x1080\…` y `<out>\nav_*.png`. **Mira las capturas** (herramienta Read): el
verificador no ve si el 3D pasa por detrás del texto o si un rótulo tapa la pieza.

Opciones: `--solo clave` (una diapositiva), `--html otro.html`. Para ver una animación parada en un instante, abre
`presentacion.html?freeze=12.5#clave`.

## 2. Añadir una diapositiva

Un archivo en `slides/` con **un** `<section class="st …" data-title="…">`. El nombre lo decide todo:

| Nombre | Qué es | Numeración en pantalla |
|---|---|---|
| `m03_mech.html` | charla principal, tercera | `03 / 05` |
| `x01_twin.html` | bloque de extras (sigue a la charla con →) | `E1 / E2` |
| `a00_index.html` | índice de anexos (ya está; no tocar) | `A · INDEX` |
| `a07_params.html` | anexo | `A7 / A18` (se numeran solos, por orden de archivo) |
| `a07b_params_b.html` | segunda diapositiva del anexo a07 | `A7b / A18` |

- La **clave** (`mech`, `params`…) es lo que va detrás de `_`: minúsculas, cifras y `_`, única. Es el nombre de la
  estación en `stations.js`, el ancla (`presentacion.html#mech`) y el destino de los botones (`data-go="params"`).
- Reordenar = renombrar los números. No escribas `data-i`, `data-k`, `hidden` ni `<script>`.
- Atributos de `<section>`: `data-title` (obligatorio, ≤ 34 caracteres: cajetín e índice), `data-view` (texto de
  «View» del cajetín), y en anexos `data-family` (familia del índice; los siguientes la heredan) y `data-desc` (una
  línea bajo el título en el índice, ≤ 60 caracteres).
- Notas del orador (español): `<aside class="notes">…</aside>` dentro del `<section>`. Se ven con N.
- Texto en inglés. Cada número, con su fuente en un comentario HTML al lado. Nada de `{{TOKENS}}`.
- Añade `class="rv"` a cada bloque que deba entrar con la animación escalonada.

### Plantilla A · texto + 3D (`class="st"`, columna de 40 u a la izquierda, robot a la derecha)

```html
<section class="st" data-title="Mechanics" data-view="Elevation">
  <div class="eyebrow rv"><b>02</b> · Mechanics</div>
  <h2 class="h rv">Headline, two lines at most</h2>
  <div class="facts">
    <div class="fact rv" data-ph="0"><span class="k">J1</span><p><b>Claim.</b> One supporting sentence.</p></div>
    <div class="fact rv" data-ph="1"><span class="k">J2</span><p><b>Claim.</b> One supporting sentence.</p></div>
    <div class="fact rv" data-ph="2"><span class="k">J3</span><p><b>Claim.</b> One supporting sentence.</p></div>
  </div>
  <!-- fuente: informe/report_v2/sections/….tex -->
  <p class="small rv">Footnote · source</p>
  <a class="more rv" data-go="transmissions"></a>
  <aside class="notes">Notas en español.</aside>
</section>
```

Variantes: `class="st wide"` (55 u: tablas, mosaicos; el robot queda en fantasma detrás), `class="st narrow"` (26 u:
deja casi toda la pantalla al 3D), `class="st backed"` (hoja opaca tras el texto: úsala en primeros planos, donde
pasan piezas por detrás). Muestras: `m02_sample_text3d`, `m04_sample_task`, `x01_sample_extra`, `a02_sample_gripper`.

### Plantilla B · figura a pantalla casi completa (`class="st full"`: sin 3D, cajetín compacto)

```html
<section class="st full" data-title="Stacking run">
  <div class="eyebrow rv"><b>Extras</b> · Results</div>
  <h2 class="h rv">One-line headline (≤ 60 characters)</h2>
  <figure class="fig rv">
    <img src="assets/graficas/apilado_ejes.png" alt="Description">
    <figcaption>
      <b>Caption: what to look at.</b>
      <span class="src">Source: datos/raw/…/apilar_2206.log · MEASURED</span>
    </figcaption>
  </figure>
  <aside class="notes">Notas.</aside>
</section>
```

- `class="fig photo"` para fotos (fondo oscuro, sin margen); `fig cover` recorta para llenar el marco.
- Figura + columna de texto: envuelve en `<div class="side"> <figure class="fig">…</figure> <div class="txt">…</div> </div>`
  (muestra: `a01_sample_cad`).
- Dos figuras: `<div class="figrow"> <figure class="fig">…</figure> <figure class="fig">…</figure> </div>` y después
  `<div class="foot"><span class="src">Sources: …</span></div>`.
- Las imágenes van en `assets/` y se citan como `src="assets/…"`. `construir.py` las reduce a ≤ 1600 px, les quita
  EXIF/GPS y las incrusta. Una gráfica 16:9 llena el marco sin bandas. Rotula siempre el origen: `MEASURED`,
  `<span class="tag sim">Simulation</span>`, `<span class="tag cad">CAD render</span>`, `<span class="tag real">Real</span>`.

### Plantilla C · anexo

Cualquiera de las dos anteriores, con nombre `aNN_clave.html` y:

```html
<section class="st full" data-title="Homing repeatability" data-family="Calibration and homing"
         data-desc="Ten consecutive homings per axis">
```

No hay que tocar el índice: `construir.py` añade la entrada (número, título, descripción, familia y la «b» si existe
`aNNb_…`). Las familias salen en el orden de los archivos: deja juntos los anexos de una misma familia. El índice usa
3 columnas (`class="anx-list"`); con 18 anexos en 5 familias sobra un tercio de la altura a 1366×768. Para cambiarlas,
en `a00_index.html`: `class="anx-list c2"` o `c4`.

## 3. Navegación (lo que ve el orador)

| Tecla / clic | Efecto |
|---|---|
| → / espacio / clic en el fondo · ← | siguiente / anterior. La charla (principal + extras) y los anexos son dos secuencias: las flechas no pasan de una a otra |
| B | de la charla al índice de anexos; desde los anexos, vuelve a la diapositiva de la charla de la que se salió |
| I, A o ↑ (en un anexo) · botón «◂ ANNEX INDEX» del cajetín | vuelve al índice de anexos |
| botón «↩ TALK» del cajetín | igual que B desde los anexos |
| en el índice: clic en un título, clic en «b», o teclear el número (dos cifras seguidas para A10+) | abre ese anexo; los visitados quedan con el número en gris |
| E | salta al primer extra y vuelve |
| N · F · Inicio / Fin | notas · pantalla completa · principio / final de la secuencia |
| cuadraditos del cajetín | salto directo (fila 1 charla, fila 2 extras, filas siguientes anexos) |

**Botón «detalle → anexo»** en cualquier diapositiva:

```html
<a class="more rv" data-go="params"></a>                          <!-- vacío: se escribe «Detail · annex A7» -->
<a class="more rv" data-go="params">Stored parameters · @A</a>    <!-- @A se sustituye por el número: «A7» -->
<div class="mores rv"><a class="more" data-go="bom"></a><a class="more" data-go="iterations"></a></div>
… see <a class="go" data-go="params">annex @A</a> …               <!-- enlace dentro de una frase -->
```

El número lo pone `construir.py`, así que no se rompe al reordenar anexos; si la clave no existe, falla la construcción.
Desde el anexo, B o «TALK» devuelven a la diapositiva de origen. `data-go="@index"` y `data-go="@back"` también valen.
En una `st full`, el botón va dentro del `<figcaption>`.

## 4. Cámara y pose del 3D (`stations.js`)

Una entrada por clave; todo es opcional. Sin entrada, la diapositiva usa la estación por defecto: `st` → robot en
isométrica con vaivén; `st wide` → robot en fantasma a la derecha; `st full` → sin 3D.

```js
mech: { az: 82, el: 10,                                   // cámara: acimut y elevación (104/20 iso · el 80 planta · el 8 alzado)
  box: [[-430, -270, -68], [190, 150, 470]],              // mm que deben caber (por defecto, el robot entero)
  zoom: 0.84, a: 0.55, up: 0.08, orbit: 10,               // a: fracción del ancho para el 3D · up: sube la escena · orbit: vaivén °
  q0: [175, 100, 40],                                     // pose fija [J1 °, Z mm, J3 °]
  poses: [[0, [175, 100, 40]], [4, [190, 100, 40]], [8, [175, 100, 40]]],   // o pose animada en bucle (t en s)
  hl: ["Accionador_J1", "FinalJ1"],                       // piezas en naranja (prefijos de nombre)
  hide: ["Codo_superior", "Cobertura_Codo"],              // piezas ocultas
  ghost: 0.86, jaw: 12.5, fly: ["Accionador_J1"],         // fantasma 0…1 · mordazas mm · piezas que caen al entrar
  show: { task: 1, cubes: "start" },                      // pedestales A4, B5, C6, F3 y cubos ("start" | "stacked" | ["pile","held","pick"])
  callouts: [{ part: "Tornillo_sin_fin#1", t: "J2 · prismatic Z", s: "TR8 lead screw", dx: -12, dy: -6, hot: 1, ph: 1 }],
  phases: [{ t: 4, hl: ["PlatoSuperior"] }, { t: 4, hl: ["Tornillo", "Columna"] }] },   // resalta por turnos; enciende data-ph="n"
```

- Nombres de pieza: `assets/robot_parts_nombres.txt` (nombre, grupo, vértices). `hl`, `hide` y `fly` van por prefijo;
  `callouts.part` es el nombre exacto. Un nombre (o prefijo) que no coincide con ninguna pieza sale como aviso de
  consola y `verificar.py` falla.
- Encuadres útiles (`box`): base `[[-150,-170,-60],[200,170,70]]` con `az 44, el 46`; pinza
  `[[-405,-115,135],[-285,15,262]]` con `q0: QC` (pose del CAD); codo `[[-250,-30,228],[-60,110,330]]` con `q0: QC`.
  Los `box` de detalle solo valen para la pose en la que se pensaron.
- Recorrido medido (HECHOS.md): J1 150,6…200,7° · Z 12…246,6 mm · J3 −110,4…+76,9°. Fuera de eso: aviso y fallo.
  `HERO = [172, 140, 48]`, `QC = [163.8, 187.0, 51.0]`.
- El cajetín tapa la esquina inferior derecha: si lo importante cae ahí, usa `up`, `a` menor o cambia `az`.
- `taskDemo({ readout: "id" })` devuelve una estación con el ciclo de apilado animado (muestra `sample_task`):
  `clave: Object.assign(taskDemo({ readout: "roTask" }), { az: 222, el: 36, … })` y en el fragmento
  `<p class="readout rv" id="roTask">Start</p>`. Es una **animación de CAD** con las posturas nominales de
  `docs/mapa_mesa/casillas.csv` (A4, B5, C6 → F3), Z nominal (20 mm al coger, 100 mm de paso) y tiempo comprimido
  (~33 s por ciclo): rotúlala `<span class="tag cad">CAD animation</span>`, nunca como medida.
- Casos especiales: `enter()`, `tick(t)` (devuelve `[J1, Z, J3]`) y `leave()` admiten JavaScript propio; hay
  `setJaw(mm)`, `setCubes([...], q)`, `keyed(poses, t, bucle)`, `fmt(n, dec)`, `SELK(clave, selector)`.

## 5. Componentes y clases

| Clase | Uso |
|---|---|
| `eyebrow` (+ `<b>` naranja) | antetítulo en mayúsculas mono |
| `h` · `xl` (+ `<span>` contorneado) | titular · rótulo gigante de portada |
| `lead` · `small` · `meta` · `src` · `eq` | entradilla · nota mono · autores · fuente · ecuación mono |
| `facts` > `fact` (+ `span.k` letra o `span.num` cifra, `data-ph`) | lista de afirmaciones con clave naranja |
| `list` > `li` | lista con cuadrado naranja |
| `kpis` > `div` > `b` (+ `small` unidad) | fila de cifras grandes (3–5) |
| `tbl` (`th`, `td.n` número, `td.v` nota, `tr.best`) | tabla de datos |
| `req` (+ `fix`) con `span.stamp` / `stamp pend` | tabla de requisitos con sello |
| `tiles` > `tile` (`h3`, `p`) | mosaico 3 × n |
| `bom` (`div.q` cantidad + `div` con `b` y `span`) | lista de materiales |
| `chips` > `span` · `flow` (`span`, `i` flecha) | etiquetas · cadena de pasos |
| `stack` > `layer`, `hal` · `ticks` > `tick` | capas de software · fases del ciclo |
| `tl` > `tl-item done/next/pend` (`tl-dot`) | línea de tiempo |
| `teach` · `code` (`span.on`) | pasos numerados · bloque de código |
| `panelbox` · `diag` · `shot` | caja blanca para SVG · diagrama · captura en una `row` |
| `row` · `cols` | fila flexible · dos columnas |
| `tag` + `sim` / `real` / `cad` / `ph` | sello de origen |
| `readout` (+ `em`) | lectura viva (la escribe la estación) |
| `more` · `mores` · `go` | botón de detalle · fila de botones · enlace en línea |
| `fig` (+ `photo` / `cover`), `figrow`, `side` + `txt`, `foot` | figuras en `st full` |
| `data-count="12.5" data-dec="1"` | la cifra cuenta desde 0 al entrar. Sustituye todo el contenido del elemento: con unidad, ponlo en un `span` propio, `<b><span data-count="162.47" data-dec="2"></span><small>EUR</small></b>` |

Unidad `u` = 1 % del ancho (o 1,78 % del alto): todo escala igual en 16:9. Colores: `var(--ink)`, `--ink-2`,
`--orange`, `--orange-ink`, `--cobalt`, `--sheet`, `--rule`.

## 6. Límites de texto (comprobados a 1366×768 y 1920×1080; mismos a ambos tamaños porque todo escala)

Altura útil ≈ 51 u. Las composiciones de `st`, `st wide`, `st narrow`, `st full` (una figura, dos figuras) y el índice de 18
anexos están **verificadas sin desborde** con un mazo de prueba; lo marcado «(estimado)» no se ha probado:

| Tipo | Cabe como máximo |
|---|---|
| `st` (40 u) | titular ≤ 45 caracteres (3 líneas) + entradilla ≤ 110 (2 líneas) + 3 `fact` de ≤ 120 caracteres + `kpis` + `small` de 2 líneas + fila de botones. Con 4 `fact`, quita la entradilla o los `kpis` |
| `st wide` (55 u) | titular ≤ 50 (2 líneas) + tabla `req fix` de 6 filas + `chips` + una frase de 120 + botón; o titular + 6 `tile` (2 líneas de texto cada uno) + nota + botón; o tabla `tbl` de unas 10 filas sola (estimado) |
| `st narrow` (26 u) | titular ≤ 30 (3 líneas) + 4 `li` de ≤ 70 + `readout` + botón |
| `st full` | titular en **una** línea: ≤ 60 caracteres (a partir de ~70 se corta con «…» y el verificador falla); pie de 1–2 líneas (≤ 150) + fuente de 1 línea (≤ 110) + un botón. En `side`: unos 5 `li` de 2 líneas (estimado) |
| `fact` / `li` | ≤ 120 caracteres (2 líneas) |
| `tile` | `h3` ≤ 22 · `p` ≤ 75 (2 líneas) |
| `kpis` | 3 cifras de ≤ 6 caracteres más unidad · leyenda ≤ 28 (con 4–5 cifras, más cortas: estimado) |
| `callouts` | `t` ≤ 22 · `s` ≤ 40 (una línea cada uno) |
| `data-title` | ≤ 34 · `data-desc` ≤ 60 |
| índice | 18 anexos en 5 familias con descripción ocupan 2/3 de la altura; si algún día no cabe, el verificador lo dice |

No hace falta contar: `verificar.py` dice «libre abajo N px» por diapositiva y falla si algo se sale, se corta o lo
tapa el cajetín. En `st`, `st wide` y `st narrow` deja ≥ 40 px libres a 1366×768 (las `st full` dan siempre 16–26 px: es su margen).

## 7. Modelo 3D: qué muestra

`assets/robot_parts.json` (2,7 MB, 204 piezas del robot + 4 pedestales) se exportó el 14/12 con `exportar_modelo.py`
desde `cad/Ensamblaje_Final/SCARA_ensamblaje_final.stp` (09/11) con dos piezas sustituidas:

- **`Accionador_J1` → v3** (`cad/Accionador_J1/v3/Imprimir/Accionador_J1_v3.stp`). Comprobado en captura.
- **`Carcasa_v2#1` → v2.3** (`cad/Pinza/Rediseno_v2_3/…`), colocada con el ajuste rígido de la v2.1 (residuo
  0,0001 mm). Por fuera es igual que la v2.1: el cambio (cámara única del piñón) solo se ve por debajo sin tapa; para
  enseñarlo usa los renders `docs/imagenes_2026-12-13/cad/02b_*` y `05_gripper_housing_v23_sections_EN.png`.

Lo demás es el ensamblaje del 09/11. A tener en cuenta:

- `Tapa_pinza_v2#1` es la tapa v2 del ensamblaje; existe `cad/Pinza/Rediseno_v2_4` (tapa) y no se ha sustituido: no
  pongas la tapa de la pinza en primer plano ni la rotules con versión sin comprobarlo en el informe.
- Las poleas no tienen dientes modelados; no hay cables, electrónica ni calzos. La mesa está 5 mm por debajo de la
  base (realce de los calzos), por eso la base «flota» 5 mm.
- En el modelo las mordazas se mueven en paralelo con `jaw`; el piñón y el brazo del servo no giran.
- Pedestales y cubos: posiciones nominales de las casillas; alturas de apoyo 47,4 mm (del CAD del utillaje).
- Límites de las animaciones: las del motor de noviembre (esquema eléctrico, máquina de estados, curvas PID,
  despiece animado, zona de trabajo) **se han quitado** porque dependían de datos desfasados. Esos contenidos van
  ahora como figuras (`st full`).

Regenerar (solo si cambia el CAD; tarda ~1 min, solo lee de `cad/`, `pc/config` y `docs/mapa_mesa`):
`pc\.venv\Scripts\python.exe -X utf8 -B docs\presentacion\v2\exportar_modelo.py`

## 8. Limitaciones del motor

- Pensado para 16:9. En 4:3 o ventanas raras escala por el lado menor y puede sobrar o solaparse el cajetín.
- Necesita WebGL (Chrome o Edge). Sin WebGL funciona todo menos el 3D. Probado en Chrome de escritorio; no en móvil.
- Cada aparición de una imagen se incrusta entera (una imagen usada en dos diapositivas pesa dos veces). Con ~25
  gráficas de 200 kB el HTML ronda los 10–13 MB (el mazo de prueba, con 31 diapositivas, pesó 13,2 MB).
- Fuentes incrustadas: Archivo y Martian Mono, solo latín. Griegas y flechas (θ, →, ≤) salen con la fuente del
  sistema; se ven bien, con otro trazo.
- Los rótulos 3D (`callouts`) no evitan solaparse entre sí ni con el texto: se ajustan a mano con `dx`, `dy`.
- La estación `phases`/`poses` empieza cuando termina el movimiento de entrada (~1,3 s). Con «reducir movimiento»
  activado en el sistema (o `?freeze=`) no hay animaciones: es el modo que usa el verificador para las capturas.
- `stations.js` es JavaScript que se inserta tal cual: un error de sintaxis deja la página sin diapositivas y
  `verificar.py` falla con «el motor no ha arrancado» y el mensaje del navegador (probado).
- Las teclas A, B, E, I, N, F y las cifras están reservadas.

## 9. Cambios del montaje (14/12) que corrigen lo anterior

- La convención vigente de anexos está en `slides/_CLAVES.md` y manda sobre esta guía: el número del anexo es el del
  archivo (`a13_…` es A13), las vistas van con letra `b`–`z`, las familias y su orden se declaran en
  `a00_index.html` (`data-families`), `data-annex` es el título del anexo en el índice y `data-title` el de la vista,
  y los enlaces admiten el alias `data-go="a13"` / `"a13d"`.
- El índice lista cada anexo con sus vistas pulsables; con más de 16 diapositivas de anexo, el minimapa del cajetín
  solo conserva el cuadrado del índice.
- `construir.py --lax` convierte en aviso un enlace a un anexo que aún no existe (solo para trabajar; la entrega va con `--strict`).
- Las diapositivas de muestra ya no existen; la charla son `m01`…`m08` (las dos de extras van como `m06` y `m07`
  para que las flechas las recorran seguidas; no hay grupo `x`). Para quitar la diapositiva opcional de la demo basta
  borrar `slides/m08_demo.html` y reconstruir.
- Componentes nuevos en `motor/motor.css`: `tr[data-ph]` (fila de tabla encendida por las fases de la estación),
  `thumbrow` + `thumb`, `list two`, `list tight`, `side even`, `mini`, esquemas SVG con `class="dia"`, y las clases
  `t2` / `x2-*` de los anexos A11–A20.
