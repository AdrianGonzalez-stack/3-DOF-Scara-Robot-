# Pruebas automáticas

Todo se ejecuta sin hardware: `.\scripts\test_all.ps1` (≈ 1,5 min). Las pruebas con el robot real están
en `docs/GUIA_PRUEBAS.md`.

| Conjunto | Cómo | Número | Qué cubre |
|---|---|---|---|
| Firmware nativo (Unity) | `cd firmware; pio test -e native` | **49** | ver tabla 1 |
| Compilación | `.\scripts\build_all.ps1` | 14 entornos | `robot`, `t00..t11`, `sim_native` sin avisos (`-Werror`) |
| PC (pytest) | `cd pc; .\.venv\Scripts\python -m pytest -q` | **232** | ver tabla 2 |

Resultado al cerrar esta versión: 49/49 nativas, 14/14 entornos compilan, 232/232 pytest.

**Fallo intermitente corregido (`test_cli::test_points_push_pull`).** El banner del simulador («# Robot SCARA ...
canal=bt») llegaba con la primera petición ya registrada y `RobotLink` lo adjuntaba a la respuesta de `p list`
(«línea incompleta»). Ahora `RobotLink`: asocia las respuestas por id (por orden de envío solo si llegan sin id);
nunca cuenta `#`, `evt` ni `D,` como respuesta; reconoce el banner (`protocol.BANNER_PREFIXES`) y lo guarda aparte
(`link.banner`), también si el robot se reinicia a mitad de sesión; al conectar espera el banner o una respuesta a
`ping` (6 intentos de 0,5 s); y abre el puerto con DTR/RTS en reposo para no reiniciar el ESP32. Nota: pyserial
vacía la entrada al abrir, así que el banner puede no llegar; por eso el `ping`.
Comprobación: `test_link_banner.py::test_banner_random_delay` 50/50 seguidas en bucle (un proceso de pytest por
pasada) y `test_cli::test_points_push_pull` 30/30 seguidas (fake + SIL en cada pasada). Para repetirlo:

```powershell
cd pc; 1..50 | % { .\.venv\Scripts\python -m pytest tests/test_link_banner.py::test_banner_random_delay -q -p no:cacheprovider }
```

## 1. Firmware (`firmware/test/`)

| Suite | Pruebas |
|---|---|
| `test_pid` (8) | proporcional, saturación, integral, anti-windup, D sobre la medida (sin pico), zona muerta + feedforward, compensación de fricción, lazo cerrado con planta de 1.er orden |
| `test_kinematics` (9) | geometría = casos, FK a mano, FK/IK con los vectores compartidos con Python, ida y vuelta en rejilla, inalcanzable, singular, elección de codo y límites, zona prohibida |
| `test_trajectory` (6) | perfil trapezoidal/triangular, movej sincronizado, movel recto, rechazo de inalcanzable/singular, parada con deceleración sobre la trayectoria, jog con rampas y límites |
| `test_parsing` (7) | tokenizado e id, comentarios, ids y argumentos erróneos, números estrictos, desbordamiento de línea, respuestas del Shell, árbitro de un solo canal |
| `test_pointstore` (5) | nombres, alta/baja/sobrescritura, capacidad, CSV ida y vuelta, errores sin perder el contenido |
| `test_programrunner` (6) | secuencia que espera al movimiento, bucles anidados, `wait` no bloqueante, `call`, errores, pausa/reanudar/parar |
| `test_integration` (8) | Robot + Shell + planta simulada: `home all` y exactitud, movej/movel, enseñar puntos + `stack`, programa desde fichero y errores, hombre muerto, `estop` y `clear`, final inesperado, calado contra un tope |

## 2. PC (`pc/tests/`)

| Fichero | Qué comprueba |
|---|---|
| `test_protocol.py` | análisis de respuestas, eventos, telemetría y clasificación de líneas |
| `test_kinematics.py` | FK/IK de Python contra `data/kinematics_cases.json` (mismos casos que el firmware), ida y vuelta aleatoria, Jacobiano numérico, zona prohibida, límites |
| `test_points_programs.py` | CSV de puntos, sintaxis de `.rbt` (misma regla que el firmware), subida de programas |
| `test_fake_robot.py` | simulador Python en proceso: estados, `home all` (orden J1, J3, J2), movej/movel (recta < 0,5 mm), rechazos, `KEEP_OUT`, `estop`, control único, hombre muerto, programas |
| `test_link_sim.py` | `RobotLink` contra el simulador Python **y el SIL** (parametrizado): ids en paralelo, eventos, telemetría, puntos, programas, segundo canal |
| `test_link_banner.py` | `RobotLink` contra un robot mínimo por TCP: banner con retraso aleatorio (0–400 ms) perdiendo o reteniendo lo recibido antes, eventos y telemetría intercalados, sin espera al conectar, reinicio a mitad de sesión, respuestas sin id, robot que no contesta |
| `test_cli.py` | órdenes de `robotctl` (`send`, `latency`, `params`, `points`, `prog`) contra los dos simuladores |
| `test_golden.py` | `data/golden_transcript.txt` contra los dos simuladores (mismas respuestas) |
| `test_coherence.py` | `config.h` ↔ `PINOUT.md` (y reglas de pines), `geometry.h` ↔ `geometry.yaml` ↔ `medidas_cad.json`, `Params.cpp` ↔ simulador Python, `kinematics_cases.h` ↔ JSON |
| `test_cad_tools.py` | parser STEP con un ensamblaje sintético (cadquery), elección del STEP del robot, mapa de eslabones; con la marca `cad`, el STEP real |
| `test_analysis.py` | métricas de escalón (1.er y 2.º orden analíticos), homing, ISO 9283, planta en lazo abierto |
| `test_task_sim.py` | tarea de apilado nominal y perturbada (determinista); Monte Carlo pequeño con la marca `slow` |
| `test_gui.py` | consola de enseñanza contra el simulador en tiempo real: telemetría, puntos, programas, jog y parada (se salta sin pantalla) |

Marcas: `-m "not slow"` (por defecto en `test_all.ps1`), `-m cad` (solo las del STEP real).

## 3. Reglas

- Ninguna prueba abre un puerto serie real ni sube nada a la placa: solo simuladores por TCP local.
- Los simuladores trabajan sobre una **copia** temporal de `firmware/data`.
- Si cambia el CAD, el pinout o un parámetro por defecto, `test_coherence.py` falla hasta que se actualizan todas las copias.
