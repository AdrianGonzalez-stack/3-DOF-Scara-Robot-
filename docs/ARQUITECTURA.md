# Arquitectura

## 1. Vista general

```
                 PC (pc/)                                            ESP32 (firmware/)
┌───────────────────────────────────────┐   USB 115200 / BT SPP  ┌──────────────────────────────────┐
│ gui/teach_pendant.py  (Tkinter)       │◄──────────────────────►│ Esp32Transport (USB, BT)         │
│ robotctl (CLI + biblioteca)           │   protocolo de líneas  │ Shell ×2  ──►  Robot (supervisor) │
│   link · protocol · kinematics        │   docs/PROTOCOLO.md    │                  │                │
│   points · programs                   │                        │   Trajectory · Kinematics         │
│ analysis/ (figuras y tablas)          │   socket://:7777       │   PointStore · ProgramRunner      │
│ sim/  fake_robot · SIL · twin · tarea │◄─────────┐             │   Axis ×3 (PID) · Gripper         │
│ cad_tools/ (STEP → geometría)         │          │             │        │  HAL (Hal.h)             │
└───────────────────────────────────────┘          │             │ Motor · Encoder · LimitSwitch     │
                                                    │             └──────────────────────────────────┘
                                ┌───────────────────┴──────────────┐
                                │ SIL: el MISMO firmware en el PC   │  firmware/src/SimMain.cpp
                                │ (Robot, Axis, Shell...) + SimHal  │  + SimPlant (planta física)
                                │ + SimPlant + servidor TCP         │  entorno PlatformIO sim_native
                                └──────────────────────────────────┘
```

## 2. Firmware por capas

| Capa | Ficheros | Depende de Arduino |
|---|---|---|
| Aplicación | `main.cpp`, `Esp32App.*` (robot real) · `SimMain.cpp`, `SimWorld.*` (SIL) | solo `Esp32App` |
| Consola | `Shell.*` (tabla de órdenes, control por canal, telemetría), `CommandParser.*` | no |
| Supervisor | `Robot.*`: máquina de estados, árbitro de canales, planificador, `home all`, `stack`, eventos | no |
| Movimiento | `Trajectory.*` (trapezoidal normalizado, movej/movel/jog), `Kinematics.*` (FK/IK/Jacobiano, zona prohibida) | no |
| Ejes | `Axis.*` (modos, rampa, homing, calibración, seguridad), `Pid.*`, `LimitSwitch.h`, `Gripper.*` | no |
| Datos | `Params.*` (por defecto, rangos, NVS), `PointStore.*` (CSV), `ProgramRunner.*` (.rbt), `Events.*` | no |
| HAL | `Hal.h` (interfaces `IMotor IEncoder IDigitalIn IGripperHw IClock ILock IParamStore IFileSystem ITransport ISystem`) | — |
| HAL ESP32 | `Motor.*` (LEDC + TB6612), `Encoder.*` (PCNT x4), `Esp32Hal.*` (NVS, LittleFS, reloj, cerrojo), `Esp32Transport.*` | sí |
| HAL simulada | `SimHal.*`, `SimPlant.*` (motor DC, reductora, rozamientos, holgura, gravedad, finales) | no |

Todo el control es C++ puro contra la HAL: se compila igual para el ESP32 (`robot`, `t00..t11`), para los
tests unitarios (`native`, Unity) y para el simulador (`sim_native`).

## 3. Hilos y tiempo real (ESP32)

| Contexto | Periodo | Hace | No hace |
|---|---|---|---|
| Tarea de control (FreeRTOS, core 1, prioridad alta, `vTaskDelayUntil`) | 5 ms (200 Hz) | `Robot::controlTick`: planificador → referencias → `Axis::tick` (encoder, finales, PID, seguridad) | heap, `String`, `printf`, esperas |
| `loop()` (core 1, prioridad normal) | continuo | `Shell::poll` USB y BT, eventos, telemetría, programas, flash | — |
| Watchdog | 100 ms / 2 s | parada si la tarea de control no avanza / reinicio | — |

- La tarea de control y el bucle principal se serializan con un cerrojo (`ILock`); la respuesta de cada orden se
  compone con el cerrojo tomado y se **escribe después** de soltarlo (escribir por BT puede tardar).
- La tarea de control publica eventos en un **anillo SPSC sin bloqueo** (`EventRing`); el bucle principal los
  imprime como `evt ...` en todos los canales.

## 4. Máquina de estados (`Robot`)

```
BOOT ─► DISABLED ─en─► ENABLED ─home all─► HOMING ─► READY ─┬─ jog ──────► MANUAL ─┐
           ▲                                           ▲    ├─ movej/l ──► MOVING ─┤
           │                                           │    └─ prog run ─► AUTO ◄──┴─► PAUSED
           │                                           └──────────── fin ──────────────┘
           └── clear ◄── FAULT (calado, seguimiento, watchdog)   ◄── cualquier estado
                    ◄── ESTOP (estop desde cualquier canal)      ◄── cualquier estado
```

El estado se **deriva** en cada ciclo de los modos de los ejes y de las banderas (`estop_`, `faulted_`,
programa, planificador); no se guarda aparte, así no se desincroniza.

## 5. Movimiento

1. `movej`: interpolación articular con un parámetro común s(t) trapezoidal (todos los ejes llegan a la vez);
   se muestrea la trayectoria para comprobar límites y zona prohibida antes de aceptar.
2. `movel`: recta cartesiana con IK en cada tick y el mismo codo que la posición inicial; la velocidad se limita
   para que ninguna articulación supere su `vmax`/`amax`.
3. Las referencias pasan a cada `Axis` en modo `TRACK`; el PID (D sobre la medida, anti-windup, zona muerta,
   compensación de fricción `minduty`, feedforward `ff`) calcula el PWM.
4. Fin: espera de asentamiento (tolerancias 0,5° / 0,3 mm / 0,5°, máx. 1,5 s) → `evt robot move_done`.

Cinemática: `docs/KINEMATICS.md` (DH, FK, IK con dos codos, Jacobiano, singularidades).

## 6. Software de PC

| Paquete | Contenido |
|---|---|
| `robotctl` | `protocol` (análisis de líneas), `link` (`RobotLink`: hilo lector, ids, eventos, telemetría, reconexión; acepta `COMx` o `socket://`), `kinematics` (idéntica a la del firmware), `points`, `programs`, `cli` |
| `gui` | `teach_pendant.py`: estado, jog con hombre muerto, movej/movel, pinza, puntos, programas, consola, PARADA |
| `sim` | `fake_robot` (simulador Python, mismo protocolo), `sil` (lanza el SIL o el Python), `plant` (modelo físico), `twin` (gemelo CAD: colisiones, mallas, visor), `task_sim` (tarea + Monte Carlo), `viewer/index.html` |
| `analysis` | identificación y PID, métricas de escalón, homing/ISO 9283, espacio de trabajo, trayectorias, `run_all` |
| `cad_tools` | parser STEP, ensamblaje OCC, mapa de eslabones, extracción de la cinemática, exportación de la geometría; `design/` (tapa de la base) |
| `tests` | pytest (ver `docs/PRUEBAS.md`) |

## 7. Fuentes de verdad y coherencia

| Dato | Fuente | Copias comprobadas por `pc/tests/test_coherence.py` |
|---|---|---|
| Pines | `firmware/include/config.h` (los PDF de `docs/electronica/` se generan a partir de él) | `docs/PINOUT.md` |
| Geometría | `cad/As_Base_STEP.stp` → `docs/cad/medidas_cad.json` | `pc/config/geometry.yaml`, `firmware/include/geometry.h` |
| Parámetros por defecto | `firmware/src/Params.cpp` | `pc/sim/fake_robot.py` |
| Casos de cinemática | `pc/tests/data/kinematics_cases.json` | `firmware/test/test_kinematics/kinematics_cases.h` |
| Protocolo | `firmware/src/Shell.cpp` | `pc/sim/fake_robot.py` (transcripción golden) |
