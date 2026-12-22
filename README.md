# SCARA R-P-R robot arm with three closed-loop DC joints

Group project for **Robot Control Architectures** (Universidad Carlos III de Madrid). A three-joint SCARA arm,
designed and built from scratch, picks three cubes from a table and stacks them.

<p align="center"><img src="informe/report_v2/fig/photo_robot.jpg" alt="The robot on the table" width="420"></p>

- **J1** base (revolute) · **J2** vertical column, Z (prismatic, lead screw) · **J3** elbow (revolute, GT2 belt) ·
  rack-and-pinion gripper with an SG90 servo.
- **ESP32 DevKitC (38 pins)**, 2 × TB6612FNG, 3 × JGB37-520 12 V gearmotors with Hall encoders, 6 limit switches.
- **Firmware (C++17, PlatformIO):** one PID with feedforward per joint at 200 Hz, forward/inverse kinematics, joint
  and Cartesian trajectories, homing on limit switches, safety supervisor, points and programs stored on the board,
  one text protocol over USB.
- **PC (Python 3.11):** `robotctl` console and library, teach pendant (Tkinter) with a 3D twin, firmware-in-the-loop
  simulator, Python simulator, analysis scripts and the script that draws the figures of the report.

The technical report is [`informe/report_v2/build/Report.pdf`](informe/report_v2/build/Report.pdf) (English, 10 pages
plus annexes). Most internal documents are in Spanish.

> **Resumen en español.** Robot SCARA R-P-R de tres ejes de corriente continua en lazo cerrado, diseñado desde cero
> por un equipo de alumnos de la UC3M: CAD e impresión 3D, electrónica con ESP32, firmware propio (PID con
> anticipación a 200 Hz, cinemática, homing, seguridades) y software de PC (consola, interfaz de enseñanza, simulador).
> Este repositorio contiene el firmware cargado en el robot, el software de PC, el CAD, el informe técnico con los
> datos que usa y las guías de montaje, cableado, calibración y pruebas. Cómo compilar, simular y probar: apartados
> «Quick start» y siguientes. Estado y limitaciones: apartado «Status and known limitations».

## Repository layout

| Folder | Contents |
|---|---|
| `firmware/` | PlatformIO project: robot firmware (`robot`), hardware test programs `t00`–`t17` (`test_apps/`), Unity tests (`native`), PC build used as simulator (`sim_native`), example points and programs (`data/`) |
| `pc/` | `robotctl` (console/library), `gui` (teach pendant and twin), `sim` (simulators), `analysis`, `cad_tools`, `config`, `tests` |
| `scripts/` | PowerShell entry points (setup, build, test, flash, simulator, GUI) and `consola/`: the Python scripts that ran the measurements and the stacking task |
| `cad/` | Solid Edge parts, STEP exports, final assembly (`Ensamblaje_Final/`), redesigned parts with print-ready files, STL and sliced plates (`Impresion/`) |
| `docs/` | Architecture, protocol, kinematics, safety, calibration, test guide, pin map, wiring PDFs, assembly instructions, drawings, printing plan, bill of materials |
| `informe/` | Technical report: LaTeX sources, figures and the final PDF (`report_v2/`) |
| `datos/` | Raw logs of the robot that the report uses (sessions of 8 and 13 December 2026) |

Where to look first:

| Topic | Document |
|---|---|
| Assembly (24 steps) | [`docs/montaje/Montaje_SCARA.pdf`](docs/montaje/Montaje_SCARA.pdf) |
| Wiring and pinout | [`docs/PINOUT.md`](docs/PINOUT.md), [`docs/electronica/Pinout_completo_robot.pdf`](docs/electronica/Pinout_completo_robot.pdf), [`docs/electronica/Guia_montaje_electronica.pdf`](docs/electronica/Guia_montaje_electronica.pdf), [`docs/electronica/Cableado_por_grupos.pdf`](docs/electronica/Cableado_por_grupos.pdf) |
| Calibration | [`docs/CALIBRACION.md`](docs/CALIBRACION.md) |
| Safety (read before powering the robot) | [`docs/SEGURIDAD.md`](docs/SEGURIDAD.md) |
| Hardware bring-up, test by test | [`docs/GUIA_PRUEBAS.md`](docs/GUIA_PRUEBAS.md) |
| Bill of materials | [`docs/BOM/BOM.xlsx`](docs/BOM/BOM.xlsx) (prices), [`docs/BOM.csv`](docs/BOM.csv) (full part list) |
| Drawings (36 A3 sheets) | [`docs/anexo_planos/Anexo_Planos_SCARA.pdf`](docs/anexo_planos/Anexo_Planos_SCARA.pdf) |
| 3D printing plan | [`docs/impresion/plan_impresion.md`](docs/impresion/plan_impresion.md) |
| Code guide | [`docs/GUIA_CODIGO.md`](docs/GUIA_CODIGO.md), [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md), [`docs/PROTOCOLO.md`](docs/PROTOCOLO.md), [`docs/KINEMATICS.md`](docs/KINEMATICS.md) |
| State of the robot on 13/12/2026 | [`docs/ESTADO_2026-12-13.md`](docs/ESTADO_2026-12-13.md) |

## Requirements

- Windows 10/11 with PowerShell (the entry scripts are `.ps1`; the Python code and PlatformIO also run elsewhere).
- **Python 3.11** (developed with 3.11.9). Dependencies are pinned in [`pc/requirements.txt`](pc/requirements.txt);
  the optional CAD tools use [`pc/requirements-cad.txt`](pc/requirements-cad.txt).
- **PlatformIO Core 6.2.0** (installed by `requirements.txt`), platform `espressif32@6.9.0` (Arduino core for ESP32)
  and library `madhephaestus/ESP32Encoder@0.11.8`, both pinned in [`firmware/platformio.ini`](firmware/platformio.ini).
- **gcc** for the unit tests and the simulator on the PC (`winget install BrechtSanders.WinLibs.POSIX.UCRT`).
- **LuaLaTeX** (MiKTeX or TeX Live) only to rebuild the report; fonts Libertinus and DejaVu.

## Quick start (no robot needed)

```powershell
.\scripts\setup_pc.ps1          # Python 3.11 virtual env in pc\.venv with the pinned packages (add -Cad for the CAD tools)
.\scripts\test_all.ps1          # firmware unit tests (Unity) + simulator build + PC tests (pytest)
.\scripts\run_sim.ps1           # firmware-in-the-loop simulator on socket://127.0.0.1:7777
.\scripts\run_gui.ps1           # in another console: teach pendant connected to the simulator
```

The console works against the simulator or the robot (from `pc/`, with the virtual env):

```powershell
python -m robotctl --port socket://127.0.0.1:7777 monitor     # interactive console (simulator)
python -m robotctl --port COM5 send "status"                   # robot on USB
python -m robotctl ports                                       # list serial ports
```

## Build and flash the firmware

```powershell
.\scripts\build_all.ps1 -Only robot,sim_native         # build without uploading
.\scripts\flash_test.ps1 -Env robot -Port COM5 -Fs     # upload firmware and firmware\data (asks for confirmation)
```

or, from `firmware/` with PlatformIO:

```bash
pio run -e robot                # build
pio run -e robot -t upload      # upload the firmware
pio run -e robot -t uploadfs    # upload points and programs (LittleFS)
pio device monitor              # console, 115200 baud, LF
pio test -e native              # unit tests on the PC
pio run -e sim_native           # firmware-in-the-loop simulator
```

If the upload fails: close the serial monitor, hold BOOT during "Connecting..." and use a data USB cable.
**Before powering the robot read [`docs/SEGURIDAD.md`](docs/SEGURIDAD.md):** the STBY pins of the drivers are tied to
VCC, so the software cannot cut motor power; the real stop is the 12 V supply switch.

## Pin map

Source of truth: `firmware/include/config.h` (checked against `docs/PINOUT.md` by `pc/tests/test_coherence.py`).

| Axis | PWM | IN1 | IN2 | ENC_A | ENC_B | Switch MIN (home) | Switch MAX | LEDC | Driver |
|---|---|---|---|---|---|---|---|---|---|
| J1 | 32 | 25 | 33 | 36 | 39 | 23 | 22 | 0 | driver 1, channel A |
| J2 | 14 | 26 | 27 | 4 | 15 | 21 | 19 | 2 | driver 1, channel B |
| J3 | 16 | 5 | 17 | 34 | 35 | 18 | 13 | 4 | driver 2, channels A+B in parallel |

Gripper servo: GPIO 2 (LEDC channel 6). Limit switches are active-low with internal pull-ups (pressed = LOW).

## Tests

```powershell
.\scripts\test_all.ps1
```

or by hand: `pio test -e native` in `firmware/` (54 test cases) and `python -m pytest -q -m "not slow"` in `pc/`.
No test opens a serial port: they use the simulators on local TCP. The PC tests also run against the compiled
firmware simulator when `pio run -e sim_native` has been built. Some documentation-consistency tests are skipped
because the documents they check are not part of this repository.

## Stacking task and measurement scripts

`scripts/consola/` holds the scripts that were run on the robot: `apilar.py` (the stacking task), `movel_demo.py`
(straight-line demo), `subir_programas.py` (stores the programs on the board), `ensayos.py` and `trio_largo.py`
(measurements of the report) and the tuning helpers. They talk to the port given on the command line; nothing in
this repository moves the robot unless a script is started on purpose.

## Rebuilding the report

```powershell
pc\.venv\Scripts\python.exe -B informe\report_v2\build.py             # BOM tables + LuaLaTeX (3 passes)
pc\.venv\Scripts\python.exe -B informe\report_v2\build.py --figures   # also redraws the figures from datos\raw
```

Details, and the source of every figure, in [`informe/report_v2/LEEME.md`](informe/report_v2/LEEME.md). Open items of
the report: [`informe/report_v2/MISSING.md`](informe/report_v2/MISSING.md).

## Status and known limitations

Measured on the robot on 13/12/2026 (sources: the report and `docs/ESTADO_2026-12-13.md`):

- The three joints run in closed loop and the robot stacked three cubes: 119 s at 100 % speed and 165 s at 60 %.
  The run was launched from the PC with `scripts/consola/apilar.py`; the programs stored on the board were read
  back but not executed on the robot.
- Measured travel: J1 150.6–200.7°, Z 12–246.6 mm, J3 −110.4…+76.9°. Profile speeds: J1 40 °/s, Z 4 mm/s, J3 49 °/s.
  Z is the slow axis and is moving during most of the task.
- Homing repeatability: J1 and J3 within 0.04°, Z within 0.20 mm (Z homes on its upper switch).
- Budget 162.47 EUR.

Limitations:

- The scale of J1 (counts per degree) is the theoretical one; it was not checked against an external measurement.
- Tool positions come from the encoders through the forward kinematics, not from an external measurement.
- Bluetooth is implemented in the firmware but was not used or tested on the final robot (USB only).
- The tracking and three-axis measurements of the report were taken with the gains from simulation; the gains tuned
  on the robot for J1 and Z were stored afterwards and used in the good stacking run.
- The drivers cannot be disabled by software (STBY tied to VCC).
- Part of the analysis package (`pc/analysis/build_results.py`, `check_final.py` and the scripts that call them)
  was written for an earlier report and slide deck that are not in this repository.
- The part generators `pc/cad_tools/accionador_j1_v3.py`, `pinza_carcasa_v2_3.py` and `pinza_tapa_v2_4.py` import
  older design modules that are not in this repository, so they do not run as they are; their results are in `cad/`.
- Remaining hardware items: [`docs/PENDIENTES_HW.md`](docs/PENDIENTES_HW.md).

## Authors

Adrián González · Ainara Fernández · María Reyes Verde · Sergio Álvarez (Universidad Carlos III de Madrid).
Part of the code, tools and documentation was produced with the assistance of an AI coding tool, as stated in the
AI-use annex of the report.

## License

No license has been chosen yet: see [`LICENSE_PENDIENTE.md`](LICENSE_PENDIENTE.md). Until one is added, all rights
are reserved by the authors.
