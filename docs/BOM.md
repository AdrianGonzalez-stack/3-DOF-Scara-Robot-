# BOM (lista de materiales) y presupuesto

El enunciado exige el BOM completo, con **proveedor, precio y enlace** de cada componente, y un total de **150–180 €**
como máximo (*Hardware Design & BOM*, pp. 8–9; *Robot Control Architectures*, p. 11).

## Archivos

| Archivo | Qué es |
|---|---|
| `docs/BOM.csv` | **Tabla editable** (separador `;`; se abre en Excel). Columnas: `componente; cantidad; precio_unitario_eur; total_eur; proveedor; enlace; estado; dentro_presupuesto; ref; grupo; origen_cantidad; nota` |
| `pc/analysis/bom_total.py` | Calcula el total y lo compara con 180 € → `informe/tablas/bom_total.csv` (lo leen el informe y la presentación) y `docs/BOM_PRECIOS_PENDIENTES.md` |
| `docs/BOM_PRECIOS_PENDIENTES.md` | **Lo que falta**: precios por dar y posible material del laboratorio a 0 € |

**Estado (08/11/2026):**
- 42 filas, **ningún precio**: en la carpeta no hay importes ni enlaces de compra y no se ha inventado ninguno
  (`PENDING:price`).
- El estado de cada componente (comprado, por comprar, aportado por el laboratorio) solo se conoce donde la carpeta
  lo dice: en el robot, que falta tornillería (`PENDIENTES_HW.md` §3) y que la seta es opcional. El resto es
  `PENDING:status`.

## De dónde salen las cantidades

- **Mecánica comercial y tornillería:** del ensamblaje final (`cad/Ensamblaje_Final/catalogo.json`). La tornillería la
  coloca `pc/cad_tools/design/tornilleria.py` sobre los agujeros reales; son cantidades de diseño y hay que contarlas en
  el montaje.
- **Rodamientos 22 × 8 (608): 5.** El STEP original tiene 3 (husillo y eje de J3) y el tensor v2 de J3 añade 2 (D20).
  La versión anterior de este archivo decía 3 porque era de antes del tensor.
- **Electrónica:** `docs/PINOUT.md` y las sesiones con el robot.
- **Escuadras de los motores:** vienen con el JGB37-520 (en el CAD son `SoporteMotor`, chapa de unos 1,4 mm).
  Confirmarlo.
- **Piezas impresas:** 27 (`catalogo.json`); una sola fila de filamento. Masas conocidas: pinza v2.1 ≈ 100 g, tapa
  119,5 g (60,2 + 59,3) y accionador 11,3 g (PETG, laminado). El resto, PENDING:slicer.

## Cómo cerrarlo

1. En `docs/BOM.csv`, rellena `precio_unitario_eur` (número), `proveedor`, `enlace` y `estado` (comprado / por comprar /
   aportado por el laboratorio).
2. Lo que ponga el laboratorio: `dentro_presupuesto` = `no` y precio 0. **Avisa al profesor** de lo que cuentas como gratis.
3. Ejecuta `python -m analysis.bom_total --write` (desde `pc/`), que rellena `total_eur` y calcula el total frente a 180 €.
4. `.\scripts\build_results.ps1`: el informe y la presentación toman el total de `informe/tablas/bom_total.csv`.
5. Si se pasa de 180 €, los candidatos a recortar son la seta (se sustituye por cortar la fuente a mano) y la
   tornillería en lote.
