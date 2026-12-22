# Tiempos del apilado (13/12/2026)

Tiempos en segundos, medidos con el reloj del robot (columna `t_ms` de la telemetría, muestras cada 20 ms). Cada orden se sitúa en la primera muestra que la sigue en el registro, así que cada frontera tiene una incertidumbre de unos ±0,06 s.

Fases (por las órdenes enviadas): **ir a la cogida** = desde la marca `### cubo N` hasta la orden `move j2 31`; **bajar** = hasta `grip close` (Z 48 → 31 → 25); **coger** = hasta `move j2 33` (cierre de la pinza y espera); **transportar** = subir a 33 y `movej` hasta encima de la pila; **posar** = bajar al nivel al 50 % y abrir la pinza; **retirar** = subir 26 mm hasta la marca del cubo siguiente.

| pasada | tramo | ir a la cogida [s] | bajar [s] | coger [s] | transportar [s] | posar [s] | retirar [s] | total [s] |
|---|---|---|---|---|---|---|---|---|
| 22:06 (100 %) | cubo 1 | 5,8 | 7,8 | 0,7 | 5,0 | 7,8 | 6,7 | 33,9 |
| 22:06 (100 %) | cubo 2 | 3,1 | 7,8 | 0,7 | 9,8 | 7,8 | 6,7 | 35,9 |
| 22:06 (100 %) | cubo 3 | 7,2 | 7,8 | 0,8 | 16,0 | 7,8 | 6,8 | 46,4 |
| 22:06 (100 %) | 3 cubos | 16,1 | 23,5 | 2,2 | 30,8 | 23,3 | 20,2 | 116,2 |
| 22:06 (100 %) | vuelta a reposo (movej 180 101 0) |  |  |  |  |  |  | 1,9 |
| 22:06 (100 %) | registro completo (primera a última muestra) |  |  |  |  |  |  | 118,8 |
| 21:45 (60 %) | cubo 1 | 9,5 | 10,6 | 0,7 | 8,0 | 7,0 | 11,1 | 46,9 |
| 21:45 (60 %) | cubo 2 | 5,1 | 10,6 | 0,8 | 15,9 | 7,0 | 11,1 | 50,4 |
| 21:45 (60 %) | cubo 3 | 11,9 | 10,6 | 0,7 | 26,3 | 7,0 | 11,1 | 67,7 |
| 21:45 (60 %) | 3 cubos | 26,5 | 31,9 | 2,2 | 50,3 | 21,0 | 33,2 | 165,1 |
| 21:45 (60 %) | vuelta a reposo (movej 180 101 0) |  |  |  |  |  |  | 3,0 |
| 21:45 (60 %) | registro completo (primera a última muestra) |  |  |  |  |  |  | 168,8 |

Origen: `apilar_2206.log` y `apilar_2145.log` (datos/raw/2026-12-13_pruebas/). Generado por `scripts/g_apilado.py`.
