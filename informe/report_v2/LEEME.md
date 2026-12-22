# Informe técnico v2 (inglés, LaTeX)

Informe nuevo del robot SCARA. El informe anterior (`informe/report/`) no se ha tocado. El PDF es
`build/Report.pdf`: 10 páginas de cuerpo (el límite es 10; la 10 está casi llena) y 21 de anexos. Lo que falta está en `MISSING.md`.

## Cómo regenerarlo

Desde la raíz del proyecto, con LuaLaTeX (MiKTeX) instalado:

```
pc\.venv\Scripts\python.exe -B informe\report_v2\build.py --figures
```

- Sin `--figures` solo vuelve a generar las tablas del presupuesto y compila (3 pasadas).
- Al final escribe el número de páginas del cuerpo y de los anexos (`build/page_count.txt`), avisa de cajas
  desbordadas y referencias sin resolver, y deja una imagen de cada página en `build/pages/`.
- No usa el puerto serie ni el robot: solo lee archivos de `datos/raw/`, `docs/` e `informe/`.

## Qué es cada archivo

| Archivo | Contenido |
|---|---|
| `report.tex` | Documento principal: formato, macros (`\photo`, `\tbm`, `\todo`, `\reportdate`, `\repourl`) y orden de las partes |
| `sections/00_introduction.tex` | Introducción y figura del robot |
| `sections/01_selection.tex` | 1. Selección de componentes, cálculos con datos medidos, presupuesto resumido |
| `sections/02_cad.tex` | 2. Diseño CAD: impresión, iteraciones y dónde falló el CAD |
| `sections/03_sensors.tex` | 3. Encoders, finales de carrera, homing y lo que salió mal |
| `sections/04_pid.tex` | 4. Ajuste del PID: velocidad frente a PWM, feedforward, PID; resumen de la simulación |
| `sections/05_curves.tex` | 5. Curvas de respuesta medidas |
| `sections/06_extras.tex` | 6. Extras: interfaz, control remoto, cinemática, simulador, seguridad |
| `sections/07_task.tex` | 7. Tarea de apilar: puntos, trayectoria, pasadas del 13/12 y limitaciones |
| `annexes/a_bom.tex` | A. Presupuesto completo (de `docs/BOM/BOM.xlsx`) y elementos sin precio |
| `annexes/b_drawings.tex` | B. Diez planos tomados de `docs/anexo_planos/Anexo_Planos_SCARA.pdf` |
| `annexes/c_pid_study.tex` | C. Estudio teórico del PID (simulación, modelo antiguo 1:30) |
| `annexes/d_curves.tex` | D. Más curvas medidas, la pasada de apilado y la tabla de puntos de la tarea |
| `annexes/e_wiring.tex` | E. Cableado y pines, con la alimentación de la lógica por MB102 |
| `annexes/f_repository.tex` | F. Estructura del repositorio |
| (anexo G) | Uso de IA: quitado el 14/12; lo redacta el equipo |
| `make_figures.py` | Lee los logs y dibuja las figuras de datos; copia y recorta las figuras de CAD; escribe `fig/figure_data.json` con los números calculados |
| `build.py` | Genera las tablas del presupuesto (`generated/`), compila y cuenta páginas |
| `generated/` | Tablas y valores generados por `build.py` (no editar a mano) |
| `fig/` | Figuras (no editar a mano las que genera `make_figures.py`) |
| `MISSING.md` | Lista de todo lo que falta y dónde va |

## De dónde sale cada figura

**Captura real** (13/12, robot conectado por COM12): figura 14 izquierda, `gui_mover.png`, copia de
`informe/Capturas/Interfaz Grafica.png`.

**Datos reales del robot** (logs de `datos/raw/2026-12-13_pruebas/` y `datos/raw/2026-12-08_pruebas/`):

| Figura | Archivo | Logs |
|---|---|---|
| 8 | `speed_pwm.png` | `z_velocidades.log`, `j1_finales.log`, `j1_velocidades.log` (13/12), `j3_dinamica_095.log` (08/12) |
| 9 | `j3_step.png` | `j3_pid_01`, `j3_pid_ajuste_4`, `j3_pid_kp55_1`, `j3_pid_final_3`, `j3_pid_final_2` (08/12) |
| 10 | `j3_feedforward.png` | `j3_ajuste/01_base`, `03_kv`, `04_ff`, `05_fino` (13/12) |
| 11 | `tracking_z_j1.png` | `z_recorrido_completo_vmax4b.log`, `j1_lazo_cerrado_kv0.022.log` (13/12) |
| 12 | `j1_z_step.png` | logs de `escalones/` (13/12) |
| 13 | `trio.png` | `trio_largo.log` (13/12) |
| 17 | `annex_z_moves.png` | `z_lazo_cerrado.log` (13/12) |
| 18 | `annex_j1_feedforward.png` | `j1_lazo_cerrado.log`, `j1_lazo_cerrado_kv0.022.log` (13/12) |
| 19 | `annex_j1_pid.png` | `j1_ajuste/z230_sim.csv`, `j1_ajuste/z230_kp12.csv` (13/12) |
| 20 | `annex_stacking.png` | `apilar_2206.log` (13/12, pasada buena de apilado al 100 %) |
| 21, 22 | `annex_j3_profile.png`, `annex_j3_speeds.png` | logs de `j3_ajuste/` (13/12) |

Los ángulos de J3 de logs anteriores a la calibración del 13/12 se pasan a grados reales (× 80,93/99,0); el pie de
cada figura lo dice.

**Calculada** (no es un log): figura 14 derecha, `workspace_measured.png`, con los límites de software medidos y las
longitudes de los eslabones del CAD.

**CAD o dibujo** (imágenes que ya existían en el proyecto, recortadas): figura 1 izquierda (`cad_robot.png`),
2 (`cad_actuator_problem_en.png`, `cad_actuator_v3_en.png`) y 3 (`cad_gripper_v23_en.png`), recortes en inglés de
`docs/imagenes_2026-12-13/cad/05_*_EN.png` que `make_figures.py` no genera (el mismo script sigue regenerando los
`cad_actuator_*.png` y `cad_gripper_v23.png` en español, ya sin uso), 4 (`cad_lid.png`, `cad_tensor.png`,
`cad_shim.png`), 7 (`diagram_loop.png`), 24 (dos hojas de la guía de recableado) y los planos del anexo B.
La figura 23 (`diagram_wiring.png`) es un diagrama nuevo dibujado a partir de `docs/PINOUT.md`.

**Simulación** (solo en el anexo C, con marca de agua y pie «Simulation, earlier model»): figuras 15 y 16
(`sim_pid_j*.png`, `sim_ident_j*.png`, copiadas de `informe/figuras/`).

**Huecos** (recuadro gris, sin imagen todavía): figura 1 derecha, 5 y 6.

Algunos archivos de `fig/` se copiaron y no se usan en el PDF (`cad_gripper_v2.png`, `cad_shim_part.png`,
`cad_table_map.png`, `cad_workspace.png`, `diagram_electronics.png`).
