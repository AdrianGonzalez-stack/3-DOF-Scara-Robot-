# Guía del código del robot final

Qué programas lleva el robot terminado, qué hace cada archivo, qué es descargado y qué es del proyecto, y en qué
orden se llaman unos a otros desde el programa principal. Escrita el 13/12/2026 a partir del código tal como está.

## 1. Lo que lleva el robot final

Son **dos programas**:

| Programa | Dónde corre | Dónde está | Cómo se lanza |
|---|---|---|---|
| Controlador del robot | Placa ESP32 | `firmware/src/` + `firmware/include/` (entorno `robot`) | `pio run -e robot -t upload` |
| Consola de enseñanza | Ordenador | `pc/gui/` + `pc/robotctl/` | `scripts\run_gui.ps1 -Port COM12` |

Se hablan por **texto**, por USB o Bluetooth: el PC envía una línea (`home j3`, `move j3 45`) y la placa contesta
`ok ...` o `err ...`, y manda eventos (`evt j3 home_done`) y telemetría. El protocolo está en `docs/PROTOCOLO.md`.

Todo lo demás del repositorio (programas de prueba `tXX`, simuladores, análisis, herramientas de CAD, tests) sirvió
para llegar hasta aquí o para el informe, pero **no forma parte del robot final** (apartado 7).

## 2. Qué es descargado y qué es del proyecto

### En la placa

| Descargado (no escrito para este proyecto) | Para qué se usa | Dónde se usa |
|---|---|---|
| Plataforma `espressif32` 6.9.0 con el núcleo Arduino para ESP32 | `pinMode`, `digitalWrite`, `Serial`, `millis`, `micros` y el PWM por hardware (`ledcSetup`, `ledcWrite`) | `Motor.cpp`, `Esp32Hal.cpp`, `Esp32Transport.cpp` |
| FreeRTOS (viene con el núcleo) | Crear la tarea de control, esperas periódicas y el cerrojo entre tareas | `Esp32App.cpp`, `Esp32Hal.cpp` |
| `esp_task_wdt` (viene con el núcleo) | Vigilante (watchdog) de la tarea de control | `Esp32App.cpp` |
| `BluetoothSerial` (viene con el núcleo) | Puerto serie por Bluetooth | `Esp32Transport.cpp` |
| `Preferences` y `LittleFS` (vienen con el núcleo) | Guardar parámetros en la flash; archivos de puntos y programas | `Esp32Hal.cpp` |
| **`ESP32Encoder`** 0.11.7 (madhephaestus), la única librería añadida | Contar los pulsos en cuadratura de los encoders con el contador de pulsos del ESP32 | `Encoder.cpp` |

Lo descargado solo da acceso al hardware. **Todo lo que decide qué hace el robot es código del proyecto:** el PID, la
anticipación, el homing, la calibración, las protecciones, la planificación de trayectorias, la cinemática, el
intérprete de órdenes, los puntos y los programas.

### En el ordenador

| Descargado | Para qué se usa |
|---|---|
| Python y su biblioteca estándar (`tkinter`, `threading`, `queue`, `math`) | Ventanas, hilos y cálculos de la consola |
| `pyserial` | Abrir el puerto USB/Bluetooth (o un socket hacia el simulador) |

La consola no necesita más. `numpy`, `scipy`, `matplotlib`, `pandas`, `sympy`, `PyYAML` y `pytest` solo los usan el
análisis, los simuladores y los tests.

## 3. Jerarquía de llamadas desde el programa principal

`main.cpp` solo tiene 15 líneas: crea un objeto `Esp32App` y le pasa `setup()` y `loop()`.

```
main.cpp
└─ Esp32App                          (reúne el hardware y arranca todo)
   │
   ├─ setup()  ── una vez al encender
   │   ├─ pone los puentes de los motores en libre
   │   ├─ crea 3 × Axis (cada uno con su Motor, su Encoder y sus 2 LimitSwitch)
   │   ├─ crea Robot  → Robot::begin(): carga parámetros de la flash (Params) y la geometría
   │   ├─ arranca Bluetooth
   │   ├─ crea 3 × Shell (USB, Bluetooth y la que ejecuta programas)
   │   └─ crea la TAREA DE CONTROL (núcleo 1, prioridad alta, con watchdog)
   │
   ├─ TAREA DE CONTROL ── 200 veces por segundo
   │   └─ Robot::controlTick(dt)
   │       ├─ Planner::step()          (Trajectory) siguiente punto de la trayectoria
   │       │    └─ Axis::track(posición, velocidad)   para cada eje
   │       ├─ Axis::tick(dt)           para cada eje  ← aquí está el control (apartado 4)
   │       │    ├─ Encoder::count()        leer posición
   │       │    ├─ LimitSwitch::update()   leer finales con antirrebote
   │       │    ├─ Pid::update()           calcular el PWM
   │       │    └─ Motor::setDuty()        aplicar el PWM
   │       ├─ si salta un final o un límite: aborta la trayectoria y sujeta los ejes
   │       └─ si un eje entra en fallo: todo el robot a FAULT (motores libres)
   │
   └─ loop()  ── tarea de fondo, continuamente
       ├─ Shell::poll()  (USB y Bluetooth)
       │    ├─ CommandParser: separa la línea en orden y argumentos
       │    └─ busca la orden en la tabla y llama a Robot:
       │         home/cal → Robot::home / calibrate → Axis::startHoming / startCalibration
       │         movej/movel/move → Robot::movej / movel → Kinematics + Planner (Trajectory)
       │         jog → Robot::jog → Planner
       │         grip → Robot::gripAngle → Gripper → servo
       │         set/get/save → Params
       │         p ... → PointStore        prog/stack → ProgramRunner
       ├─ Robot::service()
       │    ├─ hombre muerto del jog (para si no llegan latidos en 300 ms)
       │    ├─ asentamiento al terminar un movimiento → evento move_done
       │    ├─ secuencia de «home all» (paso a paso)
       │    └─ ProgramRunner: siguiente línea del programa en marcha
       ├─ saca los eventos pendientes (Events) y los escribe por USB y Bluetooth
       └─ vigila que la tarea de control siga viva; si se para, motores libres
```

Idea clave para explicarlo: **hay dos tareas.** La de control es rápida y periódica y solo hace cuentas y mueve
motores. La de fondo atiende las órdenes de texto, que pueden tardar. Comparten los datos del robot protegidos por
un cerrojo (`hal::LockGuard`), para que una orden no cambie nada a mitad de un ciclo de control.

## 4. Qué hace el control de un eje en cada ciclo (`Axis::tick`)

1. **Lee** el encoder y convierte cuentas a grados o milímetros (`cpu` = cuentas por unidad). Calcula la velocidad.
2. **Lee** los dos finales de carrera (3 muestras iguales seguidas para darlos por buenos).
3. **Según el modo del eje**, calcula el PWM:
   - *DISABLED / FAULT*: motor libre.
   - *POSITION / TRACK / JOG*: PID sobre el error de posición + anticipación
     (`kv`·velocidad + `kf`·signo + `ka`·aceleración + `ff` de gravedad).
   - *OPEN_LOOP*: PWM directo con caducidad (orden `pwm`).
   - *HOMING*: va al final a `homeduty`, lo suelta a `homeslow`, vuelve a tocarlo despacio y pone el cero en el
     flanco de suelta.
   - *CALIBRATE*: va al final MIN, luego al MAX, y de las cuentas entre los dos saca `cpu`.
4. **Protecciones**, siempre después de calcular:
   - no empuja contra un final pulsado;
   - final inesperado durante un movimiento → para;
   - límites de software;
   - error de seguimiento demasiado grande durante 0,5 s → fallo;
   - calado (PWM alto y encoder parado) → fallo;
   - recorte al PWM máximo (`maxduty`, y nunca más de 0,95).
5. **Aplica** el PWM al motor.

## 5. Archivos del controlador (placa)

Cada módulo tiene su `.h` en `firmware/include/` y su `.cpp` en `firmware/src/`. Líneas aproximadas del `.cpp`.

| Módulo | Líneas | Qué hace | Quién lo usa |
|---|---|---|---|
| `main.cpp` | 15 | Punto de entrada: `setup()` y `loop()` | — |
| `Esp32App` | 125 | Crea todos los objetos, la tarea de control y el vigilante | `main` |
| `Robot` | 917 | Supervisor: estado global (DISABLED, ENABLED, HOMING, READY, FAULT, ESTOP), órdenes de movimiento, `home all`, paro, quién tiene el control (USB o Bluetooth) | `Esp32App`, `Shell` |
| `Axis` | 607 | Un eje completo: modos, PID + anticipación, homing, calibración y protecciones | `Robot` |
| `Pid` | 57 | PID con límite del integral, derivada sobre la medida, zona muerta y compensación de rozamiento | `Axis` |
| `Motor` | 53 | Un canal del puente TB6612: dos pines de sentido y un PWM | `Axis` |
| `Encoder` | 18 | Envoltorio de la librería `ESP32Encoder` | `Axis` |
| `LimitSwitch` (solo `.h`) | 78 | Final de carrera con antirrebote y detección de flancos | `Axis` |
| `Gripper` | 45 | Pinza: ángulo → pulso del servo, con límites | `Robot` |
| `Trajectory` | 415 | Planificador: perfiles trapezoidales, movimiento articular sincronizado, línea recta cartesiana y jog | `Robot` |
| `Kinematics` | 152 | Cinemática directa e inversa del SCARA R-P-R, límites y zona prohibida | `Robot`, `Trajectory` |
| `Shell` | 1067 | Tabla de órdenes de texto y su ejecución; telemetría | `Esp32App` |
| `CommandParser` | 132 | Parte una línea en palabras y números; códigos de error | `Shell` |
| `Events` | 49 | Cola de eventos (`home_done`, `stall`...) de la tarea de control hacia la consola | `Robot`, `Axis` |
| `Params` | 332 | Parámetros por eje, valores por defecto, validación y guardado en flash | `Robot`, `Shell` |
| `PointStore` | 132 | Puntos con nombre y su archivo CSV | `Robot` |
| `ProgramRunner` | 268 | Intérprete de programas (secuencias, bucles, esperas, llamadas) | `Robot` |
| `Esp32Hal` | 168 | Lo específico del ESP32: entradas digitales, servo, reloj, cerrojo, flash, archivos | `Esp32App` |
| `Esp32Transport` | 44 | Puerto serie USB y Bluetooth con la misma interfaz | `Esp32App`, `Shell` |
| `Hal.h` | 125 | Interfaces abstractas del hardware (motor, encoder, entrada, reloj...) | todos |
| `config.h` | 115 | Pines, frecuencias y constantes de seguridad | todos |
| `geometry.h` | 50 | Medidas del robot sacadas del CAD (generado por `pc/cad_tools`) | `Params`, `Kinematics` |
| `ArduinoCompat.h` | 8 | Incluye `Arduino.h` en la placa y nada en el PC | varios |

`Hal.h` separa el control del hardware: `Axis` no sabe si mueve un motor real o uno simulado. Por eso el mismo
código se puede probar en el ordenador (archivos `Sim*`, que **no** se cargan en la placa).

## 6. Archivos de la consola (ordenador)

```
scripts/run_gui.ps1
└─ pc/gui/teach_pendant.py        ventana principal (Tkinter)
   ├─ pc/gui/gemelo.py            dibujo del robot en planta y alzado (gemelo digital)
   └─ pc/robotctl/link.py         conexión: envía órdenes y espera la respuesta, en un hilo aparte
      └─ pc/robotctl/protocol.py  formato de las líneas (ok / err / evt / telemetría)
```

| Archivo | Líneas | Qué hace |
|---|---|---|
| `gui/teach_pendant.py` | 887 | Pestañas Mover, Puntos y Programas; botones Habilitar, Home, Parar; deslizadores por eje; jog con hombre muerto; paro con Esc |
| `gui/gemelo.py` | 682 | Dibuja el robot con las posiciones que llegan por telemetría |
| `robotctl/link.py` | 281 | Cliente serie: hilo lector, respuestas por identificador, eventos, reconexión |
| `robotctl/protocol.py` | 147 | Construye y analiza las líneas del protocolo |
| `robotctl/kinematics.py` | 159 | La misma cinemática que el firmware, en Python (para el gemelo y las comprobaciones) |
| `robotctl/points.py`, `programs.py` | 75 / 70 | Leer y enviar puntos y programas |
| `robotctl/cli.py` | 230 | Las mismas órdenes desde la línea de comandos, sin ventana |

## 7. Lo que hay en el repositorio y no va en el robot final

| Carpeta | Qué es |
|---|---|
| `firmware/test_apps/t00…t17` | Programas de prueba de la puesta en marcha; cada uno sustituye al principal para probar una cosa |
| `firmware/src/Sim*` | Robot simulado para probar el mismo control en el PC |
| `firmware/test/` | Tests automáticos del firmware (Unity) |
| `pc/sim/` | Simuladores en Python y modelo de colisiones |
| `pc/analysis/` | Figuras y tablas del informe |
| `pc/cad_tools/` | Lectura del STP y generación de piezas |
| `pc/tests/` | Tests automáticos del PC |
| `scripts/consola/` | Utilidades para enviar órdenes y guardar registros |
| `_obsoletos/`, `_historial_git/` | Versiones anteriores |

## 8. Preguntas que conviene saber contestar

- **¿Por qué dos tareas?** El control necesita un periodo fijo (200 Hz); leer y contestar texto no puede retrasarlo.
- **¿Qué pasa si se cuelga el control?** El watchdog reinicia la placa y, antes, el vigilante del `loop` deja los
  motores libres en 100 ms.
- **¿Por qué homing en dos pasadas?** La primera es rápida y la segunda, lenta, da un cero más repetible.
- **¿Por qué anticipación además del PID?** Con solo PID el eje va siempre retrasado al seguir una trayectoria; la
  anticipación pone el PWM que se sabe que hará falta y el PID solo corrige el resto (J3: de ~5° a ~0,5° de error).
- **¿Qué protege al robot?** Finales de carrera, límites de software, error de seguimiento, calado, PWM máximo,
  hombre muerto en el jog, paro de emergencia y pérdida de Bluetooth.
- **¿Cómo se pasa de un punto (x, y, z) a los motores?** `Kinematics` (inversa) → `Trajectory` (perfil con
  velocidad y aceleración limitadas) → `Axis::track` cada 5 ms → PID → PWM.
- **¿Dónde están los números del robot?** En `Params` (por eje, guardados en flash con `save`), `config.h` (pines
  y seguridad) y `geometry.h` (medidas del CAD).
