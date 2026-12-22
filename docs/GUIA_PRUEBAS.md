# Guía de pruebas con el robot real

Paso a paso para el día de las pruebas. **Lee antes `docs/SEGURIDAD.md`.** Cada prueba es una app de
`firmware/test_apps` que se sube con:

```powershell
.\scripts\flash_test.ps1 -Env t00_hello -Port COM5      # pide escribir SUBIR; abre el monitor serie
```

Haz las pruebas **en orden**: cada una valida lo que necesita la siguiente. Anota el resultado en
`docs/pruebas/registro_pruebas.md` (y los ficheros `datos/raw/...` que salgan). Las apps que mueven un
motor piden escribir `si` antes de cada movimiento y limitan el PWM a 0,35.

## Material
- Fuente de 12 V con interruptor a mano · cable USB de datos · calibre, transportador y regla.
- PC con el entorno (`.\scripts\setup_pc.ps1`) y la lista `docs/cad/tapa_base_checklist_antes_de_imprimir.md` si se monta la tapa.

## Pruebas

| # | App | Mueve | Qué hacer | PASS | Sale |
|---|---|---|---|---|---|
| 0 | `t00_hello` | no | banner; enviar una línea por USB y otra por BT («Robot-SCARA») | llegan las dos y el reset no es `BROWNOUT` | — |
| 1 | `t01_motors` | **sí**, eje libre | `a j1`, `f`, `b`, `r` en cada eje | cada motor gira en los dos sentidos sin ruidos ni calentarse | `minduty` aproximado |
| 2 | `t02_encoders` | no (a mano) | `v`; girar cada eje a mano; `d <eje>` girando en positivo | cuentas en los dos sentidos y > 4 por giro; signo anotado | — |
| 3 | `t03_limits` | no (a mano) | `w` (asistente), pulsar cada final cuando lo pida | al pulsar cambia **solo** su entrada; recomendación de `LIMIT_ACTIVE_LOW` | polaridad, cables cruzados |
| 4 | `t04_motor_encoder_dir` | **sí**, pulso corto | `p <eje>` y responder si se movió en positivo | PWM + → cuentas + → sentido + | `motdir`, `encdir` |
| 5 | `t05_gripper` | servo | `u` hasta los topes, `cfg`, `b` | barrido sin forzar en los topes | `gripcal`, `gripcfg`, abierta/cerrada |
| 6 | `t07_calibration` | **sí**, MIN↔MAX | `a <eje>`, `c <recorrido>`, `g` | `cal_done`; `cpu` razonable (J1 ≈ 11 cuentas/°, J2 ≈ 165 cuentas/mm con los valores de EJEMPLO) | `cpu`, `travel`, límites |
| 7 | `t06_homing` | **sí** | `a <eje>`, `h`, después `n 10` | todos terminan y \|desplazamiento\| máx. < 0,5 unidades | repetibilidad (tabla `H,`) |
| 8 | `t08_pid_step` | **sí**, escalón relativo | `a <eje>`, `pid ...`, `s 10` | sobreoscilación < 10 %, sin calado ni `follow_err` | `kp ki kd`; CSV `S,` |
| 9 | `t09_bluetooth` | no | `ping` desde el PC (`robotctl latency --port COMx`), `hm` + `hb` | latencia medida; el jog simulado se para al dejar de mandar `hb` | latencia BT |
| 10 | `t10_kinematics_hw` | **sí** | `en`, `home all`, `t live`, `dis` y mover a mano; `t ikgo x y z` | TCP medido con regla a < 2 mm de la FK | puntos `K,` |
| 11 | `t11_trajectory` | **sí** | `en`, `home all`, `speed 20`, `t rec`, `movej`/`movel` | error de seguimiento dentro de lo previsto (`informe/tablas/trayectorias.md`) | CSV `T,` |
| 12 | `robot` | **sí** | firmware final (+ `-Fs` para subir `firmware/data`); GUI: `.\scripts\run_gui.ps1 -Port COM5` | enseñar puntos, `prog run home_and_park`, tarea de apilado | `points.csv`, vídeo |

Antes de t06 (homing) con Z baja y J2 sin calibrar: **sube Z a mano** (zona de choque de los motores, D07).

## Pruebas auxiliares (diagnóstico)

| App | Mueve | Para qué | Comandos |
|---|---|---|---|
| `t01b_pines` | no (salida del driver solo con `out±`) | medir con el polímetro que IN1/IN2/PWM llegan al driver | `a <eje>`, `in1`, `in2`, `pwm`, `0`; `out+`/`out-` **solo con el motor desconectado** |
| `t03b_identificar` | no | finales conectados al azar: dice qué GPIO salta al accionar cada uno a mano y la polaridad | `s` resumen, `r` reposo, `v` vivo |
| `t12_z_ciclo` | **sí**, Z de final a final | recorrido de Z en cuentas y velocidad a cada PWM (hasta 0,95) | pulsar a mano los dos finales de J2 para armar; `c [pwm_max] [paso] [pwm_ini]`; `x` para |
| `t13_z_tope` | **sí**, Z hasta arriba | subir Z al final «J2 arriba» y bajar unos mm | `u [mm] [cuentas_rapidas]` |
| `t14_j3_dinamica` | **sí**, J3 hasta PWM 0,95 | velocidad máxima y rampas de J3 | `go 0.35` y después `go 0.95` |
| `t15_dueto` | **sí**, J2 y J3 | coreografía (Z casi arriba al empezar); sin ejecutar aún | `go suave` y después `go` |
| `t16_servo_rango` | solo el servo (suelto) | recorrido real del SG90 en grados y pulso con el que montar la pinza cerrada; `diag` si casi no se mueve | `c`, `+`/`-` hasta cada tope, `min`, `max`, `g <a> <b>` (transportador de `docs/mapa_mesa/`), `sent a\|h`, `r`, `monta` |

`t01_motors` admite además `f/b [pwm] [s]` (hasta 3 s), `nostall`/`stall` y `vmax <pwm>`. Para pasar de PWM 0,35
hay que compilarla con `-DTEST_APP_MAX_DUTY_OVERRIDE=0.6f` (como mucho 0,6). `t12_z_ciclo` llega a 0,95 por sí
sola, porque solo mueve Z entre sus finales.

## Después de cada sesión
1. `python -m robotctl params pull --port COM5` (copia de los parámetros).
2. `save` en el robot si los parámetros son buenos.
3. Métricas de los ensayos: `.\scripts\run_analysis.ps1 -Step datos\raw\<fichero>.csv`.
4. Rellena `docs/pruebas/registro_pruebas.md` y tacha lo hecho en `docs/PENDIENTES_HW.md`.
