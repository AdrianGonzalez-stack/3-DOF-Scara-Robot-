# Propuestas de cambio en el firmware (para revisar; NO aplicadas)

Regla de la entrega (D25): no se cambia el comportamiento del firmware en movimiento ni en seguridad sin tu
revisión. Cada propuesta dice el motivo, el diff propuesto y lo que hay que tocar a la vez para que las pruebas sigan
pasando. Muchas de ellas se pueden aplicar ya en el robot **sin recompilar**, con `set … / save`: se indica en
cada caso.

Prioridad: **A** = seguridad o riesgo de daño mecánico · **B** = el robot no funcionará bien sin ello · **C** = mejora.

| # | Prioridad | Qué | ¿Se puede hacer con `set` ya? |
|---|---|---|---|
| P1 | A | `homeoff j3` y el final «J3 fin» de EJEMPLO quedan fuera del rango geométrico del CAD | Sí (`set j3 homeoff/travel`) tras medir |
| P2 | A | El calado no se vigila durante el homing ni la calibración (duty 0,18 < `stallduty` 0,20) | En parte (`set <eje> stallduty 0.15`) |
| P3 | A | Un final suelto se lee como «no pulsado»: no hay sondeo al arrancar ni antes del homing | No |
| P4 | B | J2 no arranca con el PWM del homing (0,18 / 0,10) ni con el `minduty` por defecto (0,06) | Sí (`set j2 homeduty/homeslow/minduty`) |
| P5 | B | `vmax` de J2 (15 mm/s) está muy por encima de la velocidad real de Z: salta el error de seguimiento | Sí (`set j2 vmax`) tras t07 |
| P6 | C | `cal j1` deja los límites blandos a 2° de los finales y D17 pide 4° | Sí (`set j1 softmargin 4` antes de `cal`) |
| P7 | C | Ganancias por defecto frente a la última optimización ITAE | Sí (`set <eje> kp/ki/kd`) tras t08 |
| P8 | B | El timeout de cada fase de homing/`cal` (30 s) es menor que lo que tarda Z de final a final (60–200 s) | No (rodeo en el runbook: `cpu` de J2 a mano) |

---

## P1 (A). Finales de J3 fuera del rango geométrico del CAD

**Motivo.**
- `Params.cpp` tiene, de EJEMPLO, `homeOff = −117,5°` y `travel = 236°`, así que «J3 fin» queda en **+118,5°**.
- El rango sin colisión del antebrazo con la estructura, del análisis exacto del CAD, es **[−116,99°; +117,01°]**
  (`GEOM_THETA3_MIN/MAX`, `geometry.h`).
- Si los finales reales conmutaran donde dice el EJEMPLO, el antebrazo tocaría la estructura **antes** de que salte
  el final.
- Los límites blandos (−116,5° / +115°) sí están dentro, pero el homing y `cal` van hasta el final.

**Propuesta.**
1. Medir con transportador dónde conmutan los finales de J3 (runbook, t07), ajustar las palancas para que lo hagan
   dentro del rango y poner `set j3 homeoff <θ>`.
2. Que el firmware avise si `homeOff` o `homeOff + travel` caen fuera del rango del CAD. Es una comprobación nueva
   en `validateConfig`, que se ejecuta en `selftest` y al cargar:

```diff
--- a/firmware/src/Params.cpp
+++ b/firmware/src/Params.cpp
@@ bool validateConfig(const StoredConfig& c, char* msg, size_t cap) {
     if (a.encDir != 1 && a.encDir != -1) { std::snprintf(msg, cap, "%s encdir", n); return false; }
   }
+  // J3: los dos finales deben conmutar dentro del rango geométrico del CAD (antebrazo contra la estructura)
+  {
+    const AxisParams& a = c.axis[J3];
+    const float lo = a.homeDir < 0 ? a.homeOff : a.homeOff - a.travel;
+    const float hi = lo + a.travel;
+    if (lo < GEOM_THETA3_MIN || hi > GEOM_THETA3_MAX) {
+      std::snprintf(msg, cap, "j3 finales fuera del CAD [%.1f, %.1f]", GEOM_THETA3_MIN, GEOM_THETA3_MAX);
+      return false;
+    }
+  }
   if (!(c.geom.L1 > 0 && c.geom.L3 > 0)) { std::snprintf(msg, cap, "geom L1/L3"); return false; }
```

3. Cambiar el EJEMPLO por valores dentro del rango (sigue siendo EJEMPLO hasta medir):

```diff
--- a/firmware/src/Params.cpp
+++ b/firmware/src/Params.cpp
@@ case J3:
-      p.homeOff = -117.5f;   // TODO(HW): θ3 en el final "J3 inicio" (EJEMPLO)
-      p.travel = 236.0f;     // TODO(HW): hasta el final "J3 fin" en +117° (EJEMPLO)
+      p.homeOff = -116.5f;   // PENDING:t07 θ3 en el final "J3 inicio" (EJEMPLO, dentro de GEOM_THETA3_MIN)
+      p.travel = 233.0f;     // PENDING:t07 hasta el final "J3 fin" en +116,5° (EJEMPLO, dentro de GEOM_THETA3_MAX)
-      p.softMin = -116.5f; p.softMax = 115.0f;
+      p.softMin = -114.5f; p.softMax = 114.5f;
```

**A la vez:**
- `pc/sim/fake_robot.py` (`DEFAULTS["j3"]`), `pc/config/plant.yaml` y `firmware/src/SimPlant.cpp` (`sw_min/sw_max` de J3);
- `test_coherence.py` compara `Params.cpp` con el simulador Python.
- **Atención:** hay que validarlo antes con `pio test -e native`, porque los límites de J3 cambian el
  espacio de trabajo de los puntos de EJEMPLO.

---

## P2 (A). Vigilancia de calado durante el homing y la calibración

**Hecho el 13/12/2026 (sin cargar aún en la placa),** con test en `test_integration`.

**Motivo.**
- El calado se vigila solo si |duty| ≥ `stallduty` (0,20 por defecto). El homing aproxima con `homeduty` = 0,18 y
  `homeslow` = 0,10, así que **durante el homing y `cal` nunca salta el calado**.
- Si un final no conmuta (cable roto, palanca mal ajustada, J3 sin finales conectados), el eje empuja contra el tope
  o contra la correa hasta el timeout de la fase: **30 s** (`HOMING_PHASE_TIMEOUT_MS`). Detalle en
  `docs/SEGURIDAD.md` §1.1.

**Propuesta:** mientras se busca un final, usar un umbral por debajo del PWM de búsqueda.

```diff
--- a/firmware/src/Axis.cpp
+++ b/firmware/src/Axis.cpp
@@ void Axis::tick(float dt, uint32_t nowMs) {
-  // Calado: PWM alto y el encoder no se mueve
-  if (absf(duty) >= p_.stallDuty && absf(velCounts_) < STALL_COUNTS_PER_S) {
+  // Calado: PWM alto y el encoder no se mueve. Buscando un final (homing/cal) se vigila también con el PWM
+  // de búsqueda, que es menor que stallDuty: si el final no conmuta, el eje no empuja 30 s contra el tope.
+  const float stallThr = searching ? std::fmin(p_.stallDuty, 0.9f * p_.homeSlow) : p_.stallDuty;
+  if (absf(duty) >= stallThr && absf(velCounts_) < STALL_COUNTS_PER_S) {
```

**Mientras tanto, con `set`:** `set <eje> stallduty 0.09` (por debajo de `homeslow`) solo durante las pruebas de homing.
Hay que restaurarlo después, porque con PWM bajos en reposo podría dar falsos calados.

**A la vez:** comprobar `test_integration` y el simulador Python (`fake_robot.py` tiene la misma lógica de calado).

---

## P3 (A). Sondeo de los finales al arrancar y antes del homing

**Motivo.**
- Con los finales activos en bajo y `INPUT_PULLUP`, **un cable S suelto se lee como «no pulsado»** (`SEGURIDAD.md`
  §1.1).
- `Esp32DigitalIn::probe()` sabe detectarlo, pero solo se usa en `lim` y `selftest`, a petición.

**Propuesta.**
1. **Al arrancar** (`Esp32App::setup`), sondear los 6 finales e indicarlo en el banner:
   `# AVISO: final J3 inicio (GPIO13) SIN CONECTAR`.
2. **En `home` y `cal`**, rechazar la orden si alguno de los dos finales del eje está flotante: `err FAULT` con
   el mensaje «final sin conectar».

```diff
--- a/firmware/src/Robot.cpp
+++ b/firmware/src/Robot.cpp
@@ Err Robot::home(int axis) {
+  // Un final suelto se lee como "no pulsado" (activos en bajo): no se busca un final que no está
+  for (int i = (axis < 0 ? 0 : axis); i <= (axis < 0 ? NUM_AXES - 1 : axis); ++i) {
+    if (axes_[i]->limitMin().probe() == 0 || axes_[i]->limitMax().probe() == 0) return Err::FAULT;
+  }
```

(lo mismo en `Robot::calibrate`).

**Ojo:** `probe()` cambia el pull-up y el pull-down durante ~120 µs mientras la tarea de control lee el pin. El
antirrebote de 3 muestras (15 ms) lo absorbe, pero hay que probarlo en el robot con t03.

---

## P4 (B). PWM de homing y `minduty` de J2

**Motivo.**
- El 08/11, J2 **no arrancó con PWM 0,25** y sí con 0,35 (`SESION_2026-11-08.md`).
- Los valores por defecto son comunes a los tres ejes: `homeduty` 0,18, `homeslow` 0,10 y `minduty` 0,06.
- Con ellos, el homing de Z no se mueve. Con P2 saltaría el calado; sin P2, espera 30 s.
- El PID tampoco vence el rozamiento estático con errores pequeños.

**Propuesta** (valores PENDING:t01/t06; los definitivos salen de medir):

```diff
--- a/firmware/src/Params.cpp
+++ b/firmware/src/Params.cpp
@@ case J2:
       p.cpu = static_cast<float>(motorCountsPerRev / HW_SCREW_LEAD);
+      p.homeDuty = 0.40f;    // PENDING:t06 J2 no arranca por debajo de ~0,35 (08/11/2026)
+      p.homeSlow = 0.35f;
+      p.minDuty = 0.30f;     // PENDING:t01 PWM de arranque medido de J2
```

**Ya, con `set`:** `set j2 homeduty 0.40`, `set j2 homeslow 0.35` y `set j2 minduty 0.30`, y después `save`.
`validateConfig` exige `homeslow ≤ homeduty ≤ maxduty` (0,40).

**A la vez:** `fake_robot.DEFAULTS["j2"]` (test_coherence) y repetir `identify_pid.py`, porque `minduty` entra en el PID.

---

## P5 (B). `vmax` de J2 frente a la velocidad real de Z

**Motivo.**
- El ciclo de Z del 08/11 (`t12_z_ciclo`) da unas **6 000 cuentas/s a PWM 0,95** y unas 1 900 a 0,35. A `maxduty`
  0,40, interpolando, salen unas 2 300 cuentas/s.
- Las cuentas por mm aún no se conocen (PENDING:t07). Si la carrera fuera la del CAD (246,6 mm para ≈ 383 000
  cuentas), serían ≈ 1 550 c/mm, es decir, **≈ 1,5 mm/s a 0,40 y ≈ 4 mm/s a 0,95**.
- El firmware planifica J2 a `vmax` = 15 mm/s. El eje se quedaría atrás y saltaría el **error de seguimiento**
  (> 10 mm durante 0,5 s → FAULT) en cualquier movimiento largo de Z.
- Análisis completo en `docs/ANALISIS_TIEMPO_Z.md`.

**Propuesta.**
1. Tras t07 (c/mm medidas), `set j2 vmax <0,8 × velocidad real a maxduty en mm/s>` y `set j2 amax` acorde. Es un
   parámetro: no hace falta recompilar.
2. Cuando esté medido, cambiar el valor por defecto en `Params.cpp` (`p.vmax` de J2) y en `fake_robot.DEFAULTS`.

---

## P6 (C). Margen de los límites blandos de J1 tras `cal`

**Motivo.**
- Los límites iniciales de J1 salen de `GEOM_J1_SW_MARGIN` = 4° (D17).
- `cal` los recalcula con `softMargin`, que vale 2° para todos los ejes.
- Documentado en `CALIBRACION.md` §5; hoy hay que hacer `set j1 softmargin 4` antes de `cal`.

```diff
--- a/firmware/src/Params.cpp
+++ b/firmware/src/Params.cpp
@@ case J1:
       p.deadband = 0.20f;
+      p.softMargin = static_cast<float>(GEOM_J1_SW_MARGIN);   // D17: 4° también tras cal
```

---

## P7 (C). Ganancias PID por defecto

**Motivo.**
- La comparación regenerada el 08/11 (`informe/tablas/pid_comparacion.csv`, SIMULATION, optimización con varios
  puntos de partida, D26) da como óptimo ITAE:
  - **J1** casi lo mismo que el firmware;
  - **J2** 0,381 / 0,916 / 0,0152 (ITAE 0,867 frente a 0,874 del firmware);
  - **J3** los mismos valores, pero el redondeo de `Params.cpp` (0,0378 / 0,0486 / 0,00116) **duplica el ITAE**
    (0,051 frente a 0,023), así que la respuesta es sensible a la tercera cifra.

**Propuesta: no cambiar nada hasta t08.**

---

## P8 (B). Timeout del homing y de la calibración frente a la velocidad de Z

**Hecho el 13/12/2026 (sin cargar aún en la placa):** tiempo límite por eje como constante (30 s en J1/J3, 180 s en J2,
`HOMING_PHASE_TIMEOUT_J2_MS`), sin tocar `StoredConfig`; `homeduty` admite hasta 0,95 y `homeslow` hasta 0,6.

**Motivo.**
- `HOMING_PHASE_TIMEOUT_MS` = 30 000 (`config.h`) limita **cada fase** del homing y de `cal`.
- Z recorre las ≈ 383 000 cuentas entre finales en **65 s a PWM 0,95** y en **≈ 207 s a 0,35** (`t12_z_ciclo`,
  08/11). A la velocidad del homing (≤ `maxduty` 0,40) son unos 170 s.
- Consecuencias:
  - **`cal j2` no puede terminar nunca**: MIN→MAX necesita recorrer toda la carrera en una sola fase.
  - **`home j2` solo termina si Z empieza a menos de ~30 s del final inferior.**

**Propuesta.** Timeout por eje, a partir del recorrido y de la velocidad de búsqueda. Lo más simple es un parámetro
nuevo `hometimeout` (s) en `AxisParams`, con 300 s por defecto para J2 y 30 s para J1/J3. Cambiar la estructura de
`StoredConfig` obliga a subir `CONFIG_VERSION` y borra la configuración guardada en la NVS (los sentidos de J1 y J2):
habría que volver a hacer t04 o restaurar con `robotctl params push`.

```diff
--- a/firmware/src/Axis.cpp
+++ b/firmware/src/Axis.cpp
@@ float Axis::tickHoming(uint32_t nowMs) {
-  if (nowMs - phaseStart_ > HOMING_PHASE_TIMEOUT_MS) {
+  if (nowMs - phaseStart_ > phaseTimeoutMs()) {   // J2 (Z lento): 300 s; J1/J3: 30 s
```

(y lo mismo en `tickCalibration`; `phaseTimeoutMs()` lee el parámetro nuevo).

**Rodeo sin recompilar** (`docs/RUNBOOK_MEDIDAS.md` §2):
1. Recorrido de J2 en cuentas con `t12_z_ciclo` y en mm con metro.
2. `set j2 cpu <cuentas/mm>`, `set j2 travel <mm>`, `set j2 calibrated 1` y `save`.
3. Antes del homing, bajar Z cerca del final inferior. Las ganancias definitivas salen de las curvas reales (runbook). Si se
quisiera alinear ya con la simulación, se copiarían de la fila `itae` del CSV **con 4 cifras significativas**, y a
la vez se cambiarían `fake_robot.DEFAULTS` y `CALIBRACION.md` §3 (lo comprueba `test_doc_consistency.py`).
