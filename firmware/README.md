# Firmware del robot SCARA R-P-R (ESP32)

Firmware del robot de 3 grados de libertad tipo SCARA (R-P-R, ejes verticales) con pinza, de la práctica
de Arquitecturas de Control de Robots (UC3M). Tarea: coger cubos y apilarlos.

- **J1** base (rotación, grados) · **J2** columna Z (prismático, mm) · **J3** codo (rotación, grados) · pinza SG90.
- ESP32 DevKit, 2 × TB6612FNG, motores JGB37-520 con encoder Hall, 6 finales de carrera tipo RAMPS 1.4.
- Control propio: PID por eje a 200 Hz, cinemática directa/inversa, trayectorias movej/movel, puntos,
  programas `.rbt`, consola por **USB y Bluetooth** con el mismo protocolo.

Documentación del proyecto: `../docs/` (arquitectura, protocolo, seguridad, calibración, pruebas).

## 1. Compilar y subir

Con el entorno del proyecto (`..\scripts\setup_pc.ps1`), desde la raíz:

```powershell
.\scripts\build_all.ps1                               # compila todo (robot, t00..t11, diagnóstico, sim_native)
.\scripts\flash_test.ps1 -Env robot -Port COM5 -Fs    # sube el firmware y firmware/data (pide confirmación)
```

O con VS Code + PlatformIO abriendo **esta carpeta** (`firmware/`), o en la terminal:

```bash
pio run -e robot                 # compilar
pio run -e robot -t upload       # subir
pio run -e robot -t uploadfs     # subir data/ (puntos y programas) a LittleFS
pio device monitor               # consola 115200, LF
pio test -e native               # pruebas unitarias en el PC (necesita gcc)
pio run -e sim_native            # simulador SIL (el mismo firmware en el PC)
```

Si la subida falla: cierra el monitor (el puerto no puede estar abierto dos veces), mantén BOOT pulsado
durante «Connecting...» y comprueba que el cable USB es de datos. Con todo el cableado puesto suele fallar a veces
(«No serial data received», «Wrong boot mode»): reintentar, sale al 2.º o 3.er intento.

## 2. Entornos (`platformio.ini`)

| Entorno | Qué es |
|---|---|
| `robot` | firmware final |
| `t00_hello` … `t11_trajectory` | apps de prueba del hardware, en orden (`../docs/GUIA_PRUEBAS.md`) |
| `t01b_pines`, `t03b_identificar`, `t12_z_ciclo` | diagnóstico: señales al driver con polímetro · qué final va en cada GPIO · Z de final a final con PWM creciente |
| `native` | pruebas unitarias Unity en el PC (49) |
| `sim_native` | simulador SIL: el mismo control + planta simulada + servidor TCP `127.0.0.1:7777` |

Plataforma `espressif32@6.9.0` (Arduino core 2.0.17, API de LEDC `ledcSetup`/`ledcAttachPin`), librería
`madhephaestus/ESP32Encoder` (PCNT x4 por hardware). C++17 con `-Wall -Wextra -Werror`.

## 3. Pines

Fuente: `include/config.h` y `../docs/PINOUT.md` (los compara `pc/tests/test_coherence.py`). A partir de ellos se generan
`../docs/electronica/Pinout_completo_robot.pdf` (ESP-ELE-001 rev. B) y `Guia_montaje_electronica.pdf`
(`pc/cad_tools/electronica/pinout_docs.py`).

| Eje | PWM | IN1 | IN2 | ENC_A | ENC_B | Final MIN (home) | Final MAX | LEDC | Driver |
|---|---|---|---|---|---|---|---|---|---|
| J1 | 32 | 25 | 33 | 36 | 39 | 23 «J1 inicio» | 22 «J1 fin» | 0 | #1 canal A |
| J2 | 14 | 26 | 27 | 4 | 15 | 21 «J2 abajo» | 19 «J2 arriba» | 2 | #1 canal B |
| J3 | 16 | 5 | 17 | 34 | 35 | 18 «J3 inicio» | 13 «J3 fin» | 4 | #2 canales A+B en paralelo |

Pinza SG90: GPIO 2, LEDC 6 (50 Hz, 16 bits). Prohibidos: GPIO 0, 1, 3 y 12. 34–39 son solo de entrada,
sin pull-up. **Encoders y finales a 3,3 V, nunca a 5 V.** Finales: pulsado = BAJO (`LIMIT_ACTIVE_LOW 1`, medido el 08/11/2026). STBY de los drivers a VCC: **no hay corte de
potencia por software** (ver `../docs/SEGURIDAD.md`).

## 4. Estructura

```
include/  src/
  Hal.h                         interfaces de hardware (el control no incluye Arduino.h)
  Motor  Encoder  Esp32Hal  Esp32Transport  Esp32App   HAL del ESP32 y aplicación (tarea de control 200 Hz, core 1)
  SimHal  SimPlant  SimWorld  SimMain.cpp              HAL simulada, planta física y servidor TCP (sim_native)
  Axis  Pid  LimitSwitch.h  Gripper                    ejes: modos, rampa, PID, homing, calibración, seguridad
  Kinematics  Trajectory                               FK/IK, Jacobiano, zona prohibida; movej/movel/jog
  Robot                                                supervisor: estados, árbitro de canales, home all, stack
  Shell  CommandParser                                 protocolo de la consola (../docs/PROTOCOLO.md)
  Params  PointStore  ProgramRunner  Events            parámetros (NVS), puntos (CSV), programas (.rbt), eventos
  config.h  geometry.h                                 pines y constantes · geometría extraída del CAD
data/        points.csv, programs/*.rbt (EJEMPLO) → LittleFS con uploadfs
test/        pruebas Unity (native)
test_apps/   t00..t11 + diagnóstico (t01b, t03b, t12) + TestKit.h
tools/       native_env.py (gcc para native/sim_native), log_stream.py (antiguo: usar «robotctl log»)
```

Detalle de capas, hilos y máquina de estados: `../docs/ARQUITECTURA.md`.

## 5. Primer uso (resumen)

Todo arranca **deshabilitado**. Antes del firmware final, haz las pruebas t00–t11 (`../docs/GUIA_PRUEBAS.md`)
y la calibración (`../docs/CALIBRACION.md`). Después, en la consola o con `pc\` (`robotctl`, GUI):

```
ping                  -> ok pong
en                    habilita (control para este canal)
home all              J1, J3, postura segura, Z   -> evt robot homeall_done
speed 30
movej 175 60 40       -> ok t=...   ... evt robot move_done settled=1
p save c1             guarda el punto
prog run demo_stack   tarea de apilado de EJEMPLO
estop                 parada de emergencia (cualquier canal) · clear para salir
```

Lista completa de órdenes, errores y eventos: `../docs/PROTOCOLO.md`.

## 6. Valores provisionales

Los parámetros marcados `TODO(HW)` o `EJEMPLO` en `include/geometry.h`, `include/Gripper.h` y
`src/Params.cpp` (reducción, encoder, husillo, homeoff, límites de J1/J3, pinza) se ajustan en el robot:
lista en `../docs/PENDIENTES_HW.md`. J1 trabaja en la ventana entre los finales de la tapa de la base
(`../cad/Tapa_Base`): `homeoff` 153,6°, límites 157,6°–192,7° (D17, `../docs/CALIBRACION.md` §5).
