# Registro de pruebas con el robot real

Una fila por prueba (orden de `docs/GUIA_PRUEBAS.md`). Resultado: PASS / FALLO / PARCIAL. Anota los valores
obtenidos y el fichero de datos (`datos/raw/...`). Después pasa los valores a `docs/PENDIENTES_HW.md` y al robot (`set` + `save`).

Fecha: ____ · Firmware (`ver`): ____ · Fuente: ____ V · Personas: ____

| # | Prueba | Fecha | Resultado | Valores obtenidos | Datos | Observaciones |
|---|---|---|---|---|---|---|
| 0 | t00_hello (USB, BT, reset) | | | motivo de reset: | | |
| 1 | t01_motors J1 / J2 / J3 | 02/11/2026 · 08/11/2026 | **J1, J2, J3 PASS** | J1 gira en los dos sentidos con ±0,25 · **J2** (driver 1 canal B): +1470 / −1418 cuentas en 1 s a ±0,35; 3 s a 0,35 ≈ 4 650–4 960 cuentas · **J3** (driver 2 A+B en paralelo, motor suelto, sin codo ni correa): +1080 / −955 cuentas en 1 s a ±0,25 · minduty: sin medir; **J2 no arranca con 0,25** (0 cuentas en 0,3 s), sí con 0,35 | `datos/raw/consola/sesion.log` (08/11) | 08/11: J2 y J3 cambian de driver respecto al PDF (J2 → driver 1 canal B, J3 → driver 2; ver `PINOUT.md`). t01 ampliado: `f/b [pwm] [s]` (pwm topado a 0,35, hasta 3 s), `nostall`/`stall` y cuentas de los 3 encoders cada 100 ms durante el pulso. Diagnóstico nuevo `t01b_pines` (niveles fijos de IN1/IN2/PWM sin girar; `out+/out-` solo con el motor desconectado) |
| 2 | t02_encoders J1 / J2 / J3 | 02/11/2026 · 08/11/2026 | **J1, J2, J3 PASS** | J1 cuenta en los dos sentidos (−12 233 … +549 girando a mano) · 08/11: J1 −55, J2 −59/+34, J3 −65/+11 girando a mano · cuentas/vuelta: sin medir | | Encoder J1: VCC 3V3, GND, C1 → SVP (36), C2 → SVN (39), sin pull-ups externos. Ojo: EN está al lado de SVP (ver incidencias). Encoders J2 (4/15) y J3 (34/35) estaban **cruzados** entre sí: ver incidencias |
| 3 | t03_limits (6 finales) | 08/11/2026 · 01/12/2026 | **J1, J2 PASS** (con `t03b_identificar`) · **J3: conectados y respondiendo (01/12)**: el límite antihorario baja el GPIO 18 y el horario el 13 (corregido en `config.h`: inicio 13 / fin 18); falta `t03` con los 6 · **J1 fin (22) lee pulsado en reposo (01/12)** | **LIMIT_ACTIVE_LOW = 1** (reposo ALTO, pulsado BAJO) · J1 inicio 23, J1 fin 22, J2 abajo 21, J2 arriba 19 (tras cambiar 21↔23) | `datos/raw/consola/sesion.log` (08/11) | Conectados al azar e identificados a mano. **Ciclo de Z (`t12_z_ciclo`) PASS**: recorrido entre finales ≈ 383 000 cuentas; a 0,95, 65 s subiendo y 58 s bajando (≈ 6 000 c/s); a 0,35, 207 s |
| 4 | t04_motor_encoder_dir | 02/11/2026 · 08/11/2026 | J1, J2 PASS · J3 pendiente (sin codo ni correa) | **J1: motdir = −1, encdir = −1** · **J2: motdir = −1, encdir = −1** (los dos guardados en NVS con `g`) | `datos/raw/consola/sesion.log` (08/11) | J2: con motdir = 1 el PWM positivo **baja** Z (observado: −PWM sube) y da cuentas +; `p j2 0.35` → +473 crudas, «n», `g`; comprobación: mismo pulso → −448 crudas (motor invertido). t04 ampliado: `p <eje> [pwm]` (J2 no arranca con 0,25). J1 montado (piñón en la corona), sin finales: t04 compilado con `-DLIMIT_ACTIVE_LOW=1`. 1.er pulso +0,25 0,3 s → base horaria, +409 cuentas; tras guardar, 2.º pulso → antihoraria, −390 cuentas (comprobado). Al arrancar el motor salió basura en la línea serie (posible ruido) |
| 5 | t05_gripper | | | us0 = · us180 = · min/max = · abierta/cerrada = | | |
| 6 | t07_calibration J1 / J2 / J3 | | | cpu J1 = · J2 = · J3 = · recorridos: | | |
| 7 | t06_homing (10 repeticiones) | | | desplazamiento máx. J1 / J2 / J3: | | |
| 8 | t08_pid_step J1 / J2 / J3 | | | kp ki kd · sobreoscilación · t establec.: | | |
| 9 | t09_bluetooth | | | latencia media / p95: | | |
| 10 | t10_kinematics_hw | | | error TCP con regla (máx.): | | |
| 11 | t11_trajectory | | | error de seguimiento máx. / RMS: | | |
| 12 | robot: home_and_park + apilado | | | tiempo de ciclo · cubos apilados: | | |

## Incidencias

| Fecha | Qué pasó | Causa | Solución |
|---|---|---|---|
| 02/11/2026 | El CP2102 no tenía puerto COM (error 28) | Faltaba el driver de Silicon Labs | Instalado `CP210x Universal Windows Driver` → COM3 |
| 02/11/2026 | esptool: «Failed to communicate with the flash chip» (ID 0xffffff), no se podía subir nada | Algo del cableado de la protoboard (con la placa suelta, la flash responde: ID 5e/4016, 4 MB) | Recableado; con GND, 3V3 y los pines de los drivers 1 la flash responde. Vigilar al añadir cables: P12, CMD, SD0–SD3 y CLK deben quedar libres |
| 02/11/2026 | Al conectar el encoder de J1: «No serial data received» y después 133 `POWERON_RESET` seguidos al girar el motor | Muy probablemente el cable C1 en **EN** (pin contiguo a SVP): cada pulso del encoder reiniciaba la placa (VCC–GND del encoder medía MΩ, sin corto) | C1 recolocado en SVP: 1 solo arranque y el encoder cuenta |
| 02/11/2026 | `pio device monitor` con `--filter log2file` no entregaba las órdenes a la placa | Sin aclarar (con pyserial directo las órdenes funcionan) | Las órdenes se envían con un script pyserial y se ven en un visor del registro |
| 08/11/2026 | En este PC, de nuevo el CP2102 con el error 28 | Faltaba el driver de Silicon Labs | `pnputil /add-driver silabser.inf /install` (elevado) y reconectar el USB → **COM12** |
| 08/11/2026 | J2 y J3: los pulsos de t01 daban 0 cuentas y `stall`, aunque los motores giraban | **Encoders de J2 y J3 cruzados**: el encoder del motor J3 iba a GPIO 4/15 (los de J2) y el de J2 a 34/35. Se vio imprimiendo las cuentas de los 3 encoders durante un pulso de J3: contaba la columna de J2 | Intercambiados los pares C1/C2 en la ESP32. Antes se descartaron alimentación, señales IN1/IN2/PWM (`t01b_pines`) y el canal B del driver (−12 V entre BO1 y BO2 con el motor suelto) |
| 08/11/2026 | La subida falla de forma intermitente («No serial data received», «TX path down») | Sin aclarar; aparece desde que se cablearon el driver 2 y los encoders de J2/J3 (posible ruido o pines de arranque 5/15 con carga) | Reintentar: sube al 2.º o 3.er intento. Si se agrava, mantener BOOT pulsado durante «Connecting…» |
| 08/11/2026 | Z (J2) cede: el soporte de plástico se deforma con la fuerza del motor | Rigidez de la pieza impresa | No se corrige por ahora: error de posición de Z por holgura. Tenerlo en cuenta en t07/t08 y al apilar |
