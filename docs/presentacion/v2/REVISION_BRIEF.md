# Encargo común de revisión de la presentación (14/12/2026)

Proyecto: `<proyecto>/`. Presentación en `docs\presentacion\v2\`
(fragmentos en `slides\*.html`; motor en `motor\`; guía en `GUIA_INTEGRADOR.md` y `slides\_CLAVES.md`).
Lee primero `docs\presentacion\v2\HECHOS.md` (hechos y correcciones ya conocidas).

## Qué comprobar en cada diapositiva de tu tramo
Texto en pantalla, tablas, pies y notas del orador (`<aside class="notes">` o lo que use el fragmento):
1. Cada número y cada afirmación contra su FUENTE PRIMARIA:
   - informe: `informe\report_v2\sections\*.tex`, `annexes\*.tex`, `fig\figure_data.json`;
   - datos: `docs\imagenes_2026-12-13\graficas\numeros_*.json`, `apilado_tiempos.md`, registros en `datos\raw\2026-12-13_pruebas\`;
   - documentos: `docs\CALIBRACION.md`, `docs\PINOUT.md`, `docs\BOM\` (anexo `annexes\a_*.tex` para el presupuesto);
   - código (SOLO LEER): `firmware\src`, `firmware\include`, `pc\` para lo que se afirme del firmware o de la consola
     (frecuencias, tareas, protecciones, órdenes, y los estados «robot / simulator / implemented only»).
2. Etiquetas MEASURED / SIMULATION / CAD / COMPUTED / DIAGRAM correctas; capturas de simulador rotuladas como tales.
3. Coherencia: el mismo dato con el mismo valor en la charla, en los anexos y en el informe.
4. Inglés correcto (punto decimal), unidades, fechas y horas.

## Qué hacer con lo que encuentres
- Error claro (la fuente primaria dice otra cosa, errata, unidad): CORRÍGELO en el fragmento con Edit. Manda la fuente.
- Si la fuente es ambigua o dos fuentes primarias discrepan: no cambies; anótalo.
- Error en el INFORME: no lo edites (lo revisa otro agente); anótalo.
- Mantén la longitud: no alargues textos (hay límites de espacio; ver la guía).

## Reglas
- Edita SOLO los fragmentos de tu tramo en `docs\presentacion\v2\slides\`. Nada fuera de ahí: ni motor, ni stations.js,
  ni firmware, pc, scripts, informe, puerto serie.
- En heredocs de Git Bash `\\` se vuelve `\`: usa Edit/Write.
- Al terminar, construye para comprobar que no has roto nada (desde la raíz:
  `pc\.venv\Scripts\python.exe -X utf8 -B docs\presentacion\v2\construir.py --out <tu scratchpad>\prueba.html`;
  NO escribas `v2\presentacion.html`). Si falla por un fragmento de otro revisor, espera y reintenta.
- Escribe tu informe en `docs\presentacion\v2\revision\<tramo>.md`: tabla (diapositiva, qué decía, qué dice la fuente con
  archivo y línea/clave, qué hiciste), lo no comprobado y lo que deba decidir el alumno.
- Devuelve un resumen breve: nº de hallazgos corregidos y pendientes, y los más importantes.
