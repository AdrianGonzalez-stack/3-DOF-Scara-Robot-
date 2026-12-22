# Gráficas para la presentación v2 (inglés, 16:9)

Veintiún PNG en formato de diapositiva: lienzo 10 × 5,625 in a 200 ppp (unos 1950 × 1100 px, recortado al contenido), letra de 10,5–12,5 pt, rótulos en inglés. Cada figura lleva al pie, en pequeño, el registro de origen y una etiqueta de procedencia: `MEASURED` (medido en el robot), `SIMULATION` (modelo), `COMPUTED — NOT TESTED ON THE ROBOT` (cálculo de la disposición propuesta) o `PURCHASE PRICES` (presupuesto). Los registros de `datos/raw/` solo se leen; no se ha filtrado ni suavizado nada.

## Cómo regenerarlas

```
pc\.venv\Scripts\python.exe -X utf8 -B docs\presentacion\v2\assets\graficas\scripts\s_13dic.py
pc\.venv\Scripts\python.exe -X utf8 -B docs\presentacion\v2\assets\graficas\scripts\s_informe.py
pc\.venv\Scripts\python.exe -X utf8 -B docs\presentacion\v2\assets\graficas\scripts\s_anexos.py
pc\.venv\Scripts\python.exe -X utf8 -B docs\presentacion\v2\assets\graficas\scripts\s_mapa.py
```

- `scripts/slide_comun.py` — carga `docs/imagenes_2026-12-13/graficas/scripts/comun.py` sin modificarlo y lo ajusta en memoria: formato de `es/` (16:9, letra grande), textos de `en/`, pie con `Source: … · MEASURED`.
- `scripts/s_13dic.py` — ejecuta el código de `g_apilado.py`, `g_movel.py` y `g_homing.py` (sin su bloque final, que es el que escribe `en/`, `es/`, las tablas y los `numeros_*.json`). Mismas funciones y mismos datos que las originales.
- `scripts/s_informe.py` — versiones de diapositiva de cuatro figuras del informe. No importa `informe/report_v2/make_figures.py` (al importarse crea carpetas y cambia la configuración de matplotlib): copia sus lectores de registros. Comprueba los números recalculados contra `informe/report_v2/fig/figure_data.json` y se detiene si alguno difiere.

Los scripts solo escriben los PNG de esta carpeta (además, cada ejecución crea una carpeta vacía `graficas_slide_*` en el directorio temporal del sistema, como destino de seguridad). Usar siempre `-B` para no dejar `__pycache__` en las carpetas de los scripts originales.

## Índice

Registros en `datos/raw/2026-12-13_pruebas/`.

### Ensayos del 13/12 (equivalen a `docs/imagenes_2026-12-13/graficas/en/` y `es/`, mismo nombre)

| Archivo | Qué muestra | Registro de origen | Equivalente en el informe |
|---|---|---|---|
| `apilado_ejes.png` | J1, Z y J3 frente al tiempo en la pasada al 100 % (referencia y encoder), banda de fases por cubo y sombreado con el cubo en la pinza | `apilar_2206.log` | `fig/annex_stacking.png` (misma pasada; composición distinta) |
| `apilado_xy_fases.png` | Trayectoria XY de la punta en planta (cogidas y pila) y barras con el tiempo de cada fase por cubo | `apilar_2206.log` | sin figura propia; misma pasada que `annex_stacking.png` |
| `apilado_error.png` | Error de seguimiento (referencia − encoder) de los tres ejes, con el máximo marcado | `apilar_2206.log` | sin figura propia |
| `apilado_comparacion.png` | Z en las dos pasadas (60 % y 100 %) y tiempo por cubo | `apilar_2145.log`, `apilar_2206.log` | sin figura propia |
| `apilado_velocidades.png` | Velocidad de cada eje (derivada del encoder, 40 ms) frente a su límite | `apilar_2206.log` (límites de `params_finales_2217.log`) | sin figura propia |
| `movel_recta.png` | Recta de 363 mm con `movel` y con `movej`: trayectoria XY y desviación perpendicular | `movel_demo_2215.log` | `fig/annex_movel.png` (anexo D; es la versión `en/movel_recta.png`) |
| `movel_triangulo.png` | Triángulo con `movel` y con `movej`: trayectoria XY y desviación a cada lado | `movel_demo_2213.log` | sin figura propia |
| `homing_repetibilidad.png` | Desplazamiento del cero entre homings consecutivos: J1, J3 y Z (final inferior / superior) | `home_all_repetibilidad.log`, `home_j2_arriba_repetibilidad.log` | tabla de Home All del informe (`home_all_table` de `make_figures.py`); sin figura |

Los números clave de estas ocho están en `docs/imagenes_2026-12-13/graficas/INDICE.md` y `numeros_*.json`. La posición de la punta es la cinemática directa de los encoders calculada por el firmware, no una medida exterior.

### Figuras del informe en formato de diapositiva

| Archivo | Qué muestra | Registro de origen | Equivalente en el informe |
|---|---|---|---|
| `j3_feedforward.png` | Error de seguimiento de J3 en el mismo ensayo (`w 45 5 5`) en cuatro etapas: PID de simulación, PID ajustado, + fricción, + aceleración. Máx \|e\| 8,9° → 3,1° → 1,8° → 0,5° | `j3_ajuste/01_base.log`, `03_kv.log` (segundo ensayo), `04_ff.log`, `05_fino.log` | `fig/j3_feedforward.png` (`fig_j3_ff`) |
| `tracking.png` | Seguimiento de Z (12 ↔ 246,6 mm a 4,0 mm/s) y de J1 (152 ↔ 199° a 40 °/s): referencia, posición y error. Máx \|e\| 0,338 mm y 0,673° | `z_recorrido_completo_vmax4b.log`, `j1_lazo_cerrado_kv0.022.log` | `fig/tracking_z_j1.png` (`fig_tracking`) |
| `trio.png` | Los tres ejes moviéndose a la vez, vuelta al 100 %: referencia, posición y error de J1, Z y J3. Máx \|e\| en movimiento 0,65° / 0,42 mm / 2,24° | `trio_largo.log` (tramo con `speed 100`) | `fig/trio.png` (`fig_trio`) |
| `j1_z_step.png` | Escalones de J1 (8°) y Z (3 mm) con tres juegos de ganancias (simulación, intermedio, ajustado en el robot), con la referencia y la banda muerta | `escalones/j1_sim.log`, `j1_b.log`, `j1_c.log`, `j2_sim.log`, `j2_b.log`, `j2_c.log` (primer escalón de cada uno) | `fig/j1_z_step.png` (`fig_j1_z_step`) |

Mismos registros, mismos ensayos, mismas muestras y mismos límites de ejes que en el informe. Diferencias, solo de formato:

- Lienzo 16:9, letra y trazos mayores, pie con el origen.
- `trio.png`: la leyenda está en el panel de Z (en el informe, en el de J1, donde a este tamaño tapaba la curva).
- `j1_z_step.png`: el rótulo «reference and dead band» está bajo la banda, a la derecha (en el informe, encima a la izquierda, donde a este tamaño pisaba las curvas).
- `j3_feedforward.png`: el eje Y dice «J3 tracking error [deg]» (en el informe, «tracking error [deg]»).
- Los ángulos de J3 de `j3_ajuste/` llevan la misma corrección de escala que en el informe (× 80,93 / 99,0: esos registros usaban la escala provisional).

### Figuras de los anexos (G9): más figuras del informe en formato de diapositiva

Script `scripts/s_anexos.py`. Mismo método que `s_informe.py`: lectores copiados de `make_figures.py`, mismos ejes y límites, y comprobación contra `figure_data.json` (claves `z_speed`, `j1_speed`, `j3_speed`, `j3_speeds`, `j1_ff`, `j1_pid`; todas coinciden).

| Archivo | Qué muestra | Registro de origen | Equivalente en el informe | Etiqueta |
|---|---|---|---|---|
| `speed_pwm.png` | Velocidad en lazo abierto frente al ciclo de PWM, un panel por eje y los dos sentidos: Z (mm/s), J1 (°/s, media de la carrera entre finales), J3 (velocidad de pico, °/s) | `z_velocidades.log`, `j1_finales.log` (primeras 270 líneas), `j1_velocidades.log` (13/12); `datos/raw/2026-12-08_pruebas/j3_dinamica_095.log` (08/12, con la corrección de escala de J3) | `fig/speed_pwm.png` (`fig_speed_pwm`) | MEASURED |
| `j3_speeds.png` | J3 con el feedforward final: error máximo y ciclo de PWM máximo frente a la velocidad de pico de la referencia senoidal | `j3_ajuste/06_velocidades.log` (ensayos `w 45 …`) | `fig/annex_j3_speeds.png` (`fig_j3_speeds`) | MEASURED |
| `j1_feedforward.png` | Rampas de J1 152 ↔ 199° a 40 °/s antes y después de ajustar el feedforward: error y ciclo de PWM. Máx \|e\| 2,91° → 0,67° | `j1_lazo_cerrado.log`, `j1_lazo_cerrado_kv0.022.log` | `fig/annex_j1_feedforward.png` (`fig_j1_before_after`) | MEASURED |
| `j1_pid.png` | Las mismas rampas con Z arriba: ganancias de simulación frente a ganancias ajustadas. Máx \|e\| en movimiento 0,81° → 0,31° | `j1_ajuste/z230_sim.csv`, `j1_ajuste/z230_kp12.csv` | `fig/annex_j1_pid.png` (`fig_j1_pid`) | MEASURED |
| `sim_pid_j1.png` | Escalón simulado de 10° de J1 con cuatro sintonías (manual, SIMC, Ziegler-Nichols, ITAE), con marca de agua SIMULATION | Modelo de planta de `pc/config/plant.yaml` (modelo anterior, reductora 1:30); ganancias de `informe/tablas/pid_comparacion.csv` | `fig/sim_pid_j1.png` (copia de `informe/figuras/pid_comparacion_j1.png`, del 08/11) | SIMULATION |

Notas:

- `speed_pwm.png` no lleva recta ajustada: la figura del informe tampoco la dibuja (los ajustes lineales solo están como números en `figure_data.json`, claves `z_speed`, `j1_speed` y `j3_speed`). El guion (G9) la menciona; no se ha añadido para no cambiar el contenido.
- `sim_pid_j1.png`: la imagen del informe es un PNG fijo de noviembre, así que aquí las curvas se recalculan con `closed_loop()` de `pc/analysis/identify_pid.py` (solo cálculo; no se llama a `run()`, que es lo que escribe figuras y tablas). El script comprueba que coinciden con las curvas guardadas en `informe/tablas/pid_curvas_j1.json` (diferencia máxima 0,0005°) y que `plant.yaml` sigue siendo el modelo 1:30. El título añade «(simulation, earlier model: 1:30 gearbox)».

### Disposición propuesta de la mesa (G10): calculada, no probada

Script `scripts/s_mapa.py`. Carga `docs/mapa_mesa_v2/mapa_v2.py` como módulo sin modificarlo y **sin llamar a su `main()`** (que reescribe los PDF, los CSV, las dos figuras en español y el LEEME); repite el cálculo de `main()` con las funciones del módulo y redibuja las dos figuras con los rótulos en inglés. Comprueba que los puntos obtenidos son los de `docs/mapa_mesa_v2/puntos.csv`. Tarda unos 30 s (búsqueda de la disposición). Las dos llevan arriba a la derecha el recuadro rojo **«COMPUTED — NOT TESTED ON THE ROBOT»**; lienzo exacto de 2000 × 1125 px.

| Archivo | Qué muestra | Origen | Equivalente | Etiqueta |
|---|---|---|---|---|
| `layout_comparison.png` | Planta de la disposición actual (A4, B5, C6 → F3) y de la propuesta (R3, R2, R1 → PILE) y recorrido de J1 y J3 en cada traslado. J1 35° → 250°, J3 842° → 874° en toda la tarea | `docs/mapa_mesa_v2/mapa_v2.py` (cinemática nominal); puntos actuales de `scripts/consola/apilar.py` | `docs/mapa_mesa_v2/comparativa_actual_nueva.png` | COMPUTED — NOT TESTED |
| `layout_time_levers.png` | Tiempo estimado de la tarea en doce casos (actual / propuesta × programa actual, A, B, A + B, C, A + B + C), repartido por tipo de tramo; marcados los que no pasan la comprobación de altura libre | `mapa_v2.py`; modelo de tiempos validado contra `apilar_2206.log` (119,1 s calculados frente a 118,8 s medidos) | `docs/mapa_mesa_v2/tiempos_palancas.png` | COMPUTED — NOT TESTED |

Traducciones y cambios de formato respecto de las originales: el punto «PILA» se rotula «PILE»; los traslados son «rest → pick 1», «pick 1 → pile», …; «carrera entre límites blandos» = «travel between software limits»; «[no pasa la comprobación]» = «[fails the clearance check]»; caso C = «stepped pick supports 0/25/50 mm (to print)». En `layout_comparison.png` la leyenda está sobre el panel de J1 y el rótulo del límite sobre la línea discontinua; en `layout_time_levers.png` se ha añadido un título y una línea que separa los casos de la disposición actual de los de la propuesta. Los valores son los mismos.

### Opcionales del guion

| Archivo | Qué muestra | Origen | Etiqueta |
|---|---|---|---|
| `budget_groups.png` (G1) | Coste de las piezas compradas por grupo: actuators 40,25 €, control electronics 20,07 €, Z axis 76,98 €, bearings and J3 shaft 25,17 €; total 162,47 € | `informe/report_v2/generated/tab_bom_summary.tex` (el script comprueba que los grupos suman el total) | PURCHASE PRICES |
| `sim_vs_measured_j1.png` (G7) | Escalón de J1 normalizado por su amplitud: simulación con las ganancias ITAE (modelo anterior, escalón de 10°, termina a los 2 s) frente al robot con esas ganancias redondeadas (escalón de 8°, sobrepaso 12,8 %) | Simulación: como `sim_pid_j1.png`; robot: `escalones/j1_sim.log`, primer escalón (el mismo de `j1_z_step.png`) | SIMULATION + MEASURED |

No hecha: G6 (línea de tiempo del 13/12).
