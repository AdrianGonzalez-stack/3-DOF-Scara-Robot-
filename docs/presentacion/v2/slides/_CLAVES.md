# Convención de claves y archivos de los anexos (la fija el dueño del motor, 14/12)

`construir.py` ya soporta todo lo de aquí. Manda sobre `GUIA_INTEGRADOR.md` donde difieran (números fijos, familias,
vistas b–f, alias `a13`).

## Nombre de archivo

```
slides/aNN_<clave>.html      vista «a» del anexo NN (dos cifras: a01 … a20)
slides/aNNb_<clave>.html     vista «b»; igual c, d, e, f (cualquier letra b–z)
```

- **El número del anexo es el del archivo**: `a13_…` es siempre A13 aunque falten otros. Ya no se numeran por orden.
- `<clave>`: minúsculas, cifras y `_`, empieza por letra, **única en toda la presentación**. Recomendado:
  `a13_stack_time.html`, `a13b_stack_z.html`, `a13c_stack_path.html`… La clave es el ancla (`#stack_time`) y el
  nombre de la estación en `stations.js` (solo si la diapositiva lleva 3D).
- No escribas `data-k`, `data-i`, `data-g`, `data-label` ni `hidden`: los pone `construir.py`.
- `a00_index.html` es mío: no se toca. El índice se rellena solo.

## Enlaces (`data-go`)

Para apuntar a un anexo **no hace falta saber su clave**: vale el id en minúsculas.

```html
<a class="more" data-go="a13"></a>      → botón «Detail · annex A13» (vista a)
<a class="more" data-go="a13d"></a>     → «Detail · annex A13d»
<a class="more" data-go="a6c">Protections · @A</a>   → @A se sustituye por «A6c»
<a class="go" data-go="a7">annex @A</a>               → enlace dentro de una frase
```

También vale la clave real (`data-go="stack_time"`). Si el destino no existe, la construcción falla y lo dice: mientras
el otro agente no haya creado su archivo, tu enlace a él dará error; es normal hasta que estén todos.

## Atributos del `<section>` de un anexo

```html
<!-- vista a (archivo a13_…) -->
<section class="st full" data-family="The stacking task"
         data-annex="Stacking time, phase by phase"
         data-title="Time by phase">

<!-- vistas b…f (archivo a13b_…): solo data-title; la familia se hereda -->
<section class="st full" data-title="Z sets the pace">
```

| Atributo | Dónde | Qué es |
|---|---|---|
| `data-family` | vista a (obligatorio) | una de las 6 familias, **texto exacto** de la lista de abajo |
| `data-annex` | vista a | título completo del anexo para el índice (el del guion; puede ser largo) |
| `data-title` | todas | nombre de la VISTA (columna «Views» del guion): sale en el cajetín y, si el anexo tiene varias vistas, como subentrada pulsable del índice. ≤ 60 caracteres. En anexos de una sola vista, pon el título del anexo (o uno corto) |
| `data-desc` | vista a, opcional | una línea bajo el título en el índice; solo se muestra en anexos de una sola vista |
| `data-order` | vista a, opcional | posición dentro de la familia si no es el orden numérico (p. ej. A18 `data-order="1"`, A19 `"2"`; por defecto vale NN) |

## Familias (texto exacto y orden del índice)

1. `Design and cost` — A1, A2, A3, A4
2. `Electronics and firmware` — A5, A6
3. `Calibration and homing` — A7, A8
4. `Control` — A9, A10, A11, A12, A17
5. `The stacking task` — A13, A14, A20
6. `Extras and project record` — A18 (`data-order="1"`), A19 (`data-order="2"`), A15, A16

Una familia mal escrita da aviso y `--strict` falla.

## Navegación que resulta

- Índice: cada anexo, su título; debajo, sus vistas «a Time by phase / b Z sets the pace / …», todas pulsables.
- Dentro de los anexos, → y ← recorren las vistas en orden de archivo (a13, a13b, a13c, …, a14, …).
- I, A, ↑ o el botón «ANNEX INDEX» vuelven al índice; B o «TALK», a la charla.

## `stations.js`

Solo si la vista lleva 3D (`class="st"`, `st wide`, `st backed`…). Las `st full` no necesitan entrada. Añade la tuya
con Edit, una entrada por clave, sin reescribir el archivo. Al borrar una muestra, borra su estación.

## Etiquetas de procedencia en los pies

`MEASURED`, `SIMULATOR`, `SIMULATION`, `CAD`, `COMPUTED`, `DIAGRAM`, en el `<span class="src">` o con
`<span class="tag real|sim|cad">…</span>`.

## Comprobar una sola diapositiva

```
pc\.venv\Scripts\python.exe -X utf8 -B docs\presentacion\v2\construir.py --out <scratchpad>\prueba.html
<venv de playwright>\python.exe -X utf8 docs\presentacion\v2\verificar.py --html <scratchpad>\prueba.html --out <scratchpad>\cap --solo <clave>
```

Usa `--out` a tu scratchpad para no pisar `v2\presentacion.html` mientras trabajamos tres a la vez.

## Enlaces a anexos que aún no existen: `--lax`

`construir.py --lax --out <scratchpad>\prueba.html` convierte en aviso (no error) un `data-go="a13"` cuyo archivo todavía
no ha escrito el otro agente; el botón lleva de momento al índice. La construcción final se hace sin `--lax` y con `--strict`.
