# Tiempo de ciclo de la tarea con la velocidad real de Z

El eje Z (J2) es el cuello de botella del apilado. Aquí se mide su velocidad real, se simula la tarea con ella y se
listan las opciones. **No se elige ninguna:** es una decisión tuya.

Se regenera con `.\scripts\build_results.ps1`. Tablas:
- `informe/tablas/z_ciclo*.csv` (REAL);
- `informe/tablas/tiempo_z.csv` y `montecarlo_tarea.csv` (SIMULATION).

## 1. Dato real: velocidad de Z (t12_z_ciclo, 08/11/2026)

Fuente: líneas `TRAMO` de `datos/raw/consola/sesion.log`, leídas por `pc/analysis/real_data.py` →
`informe/tablas/z_ciclo.csv`. **En cuentas/s:** no se pasa a mm/s hasta que t07 mida las cuentas por mm.

| Duty | Sentido | Tramos | Velocidad media [cuentas/s] | Final a final [s] |
|---|---|---|---|---|
| 0,35 | sube | 1 | 1 838 | 207 |
| 0,35 | baja | 1 | 1 984 | (tramo parcial) |
| 0,95 | sube | 1 | 5 875 | 65 |
| 0,95 | baja | 2 | 6 346 | 58–60 |

- Recorrido entre finales: **≈ 383 000 cuentas** (±800 entre tramos).
- Corriente medida (08/11, a mano): **≈ 0,23 A subiendo a 0,6** y **≈ 0,1 A bajando a 0,35**. **A 0,95 no se midió.**

En `pc/config/plant.yaml` (`z_medida_t12`) quedan las mismas cifras en cuentas/s. `task_sim` interpola entre los dos
duties medidos y toma el sentido más lento (subida).

## 2. De cuentas/s a mm/s: hipótesis hasta t07

- `cuentas_por_mm` real: **PENDING:t07** (carrera entre conmutaciones con metro, `RUNBOOK_MEDIDAS.md` §2.1).
- **Hipótesis usada:** la carrera entre finales es la geométrica del CAD, 246,6 mm → **1 553 c/mm**. Es una
  **cota inferior** de las c/mm: si los finales actúan antes de los topes (lo esperable), las c/mm reales son mayores
  y Z es aún **más lento**.
- Con la hipótesis, Z va a 1,2 mm/s con duty 0,35, 1,4 con 0,40 (`maxduty` por defecto) y 3,8 con 0,95. El firmware
  planifica J2 a 15 mm/s (`vmax`).
- **Consecuencia directa:** con `vmax` = 15 mm/s, un movimiento largo de Z dispararía el error de seguimiento
  (> 10 mm durante 0,5 s → FAULT). Hay que poner `vmax` de J2 a la velocidad real tras t07
  (`PROPUESTAS_FIRMWARE.md` P5).

## 3. Simulación de la tarea con la Z real

Planta del simulador Python (estimada), con J2 limitado al 90 % de su velocidad real al duty dado. `speed 40`
para J1 y J3, como `demo_stack`; a J2 se le compensa `speed` para que vaya a su máximo. Puntos de EJEMPLO en la franja
«cubo a escuadra» (D19) y cubo de 25 mm (EJEMPLO).

**3 cubos, aproximación de 40 mm (como `demo_stack`):**

| Duty de J2 | Z [mm/s] | Ciclo [s] | Ciclo [min] | Z se mueve [mm] |
|---|---|---|---|---|
| 0,35 | 1,07 | 646 | 10,8 | 639 |
| **0,40** (`maxduty` por defecto) | 1,26 | **555** | 9,3 | 640 |
| 0,60 | 2,04 | 371 | 6,2 | 639 |
| 0,95 | 3,40 | 262 | 4,4 | 639 |
| (referencia: Z a 15 mm/s, lo que suponía la simulación hasta ahora) | 15 | 202 | 3,4 | 639 |

**Número de cubos** (aproximación de 40 mm):

| Cubos | Duty 0,40 | Duty 0,95 | Separación mínima entre cubos |
|---|---|---|---|
| 2 | 369 s | 177 s | 41,8 mm |
| 3 | 555 s | 262 s | 41,8 mm |
| 4 | 806 s | 356 s | **39,8 mm** |

Con 4 cubos no caben con la separación de 12° en la ventana de J1 (157,6°–192,7°). Se reparten en 11,3° y quedan a
39,8 mm, con 2,3 mm de margen frente a lo que ocupa la carcasa de la pinza más medio cubo (37,5 mm). Es posible pero
justo; con cubos mayores de 25 mm no cabe.

**Aproximación justa** (3 cubos):

| Aproximación | Duty 0,40 | Duty 0,95 | Z se mueve |
|---|---|---|---|
| 40 mm | 555 s | 262 s | 640 mm |
| 15 mm | 301 s | 172 s | 319 mm |

**Monte Carlo** (40 ejecuciones, planta perturbada, duty 0,40, 3 cubos):
- 40/40 con éxito;
- ciclo de 553,8 ± 1,0 s;
- error del TCP al coger de 1,37 mm (p95);
- 0 muestras en la zona prohibida.

Datos en `montecarlo_tarea.csv`. Es la cifra que usan ahora el informe y la presentación, marcada como SIMULATION
con la hipótesis de c/mm.

**Para reescalar** cuando t07 dé las c/mm reales: el tiempo de Z crece en proporción a las c/mm (`z_time_s` de
`tiempo_z.csv`). Lo más sencillo es volver a ejecutar `build_results` con `cuentas_por_mm` relleno en `plant.yaml`.

## 4. Opciones (no se elige ninguna)

| Opción | Qué cambia | Ganancia estimada (3 cubos) | Riesgos y requisitos |
|---|---|---|---|
| **A. Subir `maxduty` de J2** | `set j2 maxduty 0.6` … `0.95` (parámetro; `HARD_MAX_DUTY` 0,95) | 555 → 371 s (0,6) o 262 s (0,95) | **Medir antes la corriente** a 0,95 subiendo, con Z cargado. J2 va por **un solo canal** del TB6612: **1,2 A continuos y 3,2 A de pico**. Se ha medido 0,23 A a 0,6. Vigilar la temperatura del driver en un ciclo completo. Más velocidad, más impacto si falla un final (P2) |
| **B. Minimizar el recorrido de Z** | Aproximación justa (15 mm en lugar de 40), pila a la altura mínima, sin ir a `park` entre cubos | 555 → 301 s (0,40); con A, 172 s | Hay que comprobar en el robot que la pinza no roza los cubos vecinos a 15 mm (holgura del CAD ≥ 1,5 mm en la simulación). Solo cambia el programa `.rbt`, no el firmware |
| **C. Cambiar la mecánica** | Husillo de más avance (TR8x8 en lugar de TR8x2: ×4 si se confirma TR8x2) o motorreductor de menos reducción | Del orden de ×4 en el tiempo de Z (a estimar tras t07) | TR8x8 **no es autoblocante**: Z caería sin par. Haría falta el feedforward de gravedad (`ff`) y quizá freno. Hay que comprar piezas (presupuesto). Rehacer t07/t06/t08 |
| **D. Combinar A + B** | `maxduty` alto y aproximación justa | 555 → 172 s | Lo de A y B |

**Antes de decidir hacen falta:**
1. t07 (c/mm reales; probablemente empeoran las cifras);
2. la corriente de Z a 0,95;
3. cuánto tiempo se da en la prueba en vivo para apilar.

## 5. Efecto en los guiones

La demo en clase y el vídeo deben contar con un ciclo de **varios minutos** mientras no se elija A, B, C o D.
`docs/DEMO_SCRIPT_EN.md` y `docs/VIDEO_SCRIPT_EN.md` usan estos tiempos.
