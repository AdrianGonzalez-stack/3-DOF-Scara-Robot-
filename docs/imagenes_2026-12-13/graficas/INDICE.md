# Gráficas de datos del 13/12/2026

Generadas a partir de los registros de `datos/raw/2026-12-13_pruebas/` (solo lectura; el robot no se ha usado).

- `en/` — versión para el informe: rótulos en inglés, 6,9 in de ancho, 300 ppp, mismo estilo que `informe/report_v2/make_figures.py`.
- `es/` — versión para la presentación: mismos datos, rótulos en español, letra mayor, lienzo 16:9 (10 × 5,6 in, 200 ppp) y pie con el registro de origen.
- `scripts/` — código que las genera. Para regenerarlas: `pc\.venv\Scripts\python.exe -B docs\imagenes_2026-12-13\graficas\scripts\g_apilado.py` (y lo mismo con `g_movel.py` y `g_homing.py`; `comun.py` es el módulo común).
- `apilado_tiempos.md` / `.csv` — tabla de tiempos por cubo y por fase. `numeros_*.json` — todos los números medidos.

## Qué se representa y qué no

- La posición de la punta (x, y, z) es la que da la telemetría: **cinemática directa de los encoders calculada por el firmware, no una medida exterior**. Las desviaciones de `movel` son, por tanto, error de seguimiento de los ejes proyectado en la punta; no incluyen holguras ni flexión.
- No se ha filtrado ni suavizado nada. La velocidad es la diferencia central de la posición del encoder (ventana de 40 ms).
- Los tiempos usan el reloj del robot (`t_ms`, muestras cada 20 ms). Cada orden `>>>` y cada marca `###` se sitúa en la primera muestra que la sigue en el registro: cada frontera tiene una incertidumbre de unos ±0,06 s.
- Líneas ilegibles (basura del puerto serie) descartadas: 1 en `apilar_2206.log` (22:08:25) y 1 en `movel_demo_2213.log` (22:13:33); cada una deja un hueco de una o dos muestras. Los otros registros están completos.

## Índice

| Archivo (en `en/` y `es/`) | Qué muestra | Registro de origen | Números clave medidos |
|---|---|---|---|
| `apilado_ejes.png` | J1, Z y J3 frente al tiempo en la pasada buena (referencia y encoder), con la banda de fases de cada cubo y sombreado el intervalo con el cubo en la pinza (de `grip close` al primer `grip` de apertura) | `apilar_2206.log` | Registro de 118,8 s (el script anota 119,2 s). Cubos: 33,9 / 35,9 / 46,4 s; 3 cubos 116,2 s; vuelta a reposo 1,9 s |
| `apilado_xy_fases.png` | Izquierda: trayectoria XY de la punta en planta, con las tres cogidas y la pila. Derecha: barras con el tiempo de cada fase por cubo | `apilar_2206.log` | Fases (cubo 1 / 2 / 3, s): ir 5,8 / 3,1 / 7,2; bajar 7,8 / 7,8 / 7,8; coger 0,7 / 0,7 / 0,8; transportar 5,0 / 9,8 / 16,0; posar 7,8 / 7,8 / 7,8; retirar 6,7 / 6,7 / 6,8. Punta al cerrar la pinza: (−349,5, −101,5), (−300,7, −148,9), (−250,4, −199,3); al soltar: (−200,1…−200,7, 199,3…199,4) |
| `apilado_error.png` | Error de seguimiento (referencia − encoder) de cada eje, con el máximo marcado | `apilar_2206.log` | Máximo: J1 0,38° (t = 36,9 s); Z 0,37 mm (t = 70,9 s); J3 1,51° (t = 17,8 s, arranque del `movej` con el primer cubo). Con el robot parado (estado READY): J1 ≤ 0,33°, Z ≤ 0,29 mm, J3 ≤ 0,19°. Al cerrar y al soltar la pinza: J1 ≤ 0,20°, Z ≤ 0,16 mm, J3 ≤ 0,16° |
| `apilado_comparacion.png` | Izquierda: Z frente al tiempo en las dos pasadas, superpuestas desde el inicio del cubo 1. Derecha: tiempo por cubo y de los tres cubos | `apilar_2145.log` (60 %) y `apilar_2206.log` (100 %) | 60 %: 46,9 / 50,4 / 67,7 s, 3 cubos 165,1 s (registro 168,9 s; el script anota 169,3 s). 100 %: 33,9 / 35,9 / 46,4 s, 3 cubos 116,2 s. Reducción del 30 %. Las bajadas finales (al 50 % en ambas) duran lo mismo |
| `apilado_velocidades.png` | Velocidad de cada eje (derivada del encoder) frente a su límite (J1 40 °/s, Z 4 mm/s, J3 49 °/s) | `apilar_2206.log`; límites de `params_finales_2217.log` | Z se mueve el 92 % de la pasada y va a ≥ 95 % de su límite el 59 %. J1 se mueve el 35 % y no pasa de 2,8 °/s (7 % de su límite). J3 se mueve el 35 % y solo llega a su límite el 6 % del tiempo. Z es el eje que limita |
| `movel_recta.png` | Recta de 363 mm, A (−376, 80,3) ↔ B (−222,1, −248,7): trayectoria XY con `movel`, con `movej` y recta ideal (ejes a la misma escala), y desviación perpendicular frente a la distancia a lo largo de la recta | `movel_demo_2215.log` | `movel`: máx 2,86 mm (transitorio al llegar a A en la vuelta; 1,97 mm en la ida), eficaz ≈ 1,0 mm; 13,9 s y 14,1 s por tramo. `movej`: máx 59,7 mm (58,7 mm en la vuelta); 1,4 s por tramo. La trayectoria que pide el planificador (cinemática directa de las referencias) se aparta ≤ 0,03 mm de la recta |
| `movel_triangulo.png` | Triángulo P1 (−350, −100) → P2 (−250, −200) → P3 (−345, −160) → P1: trayectoria XY y desviación perpendicular a cada lado frente a la distancia recorrida por el perímetro ideal | `movel_demo_2213.log` | `movel`: máx 2,75 mm (final del lado P2→P3); por lado 0,90 / 2,75 / 0,60 mm. `movej`: máx 13,0 mm; por lado 11,5 / 13,0 / 2,8 mm. Lados de 141,4 / 103,1 / 60,2 mm |
| `homing_repetibilidad.png` | Desplazamiento del cero entre homings consecutivos (`shift` del evento `home_done`): J1 y J3 en grados; Z en mm con el final inferior (antes) y con el final superior (después) | `home_all_repetibilidad.log` (J1, J3 y Z con final inferior) y `home_j2_arriba_repetibilidad.log` (Z con final superior) | J1: 0,00 / 0,00 / 0,00 / 0,04 / 0,01°, máx 0,04°. J3: −0,02 / 0,03 / −0,04 / 0,00 / −0,01°, máx 0,04°. Z final inferior: 3,06 / −1,40 / −1,26 / 3,15 / −2,17 mm, máx 3,15 mm. Z final superior (6 homings): 0,20 / 0,02 / −0,20 / 0,14 / −0,05 / 0,02 mm, máx 0,20 mm. Cada Home All dura 89,9–91,5 s |

## Notas de interpretación

- **Fases del apilado** (definidas por las órdenes enviadas): *ir a la cogida* = de la marca `### cubo N` a la orden `move j2 31`; *bajar* = hasta `grip close` (Z 48 → 31 a la velocidad de la pasada y 31 → 25 al 50 %); *coger* = hasta `move j2 33`; *transportar* = subir a 33 y `movej` hasta encima de la pila; *posar* = bajar al nivel al 50 % y abrir la pinza; *retirar* = subir 26 mm hasta la marca siguiente.
- **Orden de los cubos**: el cubo 1 sale de la cogida 3 (−350, −100), el 2 de la cogida 2 (−300, −150) y el 3 de la cogida 1 (−250, −200), según las marcas del registro.
- **Homing**: `home_all_repetibilidad.log` contiene 6 Home All; el primero se deja fuera (su `shift` se refiere a un homing anterior al ensayo: J1 0,04°, J3 0,04°, Z −0,26 mm), igual que hace `make_figures.py`. Quedan 5.
- **Tramos de `movel` / `movej`**: cada tramo va de su orden a la orden siguiente, así que incluye el asentamiento en el vértice. La desviación tiene signo: positiva a la izquierda del sentido A → B (o del sentido de recorrido de cada lado del triángulo).
- **Error de J1 parado**: queda un error fijo de unos 0,2° con el eje ya detenido; es lo que mide el registro, no se ha corregido.
