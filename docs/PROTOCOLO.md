# Protocolo de la consola

Lo implementan `firmware/src/Shell.cpp` (robot y SIL), `pc/sim/fake_robot.py` (simulador Python) y lo
usa `pc/robotctl` (PC). La transcripción `pc/tests/data/golden_transcript.txt` la cumplen los dos
simuladores (`pc/tests/test_golden.py`).

## 1. Transporte

| Canal | Dónde | Notas |
|---|---|---|
| `usb` | USB del DevKit, 115200 baudios, 8N1 | El mismo cable programa el ESP32. robotctl no toca DTR/RTS al abrir (no reinicia la placa). |
| `bt` | Bluetooth clásico SPP, nombre `Robot-SCARA` | En Windows aparece como un puerto COM («Estándar a través de vínculo Bluetooth»). |
| `tcp` | Solo simuladores: `socket://127.0.0.1:7777` | El 1.er cliente es `usb`, el 2.º `bt`, el 3.º `tcp`. |
| `prog` | Interno: líneas de un programa en ejecución | — |

## 2. Formato de línea

ASCII, una orden por línea terminada en `\n` (se ignora `\r`). **Máximo 120 caracteres** (`err TOO_LONG`).

```
petición     [#id ]orden arg1 arg2 ...
respuesta    [#id ]ok [clave=valor ...]          o   [#id ]err CODIGO texto
información  # texto                              (antes de la respuesta, p. ej. 'status', 'p list')
evento       evt <fuente> <nombre> [args]         (asíncrono, a todos los canales)
telemetría   D,t_ms,q1,q2,q3,r1,r2,r3,u1,u2,u3,x,y,z,state
```

- `#id` (entero) es opcional; si se envía, la respuesta lo repite. robotctl siempre lo usa, para casar respuestas en paralelo.
- Las líneas que empiezan por `# `, `//` o `;` se ignoran (comentarios).
- Números con punto decimal. Unidades: grados (J1, J3), mm (J2, cartesianas), ms.
- `clave=valor`: valores numéricos o palabras; entre comillas si llevan espacios.

## 3. Control del robot (un solo canal manda)

| Clase | Órdenes | Regla |
|---|---|---|
| Lectura (`RO`) | `ping`, `status`, `pos`, `get`, `p list`, `prog list`... | Cualquier canal, siempre. |
| Control (`CTRL`) | `en`, `movej`, `jog`, `set`, `grip`, `home`... | El primer canal que manda una toma el control (`evt ctrl taken <canal>`). Los demás reciben `err NOT_CONTROLLER`. |
| Manual (`MANUAL`) | Las de control salvo `dis`, `clear`, `hb`, `reset` | Rechazadas con `err BUSY` mientras corre un programa. |
| Siempre (`ANY`) | `stop`, `estop`, `release` | Cualquier canal, en cualquier estado. |

El control se libera con `release`, tras **5 s sin órdenes** con el robot parado, o al perder el canal.
Si se pierde el canal que manda con el robot en marcha: parada controlada y `evt robot bt_lost <canal>`.

## 4. Órdenes

`<eje>` = `j1 | j2 | j3`. Movimientos: responden `ok t=<s>` (duración prevista) al **aceptar**; el
final llega como `evt robot move_done settled=<0|1>`.

### Diagnóstico y estado
| Orden | Respuesta / efecto |
|---|---|
| `ping` | `ok pong` |
| `ver` · `info` | versión; motivo del último reset, heap, estado BT, uptime, canal que manda |
| `help` | lista de órdenes (líneas `#`) |
| `status` | `ok state=<estado> homed=1,1,1 ctrl=<canal> speed=<%> prog=<nombre>` + una línea `#` por eje |
| `mode` | estado de la máquina de estados |
| `pos` | `ok j1= j2= j3= x= y= z=` |
| `enc` · `lim` | cuentas crudas · estado de los 6 finales |
| `selftest` | comprobaciones sin mover (`ok pass= fail=`) |
| `log [n]` | últimos eventos con su instante |

### Habilitación y paradas
| Orden | Efecto |
|---|---|
| `en [eje\|all]` | habilita manteniendo la posición |
| `dis [eje\|all]` | motores libres (también cancela programa y homing) |
| `stop` | deceleración controlada; para programas, jog y homing |
| `estop` | **parada de emergencia**: motores libres al instante → estado `ESTOP` |
| `clear` | `ESTOP`/`FAULT` → `DISABLED` |
| `release` | libera el control del canal |
| `reset` | reinicia el controlador |

### Movimiento
| Orden | Efecto |
|---|---|
| `home <eje\|all>` | homing contra el final MIN; `all` = secuencia segura (D08): J1, J3, postura segura, J2 → `evt robot homeall_done` |
| `cal <eje> <recorrido>` | calibración MIN↔MAX (cpu, signo, límites) → `evt <eje> cal_done` (solo firmware/SIL) |
| `movej <j1> <j2> <j3>` | articular sincronizado, perfil trapezoidal |
| `movel <x> <y> <z>` | lineal cartesiano (mismo codo que la posición actual) |
| `move <eje> <pos>` · `rel <eje> <delta>` | un solo eje (absoluto / relativo) |
| `speed [1..100]` | velocidad global en % de `vmax`/`amax` |
| `jog <eje> <v>` | jog articular, `v` ∈ [−1, 1] × vmax; **hombre muerto 300 ms** (repetir `jog` o `hb`) |
| `jogc <vx> <vy> <vz>` | jog cartesiano en mm/s (necesita homing) |
| `hb` | latido del hombre muerto |
| `pwm <eje> <duty> [ms]` | lazo abierto, caduca (500 ms por defecto, 2000 máx.) → `evt <eje> pwm_done` |
| `zero <eje> [valor]` | la posición actual pasa a valer `valor` |

### Cinemática y geometría
| Orden | Respuesta |
|---|---|
| `fk [j1 j2 j3]` | `ok x= y= z= phi= det=` (sin argumentos: la posición actual) |
| `ik <x> <y> <z> [+\|-\|auto]` | `ok j1= j2= j3= codo=+` o `err UNREACHABLE/SINGULAR/OUT_OF_RANGE/KEEP_OUT` |
| `geom [clave valor]` | `ok L1= L3= z0= rmin= rmax=` |

### Puntos con nombre (`firmware/data/points.csv`)
Nombres de 1 a 15 caracteres `[A-Za-z0-9_]`.

| Orden | Efecto |
|---|---|
| `p save <n>` | guarda la posición actual (y la pinza si está activa); necesita homing |
| `p go <n> [dz]` | movej al punto (+dz mm en Z) |
| `p gol <n> [dz]` | movel al punto (+dz) |
| `p list` | una línea `# nombre,j1,j2,j3,pinza` por punto |
| `p put <n> <j1> <j2> <j3> [pinza]` · `p del <n>` · `p ren <n> <nuevo>` | alta, baja y renombrado |

### Programas (`firmware/data/programs/*.rbt`)
| Orden | Efecto |
|---|---|
| `prog list` · `prog cat <n>` · `prog status` | listado (`# nombre.rbt bytes`) · texto numerado · `ok state=IDLE\|RUNNING\|PAUSED name=` |
| `prog put <n>` | `ok ready`; después, las líneas del programa y una línea con `.` → `ok bytes=N` o `err SYNTAX ...` |
| `prog run <n>` | ejecuta → `evt prog start`, `evt prog line <k>`, `evt prog done` o `evt prog error line= err=` |
| `prog pause` · `prog resume` · `prog stop` · `prog del <n>` | — |
| `stack <prefijo> <n> <destino> <altCubo> [aprox]` | genera y ejecuta el apilado de `<prefijo>1..n` sobre `<destino>` |

Lenguaje `.rbt`: cualquier orden de la consola, una por línea, más `loop N` / `endloop` (hasta 4 niveles),
`wait <ms>`, `call <programa>` (hasta 4 niveles) y `end`. Comentarios `//`, `;`, `#`. Máximo 3072 bytes.
Cada movimiento se espera a que termine antes de la línea siguiente. `robotctl` comprueba la sintaxis
antes de subir (`pc/robotctl/programs.py`, misma regla que `ProgramRunner::checkSyntax`).

### Pinza
| Orden | Efecto |
|---|---|
| `grip <grados\|open\|close>` | mueve el servo (dentro de `gripcfg`) → `ok deg= us=` |
| `gripus <us>` | pulso directo 400..2600 µs |
| `gripcfg <min> <max>` · `gripcal <us0> <us180>` · `gripoff` | límites mecánicos · calibración de pulsos · sin señal |

### Parámetros
| Orden | Efecto |
|---|---|
| `pid <eje> [kp ki kd]` | ver / ajustar |
| `set <eje\|grip\|geom> <clave> <valor>` · `get <eje\|grip\|geom>` | un parámetro (con límites; `err OUT_OF_RANGE`) · todos |
| `params` | todos como líneas `set ...` (lo usa `robotctl params pull`) |
| `save` · `load` · `defaults` | flash (NVS) · recargar · valores por defecto sin guardar |

Claves por eje (`get j1` las lista): `kp ki kd imax maxduty minduty db vmax amax ff homeduty homeslow
homeoff softmin softmax soft cpu motdir encdir travel ...`. Geometría (`geom`): `cartvmax cartamax
homesafe homesafe3 zlift speed singular keepxmin keepxmax keepymin keepymax keepz`.

### Telemetría
`stream <ms|off>` → `ok cols=D,t_ms,q1,q2,q3,r1,r2,r3,u1,u2,u3,x,y,z,state`. `q` = posición medida,
`r` = referencia, `u` = PWM (−1..1). Las apps de prueba añaden líneas `S,` (escalón), `T,` (trayectoria),
`H,` (homing) y `K,` (cinemática); `robotctl log` las guarda todas.

## 5. Códigos de error

| Código | Significado |
|---|---|
| `DISABLED` | robot o eje deshabilitado |
| `FAULT` · `ESTOP` | fallo o parada de emergencia activos (usar `clear`) |
| `BUSY` | movimiento, homing o programa en curso |
| `NOT_HOMED` · `NOT_CALIBRATED` | falta el homing · eje sin calibrar |
| `OUT_OF_RANGE` | fuera de límites (articulares o de un parámetro) |
| `UNREACHABLE` · `SINGULAR` · `KEEP_OUT` | fuera del espacio de trabajo · θ3 ≈ 0°/±180° · TCP en la zona prohibida sobre la base |
| `LIMIT` | final de carrera pulsado en ese sentido |
| `BAD_ARG` · `UNKNOWN_CMD` · `TOO_LONG` · `SYNTAX` | argumentos · orden desconocida · línea > 120 · error en un programa |
| `NOT_CONTROLLER` | otro canal tiene el control |
| `NOT_FOUND` · `FS_ERROR` · `FULL` | punto/programa inexistente · sistema de ficheros · sin espacio |

## 6. Eventos

`evt <fuente> <nombre> [args]`, fuentes `robot j1 j2 j3 grip prog ctrl`.

| Nombre | Cuándo |
|---|---|
| `state <ESTADO>` | cambio de estado: `BOOT DISABLED ENABLED HOMING READY MANUAL MOVING AUTO PAUSED FAULT ESTOP` |
| `move_done` | fin de movimiento (`robot`: `settled=0/1`; eje: `pos= err=`) |
| `home_done` · `home_fail` · `homeall_step` · `homeall_done` · `homeall_fail` | homing |
| `cal_done` · `cal_fail` | calibración |
| `limit_min` · `limit_max` · `soft_min` · `soft_max` | final pulsado / límite blando alcanzado |
| `stall` · `follow_err` · `watchdog` · `fault` · `estop` · `motion_fault` | seguridad (ver SEGURIDAD.md) |
| `jog_timeout` | el hombre muerto paró el jog |
| `pwm_done` | fin de `pwm` |
| `taken` · `released` (`ctrl`) · `bt_lost` | control del robot |
| `start` · `line` · `done` · `error` · `paused` (`prog`) | programas |

## 7. Ejemplo

```
> #1 en
< evt ctrl taken usb
< #1 ok
> #2 home all
< #2 ok
< evt robot state HOMING
< evt j1 home_done off=-90.000 shift=0.0000
...
< evt robot homeall_done
> #3 movej 175 60 40
< #3 ok t=3.12
< evt robot move_done settled=1
```
