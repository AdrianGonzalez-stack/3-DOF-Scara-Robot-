// t15_dueto: J2 (Z) y J3 (codo) a la vez. Comandos "go", "go suave" y "go max" (piden "si").
//   go max (13/12/2026): la misma coreografía con J3 pidiendo unos 70 °/s (su máximo medido es 71 °/s a PWM 0,95) y Z a PWM 0,95
//   también al bajar. Sirve para ver cuánto se retrasa cada eje al límite; las amplitudes y las protecciones no cambian.
//   J3: referencia en su final MIN y ondas senoidales con el PID y la anticipación de la flash (modo TRACK).
//   13/12/2026: las ondas entran y salen con una envolvente suave (sin escalón de velocidad) y la referencia de
//   velocidad incluye la derivada de la envolvente. Antes, el final de la rampa lineal de 1 s era un escalón de
//   hasta 43 °/s y el movimiento siguiente arrancaba con la onda en marcha: de ahí los ~11° de error.
//   J2: en lazo abierto entre su posición de partida (casi arriba) y Z_DEPTH miles de cuentas más abajo.
//   J2 nunca sube por encima de donde empezó.
// Seguridad: J3 dentro de ±70° y corte a ±85°; J2 dentro de [-Z_DEPTH-3, +0,5]; fallo, calado, final
// inesperado o "x" paran los dos con freno. No guarda nada en la flash.
#include <cmath>

#include "TestKit.h"

namespace {
tk::TestRig rig;
constexpr float HOME_POS = -117.0f;
constexpr float KV_J3 = 0.0158f;   // medido el 13/12/2026 (t17); solo si la flash no trae kv
constexpr float Z_DEPTH = 35.0f;   // miles de cuentas (unos 2,5-3,5 cm)
constexpr float J3_SOFT = 70.0f;
constexpr float J3_WINDOW = 85.0f;
constexpr float TWO_PI_F = 6.2831853f;
constexpr float ENV_IN = 1.5f;     // s de entrada de la onda
constexpr float ENV_OUT = 1.0f;    // s de salida

// Órdenes de la escena en curso (las ejecuta la tarea de control)
volatile bool waving = false;
volatile bool guard = false;
volatile bool fading = false;   // la onda se está apagando
float amp = 0, period = 5, phase = 0, envelope = 0;
float zGoal = 0;
int zDir = 0;
float zDuty = 0;
int zHold = 0;          // ticks con freno antes de invertir Z
float kk = 1.0f;        // intensidad: 1 = completa, 0,35 = ensayo suave
bool fastMode = false;  // go max: velocidades al límite físico
float depth = Z_DEPTH;
AxisParams stored;      // J3 tal como estaba en la flash
float j3Min = 0, j3Max = 0, errMax = 0;

void tickHook(void*) {
  constexpr float DT = 0.005f;
  Axis& z = rig.axis(J2);
  Axis& e = rig.axis(J3);
  const float p = e.pos();
  if (guard && std::fabs(p) > J3_WINDOW && e.enabled()) {
    e.forceFault(AxisFault::LIMIT);
    z.forceFault(AxisFault::LIMIT);
  }
  if (waving && e.enabled()) {
    // Envolvente s(u) = u²(3 − 2u): posición y velocidad continuas al entrar y al salir
    float du = fading ? -DT / ENV_OUT : DT / ENV_IN;
    float u = envelope + du;
    if (u >= 1.0f) { u = 1.0f; du = 0.0f; }
    if (u <= 0.0f) { u = 0.0f; du = 0.0f; }
    envelope = u;
    const float s = u * u * (3.0f - 2.0f * u);
    const float ds = 6.0f * u * (1.0f - u) * du / DT;
    const float w = TWO_PI_F / period;
    phase += w * DT;
    if (phase > TWO_PI_F) phase -= TWO_PI_F;
    e.track(amp * s * std::sin(phase), amp * (ds * std::sin(phase) + s * w * std::cos(phase)));
    if (fading && u <= 0.0f) waving = fading = false;  // queda en TRACK, parado en 0
  }
  if (guard && e.enabled()) {  // también en los movimientos punto a punto
    const float err = std::fabs(e.ref() - p);
    if (err > errMax) errMax = err;
    if (p < j3Min) j3Min = p;
    if (p > j3Max) j3Max = p;
  }
  if (zDir != 0 && z.enabled()) {
    const bool arrived = zDir < 0 ? (z.pos() <= zGoal) : (z.pos() >= zGoal || z.limMax());
    if (arrived) {
      zDir = 0;
      z.openLoop(0.0f, 300, millis(), false);  // freno
    } else if (zHold > 0) {
      --zHold;
      z.openLoop(0.0f, 300, millis(), false);
    } else {
      float top = zDir < 0 ? (fastMode ? 0.95f : 0.60f) : 0.95f;
      if (zDir > 0 && zGoal - z.pos() < 4.0f) top = 0.50f;  // llegada suave al subir
      if (kk < 1.0f) top = 0.50f;
      zDuty += 1.0f * DT;
      if (zDuty > top) zDuty = top;
      z.openLoop(static_cast<float>(zDir) * zDuty, 300, millis(), false);
    }
  }
}

bool alive() {
  rig.printEvents();
  rig.readLine();  // "x"
  vTaskDelay(1);
  hal::LockGuard g(rig.lock());
  for (int i = J2; i <= J3; ++i) {
    const AxisMode m = rig.axis(i).mode();
    if (m == AxisMode::FAULT || m == AxisMode::DISABLED) {
      rig.print("# ABORTADO: %s en fallo o parado\n", AXIS_NAMES[i]);
      return false;
    }
  }
  if (guard && (rig.axis(J3).limMin() || rig.axis(J3).limMax() || rig.axis(J2).limMin())) {
    rig.print("# ABORTADO: final de carrera inesperado\n");
    return false;
  }
  return true;
}

bool wait(uint32_t ms) {
  const uint32_t end = millis() + ms;
  while (static_cast<int32_t>(millis() - end) < 0) {
    if (!alive()) return false;
  }
  return true;
}

bool moveJ3(float tgt, float v, float a) {
  tgt *= kk;
  v *= kk;
  a *= kk;
  {
    hal::LockGuard g(rig.lock());
    waving = fading = false;
    rig.cfg.axis[J3].vmax = v;
    rig.cfg.axis[J3].amax = a;
    rig.axis(J3).moveTo(tgt, true);
  }
  const uint32_t t0 = millis();
  for (;;) {
    if (!alive()) return false;  // antes que busy(): en fallo busy() es falso
    bool busy;
    {
      hal::LockGuard g(rig.lock());
      busy = rig.axis(J3).busy();
    }
    if (!busy) return true;
    if (millis() - t0 > 20000) return false;
  }
}

void moveZ(float goal) {
  hal::LockGuard g(rig.lock());
  const int dir = goal < rig.axis(J2).pos() ? -1 : 1;
  zHold = (zDir != 0 && dir != zDir) ? 30 : 0;  // 150 ms
  zGoal = goal;
  zDir = dir;
  zDuty = 0.45f;
}

void wave(float a, float per) {
  hal::LockGuard g(rig.lock());
  amp = a * kk;
  period = per;
  phase = envelope = 0;
  fading = false;
  waving = true;
}

// Apaga la onda con la envolvente y espera a que J3 quede parado en 0
bool stopWave() {
  {
    hal::LockGuard g(rig.lock());
    if (waving) fading = true;
  }
  const uint32_t t0 = millis();
  while (waving) {
    if (!alive()) return false;
    if (millis() - t0 > 3000) return false;
  }
  return true;
}

// Ondea hasta que Z llegue y, como mínimo, minMs
bool untilZ(uint32_t minMs, const char* name) {
  const uint32_t t0 = millis();
  for (;;) {
    int dir;
    {
      hal::LockGuard g(rig.lock());
      dir = zDir;
    }
    if (dir == 0 && millis() - t0 >= minMs) break;
    if (!alive()) return false;
    if (millis() - t0 > 40000) { rig.print("# ABORTADO: J2 no llega\n"); return false; }
  }
  rig.print("R,%s,t=%.1f_s,z=%.2f,z_objetivo=%.1f,j3=%.0f..%.0f,err_max=%.1f\n", name,
            static_cast<double>((millis() - t0) * 0.001f), static_cast<double>(rig.axis(J2).pos()), static_cast<double>(zGoal), static_cast<double>(j3Min), static_cast<double>(j3Max),
            static_cast<double>(errMax));
  j3Min = j3Max = errMax = 0;
  return true;
}

bool seekMinJ3() {
  uint32_t lastKick = 0;
  const uint32_t t0 = millis();
  for (;;) {
    bool pressed;
    {
      hal::LockGuard g(rig.lock());
      Axis& e = rig.axis(J3);
      pressed = e.limMin();
      if (pressed) {
        e.hold();
        e.zeroAt(HOME_POS);
      } else if (millis() - lastKick >= 100) {
        lastKick = millis();
        e.openLoop(-0.30f, 300, lastKick, false);
      }
    }
    if (pressed) return true;
    if (!alive()) return false;
    if (millis() - t0 > 30000) return false;
  }
}

bool show() {
  depth = kk < 1.0f ? 10.0f : Z_DEPTH;
  {
    hal::LockGuard g(rig.lock());
    rig.cfg.axis[J3] = stored;  // una segunda pasada no hereda el modo rapido
    AxisParams& z = rig.cfg.axis[J2];  // solo RAM: 1 unidad = 1000 cuentas
    z.cpu = 1000.0f;
    z.maxDuty = HARD_MAX_DUTY;
    z.softMin = -(depth + 3.0f);
    z.softMax = 0.5f;
    z.stallMs = 1000;
    z.faultBrake = 1;
    // J2 sin PID: al llegar no intenta sujetar (el husillo no retrocede) y no puede calar por ello
    z.kp = z.ki = z.kd = 0.0f;
    z.minDuty = z.ff = z.kv = 0.0f;
    rig.cfg.axis[J3].faultBrake = 1;
    rig.axis(J2).enable();
    rig.axis(J2).zeroAt(0.0f);
    rig.axis(J3).markUnhomed();
    rig.axis(J3).enable();
  }
  rig.print("# referencia de J3\n");
  if (!seekMinJ3()) return false;
  if (!moveJ3(0.0f, 20.0f, 80.0f)) return false;
  {
    hal::LockGuard g(rig.lock());
    AxisParams& e = rig.cfg.axis[J3];
    e.maxDuty = HARD_MAX_DUTY;
    e.softMin = -J3_SOFT;
    e.softMax = J3_SOFT;
    if (e.kv <= 0.0f) e.kv = KV_J3;   // normalmente manda la flash (kv, kf y ka del 13/12/2026)
    guard = true;
  }
  rig.print("# 1: Z baja mientras J3 hace ondas amplias\n");
  moveZ(-depth);
  wave(45.0f, fastMode ? 4.0f : 5.0f);    // pico de 71 °/s en go max (57 en go)
  if (!untilZ(10000, "bajada")) return false;
  if (!stopWave()) return false;
  if (!moveJ3(0.0f, fastMode ? 70.0f : 50.0f, fastMode ? 400.0f : 200.0f)) return false;
  rig.print("# 2: Z sube mientras J3 tiembla deprisa\n");
  moveZ(-8.0f);
  wave(12.0f, fastMode ? 1.1f : 2.0f);    // pico de 69 °/s en go max (38 en go)
  if (!untilZ(6000, "subida")) return false;
  if (!stopWave()) return false;
  if (!moveJ3(0.0f, fastMode ? 70.0f : 50.0f, fastMode ? 400.0f : 200.0f)) return false;
  rig.print("# 3: saludo: tres golpes secos con Z rebotando\n");
  for (int i = 0; i < 3; ++i) {
    moveZ(-20.0f);
    const float gv = fastMode ? 70.0f : 60.0f, ga = fastMode ? 900.0f : 600.0f;
    if (!moveJ3(55.0f, gv, ga)) return false;
    if (!moveJ3(-55.0f, gv, ga)) return false;
    moveZ(-8.0f);
    if (!moveJ3(0.0f, gv, ga)) return false;
    if (!wait(300)) return false;
    // Z puede seguir subiendo hacia -8 en este momento: z es dónde va, no dónde acaba
    rig.print("R,golpe%d,z_en_ese_momento=%.2f,z_objetivo=-8.0,j3=%.0f..%.0f,err_max=%.1f\n", i + 1, static_cast<double>(rig.axis(J2).pos()),
              static_cast<double>(j3Min), static_cast<double>(j3Max), static_cast<double>(errMax));
    j3Min = j3Max = errMax = 0;
  }
  rig.print("# 4: final: ondas y vuelta a casa\n");
  moveZ(-3.0f);
  wave(30.0f, fastMode ? 2.7f : 3.0f);    // pico de 70 °/s en go max (63 en go)
  if (!untilZ(6000, "final")) return false;
  if (!stopWave()) return false;
  if (!moveJ3(0.0f, 30.0f, 100.0f)) return false;
  rig.print("# COREOGRAFIA COMPLETA\n");
  return true;
}
}  // namespace

void setup() {
  rig.begin("J2 y J3 a la vez: coreografía dentro de los límites");
  stored = rig.cfg.axis[J3];
  rig.setTickHook(tickHook, nullptr);
  rig.print("# go = coreografía · go suave = ensayo a un tercio · go max = al límite de velocidad · x = parar\n");
}

void loop() {
  rig.printEvents();
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) {
      const bool ok = show();
      {
        hal::LockGuard g(rig.lock());
        waving = fading = guard = false;
        zDir = 0;
        if (!ok) {
          for (int i = J2; i <= J3; ++i) {
            if (rig.axis(i).enabled()) rig.axis(i).forceFault(AxisFault::LIMIT);
          }
        }
      }
      vTaskDelay(500);
      rig.stopAll();
      rig.print("# motores libres\n");
    }
    return;
  }
  if (strEq(l, "go") || strEq(l, "go suave") || strEq(l, "go max")) {
    kk = strEq(l, "go suave") ? 0.35f : 1.0f;
    fastMode = strEq(l, "go max");
    rig.ask(1, "coreografia de J2 y J3");
  }
}
