// t14_j3_dinamica: velocidad máxima física de J3 y seguimiento de rampas con aceleraciones altas.
// Secuencia automática (comando "go", pide "si"):
//   1. Referencia: va al final MIN a PWM 0,30 y fija ahí -117° (valor provisional del CAD).
//   2. Lazo abierto con PWM 0,35 / 0,55 / 0,75 / 0,95 en los dos sentidos: velocidad punta de cada uno.
//   3. Con esa medida calcula kv y hace rampas -60° <-> +60° cada vez más exigentes (PID en flash).
//   4. Vuelve a tocar el final MIN: la diferencia con la primera vez delata saltos de la correa.
// Seguridad: límites blandos ±80° (los finales están hacia ±117°), corte si pasa de ±95°, cualquier final
// pulsado fuera de la referencia o cualquier fallo del eje detiene la secuencia. "x" para todo.
// No guarda nada en la flash.
// Salida: "R,..." resúmenes · "S,tramo,t_ms,ref,pos,duty" a 50 Hz.
#include <cmath>

#include "TestKit.h"

namespace {
tk::TestRig rig;
constexpr int AX = J3;
constexpr float HOME_POS = -117.0f;
constexpr float REF_DUTY = 0.30f;
constexpr float SOFT = 80.0f;
constexpr float HARD_WINDOW = 95.0f;

struct Sample { uint16_t seg; uint32_t t; float ref, pos, duty; };
constexpr int N = 600;
Sample buf[N];
volatile int head = 0;
int tail = 0;

// Estadísticas del tramo en curso (las actualiza la tarea de control)
volatile bool logging = false;
volatile bool aborted = false;
volatile bool guard = false;  // ventana ±95°: solo durante la parte rápida
float lastBrake = 0;
uint16_t seg = 0;
uint32_t t0 = 0;
int decim = 0;
float hist[20];
int histN = 0;
float vPeak = 0, errMax = 0, dutyMax = 0, posMax = 0, posMin = 0, lastOut = 0;
float target = 0;
float topDuty = 0.35f;

void tickHook(void*) {
  Axis& a = rig.axis(AX);
  const float p = a.pos();
  if (guard && std::fabs(p) > HARD_WINDOW && a.enabled()) {
    a.forceFault(AxisFault::LIMIT);  // freno; ningun pulso posterior lo vuelve a habilitar
    aborted = true;
  }
  if (!logging) return;
  const int k = histN % 20;
  if (histN >= 20) {
    const float v = std::fabs(p - hist[k]) / 0.1f;  // ventana de 100 ms a 200 Hz
    if (v > vPeak) vPeak = v;
  }
  hist[k] = p;
  ++histN;
  const float e = std::fabs(a.ref() - p);
  if (a.mode() == AxisMode::POSITION && e > errMax) errMax = e;
  if (std::fabs(a.duty()) > dutyMax) dutyMax = std::fabs(a.duty());
  if (p > posMax) posMax = p;
  if (p < posMin) posMin = p;
  if (std::fabs(p - target) > 0.5f) lastOut = static_cast<float>(millis() - t0);
  if (++decim < 4) return;
  decim = 0;
  const int h = head;
  const int n = (h + 1) % N;
  if (n == tail) return;
  buf[h] = Sample{seg, millis() - t0, a.ref(), p, a.duty()};
  head = n;
}

void drain() {
  while (tail != head) {
    const Sample& s = buf[tail];
    rig.print("S,%u,%lu,%.2f,%.2f,%.3f\n", s.seg, static_cast<unsigned long>(s.t), static_cast<double>(s.ref),
              static_cast<double>(s.pos), static_cast<double>(s.duty));
    tail = (tail + 1) % N;
  }
}

// Atiende la consola y comprueba las condiciones de parada comunes
bool alive() {
  drain();
  rig.printEvents();
  rig.readLine();  // "x" para todo desde dentro
  vTaskDelay(1);
  AxisMode m;
  {
    hal::LockGuard g(rig.lock());
    m = rig.axis(AX).mode();
  }
  if (aborted) { rig.print("# ABORTADO: fuera de la ventana de %.0f grados\n", static_cast<double>(HARD_WINDOW)); return false; }
  if (m == AxisMode::FAULT) { rig.print("# ABORTADO: fallo del eje\n"); return false; }
  if (m == AxisMode::DISABLED) { rig.print("# ABORTADO: eje deshabilitado (x)\n"); return false; }
  return true;
}

bool anyLimit() {
  hal::LockGuard g(rig.lock());
  return rig.axis(AX).limMin() || rig.axis(AX).limMax();
}

bool wait(uint32_t ms) {
  const uint32_t end = millis() + ms;
  while (static_cast<int32_t>(millis() - end) < 0) {
    if (!alive()) return false;
  }
  return true;
}

void startStats(float tgt) {
  hal::LockGuard g(rig.lock());
  ++seg;
  t0 = millis();
  histN = decim = 0;
  vPeak = errMax = dutyMax = lastOut = 0;
  posMax = posMin = rig.axis(AX).pos();
  target = tgt;
  logging = true;
}

// Va al final MIN a PWM bajo. posAtTrip = posición (referencia anterior) en la que ha saltado.
bool seekMin(float* posAtTrip) {
  {
    hal::LockGuard g(rig.lock());
    rig.axis(AX).markUnhomed();
    rig.axis(AX).enable();
  }
  const uint32_t start = millis();
  uint32_t lastKick = 0;
  for (;;) {
    bool pressed;
    {
      hal::LockGuard g(rig.lock());
      Axis& a = rig.axis(AX);
      pressed = a.limMin();
      if (pressed) {
        *posAtTrip = a.pos();
        a.hold();
      } else if (millis() - lastKick >= 100) {
        lastKick = millis();
        a.openLoop(-REF_DUTY, 300, lastKick, false);
      }
    }
    if (pressed) return true;
    if (!alive()) return false;
    if (millis() - start > 30000) { rig.print("# ABORTADO: el final MIN no salta\n"); return false; }
  }
}

bool moveRamp(float tgt, float vmax, float amax) {
  startStats(tgt);
  // El tramo puede empezar apoyado en el final MIN (tras la referencia): solo cuenta si no se suelta
  bool minAtStart;
  float startPos;
  {
    hal::LockGuard g(rig.lock());
    minAtStart = rig.axis(AX).limMin();
    startPos = rig.axis(AX).pos();
    rig.cfg.axis[AX].vmax = vmax;
    rig.cfg.axis[AX].amax = amax;
    rig.axis(AX).enable();
    rig.axis(AX).moveTo(tgt, true);
  }
  for (;;) {
    bool busy;
    {
      hal::LockGuard g(rig.lock());
      busy = rig.axis(AX).busy();
    }
    if (!busy) break;
    if (!alive()) return false;
    bool hit;
    {
      hal::LockGuard g(rig.lock());
      Axis& a = rig.axis(AX);
      if (!a.limMin()) minAtStart = false;
      hit = a.limMax() || (a.limMin() && (!minAtStart || std::fabs(a.pos() - startPos) > 10.0f));
    }
    if (hit) { rig.print("# ABORTADO: final pulsado durante una rampa\n"); return false; }
    if (millis() - t0 > 20000) { rig.print("# ABORTADO: la rampa no termina\n"); return false; }
  }
  const bool ok = wait(600);
  logging = false;
  return ok;
}

// Lazo abierto: PWM en rampa de 0,3 s hasta duty y freno al pasar cut. Devuelve la velocidad punta.
bool openRun(float dir, float duty, float cut, float* speed) {
  startStats(cut);
  {
    hal::LockGuard g(rig.lock());
    rig.axis(AX).enable();
  }
  uint32_t lastKick = 0;
  for (;;) {
    float p;
    {
      hal::LockGuard g(rig.lock());
      Axis& a = rig.axis(AX);
      p = a.pos();
      if (millis() - lastKick >= 20) {
        lastKick = millis();
        float d = 0.20f + (duty - 0.20f) * static_cast<float>(lastKick - t0) / 300.0f;
        if (d > duty) d = duty;
        a.openLoop(dir * d, 300, lastKick, false);
      }
    }
    if ((dir > 0 && p >= cut) || (dir < 0 && p <= cut)) break;
    if (!alive()) return false;
    if (anyLimit()) { rig.print("# ABORTADO: final pulsado en lazo abierto\n"); return false; }
    if (millis() - t0 > 15000) { rig.print("# ABORTADO: no llega al punto de corte\n"); return false; }
  }
  const float atCut = rig.axis(AX).pos();
  {
    hal::LockGuard g(rig.lock());
    rig.axis(AX).openLoop(0.0f, 500, millis(), false);  // duty 0 = freno
  }
  if (!wait(700)) return false;
  logging = false;
  *speed = vPeak;
  lastBrake = std::fabs(rig.axis(AX).pos() - atCut);
  rig.print("R,lazo_abierto,tramo=%u,pwm=%+.2f,vpunta=%.1f,frenada=%.1f\n", seg, static_cast<double>(dir * duty),
            static_cast<double>(vPeak), static_cast<double>(lastBrake));
  if (lastBrake > 15.0f) {
    rig.print("# ABORTADO: la frenada pasa de 15 grados, no subo mas el PWM\n");
    return false;
  }
  return true;
}

// fast = false: PWM 0,35, límites blandos guardados y sin ventana (referencia en el final).
// fast = true: PWM hasta `top`, límites ±80° y corte a ±95°.
void setFast(bool fast, float top, float softMin, float softMax) {
  hal::LockGuard g(rig.lock());
  AxisParams& p = rig.cfg.axis[AX];
  p.maxDuty = fast ? top : TEST_APP_MAX_DUTY;
  p.softMin = fast ? -SOFT : softMin;
  p.softMax = fast ? SOFT : softMax;
  guard = fast;
}

bool sequence(float top) {
  float first = 0, again = 0;
  float softMin, softMax;
  {
    hal::LockGuard g(rig.lock());
    softMin = rig.cfg.axis[AX].softMin;
    softMax = rig.cfg.axis[AX].softMax;
    rig.cfg.axis[AX].faultBrake = 1;
  }
  setFast(false, top, softMin, softMax);
  rig.print("# 1/4 referencia en el final MIN (PWM maximo de esta pasada: %.2f)\n", static_cast<double>(top));
  if (!seekMin(&first)) return false;
  {
    hal::LockGuard g(rig.lock());
    rig.axis(AX).zeroAt(HOME_POS);
  }
  if (!moveRamp(-70.0f, 15.0f, 60.0f)) return false;
  setFast(true, top, softMin, softMax);

  rig.print("# 2/4 velocidad en lazo abierto\n");
  const float duties[4] = {0.35f, 0.55f, 0.75f, 0.95f};
  float v[4] = {0, 0, 0, 0};
  int n = 0;
  for (int i = 0; i < 4 && duties[i] <= top + 0.001f; ++i) {
    float fwd = 0, back = 0;
    if (!openRun(+1.0f, duties[i], 55.0f, &fwd)) return false;
    if (!openRun(-1.0f, duties[i], -55.0f, &back)) return false;
    v[i] = 0.5f * (fwd + back);
    n = i + 1;
    if (!moveRamp(-70.0f, 15.0f, 60.0f)) return false;
  }
  if (n >= 2) {
  float kv = v[n - 1] > v[0] + 1.0f ? (duties[n - 1] - duties[0]) / (v[n - 1] - v[0]) : 0.0f;
  if (kv > 0.05f) kv = 0.05f;
  rig.print("R,motor,v35=%.1f,v55=%.1f,v75=%.1f,v95=%.1f,kv=%.4f\n", static_cast<double>(v[0]), static_cast<double>(v[1]),
            static_cast<double>(v[2]), static_cast<double>(v[3]), static_cast<double>(kv));

  rig.print("# 3/4 rampas -60 <-> +60\n");
  const float vt = v[n - 1];
  struct Case { float v, a; bool ff; };
  const Case cases[] = {{20.0f, 60.0f, false}, {20.0f, 60.0f, true},        {0.50f * vt, 150.0f, true},
                        {0.70f * vt, 300.0f, true}, {0.85f * vt, 600.0f, true}, {0.85f * vt, 1200.0f, true}};
  if (!moveRamp(-60.0f, 15.0f, 60.0f)) return false;
  for (const Case& c : cases) {
    {
      hal::LockGuard g(rig.lock());
      rig.cfg.axis[AX].kv = c.ff ? kv : 0.0f;
    }
    for (int leg = 0; leg < 2; ++leg) {
      const float tgt = leg == 0 ? 60.0f : -60.0f;
      const bool ok = moveRamp(tgt, c.v, c.a);
      const float over = leg == 0 ? posMax - tgt : tgt - posMin;
      rig.print("R,rampa,tramo=%u,vmax=%.1f,amax=%.0f,kv=%.4f,vpunta=%.1f,err_max=%.2f,sobre=%.2f,asienta_ms=%.0f,pwm_max=%.2f,%s\n",
                seg, static_cast<double>(c.v), static_cast<double>(c.a), static_cast<double>(c.ff ? kv : 0.0f),
                static_cast<double>(vPeak), static_cast<double>(errMax), static_cast<double>(over > 0 ? over : 0.0f),
                static_cast<double>(lastOut), static_cast<double>(dutyMax), ok ? "ok" : "FALLO");
      if (!ok) return false;
    }
  }
  {
    hal::LockGuard g(rig.lock());
    rig.cfg.axis[AX].kv = kv;
  }
  }  // n >= 2

  rig.print("# 4/4 comprobacion de la referencia\n");
  if (!moveRamp(-70.0f, 15.0f, 60.0f)) return false;
  setFast(false, top, softMin, softMax);
  if (!seekMin(&again)) return false;
  rig.print("R,referencia,deriva=%.2f_grados\n", static_cast<double>(again - HOME_POS));
  {
    hal::LockGuard g(rig.lock());
    rig.axis(AX).zeroAt(HOME_POS);
  }
  if (!moveRamp(0.0f, 15.0f, 60.0f)) return false;
  rig.print("# SECUENCIA COMPLETA\n");
  return true;
}
}  // namespace

void setup() {
  rig.begin("J3: velocidad máxima y rampas con aceleraciones altas (PWM hasta 0,95)");
  rig.setTickHook(tickHook, nullptr);
  rig.print("# go [pwm_max 0.35..0.95] = secuencia · x = parar\n");
}

void loop() {
  rig.printEvents();
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) {
      aborted = false;
      const bool ok = sequence(topDuty);
      logging = false;
      guard = false;
      if (!ok) {  // frenar antes de soltar
        {
          hal::LockGuard g(rig.lock());
          if (rig.axis(AX).enabled()) rig.axis(AX).forceFault(AxisFault::LIMIT);
        }
        vTaskDelay(500);
      }
      rig.stopAll();  // primero parar; despues vaciar el registro
      drain();
      rig.print("# motores libres\n");
    }
    return;
  }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  if (strEq(pl.argv[0], "go")) {
    float d = 0.35f;
    if (pl.argc > 1 && (!parseFloat(pl.argv[1], &d) || d < 0.35f || d > HARD_MAX_DUTY)) {
      rig.print("# pwm fuera de rango (0,35 a 0,95)\n");
      return;
    }
    topDuty = d;
    rig.ask(1, "secuencia de J3");
  }
}
