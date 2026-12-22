# Pinout del robot (versión texto)

**Fuente de verdad:**
- **Pines:** `firmware/include/config.h`.
- **Reparto de drivers:** la columna «Driver» de este archivo.
- El test `pc/tests/test_coherence.py` comprueba que los dos coinciden.

**Los PDF se generan a partir de ellos** con `pc/cad_tools/electronica/pinout_docs.py`. Fuentes HTML en
`docs/electronica/fuente/`.
- `docs/electronica/Pinout_completo_robot.pdf`: **ESP-ELE-001 rev. B** (08/11/2026). Especificación técnica: diagrama de
  bloques, asignación de los 38 pines, esquemas, lista de cableado W01–W66, conectores y estado de verificación.
- `docs/electronica/Guia_montaje_electronica.pdf`: guía de montaje paso a paso con dibujos de las placas.

**Si cambias el cableado:** cambia `config.h` y este archivo, pasa el test y vuelve a generar los PDF.

**Versiones anteriores** (en `docs/electronica/obsoleto/`; no valen):
- `Pinout_completo_robot_revA_30pines.pdf`: rev. A, DevKit de 30 pines y reparto de drivers anterior.
- `Conexionado_robot.pdf`.

> **Cambio del 08/11/2026: J2 y J3 intercambian driver.**
> - J2 (Z) va al canal B del driver 1 (PWM 14, IN1 26, IN2 27).
> - J3 (codo) va al driver 2, con los canales A+B en paralelo (PWM 16, IN1 5, IN2 17).
> - Encoders y finales no cambian.
> - Consecuencia: J2 tiene un solo canal (1,2 A continuos, 3,2 A de pico).
> - La placa real es una DevKitC de 38 pines. La rev. B ya la dibuja así.

> **Cambio del 08/12/2026: la lógica se alimenta de un convertidor MB102** (jack a 9 V).
> - Sus 3,3 V van a la regleta +3V3 (encoders, finales y lógica de los dos TB6612) y sus 5 V a una regleta +5 V (solo el servo).
> - El ESP32 sigue por USB: comparte GND y **su patilla 3V3 no se conecta a nada**.
> - Encender: USB, convertidor y 12 V. Apagar al revés.
> - Los PDF aún muestran la alimentación anterior. El cableado vigente, dibujado, está en `docs/electronica/reconexion/`.

> **Estado a 13/12/2026.** Los pines no han cambiado. Versión anterior de este archivo: `_obsoletos/docs/2026-12-13/PINOUT.md`.
> - **Z se referencia en el final superior** («J2 arriba», GPIO 19, `homedir` 1 en la flash). En `config.h` el GPIO 21
>   sigue siendo `LIM_MIN` y el 19 `LIM_MAX`.
> - **El servo de la pinza funciona** (GPIO 2, 5 V del convertidor): abierta 92°, cerrada 59°.
> - Los seis finales responden (`lim`, 13/12 a las 22:04). Ese día hubo tres averías de cableado: la fuente de 12 V
>   apagada, el final «J1 inicio» sin señal y un conector de encoder de J1 flojo.
> - El Bluetooth del ESP32 no se usa en el robot final (decisión del 13/12): todo va por USB.

## Ejes (motor + encoder + finales)

Formato de máquina (lo lee el test de coherencia; no cambies el formato de la tabla):

| Eje | PWM | IN1 | IN2 | ENC_A | ENC_B | LIM_MIN | LIM_MAX | LEDC | Driver |
|---|---|---|---|---|---|---|---|---|---|
| J1 | 32 | 25 | 33 | 36 | 39 | 23 | 22 | 0 | #1 canal A |
| J2 | 14 | 26 | 27 | 4 | 15 | 21 | 19 | 2 | #1 canal B |
| J3 | 16 | 5 | 17 | 34 | 35 | 18 | 13 | 4 | #2 canales A+B en paralelo |

| Señal | GPIO | LEDC |
|---|---|---|
| GRIPPER | 2 | 6 |

## Detalle por componente

| Componente | Pin del componente | GPIO ESP32 | Tensión | Nota |
|---|---|---|---|---|
| Driver 1 | PWMA / AIN2 / AIN1 | 32 / 33 / 25 | 3,3 V | Motor J1 (base), canal A |
| Driver 1 | BIN1 / BIN2 / PWMB | 26 / 27 / 14 | 3,3 V | Motor J2 (Z), canal B |
| Driver 2 | AIN1 / AIN2 / PWMA | 5 / 17 / 16 | 3,3 V | Motor J3 (codo). Puentes AIN1–BIN1, AIN2–BIN2, PWMA–PWMB |
| Drivers 1 y 2 | STBY | puente a VCC | 3,3 V | Siempre habilitados: **no hay desconexión por software** |
| Drivers 1 y 2 | VCC / GND (lógica) | fila + / fila − | 3,3 V | Regleta +3V3 del convertidor |
| Drivers 1 y 2 | VM / GND (potencia) | fuente + / − | 12 V | Directo de la fuente, no por la protoboard |
| Driver 1 | AO1 / AO2 · BO1 / BO2 | — | 12 V PWM | J1 M1/M2 · J2 M1/M2 |
| Driver 2 | AO1+BO1 / AO2+BO2 | — | 12 V PWM | J3 M1/M2. Puentes AO1–BO1, AO2–BO2 |
| Encoder J1 | C1 / C2 | 36 (VP) / 39 (VN) | 3,3 V | Solo entrada, sin pull-up interno |
| Encoder J3 | C1 / C2 | 34 / 35 | 3,3 V | Solo entrada, sin pull-up interno |
| Encoder J2 | C1 / C2 | 4 / 15 | 3,3 V | GPIO15 es pin de arranque (aceptado) |
| Encoders | 3V3 / GND | fila + / fila − | 3,3 V | **Nunca a 5 V** |
| Final J1 inicio / fin | S | 23 / 22 | 3,3 V | inicio = MIN = home; **medido el 13/12/2026: conmutan en θ1 = 146,6° / 204,7°** (finales abiertos al máximo, accionador v3; el diseño D17 daba 153,6° / 196,7°). Comprobado el 08/11/2026 (`t03b_identificar`) |
| Final J2 abajo / arriba | S | 21 / 19 | 3,3 V | abajo = MIN; arriba = MAX = **home del eje Z desde el 13/12/2026** (`homedir` 1, `homeoff` 253,9 mm; el de abajo no repite). Comprobado el 08/11/2026 (`t03b_identificar` y `t12_z_ciclo`) |
| Final J3 inicio / fin | S | 18 / 13 | 3,3 V | inicio = MIN = home = límite **horario** (−112,4°); fin = MAX = límite **antihorario** (θ3 positivo, +78,9°). **Medido el 08/12/2026**, tras recablear: llevando J3 con el motor al extremo horario queda pulsado el GPIO 18 (el 01/12 era al revés) |
| Finales (×6) | VCC / GND | fila + / fila − | 3,3 V | Comprueba el orden S/GND/VCC del módulo. **Polaridad medida: reposo = ALTO, pulsado = BAJO** (`LIMIT_ACTIVE_LOW 1`); un cable S suelto se lee como «no pulsado» |
| Servo pinza SG90 | naranja / rojo / marrón | 2 / regleta +5 V / fila − | 5 V (convertidor) | **Funciona desde el 13/12/2026** (carcasa v2.3): `us0`/`us180` 500/2500 µs, abierta 92°, cerrada 59° sobre el cubo de 25 mm. GPIO2 es pin de arranque (aceptado) |
| ESP32 | GND | fila − | 0 V | Masa común. La patilla 3V3 queda sin conectar |
| ESP32 | USB | ordenador | 5 V | Programación, consola y alimentación del ESP32 |

## Reglas

- **No usar nunca**: GPIO 0, 1 (TX0), 3 (RX0) y 12 (impide arrancar si está en alto).
- Pines de arranque en uso, aceptados por el PDF: 5 (IN1 de J3 desde el 08/11/2026; antes de J2), 15 (encoder B de J2) y 2 (servo).
  Desde que se cablearon el driver 2 y los encoders de J2/J3, la subida falla a veces y sale al 2.º o 3.er intento;
  el 13/12 entró a 115 200 baudios (`PLATFORMIO_UPLOAD_SPEED=115200`).
- 34, 35, 36 y 39 son solo de entrada y no tienen pull-up/pull-down interno.
- Canales LEDC: 0, 2 y 4 para los motores (20 kHz, 10 bits; un temporizador cada uno) y 6 para el servo (50 Hz, 16 bits).
- No quedan pines libres útiles.

## Correspondencia con el firmware

`firmware/include/config.h` → `AXIS_PINS[]` (orden J1, J2, J3) y `GRIPPER_PIN` / `GRIPPER_LEDC_CH`.
