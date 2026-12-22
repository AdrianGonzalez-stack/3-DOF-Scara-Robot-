// t17_j3_ajuste: banco para ajustar el PID de J3 (codo) a su velocidad máxima, con Z opcionalmente en marcha.
// Nada se guarda en la flash: las ganancias se cambian en RAM con "k" y se prueban con ondas y rampas.
// Comandos:
//   ref                      (pide "si") busca el final MIN de J3, fija -117° y va a 0°. Z toma su posición como 0.
//   k kp ki kd kv [minduty] [imax]   ganancias de J3 en RAM
//   ka <duty/(°/s²)>         anticipación de aceleración (solo en las ondas; el firmware no la tiene)
//   w <amp> <periodo_s> <ciclos>     onda senoidal en modo TRACK; mide el error con la envolvente completa
//   m <destino> <vmax> <amax>        rampa punto a punto en modo POSITION (la del firmware: solo kv)
//   t <destino> <vmax> <amax>        la misma rampa generada aquí en TRACK, con toda la anticipación (kv, ka, kf)
//   kf <duty+> [duty-]       anticipación del rozamiento seco, por sentido · kvn <factor>  kv al ir en negativo
//   z 0|1                    Z rebotando entre 0 y -30 mil cuentas a PWM 0,95 mientras se prueba J3
//   p                        ganancias actuales · clr  quita un fallo · x  para todo
// Salida: "R,..." resumen de cada prueba · "S,t_ms,ref,pos,duty" a 50 Hz · "FIN" al terminar cada prueba.
// Seguridad: J3 dentro de ±70° (corte a ±85°); Z dentro de [-33, +0,5] mil cuentas; final inesperado o fallo paran todo.
#include <cmath>
#include <cstdlib>
#include <cstring>

#include "TestKit.h"

namespace {
tk::TestRig rig;
constexpr float HOME_POS = -117.0f;
constexpr float J3_SOFT = 70.0f;
constexpr float J3_WINDOW = 85.0f;
constexpr float Z_DEPTH = 30.0f;
constexpr float TWO_PI_F = 6.2831853f;
constexpr float DT = 1.0f / CONTROL_HZ;

struct Sample { uint32_t t; float ref, pos, duty; };
constexpr int N = 1500;  // 30 s a 50 Hz
Sample buf[N];
volatile int nS = 0;
int decim = 0;
uint32_t tStart = 0;

volatile bool guard = false, referenced = false;
volatile bool logging = false, waving = false, waveDone = false, zOn = false;
float amp = 0, period = 4, phase = 0, envelope = 0, ka = 0;
float kfPos = 0, kfNeg = 0, kvNegScale = 1.0f;  // rozamiento seco por sentido [duty] y factor de kv al ir en negativo
// rampa propia en TRACK (misma ley que la del firmware, pero con toda la anticipación)
volatile bool profiling = false, profDone = false;
float pTarget = 0, pRef = 0, pVel = 0, pVmax = 0, pAmax = 0;
int settleTicks = 0;

// Anticipación completa -> velocidad equivalente para Axis::track (que multiplica por kv)
float ffVel(float v, float acc) {
  (void)acc;  // desde el 13/12 kf y ka los aplica el propio firmware (Axis::motionFf) a partir de v
  return v;
}
int cyclesLeft = 0;
// estadísticas (envolvente completa en las ondas; todo el movimiento en las rampas)
float errMax = 0, errSq = 0, errPos = 0, errNeg = 0, dutyMax = 0, vPeak = 0, posMin = 0, posMax = 0;
uint32_t nStat = 0, nPos = 0, nNeg = 0, nSat = 0;
bool statOn = false;
int zDir = 0;
float zDuty = 0;
int zHold = 0;

void resetStats() {
  errMax = errSq = errPos = errNeg = dutyMax = vPeak = 0;
  posMin = 1e9f;
  posMax = -1e9f;
  nStat = nPos = nNeg = nSat = 0;
}

void tickHook(void*) {
  Axis& z = rig.axis(J2);
  Axis& e = rig.axis(J3);
  const float p = e.pos();
  if (guard && std::fabs(p) > J3_WINDOW && e.enabled()) {
    e.forceFault(AxisFault::LIMIT);
    z.forceFault(AxisFault::LIMIT);
  }
  float refVel = 0;
  if (waving && e.enabled()) {
    const float w = TWO_PI_F / period;
    const float target = cyclesLeft > 1 ? 1.0f : 0.0f;  // el último ciclo se apaga
    const float slope = DT / period;  // entrada y salida en un periodo entero
    float envRate = 0;
    if (envelope < target) { envelope = std::fmin(target, envelope + slope); envRate = 1.0f / period; }
    if (envelope > target) { envelope = std::fmax(target, envelope - slope); envRate = -1.0f / period; }
    if (envelope >= 1.0f || envelope <= 0.0f) envRate = 0;
    phase += w * DT;
    if (phase >= TWO_PI_F) {
      phase -= TWO_PI_F;
      if (--cyclesLeft <= 0) {
        waving = false;
        waveDone = true;
        e.hold();
      }
    }
    if (waving) {
      const float a = amp * envelope;
      refVel = a * w * std::cos(phase) + amp * envRate * std::sin(phase);
      const float acc = -a * w * w * std::sin(phase) + 2.0f * amp * envRate * w * std::cos(phase);
      e.track(a * std::sin(phase), ffVel(refVel, acc));
      if (envelope >= 1.0f) { if (++settleTicks > 100) statOn = true; } else { settleTicks = 0; statOn = false; }
    }
  }
  if (profiling && e.enabled()) {
    const float er = pTarget - pRef;
    const float vcmd = (er > 0 ? 1.0f : -1.0f) * std::fmin(pVmax, std::sqrt(2.0f * pAmax * std::fabs(er)));
    float dv = vcmd - pVel;
    if (dv > pAmax * DT) dv = pAmax * DT;
    if (dv < -pAmax * DT) dv = -pAmax * DT;
    pVel += dv;
    float nref = pRef + pVel * DT;
    float acc = dv / DT;
    if ((er > 0 && nref >= pTarget) || (er < 0 && nref <= pTarget) || er == 0.0f) {
      nref = pTarget;
      pVel = 0;
      acc = 0;
      profDone = true;
    }
    pRef = nref;
    refVel = pVel;
    e.track(pRef, ffVel(pVel, acc));
  }
  if (statOn && e.enabled()) {
    const float err = e.ref() - p;
    const float ae = std::fabs(err);
    if (ae > errMax) errMax = ae;
    errSq += err * err;
    ++nStat;
    const float rv = (waving || profiling) ? refVel : e.vel();
    if (rv > 1.0f) { errPos += err; ++nPos; }
    if (rv < -1.0f) { errNeg += err; ++nNeg; }
    const float d = std::fabs(e.duty());
    if (d > dutyMax) dutyMax = d;
    if (d >= HARD_MAX_DUTY - 0.005f) ++nSat;
    if (std::fabs(e.vel()) > vPeak) vPeak = std::fabs(e.vel());
    if (p < posMin) posMin = p;
    if (p > posMax) posMax = p;
  }
  if (logging && ++decim >= 4) {
    decim = 0;
    const int k = nS;
    if (k < N) {
      buf[k] = Sample{millis() - tStart, e.ref(), p, e.duty()};
      nS = k + 1;
    }
  }
  // Z rebotando en lazo abierto a PWM máximo (como en t15)
  if (zOn && z.enabled()) {
    if (zDir == 0) zDir = -1;
    const bool arrived = zDir < 0 ? (z.pos() <= -Z_DEPTH) : (z.pos() >= -3.0f || z.limMax());
    if (arrived) {
      zDir = -zDir;
      zHold = 30;
      zDuty = 0.45f;
    }
    if (zHold > 0) {
      --zHold;
      z.openLoop(0.0f, 300, millis(), false);
    } else {
      float top = 0.95f;
      if (zDir > 0 && -3.0f - z.pos() < 4.0f) top = 0.50f;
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
  const AxisMode m = rig.axis(J3).mode();
  if (m == AxisMode::FAULT || m == AxisMode::DISABLED) {
    rig.print("# ABORTADO: J3 en fallo o parado\n");
    return false;
  }
  if (zOn && (rig.axis(J2).mode() == AxisMode::FAULT || rig.axis(J2).mode() == AxisMode::DISABLED)) {
    rig.print("# ABORTADO: J2 en fallo o parado\n");
    return false;
  }
  if (guard && (rig.axis(J3).limMin() || rig.axis(J3).limMax() || rig.axis(J2).limMin())) {
    rig.print("# ABORTADO: final de carrera inesperado\n");
    return false;
  }
  return true;
}

void abortAll() {
  {
    hal::LockGuard g(rig.lock());
    waving = profiling = logging = statOn = zOn = false;
    zDir = 0;
    for (int i = J2; i <= J3; ++i) {
      if (rig.axis(i).enabled()) rig.axis(i).forceFault(AxisFault::LIMIT);
    }
  }
  vTaskDelay(400);
  rig.stopAll();
  rig.print("# motores libres (clr y ref para seguir)\n");
}

bool moveJ3(float tgt, float v, float a, uint32_t timeoutMs = 20000) {
  {
    hal::LockGuard g(rig.lock());
    rig.cfg.axis[J3].vmax = v;
    rig.cfg.axis[J3].amax = a;
    rig.axis(J3).moveTo(tgt, true);
  }
  const uint32_t t0 = millis();
  for (;;) {
    if (!alive()) return false;
    bool busy;
    {
      hal::LockGuard g(rig.lock());
      busy = rig.axis(J3).busy();
    }
    if (!busy) return true;
    if (millis() - t0 > timeoutMs) return false;
  }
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
    rig.printEvents();
    rig.readLine();
    vTaskDelay(1);
    {
      hal::LockGuard g(rig.lock());
      const AxisMode m = rig.axis(J3).mode();
      if (m == AxisMode::FAULT || m == AxisMode::DISABLED) return false;
    }
    if (millis() - t0 > 30000) return false;
  }
}

bool reference() {
  {
    hal::LockGuard g(rig.lock());
    guard = false;
    rig.cfg.axis[J3].softMin = -116.5f;  // una segunda referencia no hereda la ventana de ±70
    rig.cfg.axis[J3].softMax = 115.0f;
    AxisParams& z = rig.cfg.axis[J2];  // solo RAM: 1 unidad = 1000 cuentas, lazo abierto
    z.cpu = 1000.0f;
    z.maxDuty = HARD_MAX_DUTY;
    z.softMin = -(Z_DEPTH + 3.0f);
    z.softMax = 0.5f;
    z.stallMs = 1000;
    z.faultBrake = 1;
    z.kp = z.ki = z.kd = 0.0f;
    z.minDuty = z.ff = z.kv = 0.0f;
    rig.axis(J2).enable();
    rig.axis(J2).zeroAt(0.0f);
    rig.cfg.axis[J3].faultBrake = 1;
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
    guard = true;
    referenced = true;
  }
  return true;
}

void dump() {
  const int n = nS;
  for (int i = 0; i < n; ++i) {
    rig.print("S,%lu,%.2f,%.2f,%.3f\n", static_cast<unsigned long>(buf[i].t), static_cast<double>(buf[i].ref),
              static_cast<double>(buf[i].pos), static_cast<double>(buf[i].duty));
    if ((i & 15) == 15) vTaskDelay(2);
  }
}

void startLog() {
  hal::LockGuard g(rig.lock());
  resetStats();
  nS = 0;
  decim = 0;
  tStart = millis();
  logging = true;
}

void report(const char* kind, float a, float b, float c, bool ok) {
  const AxisParams& e = rig.cfg.axis[J3];
  const float n = nStat > 0 ? static_cast<float>(nStat) : 1.0f;
  rig.print("R,%s,a=%.1f,b=%.2f,c=%.1f,kp=%.4f,ki=%.4f,kd=%.5f,kv=%.4f,ka=%.5f,minduty=%.3f,z=%d,err_max=%.2f,err_rms=%.2f,"
            "err_medio_pos=%.2f,err_medio_neg=%.2f,pwm_max=%.2f,satura_pct=%.0f,v_punta=%.1f,pos=%.1f..%.1f,%s\n",
            kind, static_cast<double>(a), static_cast<double>(b), static_cast<double>(c), static_cast<double>(e.kp),
            static_cast<double>(e.ki), static_cast<double>(e.kd), static_cast<double>(e.kv), static_cast<double>(ka),
            static_cast<double>(e.minDuty), zOn ? 1 : 0, static_cast<double>(errMax), static_cast<double>(std::sqrt(errSq / n)),
            static_cast<double>(nPos ? errPos / static_cast<float>(nPos) : 0.0f),
            static_cast<double>(nNeg ? errNeg / static_cast<float>(nNeg) : 0.0f), static_cast<double>(dutyMax),
            static_cast<double>(100.0f * static_cast<float>(nSat) / n), static_cast<double>(vPeak), static_cast<double>(posMin),
            static_cast<double>(posMax), ok ? "ok" : "ABORTADO");
}

void runWave(float a, float per, int cycles) {
  if (a < 1.0f || a > 60.0f || per < 0.5f || per > 20.0f || cycles < 3 || cycles > 20) {
    rig.print("# w <amp 1..60> <periodo 0,5..20> <ciclos 3..20>\nFIN\n");
    return;
  }
  bool ok = moveJ3(0.0f, 30.0f, 100.0f);
  if (ok) {
    startLog();
    {
      hal::LockGuard g(rig.lock());
      amp = a;
      period = per;
      phase = envelope = 0;
      cyclesLeft = cycles;
      waveDone = false;
      statOn = false;
      waving = true;
    }
    const uint32_t t0 = millis();
    while (!waveDone) {
      if (!alive() || millis() - t0 > 60000) { ok = false; break; }
    }
  }
  {
    hal::LockGuard g(rig.lock());
    waving = statOn = false;
  }
  if (ok) vTaskDelay(300);
  logging = false;
  report("onda", a, per, static_cast<float>(cycles), ok);
  dump();
  if (!ok) abortAll();
  rig.print("FIN\n");
}

void runMove(float tgt, float v, float a) {
  if (std::fabs(tgt) > 65.0f || v < 5.0f || v > 120.0f || a < 20.0f || a > 3000.0f) {
    rig.print("# m <destino ±65> <vmax 5..120> <amax 20..3000>\nFIN\n");
    return;
  }
  startLog();
  statOn = true;
  const uint32_t t0 = millis();
  const bool ok = moveJ3(tgt, v, a);
  const float tMs = static_cast<float>(millis() - t0);
  statOn = false;
  vTaskDelay(200);
  logging = false;
  report("rampa", tgt, v, a, ok);
  rig.print("R,rampa_fin,destino=%.1f,pos=%.2f,t_ms=%.0f\n", static_cast<double>(tgt), static_cast<double>(rig.axis(J3).pos()),
            static_cast<double>(tMs));
  dump();
  if (!ok) abortAll();
  rig.print("FIN\n");
}

void runProfile(float tgt, float v, float a) {
  if (std::fabs(tgt) > 65.0f || v < 5.0f || v > 120.0f || a < 20.0f || a > 3000.0f) {
    rig.print("# t <destino ±65> <vmax 5..120> <amax 20..3000>\nFIN\n");
    return;
  }
  startLog();
  {
    hal::LockGuard g(rig.lock());
    pTarget = tgt;
    pRef = rig.axis(J3).ref();
    pVel = 0;
    pVmax = v;
    pAmax = a;
    profDone = false;
    statOn = true;
    profiling = true;
  }
  bool ok = true;
  const uint32_t t0 = millis();
  while (!profDone) {
    if (!alive() || millis() - t0 > 20000) { ok = false; break; }
  }
  const uint32_t tTravel = millis() - t0;
  statOn = false;
  // asentamiento: sobrepaso y tiempo hasta quedarse dentro de 0,5 grados
  float over = 0, last = 0;
  uint32_t tIn = 0;
  const uint32_t t1 = millis();
  while (ok && millis() - t1 < 1200) {
    if (!alive()) { ok = false; break; }
    const float d = rig.axis(J3).pos() - tgt;
    last = d;
    if (std::fabs(d) > std::fabs(over)) over = d;
    if (std::fabs(d) < 0.5f) { if (tIn == 0) tIn = (millis() - t1) | 1u; } else { tIn = 0; }
  }
  {
    hal::LockGuard g(rig.lock());
    profiling = false;
    if (rig.axis(J3).enabled()) rig.axis(J3).hold();
  }
  logging = false;
  report("perfil", tgt, v, a, ok);
  rig.print("R,perfil_fin,destino=%.1f,t_viaje_ms=%lu,desvio_max_tras_llegar=%.2f,asienta_ms=%ld,error_final=%.2f\n",
            static_cast<double>(tgt), static_cast<unsigned long>(tTravel), static_cast<double>(over),
            tIn ? static_cast<long>(tIn) : -1L, static_cast<double>(last));
  dump();
  if (!ok) abortAll();
  rig.print("FIN\n");
}

void help() {
  rig.print("# ref · k kp ki kd kv [minduty] [imax] · ka <v> · w <amp> <per> <ciclos> · m <dest> <vmax> <amax> · z 0|1 · p · clr · x\n");
}

void show() {
  const AxisParams& e = rig.cfg.axis[J3];
  rig.print("# kf+=%.3f kf-=%.3f kv_neg=x%.3f\n", static_cast<double>(kfPos), static_cast<double>(kfNeg), static_cast<double>(kvNegScale));
  rig.print("# J3: kp=%.4f ki=%.4f kd=%.5f kv=%.4f ka=%.5f minduty=%.3f imax=%.3f db=%.2f maxduty=%.2f cpu=%.3f · z=%d · ref=%d\n",
            static_cast<double>(e.kp), static_cast<double>(e.ki), static_cast<double>(e.kd), static_cast<double>(e.kv),
            static_cast<double>(ka), static_cast<double>(e.minDuty), static_cast<double>(e.iMax), static_cast<double>(e.deadband),
            static_cast<double>(e.maxDuty), static_cast<double>(e.cpu), zOn ? 1 : 0, referenced ? 1 : 0);
}
}  // namespace

void setup() {
  rig.begin("Ajuste del PID de J3 a velocidad máxima (ondas y rampas, con Z opcional)");
  rig.setTickHook(tickHook, nullptr);
  help();
  show();
}

void loop() {
  rig.printEvents();
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) {
      const bool ok = reference();
      if (!ok) abortAll();
      rig.print(ok ? "# referenciado: J3 en 0\nFIN\n" : "# referencia fallida\nFIN\n");
    }
    return;
  }
  char* cmd = strtok(l, " \t");
  if (!cmd) return;
  float v[6];
  int n = 0;
  for (char* a = strtok(nullptr, " \t"); a && n < 6; a = strtok(nullptr, " \t")) v[n++] = strtof(a, nullptr);
  if (!strcmp(cmd, "ref")) {
    rig.ask(1, "referencia de J3 (gira hasta su final MIN) y Z a cero aqui");
  } else if (!strcmp(cmd, "k") && n >= 4) {
    hal::LockGuard g(rig.lock());
    AxisParams& e = rig.cfg.axis[J3];
    if (v[0] >= 0 && v[0] <= 0.5f && v[1] >= 0 && v[1] <= 2.0f && v[2] >= 0 && v[2] <= 0.05f && v[3] >= 0 && v[3] <= 0.03f) {
      e.kp = v[0];
      e.ki = v[1];
      e.kd = v[2];
      e.kv = v[3];
      if (n >= 5 && v[4] >= 0 && v[4] <= 0.3f) e.minDuty = v[4];
      if (n >= 6 && v[5] >= 0 && v[5] <= 0.6f) e.iMax = v[5];
    } else {
      rig.print("# fuera de rango\n");
    }
  } else if (!strcmp(cmd, "ka") && n >= 1) {
    if (v[0] >= 0 && v[0] <= 0.01f) { ka = v[0]; hal::LockGuard g(rig.lock()); rig.cfg.axis[J3].ka = v[0]; }
  } else if (!strcmp(cmd, "kf") && n >= 1) {
    if (v[0] >= 0 && v[0] <= 0.2f) { kfPos = kfNeg = v[0]; hal::LockGuard g(rig.lock()); rig.cfg.axis[J3].kf = v[0]; }
  } else if (!strcmp(cmd, "kvn") && n >= 1) {
    if (v[0] >= 0.8f && v[0] <= 1.3f) kvNegScale = v[0];
  } else if (!strcmp(cmd, "t") && n >= 3) {
    if (referenced) runProfile(v[0], v[1], v[2]);
    else rig.print("# primero ref\nFIN\n");
    return;
  } else if (!strcmp(cmd, "z") && n >= 1) {
    hal::LockGuard g(rig.lock());
    zOn = v[0] > 0.5f && referenced;
    if (!zOn) {
      zDir = 0;
      if (rig.axis(J2).enabled()) rig.axis(J2).openLoop(0.0f, 300, millis(), false);
    } else {
      zDuty = 0.45f;
    }
  } else if (!strcmp(cmd, "clr")) {
    hal::LockGuard g(rig.lock());
    for (int i = J2; i <= J3; ++i) {
      rig.axis(i).clearFault();
      rig.axis(i).enable();
    }
  } else if (!strcmp(cmd, "w") && n >= 3) {
    if (referenced) runWave(v[0], v[1], static_cast<int>(v[2]));
    else rig.print("# primero ref\nFIN\n");
    return;
  } else if (!strcmp(cmd, "m") && n >= 3) {
    if (referenced) runMove(v[0], v[1], v[2]);
    else rig.print("# primero ref\nFIN\n");
    return;
  } else if (strcmp(cmd, "p")) {
    help();
  }
  show();
}
