# BOM: precios y estados que faltan

Generado por `pc/analysis/bom_total.py` a partir de `docs/BOM.csv`. **No se ha inventado ningún precio**:
en la carpeta no hay importes ni enlaces de compra. Rellena `precio_unitario_eur`, `proveedor`, `enlace` y `estado`
en `docs/BOM.csv` y vuelve a ejecutar `python -m analysis.bom_total --write`.

**Total conocido: 0.00 € de 180 €. Estado: PENDING:price**
(42 filas sin precio de 42).

## 1. Precios que tienes que darme

| Ref | Componente | Cantidad | Estado actual |
|---|---|---|---|
| E1 | ESP32 DevKitC (38 pines, ESP32-D0WD-V3, USB CP2102) | 1 | PENDING:status (montado y probado) |
| E2 | Driver TB6612FNG (doble puente H 1,2 A / 3,2 A pico) | 2 | PENDING:status (montado y probado) |
| E3 | Motorreductor JGB37-520 12 V con encoder Hall | 3 | PENDING:status (montados, J1 J2 J3 probados con t01) |
| E4 | Modulo final de carrera (tipo RAMPS 1.4) | 6 | PENDING:status (los 6 conectados el 01/12) |
| E5 | Servo SG90 | 1 | PENDING:status (probado el 01/12: no se mueve) |
| E6 | Fuente de alimentacion 12 V | 1 | PENDING:status (candidato: fuente del laboratorio) |
| E7 | Protoboard | 1 | PENDING:status (candidato: laboratorio) |
| E8 | Cables Dupont (M-M y M-H) | 1 lote | PENDING:status (candidato: laboratorio) |
| E9 | Cable USB de datos | 1 | PENDING:status (candidato: propio o laboratorio) |
| E10 | Seta / interruptor de emergencia en serie con los 12 V | 1 | por comprar (opcional: decision pendiente) |
| M1 | Rodamiento 608 (22 x 8 x 7) | 5 | PENDING:status |
| M2 | Rodamiento axial 104 x 80 | 2 | PENDING:status |
| M3 | Rodamiento axial 42 x 25 | 2 | PENDING:status |
| M4 | Varilla lisa D12 x 400 mm | 4 | PENDING:status |
| M5 | Barra 150 mm (eje de J3) | 1 | PENDING:status |
| M6 | Husillo TR8 x 400 con tuerca | 1 | PENDING:status |
| M7 | Acoplamiento motor-husillo | 1 | PENDING:status |
| M8 | Polea dentada GT2 motriz (J3) | 1 | PENDING:status |
| M9 | Polea dentada GT2 conducida (J3) | 1 | PENDING:status |
| M10 | Correa GT2 cerrada 6 mm x 300 mm | 1 | PENDING:status (montada) |
| T1 | Tornillo ISO 4762 M3 x 6 | 18 | PENDING:status |
| T2 | Tornillo ISO 4762 M3 x 8 | 2 | PENDING:status |
| T3 | Tornillo ISO 4762 M3 x 10 | 22 | PENDING:status (hay algunos: PENDIENTES_HW §3) |
| T4 | Tornillo ISO 4762 M3 x 12 | 2 | PENDING:status |
| T5 | Tornillo ISO 4762 M3 x 16 | 4 | PENDING:status |
| T6 | Tornillo ISO 4762 M3 x 30 | 1 | por comprar (PENDIENTES_HW §3) |
| T7 | Tornillo ISO 4762 M4 x 10 | 2 | PENDING:status (hay M4x10: PENDIENTES_HW §3) |
| T8 | Tornillo ISO 4762 M4 x 12 | 4 | PENDING:status |
| T9 | Tornillo ISO 4762 M4 x 15 | 4 | PENDING:status (hay M4x15: PENDIENTES_HW §3) |
| T10 | Tornillo ISO 4762 M4 x 25 | 4 | PENDING:status |
| T11 | Tornillo ISO 4762 M4 x 30 | 2 | por comprar (PENDIENTES_HW §3) |
| T12 | Tornillo ISO 4762 M5 x 16 | 4 | PENDING:status |
| T13 | Tornillo ISO 4762 M5 x 20 | 4 | PENDING:status |
| T14 | Tornillo ISO 4762 M5 x 90 | 4 | PENDING:status |
| T15 | Tornillo avellanado ISO 10642 M6 x 20 | 4 | por comprar (PENDIENTES_HW §3) |
| T16 | Tuerca ISO 4032 M3 | 31 | PENDING:status (hay tuercas M3: PENDIENTES_HW §3) |
| T17 | Tuerca ISO 4032 M4 | 16 | por comprar (al menos 6: PENDIENTES_HW §3) |
| T18 | Tuerca ISO 4032 M5 | 8 | PENDING:status |
| T19 | Tuerca ISO 4032 M6 | 4 | por comprar (PENDIENTES_HW §3) |
| T20 | Arandela ISO 7089 M4 | 4 | por comprar (PENDIENTES_HW §3) |
| T21 | Brida de nailon (ancho <= 3,6 mm) | 2 | PENDING:status |
| P1 | Filamento PETG/PLA (27 piezas impresas) | 1 kg | PENDING:status (candidato: impresora o filamento del laboratorio) |

## 2. Posible material del laboratorio (a 0 €): confirmar y avisar al profesor

Hoy no hay ninguno confirmado como aportado por el laboratorio. Estos son **candidatos** (por el contexto de la
carpeta, no por un dato). Si lo son, pon `dentro_presupuesto` = `no` y `estado` = «aportado por el laboratorio», y
**díselo al profesor**, porque cuentan como gratis en el presupuesto:

| Ref | Componente | Por qué es candidato |
|---|---|---|
| E6 | Fuente de alimentacion 12 V | PENDING:status (candidato: fuente del laboratorio) |
| E7 | Protoboard | PENDING:status (candidato: laboratorio) |
| E8 | Cables Dupont (M-M y M-H) | PENDING:status (candidato: laboratorio) |
| E9 | Cable USB de datos | PENDING:status (candidato: propio o laboratorio) |
| E10 | Seta / interruptor de emergencia en serie con los 12 V | por comprar (opcional: decision pendiente) |
| P1 | Filamento PETG/PLA (27 piezas impresas) | PENDING:status (candidato: impresora o filamento del laboratorio) |

## Notas

- Rodamientos 22 × 8 (608): **5**, no 3. El STEP original tiene 3 (husillo y eje de J3) y el tensor v2 de J3
  (D20) añade 2 (`cad/Ensamblaje_Final/catalogo.json`). `BOM.md` decía 3 por estar desfasado.
- La tornillería sale del ensamblaje final (`tornilleria.py` sobre los agujeros reales): son cantidades de
  diseño; hay que contarlas en el montaje. Las marcadas «por comprar» son las que `PENDIENTES_HW.md` §3 da por
  faltantes.
- Las escuadras de los motores se suministran con el JGB37-520 (`BOM.md`): no tienen fila propia.
