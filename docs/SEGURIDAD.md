# Seguridad

Criterio general: ante la duda, la opción más conservadora. Nada se mueve sin `en` y sin una orden
explícita; todo arranca **deshabilitado** (motores libres).

## 1. Lo que el software NO puede hacer

> **Los dos TB6612FNG tienen STBY puenteado a VCC** (`docs/PINOUT.md`): no hay desconexión de potencia por
> software. `estop` deja los motores **libres** (IN1 = IN2 = 0, PWM 0), pero si el ESP32 se cuelga con un
> PWM activo, solo lo para el watchdog o **cortar los 12 V**. Ten siempre la mano en el interruptor de la
> fuente durante las pruebas.

- Recomendación de hardware (PENDIENTES_HW): seta de emergencia en serie con los 12 V de VM.
- El servo de la pinza va a 5 V del USB: provisional y sin carga (los picos pueden reiniciar el ESP32).

### 1.1 Finales de carrera: un cable roto NO se detecta

Los finales son **activos en bajo** (pulsado = BAJO, `LIMIT_ACTIVE_LOW 1` en `config.h`, medido el 08/11/2026) y
los pines usan `INPUT_PULLUP`. Por eso **un cable S roto o suelto se lee como «no pulsado»**: el fallo no va hacia
el lado seguro y el firmware no lo detecta por sí solo.
- Solo lo detectan, **a petición**, `lim` (columna `conectado=si/NO`) y `selftest` («finales conectados»). Usan
  `Esp32DigitalIn::probe()`, que conmuta el pull-up y el pull-down. El firmware `robot` **no** hace este sondeo al
  arrancar ni antes del homing.
- **Qué pasa hoy con J3 sin finales conectados** (comprobado en el código, `Axis.cpp`):
  - Los dos finales se leen como no pulsados, así que no bloquean nada.
  - `home j3` (o `home all`, tras J1) mueve J3 hacia MIN a `homeduty` = 0,18.
  - La vigilancia de calado solo actúa con |duty| ≥ `stallduty` = 0,20, así que **durante el homing no se vigila**.
  - El eje empuja contra el tope mecánico (o la correa contra el antebrazo) hasta que salta el timeout de la fase,
    **30 s** (`HOMING_PHASE_TIMEOUT_MS`), y termina en `home_fail` (TIMEOUT).
    (Firmware del 13/12/2026, aún sin cargar: el calado se vigila también durante el homing y salta en 0,4 s; el
    tiempo límite de J2 pasa a 180 s y el de J1/J3 sigue en 30 s.)
  - La calibración (`cal j3`) se comporta igual.
  - El jog sin homing está permitido al 25 % de `vmax`, sin la protección de los finales.
- **Lo mismo con J2:** no arranca por debajo de un PWM de unos 0,35 (08/11) y `homeduty` es 0,18. El homing de Z se
  quedaría quieto 30 s sin que salte el calado.
- **Hasta que se cambie el firmware** (`docs/PROPUESTAS_FIRMWARE.md` P2–P4):
  - **no hacer `home`/`cal` de un eje cuyos finales no estén conectados y comprobados** con `lim`;
  - en J2, subir `homeduty`/`homeslow` por encima del PWM de arranque antes del homing (runbook).

## 2. Medidas del firmware

| Riesgo | Medida | Dónde / valor |
|---|---|---|
| Arranque con movimiento | Todo `DISABLED` al arrancar; la pinza no emite pulsos hasta la primera orden | `Robot`, `Gripper` |
| Parada de emergencia | `estop` desde **cualquier** canal y en cualquier estado: motores libres, programa y homing cancelados → `ESTOP`; solo `clear` lo quita (→ `DISABLED`) | `Robot::estop()` |
| Choque contra un final | Movimiento bloqueado **hacia** un final pulsado (se puede salir); final pulsado durante un movimiento → se aborta todo el movimiento (`evt robot motion_fault`) | `Axis`, `Robot::controlTick` |
| Salirse del recorrido | Límites blandos por eje (`softmin`/`softmax`), comprobados al planificar y en cada tick | `Params.cpp` |
| TCP contra la base | **Zona prohibida**: huella de la base inflada con el radio de la pinza (x −134..239, y ±177 mm) por debajo de z = 37 mm (D19). Se comprueba en IK, en `movej` (muestreo de la trayectoria), `movel` y jog cartesiano → `err KEEP_OUT` | `geometry.h`, `Kinematics` |
| Choque motor codo / motor J1 | `softmin j2 = 12 mm` (choque por debajo de 8,6 mm, D07) | `Params.cpp` |
| Antebrazo contra la estructura | Límites blandos de J3 dentro del rango geométrico del CAD [−116,99°; +117,01°] (`geometry.h`): por defecto [−116,5°; +115°] y el firmware nunca los amplía | `Params.cpp` |
| Homing peligroso | `home all` en orden seguro: J1, J3, postura segura (θ1 = 175°, θ3 = −30°, TCP fuera de la base y de la zona de cubos; D17), J2 al final (D08) | `Robot` |
| Singularidad | `movel`/`jogc` rechazan \|sin θ3\| < sin 3° (`err SINGULAR`) | `Kinematics` |
| Corriente del driver | `maxduty` 0,40 por defecto; tope absoluto 0,95 (`HARD_MAX_DUTY`) que ningún parámetro supera; apps de prueba ≤ 0,35 | `config.h` |
| Motor bloqueado | Calado: \|duty\| ≥ 0,20 con < 30 cuentas/s durante 400 ms → eje en `FAULT` → **todo el robot en FAULT** (motores libres) | `Axis.cpp` |
| Encoder perdido / eje enganchado | Error de seguimiento > 15° (J1, J3) o 10 mm (J2) durante 0,5 s → `FAULT` | `Axis.cpp` |
| Lazo abierto olvidado | `pwm` caduca (500 ms por defecto, 2 s máx.) | `config.h` |
| Pérdida del mando | Jog con **hombre muerto**: se para si en 300 ms no llega `jog` ni `hb` | `DEADMAN_MS` |
| Pérdida del canal | Si se cae el canal que manda con el robot en marcha: parada controlada y `evt robot bt_lost` | `Robot` |
| Dos mandos a la vez | Un solo canal tiene el control; los demás solo leen (y pueden mandar `stop`/`estop`) | PROTOCOLO §3 |
| Tarea de control colgada | Watchdog: si la tarea de control no avanza en 100 ms → parada; watchdog hardware de la tarea a 2 s → reinicio | `Esp32App.cpp` |
| Bajada de tensión | El banner y `info` dan el motivo del reset (`BROWNOUT` = la fuente o el servo tiran la alimentación) | `t00_hello` |
| Parámetros absurdos | `set` comprueba rangos (`err OUT_OF_RANGE`), `softmin < softmax`, y la flash se valida con *magic* + tamaño | `Params.cpp` |

## 3. Pruebas de hardware (`firmware/test_apps`)

- Cada app que mueve un motor **pide escribir `si`** antes de cada movimiento.
- PWM ≤ 0,35 y movimientos cortos; las de lazo abierto empiezan con el eje libre (sin mecánica).
- `scripts/flash_test.ps1` pide escribir `SUBIR` y recuerda las precauciones.
- Orden obligatorio t00 → t11 (`docs/GUIA_PRUEBAS.md`): cada prueba valida lo que necesita la siguiente.

## 4. Antes de mover el robot real

1. Zona despejada; el robot sujeto a la mesa; nadie al alcance (radio ≈ 385 mm + pinza).
2. Mano en el interruptor de 12 V. `estop` (o Esc en la GUI) a mano.
3. Si Z está baja y J2 sin calibrar, **subir Z a mano** antes de `home all` (zona de choque, D07).
4. Comprobar finales (`lim`, t03) y sentidos motor/encoder (t04) **antes** de cualquier homing. En `lim`, los 6
   finales deben salir `conectado=si` (§1.1): uno suelto se lee como «no pulsado».
5. `speed 30` para los primeros movimientos.
6. No apoyar nada en la zona prohibida: los límites se calculan con la geometría del CAD.

## 5. Simulación

El simulador Python y el SIL aplican las mismas reglas. Las pruebas (`pc/tests/test_fake_robot.py`,
`test_golden.py`) comprueban que `estop`, `KEEP_OUT`, `OUT_OF_RANGE`, `NOT_HOMED`, el hombre muerto y el
control único funcionan antes de tocar el hardware.
