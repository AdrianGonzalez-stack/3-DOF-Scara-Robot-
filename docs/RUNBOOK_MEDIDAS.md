# Runbook de medidas con el robot real

Qué medir, en qué orden, con qué orden exacta, qué guardar y dónde, cuándo se da por bueno y qué se actualiza después.
Con estos datos, `.\scripts\build_results.ps1` convierte las tablas y figuras del informe y del deck de SIMULATION a
**REAL**, y `.\scripts\check_final.ps1` dice qué falta para entregar.

Antes de empezar, lee `docs/SEGURIDAD.md` (sobre todo §1.1: un final suelto se lee como «no pulsado»).

## 0. Cómo se trabaja (vale para todos los pasos)

**Puerto.** En este PC la placa sale en `COM12` (en el otro, `COM3`). Compruébalo con
`pc\.venv\Scripts\pio.exe device list`.

**Subir una app** (sin monitor):

```powershell
.\scripts\consola\subir.ps1 -Env <app> -Port COM12
```

**Ver la consola en directo** (en otra ventana):

```powershell
Start-Process powershell -ArgumentList '-NoExit','-ExecutionPolicy','Bypass','-File','scripts\consola\visor.ps1'
```

**Mandar órdenes y guardar la prueba en su propio archivo.** Cada orden espera 1 s; `"@N"` escucha N s más; `"si"`
confirma los movimientos.

```powershell
pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_Jx\<prueba>.log "orden1" "si" "@10"
```

**Dónde se guarda.** Una carpeta por sesión y eje: `datos\raw\AAAA-MM-DD_J1\`, `…_J2\`, `…_J3\`. Los nombres de
archivo **importan**, porque `build_results` los reconoce:

| Archivo | Prueba |
|---|---|
| `t02_<eje>.log` | cuentas por vuelta de salida |
| `t07_<eje>.log` | calibración |
| `t06_<eje>.log` | homing |
| `t08_<eje>_<metodo>.log` | escalón PID; `<metodo>` = `manual`, `simc`, `zn`, `itae` o `firmware` |
| `t12_z.log` | ciclo de Z |
| `iso9283_AAAA-MM-DD.csv` | ISO 9283 |
| `medidas.yaml` | medidas a mano |

**`medidas.yaml`.** Hay uno por carpeta y se combinan entre carpetas. Plantilla:

```yaml
# datos/raw/AAAA-MM-DD_Jx/medidas.yaml  (solo lo que se haya medido; números, sin texto)
z_recorrido_mm: 0.0            # metro: altura del carro entre la conmutación de "J2 abajo" y la de "J2 arriba"
z_recorrido_cuentas: 0         # t12 (líneas TRAMO de final a final)
husillo_avance_mm: 0.0         # mm que sube Z por 10 vueltas del acoplador / 10
j1_conmuta_inicio_deg: 0.0     # transportador, θ1 desde +X de la base (CALIBRACION.md §5)
j1_conmuta_fin_deg: 0.0
j3_conmuta_min_deg: 0.0        # transportador; debe estar dentro de [−116,99; +117,01]
j3_conmuta_max_deg: 0.0
j3_dientes: {polea_motor: 0, polea_codo: 0, correa: 0}
pinza: {us0: 0, us180: 0, min_deg: 0, max_deg: 0, abierta_deg: 0, cerrada_deg: 0}
cubo_mm: 0.0                   # calibre
tarea: {cubos_apilados: 0, intentos: 0, ciclo_s: 0.0}
```

**Regla de oro:** si algo no sale como dice el criterio de éxito, para, anótalo en `docs/pruebas/registro_pruebas.md`
y no sigas con el paso siguiente.

---

## 1. Conectar los finales de J3

Requiere que haya llegado el componente que falta para J3 (codo y correa montados).

1. Conecta los finales de J3: **inicio → GPIO 13** (MIN, home, límite **horario**) y **fin → GPIO 18** (MAX, límite
   **antihorario**; el montaje original los tenía al revés y se corrigió en `config.h` el 01/12/2026). Orden S/GND/VCC según
   la serigrafía del módulo y a **3,3 V**.
2. Comprueba los 6 finales sin mover nada:
   ```powershell
   .\scripts\consola\subir.ps1 -Env t03b_identificar -Port COM12
   pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_J3\t03b.log "r" "@30" "s"
   ```
   Durante los 30 s, acciona a mano «J3 inicio» y luego «J3 fin».
3. Pasa el asistente de polaridad con los 6 finales (`t03_limits`, orden `w`).

**Éxito:**
- `t03b` muestra los 6 pines **conectado** (no «SUELTO»);
- al accionar cada final cambia **solo** su GPIO;
- el asistente de t03 recomienda `LIMIT_ACTIVE_LOW 1`.

**Se actualiza:**
- `docs/PINOUT.md` (quitar «Sin conectar» en J3), `docs/pruebas/registro_pruebas.md` fila 3;
- se levanta la regla «no subir el firmware `robot` hasta pasar t03 con los 6 finales».

---

## 2. t07: cuentas por vuelta de salida y carrera de Z (metro)

`cal` mide las cuentas entre los dos finales y las divide por el recorrido. Hay que **conocer el recorrido**:
transportador en J1/J3 y metro en Z.

### 2.1 J2 (Z): no se puede usar `cal`, porque tarda más de los 30 s del timeout (`PROPUESTAS_FIRMWARE.md` P8)

1. **Cuentas entre finales:** `t12_z_ciclo` (ya hecho el 08/11: ≈ 383 000 cuentas). Repítelo para tener el archivo:
   ```powershell
   .\scripts\consola\subir.ps1 -Env t12_z_ciclo -Port COM12
   pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_J2\t12_z.log "c 0.95 0.3 0.95" "si" "@200"
   ```
   Antes, acciona a mano «J2 abajo» y «J2 arriba» una vez cada uno para armarlo.
2. **Carrera en mm, con metro:**
   - con Z parado justo en la conmutación de «J2 abajo», mide la altura de una cara fija del carro respecto a la base;
   - repite en la conmutación de «J2 arriba»;
   - la diferencia es `z_recorrido_mm`, que va a `medidas.yaml`.
3. **Avance del husillo (opcional, para el simulador y el informe):** marca el acoplador con cinta, gira 10 vueltas y
   mide cuánto sube el carro → `husillo_avance_mm`. Si a mano no gira, cuenta 10 vueltas con pulsos de `t01_motors`
   (`a j2`, `f 0.35 3`).
4. **Cuentas por mm:** `cpu = z_recorrido_cuentas / z_recorrido_mm`. Ponlas en el robot con la app completa (t10
   tiene todas las órdenes; **no envíes `en`**):
   ```powershell
   .\scripts\consola\subir.ps1 -Env t10_kinematics_hw -Port COM12
   pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_J2\t07_j2.log `
     "set j2 cpu <cpu>" "set j2 travel <z_recorrido_mm>" "set j2 calibrated 1" `
     "set j2 homeduty 0.40" "set j2 homeslow 0.35" "set j2 minduty 0.30" "save" "get j2"
   ```
   `homeduty`, `homeslow` y `minduty` siguen `PROPUESTAS_FIRMWARE.md` P4: J2 no arranca por debajo de ~0,35.

**Éxito:**
- `get j2` muestra el `cpu` nuevo;
- el recorrido medido es **≤ 246,6 mm**, la carrera geométrica del CAD. Si sale mayor, revisa la medida: el pie de
  rey dio ≈ 1 000 c/mm el 08/11 y no cuadraba.

### 2.2 J1 (base)

1. `cal` con la ventana de la tapa. Antes, gira J1 a mano dentro de la ventana, brazo hacia −X:
   ```powershell
   .\scripts\consola\subir.ps1 -Env t07_calibration -Port COM12
   pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_J1\t07_j1.log "a j1" "c 43.1" "si" "@40" "g"
   ```
2. **Comprobación con transportador:** mide θ1 en las dos conmutaciones (`j1_conmuta_inicio_deg`,
   `j1_conmuta_fin_deg`). Si la diferencia no es 43,1°, repite `c <diferencia medida>`.
3. Pon el margen de D17 (`PROPUESTAS` P6) con t10: `"set j1 softmargin 4"` antes del `cal` definitivo y `"save"`.
4. **Cuentas por vuelta de salida (opcional):** `cpu × 360 / (64/21)`, o con `t02_encoders` `r j1 <n>` y el motor
   desacoplado.

**Éxito:**
- `PASS cal_j1` en el log;
- la «reducción equivalente» que imprime t07 está cerca de un valor de catálogo del JGB37-520;
- los ángulos medidos están a ±2° de 153,6° / 196,7°.

### 2.3 J3 (codo)

Antes, el paso 6 (t04 de J3).

1. **Cuenta los dientes** de las dos poleas y de la correa → `j3_dientes`. Se esperan 20/60 y 150; con eso, la
   relación es 3,00.
2. Mide con transportador las dos conmutaciones (`j3_conmuta_min_deg`, `j3_conmuta_max_deg`). **Deben estar dentro de
   [−116,99°; +117,01°]**; si no, ajusta las palancas antes de seguir (`PROPUESTAS` P1).
3. `cal`:
   ```powershell
   pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_J3\t07_j3.log "a j3" "c <max-min>" "si" "@40" "g"
   ```
4. `homeoff`, con t10: `"set j3 homeoff <j3_conmuta_min_deg>" "save"`.

**Éxito:** `PASS cal_j3` y los finales dentro del rango del CAD.

---

## 3. Actualizar geometry y plant, y regenerar

1. **`pc/config/hw_medidas.yaml`:**
   - `encoder_cpr`, `gearbox_ratio` y `screw_lead` con lo medido;
   - `estado: "medido AAAA-MM-DD (t07)"`.
   - Si no se ha podido medir el `encoder_cpr` por separado, deja 44 y pon en `gearbox_ratio` la «reducción
     equivalente» de t07.
2. **Regenera la geometría:**
   ```powershell
   pc\.venv\Scripts\python.exe pc\cad_tools\export_geometry.py
   ```
3. **Copia a mano** los tres valores a `firmware/include/geometry.h` (`HW_ENCODER_CPR`, `HW_GEARBOX_RATIO`,
   `HW_SCREW_LEAD`).
4. **`pc/config/plant.yaml`:**
   - `cpr`, `gear_ratio` y `lead_mm` (J2);
   - `trans_ratio` de J3 = relación de dientes (3,00 si 20/60);
   - quita las marcas `PENDING:t07` de lo medido.
5. **Comprueba y regenera:**
   ```powershell
   .\scripts\test_all.ps1                 # test_coherence comprueba geometry.h ↔ geometry.yaml
   .\scripts\build_results.ps1            # tablas, figuras y deck con lo nuevo
   ```

**Éxito:** las pruebas pasan y `informe/tablas/calibracion.csv` sale con origen REAL.

**Se actualiza:**
- `docs/PENDIENTES_HW.md`: tacha las filas;
- el texto canónico «Relación de J3: … PENDING:t07» se sustituye por el valor medido en `CALIBRACION.md`,
  `PENDIENTES_HW.md`, `RESUMEN_PARA_CHAT.md`, `SIMULACION.md`, `INFORME_TECNICO.md` y `plant.yaml`, y en el informe en
  inglés. Hay que cambiar a la vez `test_doc_consistency.py` (`J3_RATIO_ES` / `J3_RATIO_EN`).

---

## 4. t06: homing (repetibilidad del cero)

Requisitos:
- finales comprobados (paso 1);
- `cpu` y sentidos correctos (pasos 2 y 6);
- en J2, Z bajado cerca de «J2 abajo» antes de empezar (P8).

```powershell
.\scripts\consola\subir.ps1 -Env t06_homing -Port COM12
pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_J1\t06_j1.log "a j1" "n 20 10" "si" "@240"
```

Repite con J3 (`n 20 10`) y J2 (`n 20 5`: 5 mm entre homings, por la lentitud de Z). Ajusta el `"@…"` al tiempo real.

**Éxito:**
- los 20 homings terminan con `home_done`;
- `|desplazamiento| máx < 0,5` (`PASS repetib_<eje>`);
- las líneas `H,i,shift` están en el log.

**Se actualiza:**
- `homing_repetibilidad` pasa a REAL con `build_results`;
- el informe (§5 Sensors and homing) y la diapositiva 6 dejan de decir `PENDING:t06`;
- la diapositiva 2 pasa de «pending hardware validation» a cumplido.

---

## 5. t05: pinza (SG90)

```powershell
.\scripts\consola\subir.ps1 -Env t05_gripper -Port COM12
pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_J3\t05_pinza.log "u 1500" "@2"
```

1. Busca los topes con `u <us>` en pasos de 50 µs **sin forzar**. Después:
   `cal <us0> <us180>`, `cfg <min> <max>`, `open <g>` y `close <g>`, cerrando sobre un cubo real. Termina con `g`.
2. Si se monta el piñón v2.2, antes la galga y la holgura (`docs/cad/pinza_v2.md` §9).
3. Mide el cubo con calibre → `cubo_mm`.

**Éxito:**
- abre más que la diagonal del cubo;
- cierra y sujeta el cubo sin que el servo zumbe en continuo;
- con el servo a 5 V del USB no hay `BROWNOUT` al arrancar.

**Se actualiza:** `pinza` y `cubo_mm` en `medidas.yaml`, y `firmware/data/programs/demo_stack.rbt` (altura del cubo)
cuando se enseñen los puntos reales.

---

## 6. t04 y finales de J3

**Hazlo antes de 2.3:** `cal j3` necesita el sentido correcto.

```powershell
.\scripts\consola\subir.ps1 -Env t04_motor_encoder_dir -Port COM12
pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_J3\t04_j3.log "p j3" "si" "@2"
```

1. Mira si el codo giró **antihorario visto desde arriba**: responde `s`/`n` y guarda con `g`.
2. Repite el pulso para comprobarlo.
3. Comprueba a mano, girando J3 sin motor, que los finales disparan **antes** del contacto de la correa con el
   antebrazo (−118° / +116,5°) y dentro del rango del CAD.

**Éxito:** el segundo pulso gira en el sentido positivo y las cuentas suben; `motdir`/`encdir` quedan en la NVS.

---

## 7. t08: PID en los 3 ejes con las 4 configuraciones

Requisitos: pasos 2, 3, 4 y 6 hechos. `t08` no necesita homing: el escalón es relativo.

**Ganancias de cada configuración:** las filas `manual`, `simc`, `zn` e `itae` de `informe/tablas/pid_comparacion.csv`
(calculadas sobre la planta, ya con los valores del paso 3). Añade `firmware` (los valores actuales) como quinta
referencia.

Por eje, **un archivo por configuración**:

```powershell
.\scripts\consola\subir.ps1 -Env t08_pid_step -Port COM12
pc\.venv\Scripts\python.exe scripts\consola\send.py COM12 --log datos\raw\AAAA-MM-DD_J1\t08_j1_itae.log `
  "a j1" "pid <kp> <ki> <kd>" "s 10 2" "si" "@4"
```

| Eje | Escalón | Duración (`s <amp> <seg>`) | Notas |
|---|---|---|---|
| J1 | 10° | `s 10 2` | Con J1 en el centro de la ventana (≈ 175°) |
| J2 | 5 mm | `s 5 10` | Z es lento (≈ 1,5 mm/s a 0,40 si la carrera es la del CAD) |
| J3 | 10° | `s 10 2` | Lejos de los finales (θ3 entre −60° y +60°) |

**Orden:** `firmware` → `itae` → `manual` → `simc` → **`zn` el último** (es el más agresivo: Ziegler-Nichols da ki ≈
35 en J2). Mano en el interruptor de 12 V; si oscila, `x`.

Guarda con `g` **solo** la configuración elegida al final (§6 del informe: criterio del mejor PID).

**Éxito:**
- 5 archivos por eje con líneas `S,…`;
- ninguna configuración llega a `stall` ni a FAULT;
- `build_results` saca `pid_comparacion_<eje>.png` REAL.

**Se actualiza:**
- `pid_comparacion.csv` (filas REAL), la figura y la diapositiva 7;
- el texto del informe §6 (criterio de elección, con los umbrales de apilado);
- `Params.cpp` con las ganancias elegidas, solo si tú lo apruebas (P7).

---

## 8. Opcional

- **Identificación real en lazo abierto** (K, τ y L medidos): con t10, `en` y la telemetría:
  `python -m robotctl log --port COM12 --seconds 3 --cmd "pwm j1 0.25 800"`. Mueve el eje sin homing, así que
  hazlo con J1 en el centro de la ventana. Por ahora `build_results` no lo procesa (la identificación sigue en
  SIMULATION).
- **ISO 9283 (t10):** 10 ciclos A→B midiendo B con calibre → `datos\raw\…\iso9283_AAAA-MM-DD.csv`, con el formato de
  `datos/procesados/plantilla_iso9283.csv`.
- **Tarea real:** cuando se enseñen los puntos (GUI) y se ejecute `demo_stack`, apunta `tarea` en `medidas.yaml` y
  graba el vídeo (`docs/VIDEO_SCRIPT_EN.md`).

## 9. Al terminar cada sesión

1. `.\scripts\build_results.ps1`: todo lo que tenga datos pasa a REAL.
2. `.\scripts\check_final.ps1`: lista lo que falta para entregar.
3. Actualiza `docs/pruebas/registro_pruebas.md` y `docs/PENDIENTES_HW.md`.
