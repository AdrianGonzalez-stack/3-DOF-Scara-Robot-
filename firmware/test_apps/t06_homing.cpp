// t06_homing: homing de un eje con trazas de cada fase y repetibilidad del cero.
// Comandos:
//   a <eje>        eje elegido
//   h              un homing   [pide "si"]
//   n <N> [dist]   N homings seguidos alejándose `dist` unidades entre uno y otro (por defecto 10)
//                  y calcula media / desviación / máximo del desplazamiento del cero
//   t              trazas on/off (modo, posición, finales cada 100 ms)
// Salida CSV para pc/analysis/homing_repeatability.py:  H,<i>,<desplazamiento>
// PASS: todos los homing terminan (home_done) y |desplazamiento| máx. < 0,5 unidades.
#include <cmath>

#include "TestKit.h"

namespace {
tk::TestRig rig;
int ax = 0;
bool trace = true;
uint32_t lastTrace = 0;
int remaining = 0;     // homings pendientes en una serie
int done = 0;
float awayDist = 10.0f;
enum Phase { IDLE_P, HOMING_P, MOVING_AWAY } phase = IDLE_P;
double sum = 0, sum2 = 0, maxAbs = 0;
int nShift = 0;
bool lastOk = false;

void onEvent(const Event& e, void*) {
  if (static_cast<int>(e.src) != ax + 1) return;
  if (e.code == EvCode::HOME_DONE) {
    lastOk = true;
    ++done;
    if (done > 1) {  // el primero no tiene referencia anterior
      const double s = e.b;
      rig.print("H,%d,%.4f\n", done - 1, s);
      sum += s;
      sum2 += s * s;
      if (std::fabs(s) > maxAbs) maxAbs = std::fabs(s);
      ++nShift;
    }
    phase = IDLE_P;
  } else if (e.code == EvCode::HOME_FAIL || e.code == EvCode::FAULT) {
    lastOk = false;
    remaining = 0;
    phase = IDLE_P;
    char name[24];
    snprintf(name, sizeof(name), "homing_%s", AXIS_NAMES[ax]);
    rig.result(name, false, "home_fail / fallo: revisa sentido (t04) y finales (t03)");
  }
}

void startHoming() {
  hal::LockGuard g(rig.lock());
  rig.axis(ax).enable();
  rig.axis(ax).startHoming(millis());
  phase = HOMING_P;
}

void report() {
  if (nShift == 0) return;
  const double mean = sum / nShift;
  const double sd = std::sqrt(std::fmax(0.0, sum2 / nShift - mean * mean));
  char det[64];
  snprintf(det, sizeof(det), "n=%d media=%.4f sd=%.4f max=%.4f %s", nShift, mean, sd, maxAbs, AXIS_UNITS[ax]);
  char name[24];
  snprintf(name, sizeof(name), "repetib_%s", AXIS_NAMES[ax]);
  rig.result(name, maxAbs < 0.5, det);
}
}  // namespace

void setup() {
  rig.begin("homing de un eje: fases y repetibilidad del cero (mecánica acoplada, con cuidado)");
  rig.setEventHook(onEvent, nullptr);
  rig.print("# a <eje> · h homing · n <N> [dist] serie · t trazas · fin\n");
  rig.print("# Parámetros: homedir=%d homeduty=%.2f homeslow=%.2f homeoff=%.2f hometwice=%d\n", rig.cfg.axis[ax].homeDir,
            static_cast<double>(rig.cfg.axis[ax].homeDuty), static_cast<double>(rig.cfg.axis[ax].homeSlow),
            static_cast<double>(rig.cfg.axis[ax].homeOff), rig.cfg.axis[ax].homeTwice);
}

void loop() {
  rig.printEvents();
  if (trace && phase != IDLE_P && millis() - lastTrace >= 100) {
    lastTrace = millis();
    hal::LockGuard g(rig.lock());
    Axis& a = rig.axis(ax);
    rig.print("T,%lu,%s,%.3f,%lld,%d,%d,%.2f\n", static_cast<unsigned long>(millis()), axisModeName(a.mode()),
              static_cast<double>(a.pos()), static_cast<long long>(a.counts()), a.limMin() ? 1 : 0, a.limMax() ? 1 : 0,
              static_cast<double>(a.duty()));
  }
  // Serie: alejarse y repetir
  if (remaining > 0 && phase == IDLE_P && lastOk) {
    hal::LockGuard g(rig.lock());
    Axis& a = rig.axis(ax);
    const float dir = rig.cfg.axis[ax].homeDir < 0 ? 1.0f : -1.0f;
    a.moveTo(a.pos() + dir * awayDist, true);
    phase = MOVING_AWAY;
  } else if (phase == MOVING_AWAY) {
    bool busy;
    {
      hal::LockGuard g(rig.lock());
      busy = rig.axis(ax).busy();
    }
    if (!busy) {
      --remaining;
      startHoming();
      if (remaining == 0) rig.print("# último homing de la serie\n");
    }
  } else if (remaining == 0 && phase == IDLE_P && nShift > 0 && done > 0) {
    static int reported = -1;
    if (reported != done) {
      reported = done;
      report();
    }
  }

  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) startHoming();
    if (act == 2) { sum = sum2 = maxAbs = 0; nShift = 0; done = 0; startHoming(); }
    return;
  }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  if (strEq(pl.argv[0], "a") && pl.argc > 1) {
    const int a = parseAxis(pl.argv[1]);
    if (a >= 0 && a < 3) ax = a;
    rig.print("# eje %s\n", AXIS_NAMES[ax]);
  } else if (strEq(pl.argv[0], "h")) {
    rig.ask(1, "homing del eje");
  } else if (strEq(pl.argv[0], "n") && pl.argc > 1) {
    long n = 0;
    if (!parseLong(pl.argv[1], &n) || n < 2 || n > 100) { rig.print("# N en 2..100\n"); return; }
    if (pl.argc > 2) parseFloat(pl.argv[2], &awayDist);
    remaining = static_cast<int>(n) - 1;
    rig.ask(2, "serie de homings (el eje se alejará entre uno y otro)");
  } else if (strEq(pl.argv[0], "t")) {
    trace = !trace;
  } else {
    rig.print("# a <eje> · h · n <N> [dist] · t · fin\n");
  }
}
