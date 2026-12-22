// t12_z_ciclo: ciclos de Z (J2) de final a final en lazo abierto, subiendo el PWM en cada ciclo
// hasta el máximo del firmware (HARD_MAX_DUTY = 0,95). Mide la velocidad de cada tramo.
// Seguridad:
//   - Solo se arma si los dos finales de J2 se han visto pulsados A MANO desde el arranque
//     (comprueba que llegan y que están en su sitio) y ahora están sueltos.
//   - El PWM se renueva cada 100 ms con caducidad de 300 ms: si el programa se cuelga, el motor para.
//   - Al llegar al final, el propio Axis corta el PWM hacia él (freno) y el programa deja el eje libre.
//   - Calado activo (0,4 s sin moverse) y tiempo máximo por tramo.
//   - x = PARAR TODO en cualquier momento.
// Comandos:
//   c [pwm_max] [paso] [pwm_ini]  ciclo: baja a "J2 abajo" con pwm_ini y después sube/baja con pwm_ini,
//                        pwm_ini+paso, ... hasta pwm_max (por defecto 0,95, 0,15 y 0,35)   [pide "si"]
//   v                    estado de los finales de J2 en vivo on/off
#include "TestKit.h"

namespace {
tk::TestRig rig;
constexpr int AX = J2;
constexpr float D_MIN = 0.35f;       // J2 no arranca con 0,25
float dStart = D_MIN;                // PWM del primer ciclo (y de la bajada inicial)
constexpr uint32_t LEG_TIMEOUT_MS = 300000;
constexpr float MM_PER_COUNT = 0.001f;  // ≈1 mm / 1000 cuentas (pie de rey, 08/11/2026; lo fija t07)

enum class St { IDLE, LEG, PAUSE };
St st = St::IDLE;
bool seenMin = false, seenMax = false, live = false;
float dMax = HARD_MAX_DUTY, dStep = 0.15f;
float duty = 0.0f;       // |PWM| del tramo
int dir = 0;             // +1 sube (hacia J2 arriba), -1 baja
bool initialDown = false;
uint32_t legStart = 0, lastKick = 0, lastInfo = 0, pauseEnd = 0, lastLive = 0;
int64_t c0 = 0;
float peakCps = 0.0f;
int legNo = 0;
bool otherReleased = false;

bool limTarget() { return dir > 0 ? rig.axis(AX).limMax() : rig.axis(AX).limMin(); }

void stopAxis() {
  hal::LockGuard g(rig.lock());
  rig.axis(AX).disable();
}

void startLeg(int d, float dutyAbs) {
  dir = d;
  duty = dutyAbs;
  peakCps = 0.0f;
  otherReleased = false;
  {
    hal::LockGuard g(rig.lock());
    c0 = rig.axis(AX).counts();
    if (limTarget()) {  // ya está en ese final
      rig.axis(AX).disable();
      st = St::PAUSE;
      pauseEnd = millis() + 200;
      rig.print("# tramo %s: ya estaba en el final\n", dir > 0 ? "SUBE" : "BAJA");
      return;
    }
    rig.axis(AX).enable();
    rig.axis(AX).openLoop(static_cast<float>(dir) * duty, 300, millis(), true);
  }
  legStart = lastKick = lastInfo = millis();
  st = St::LEG;
  rig.print("# tramo %d: %s a PWM %.2f\n", ++legNo, dir > 0 ? "SUBE" : "BAJA", static_cast<double>(duty));
}

void abortCycle(const char* why) {
  stopAxis();
  st = St::IDLE;
  rig.print("# CICLO ABORTADO: %s\n", why);
  rig.result("ciclo_z", false, why);
}

// Siguiente tramo tras llegar a un final
void nextLeg() {
  if (initialDown) {
    initialDown = false;
    startLeg(+1, dStart);
    return;
  }
  if (dir > 0) {  // ha subido: baja con el mismo PWM
    startLeg(-1, duty);
    return;
  }
  const float nd = duty + dStep;  // ha bajado: siguiente PWM
  if (duty >= dMax - 1e-4f) {
    st = St::IDLE;
    rig.print("# CICLO COMPLETO: Z en \"J2 abajo\"\n");
    rig.result("ciclo_z", true, "todos los tramos de final a final");
    return;
  }
  startLeg(+1, nd > dMax ? dMax : nd);
}

void serviceLeg() {
  const uint32_t now = millis();
  bool arrived, other, running;
  AxisMode m;
  int64_t c;
  float cps;
  {
    hal::LockGuard g(rig.lock());
    arrived = limTarget();
    other = dir > 0 ? rig.axis(AX).limMin() : rig.axis(AX).limMax();
    m = rig.axis(AX).mode();
    running = m == AxisMode::OPEN_LOOP;
    c = rig.axis(AX).counts();
    cps = rig.axis(AX).countsPerSec();
    if (arrived) rig.axis(AX).disable();
  }
  if (fabsf(cps) > peakCps) peakCps = fabsf(cps);
  if (arrived) {
    const uint32_t ms = now - legStart;
    const double dc = static_cast<double>(c > c0 ? c - c0 : c0 - c);
    const double avg = ms ? dc * 1000.0 / ms : 0.0;
    rig.print("TRAMO,%d,%s,pwm=%.2f,ms=%lu,cuentas=%.0f,media=%.0f c/s,pico=%.0f c/s,~%.1f mm,~%.2f mm/s\n", legNo,
              dir > 0 ? "sube" : "baja", static_cast<double>(duty), static_cast<unsigned long>(ms), dc, avg,
              static_cast<double>(peakCps), dc * MM_PER_COUNT, avg * MM_PER_COUNT);
    st = St::PAUSE;
    pauseEnd = now + 800;
    return;
  }
  // El final de partida se suelta al poco; si vuelve a pulsarse durante el tramo, algo va mal
  if (!other) otherReleased = true;
  else if (otherReleased) { abortCycle("se ha pulsado el final CONTRARIO (sentido o cables mal)"); return; }
  if (m == AxisMode::FAULT) { abortCycle("fallo del eje (calado?): mira el evento"); return; }
  if (!running && m != AxisMode::DISABLED) { abortCycle("el eje ha salido de lazo abierto"); return; }
  if (m == AxisMode::DISABLED) { abortCycle("eje deshabilitado (x?)"); return; }
  if (now - legStart > LEG_TIMEOUT_MS) { abortCycle("tiempo máximo del tramo"); return; }
  if (now - lastKick >= 100) {
    lastKick = now;
    hal::LockGuard g(rig.lock());
    rig.axis(AX).openLoop(static_cast<float>(dir) * duty, 300, now, true);
  }
  if (now - lastInfo >= 2000) {
    lastInfo = now;
    rig.print("P,%lu,pwm=%+.2f,cuentas=%lld,%.0f c/s\n", static_cast<unsigned long>(now - legStart),
              static_cast<double>(dir * duty), static_cast<long long>(c - c0), static_cast<double>(cps));
  }
}

void help() {
  rig.print("# c [pwm_max] [paso] ciclo (por defecto %.2f y %.2f) · v finales en vivo · x PARAR · fin\n",
            static_cast<double>(HARD_MAX_DUTY), 0.15);
  rig.print("# Para armar: pulsa A MANO \"J2 abajo\" y \"J2 arriba\" una vez cada uno (visto: %s / %s)\n",
            seenMin ? "si" : "no", seenMax ? "si" : "no");
}
}  // namespace

void setup() {
  rig.begin("ciclos de Z de final a final con PWM creciente (lazo abierto)");
  {
    hal::LockGuard g(rig.lock());
    rig.cfg.axis[AX].maxDuty = HARD_MAX_DUTY;  // solo RAM: esta prueba llega al tope del firmware
  }
  int cMin, cMax;
  {
    hal::LockGuard g(rig.lock());
    cMin = rig.axis(AX).limitMin().probe();
    cMax = rig.axis(AX).limitMax().probe();
  }
  rig.print("# J2 abajo GPIO%d: %s · J2 arriba GPIO%d: %s · LIMIT_ACTIVE_LOW=%d\n", AXIS_PINS[AX].limMin,
            cMin ? "conectado" : "SUELTO", AXIS_PINS[AX].limMax, cMax ? "conectado" : "SUELTO", LIMIT_ACTIVE_LOW);
  help();
}

void loop() {
  rig.printEvents();
  const uint32_t now = millis();
  if (st == St::IDLE) {
    bool pmin, pmax;
    {
      hal::LockGuard g(rig.lock());
      pmin = rig.axis(AX).limMin();
      pmax = rig.axis(AX).limMax();
    }
    if (pmin && !seenMin) { seenMin = true; rig.print("# visto pulsado: J2 abajo (GPIO%d)\n", AXIS_PINS[AX].limMin); }
    if (pmax && !seenMax) { seenMax = true; rig.print("# visto pulsado: J2 arriba (GPIO%d)\n", AXIS_PINS[AX].limMax); }
    if (live && now - lastLive >= 300) {
      lastLive = now;
      rig.print("L J2 abajo=%d J2 arriba=%d\n", pmin ? 1 : 0, pmax ? 1 : 0);
    }
  } else if (st == St::LEG) {
    serviceLeg();
  } else if (st == St::PAUSE && static_cast<int32_t>(now - pauseEnd) >= 0) {
    nextLeg();
  }

  char* l = rig.readLine();
  if (!l) {  // "x" lo gestiona readLine (stopAll): el tramo lo detecta como eje deshabilitado
    vTaskDelay(1);
    return;
  }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) {
      legNo = 0;
      bool pmin;
      {
        hal::LockGuard g(rig.lock());
        pmin = rig.axis(AX).limMin();
      }
      if (pmin) {  // ya abajo: el primer tramo sube con dStart
        initialDown = false;
        startLeg(+1, dStart);
      } else {
        initialDown = true;
        startLeg(-1, dStart);
      }
    }
    return;
  }
  if (st != St::IDLE) {
    rig.print("# ciclo en marcha: x para parar\n");
    return;
  }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  if (strEq(pl.argv[0], "c")) {
    float a = HARD_MAX_DUTY, b = 0.15f, s = D_MIN;
    if (pl.argc > 1 && (!parseFloat(pl.argv[1], &a) || a < D_MIN || a > HARD_MAX_DUTY)) {
      rig.print("# pwm_max fuera de rango (%.2f a %.2f)\n", static_cast<double>(D_MIN), static_cast<double>(HARD_MAX_DUTY));
      return;
    }
    if (pl.argc > 2 && (!parseFloat(pl.argv[2], &b) || b < 0.02f || b > 0.6f)) {
      rig.print("# paso fuera de rango (0,02 a 0,6)\n");
      return;
    }
    if (pl.argc > 3 && (!parseFloat(pl.argv[3], &s) || s < D_MIN || s > a)) {
      rig.print("# pwm_ini fuera de rango (%.2f a pwm_max)\n", static_cast<double>(D_MIN));
      return;
    }
    dStart = s;
    bool pmin, pmax;
    {
      hal::LockGuard g(rig.lock());
      pmin = rig.axis(AX).limMin();
      pmax = rig.axis(AX).limMax();
    }
    if (!seenMin || !seenMax) { help(); return; }
    if (pmin && pmax) { rig.print("# los dos finales pulsados a la vez: revisa el cableado\n"); return; }
    dMax = a;
    dStep = b;
    char q[96];
    snprintf(q, sizeof(q), "ciclo de Z final a final, PWM %.2f -> %.2f (paso %.2f)", static_cast<double>(dStart),
             static_cast<double>(dMax), static_cast<double>(dStep));
    rig.ask(1, q);
  } else if (strEq(pl.argv[0], "v")) {
    live = !live;
  } else {
    help();
  }
}
