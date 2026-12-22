# Requisitos y trazabilidad

Requisitos del robot SCARA R-P-R (práctica de Arquitecturas de Control de Robots, UC3M) y dónde se cumplen
y comprueban. Estado: ✔ hecho y probado en simulación · ◐ hecho, falta el robot real · ○ pendiente.

## Funcionales

| # | Requisito | Implementación | Prueba | Estado |
|---|---|---|---|---|
| F1 | Control de posición en lazo cerrado de 3 ejes DC con encoder (PID propio) | `Axis`, `Pid` | `test_pid`, t08 | ◐ |
| F2 | Homing con finales de carrera (encoders relativos) | `Axis`, `Robot` (`home all` seguro) | `test_integration`, `test_fake_robot`, t06 | ◐ |
| F3 | Calibración de cada eje (cuentas/unidad, sentido, límites) | `cal` | t07 | ◐ |
| F4 | Cinemática directa e inversa (dos codos), Jacobiano, singularidades | `Kinematics` (firmware) = `robotctl.kinematics` (PC) | `test_kinematics` (C++ y Python, casos compartidos), t10 | ◐ |
| F5 | Movimientos articulares y lineales sincronizados con perfil trapezoidal | `Trajectory` | `test_trajectory`, `trajectories.py`, t11 | ◐ |
| F6 | Jog articular y cartesiano | `jog`, `jogc` | `test_fake_robot`, `test_gui` | ◐ |
| F7 | Pinza (servo) con límites y calibración | `Gripper` | t05 | ◐ |
| F8 | Puntos con nombre persistentes | `PointStore` (LittleFS, CSV) | `test_pointstore`, `test_points_programs` | ◐ |
| F9 | Programas de texto (bucles, esperas, subprogramas) y tarea de apilado | `ProgramRunner`, `stack`, `demo_stack.rbt` | `test_programrunner`, `test_task_sim` | ◐ |
| F10 | Control desde el PC por USB y Bluetooth | `Esp32Transport`, `robotctl`, GUI | `test_link_sim`, `test_cli`, t09 | ◐ |
| F11 | Consola de enseñanza (GUI) | `pc/gui/teach_pendant.py` | `test_gui` | ✔ (sim) |
| F12 | Telemetría y registro de ensayos | `stream`, `robotctl log/tune` | `test_link_sim` | ✔ (sim) |
| F13 | Parámetros persistentes y exportables | `Params` (NVS), `params` | `test_cli` | ◐ |

## Seguridad (detalle en `docs/SEGURIDAD.md`)

| # | Requisito | Implementación | Prueba | Estado |
|---|---|---|---|---|
| S1 | Arranque deshabilitado; parada de emergencia desde cualquier canal | `Robot::estop` | `test_fake_robot`, `test_link_sim`, golden | ✔ (sim) |
| S2 | Límites blandos y finales; nada se mueve hacia un final pulsado | `Axis` | `test_integration` | ◐ |
| S3 | Zona prohibida sobre la base | `Kinematics::inKeepOut` | `test_kinematics`, `test_fake_robot` | ✔ (sim) |
| S4 | Detección de calado y de error de seguimiento | `Axis` | `test_integration` (calado; el de seguimiento sin prueba automática) | ◐ |
| S5 | Hombre muerto en el jog; pérdida del canal | `DEADMAN_MS`, `bt_lost` | `test_fake_robot`, `test_gui`, t09 | ◐ |
| S6 | Un solo canal con el control | `Robot` (árbitro) | `test_fake_robot`, `test_link_sim` | ✔ (sim) |
| S7 | Watchdog de la tarea de control | `Esp32App` | — (solo hardware) | ○ |

## No funcionales

| # | Requisito | Cómo se cumple |
|---|---|---|
| N1 | Lazo de control a 200 Hz determinista | tarea FreeRTOS en el core 1, sin heap/`printf`/esperas en la tarea |
| N2 | Firmware sin avisos | `-Wall -Wextra -Werror` en todos los entornos (`build_all.ps1`) |
| N3 | Medidas trazables, nada inventado | CAD → `medidas_cad.json` → YAML → `geometry.h` con `[clave]`; lo demás `TODO(HW)` |
| N4 | Probar sin hardware | SIL + simulador Python + gemelo CAD (`docs/SIMULACION.md`) |
| N5 | Reproducible | versiones fijadas (`platformio.ini`, `pc/requirements*.txt`), scripts (`scripts/`) |
| N6 | Documentado en español | `docs/` |

## Tapa de la base (diseño mecánico)

Finales de J1 en una tapa imprimible, sin modificar ninguna pieza existente: `docs/cad/tapa_base_diseno.md`
(validaciones de interferencia, accionamiento y holguras). Estado: ◐ (falta medir con calibre e imprimir).
