// t08_pid_step: respuesta al escalón con el PID ajustable en caliente.
// Requiere cpu y sentidos correctos (t04, t07). No necesita homing: el escalón es relativo.
// Comandos:
//   a <eje>              eje elegido
//   pid <kp> <ki> <kd>   ganancias
//   s <amplitud> [seg]   escalón (sin rampa) de `amplitud` unidades y registro durante seg (2 s)  [pide "si"]
//   r <amplitud> [seg]   movimiento con rampa (vmax/amax)  [pide "si"]
//   g                    guarda el PID en la flash
// Salida CSV a 100 Hz (para pc/analysis/step_metrics.py):  S,t_ms,ref,pos,duty
#include "TestKit.h"

namespace {
tk::TestRig rig;
int ax = 0;
float amp = 0.0f;
float secs = 2.0f;
bool ramp = false;

// Registro: la tarea de control escribe en un anillo, el bucle principal lo imprime
struct Sample { uint32_t t; float ref, pos, duty; };
constexpr int N = 256;
Sample buf[N];
volatile int head = 0;
int tail = 0;
volatile bool logging = false;
uint32_t logUntil = 0;
uint32_t t0 = 0;
int decim = 0;

void tickHook(void*) {
  if (!logging) return;
  if (++decim < 2) return;  // 200 Hz -> 100 Hz
  decim = 0;
  const int h = head;
  const int n = (h + 1) % N;
  if (n == tail) return;
  Axis& a = rig.axis(ax);
  buf[h] = Sample{millis() - t0, a.ref(), a.pos(), a.duty()};
  head = n;
}

void start(bool withRamp) {
  hal::LockGuard g(rig.lock());
  Axis& a = rig.axis(ax);
  a.enable();
  a.hold();
  t0 = millis();
  logging = true;
  logUntil = t0 + static_cast<uint32_t>(secs * 1000.0f);
  a.moveTo(a.pos() + amp, withRamp);
}
}  // namespace

void setup() {
  rig.begin("respuesta al escalón y ajuste del PID");
  rig.setTickHook(tickHook, nullptr);
  rig.print("# a <eje> · pid kp ki kd · s <amp> [seg] escalón · r <amp> [seg] rampa · g guardar · fin\n");
  for (int i = 0; i < NUM_AXES; ++i) {
    rig.print("# %s pid %.4g %.4g %.4g maxduty=%.2f\n", AXIS_NAMES[i], static_cast<double>(rig.cfg.axis[i].kp),
              static_cast<double>(rig.cfg.axis[i].ki), static_cast<double>(rig.cfg.axis[i].kd),
              static_cast<double>(rig.cfg.axis[i].maxDuty));
  }
}

void loop() {
  rig.printEvents();
  while (tail != head) {
    const Sample& s = buf[tail];
    rig.print("S,%lu,%.4f,%.4f,%.4f\n", static_cast<unsigned long>(s.t), static_cast<double>(s.ref),
              static_cast<double>(s.pos), static_cast<double>(s.duty));
    tail = (tail + 1) % N;
  }
  if (logging && static_cast<int32_t>(millis() - logUntil) >= 0) {
    logging = false;
    hal::LockGuard g(rig.lock());
    const float err = rig.axis(ax).ref() - rig.axis(ax).pos();
    rig.print("# fin del registro: error final %.4f %s\n", static_cast<double>(err), AXIS_UNITS[ax]);
    rig.print("# Guarda la salida (líneas S,...) con: python -m robotctl log ... o copia y pega en un CSV\n");
  }
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) start(ramp);
    return;
  }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  float kp, ki, kd;
  if (strEq(pl.argv[0], "a") && pl.argc > 1) {
    const int a = parseAxis(pl.argv[1]);
    if (a >= 0 && a < 3) ax = a;
    rig.print("# eje %s\n", AXIS_NAMES[ax]);
  } else if (strEq(pl.argv[0], "pid") && pl.argc > 3 && parseFloat(pl.argv[1], &kp) && parseFloat(pl.argv[2], &ki) &&
             parseFloat(pl.argv[3], &kd)) {
    hal::LockGuard g(rig.lock());
    rig.cfg.axis[ax].kp = kp;
    rig.cfg.axis[ax].ki = ki;
    rig.cfg.axis[ax].kd = kd;
    rig.print("# %s pid %.4g %.4g %.4g\n", AXIS_NAMES[ax], static_cast<double>(kp), static_cast<double>(ki), static_cast<double>(kd));
  } else if ((strEq(pl.argv[0], "s") || strEq(pl.argv[0], "r")) && pl.argc > 1 && parseFloat(pl.argv[1], &amp)) {
    secs = 2.0f;
    if (pl.argc > 2) parseFloat(pl.argv[2], &secs);
    if (secs > 10.0f) secs = 10.0f;
    ramp = strEq(pl.argv[0], "r");
    rig.ask(1, ramp ? "movimiento con rampa" : "escalón");
  } else if (strEq(pl.argv[0], "g")) {
    StoredConfig full;
    loadConfig(rig.store(), full);
    for (int i = 0; i < NUM_AXES; ++i) {
      full.axis[i].kp = rig.cfg.axis[i].kp;
      full.axis[i].ki = rig.cfg.axis[i].ki;
      full.axis[i].kd = rig.cfg.axis[i].kd;
    }
    rig.print(saveConfig(rig.store(), full) ? "# PID guardado\n" : "# ERROR al guardar\n");
  } else {
    rig.print("# a <eje> · pid kp ki kd · s <amp> [seg] · r <amp> [seg] · g · fin\n");
  }
}
