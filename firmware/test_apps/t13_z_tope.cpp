// t13_z_tope: sube Z (J2) hasta el final «J2 arriba» en lazo abierto, lo detecta por el final de carrera y baja un poco
// para dejarlo suelto. Sirve para dejar Z en una posición conocida y sin pulsar el final.
// Seguridad:
//   - Solo arranca si el final «J2 arriba» está CONECTADO (probe()) y se pide confirmación («si»).
//   - PWM fijo y bajo (0,35: el mínimo con el que J2 arranca). Se renueva cada 100 ms con caducidad de 300 ms:
//     si el programa se cuelga, el motor para.
//   - Al llegar al final, el propio Axis corta el PWM hacia él y el programa deja el eje libre.
//   - Topes de reserva por si el final no actúa: recorrido máximo en cuentas y tiempo máximo.
//   - Calado activo. x = PARAR TODO en cualquier momento.
// Comandos:
//   u [mm]   sube hasta el final y baja ~mm (por defecto 4; con 1 mm ≈ 1000 cuentas)   [pide "si"]
//   v        estado de los finales de J2 en vivo on/off
#include "TestKit.h"

namespace {
tk::TestRig rig;
constexpr int AX = J2;
constexpr float SLOW_DUTY = 0.35f;            // J2 no arranca con 0,25 (08/11/2026); también el tramo final y la bajada
constexpr float FAST_DUTY = HARD_MAX_DUTY;    // máximo del firmware (0,95), como t12
constexpr float RAMP_PER_S = 0.20f;           // rampa de arranque: 0,35 -> 0,95 en 3 s
int64_t fastCounts = 100000;                  // cuentas a PWM alto; después 0,35 hasta el final (no pasarse a tope)
constexpr float COUNTS_PER_MM = 1000.0f;      // ≈1 mm / 1000 cuentas (pie de rey, 08/11/2026)
constexpr int64_t MAX_UP_COUNTS = 420000;     // el recorrido entre finales es ≈ 383 000
constexpr uint32_t MAX_UP_MS = 600000;
constexpr int64_t MAX_BACK_COUNTS = 25000;    // reserva de la bajada
constexpr uint32_t MAX_BACK_MS = 30000;

enum class St { IDLE, UP, PAUSE, DOWN };
St st = St::IDLE;
bool live = false;
bool bottomReleased = false;   // el final de partida (abajo) se ha soltado ya
float backMm = 4.0f;
int64_t c0 = 0, cTop = 0;
uint32_t legStart = 0, lastKick = 0, lastInfo = 0, pauseEnd = 0, lastLive = 0;

void stopAxis() {
  hal::LockGuard g(rig.lock());
  rig.axis(AX).disable();
}

void abortRun(const char* why) {
  stopAxis();
  st = St::IDLE;
  rig.print("# ABORTADO: %s\n", why);
  rig.result("z_tope", false, why);
}

void kick(int dir, float duty) {
  const uint32_t now = millis();
  lastKick = now;
  hal::LockGuard g(rig.lock());
  rig.axis(AX).openLoop(static_cast<float>(dir) * duty, 300, now, true);
}

void startUp() {
  bool top;
  {
    hal::LockGuard g(rig.lock());
    c0 = rig.axis(AX).counts();
    top = rig.axis(AX).limMax();
  }
  if (top) {  // ya está pulsado: solo hay que bajar
    cTop = c0;
    rig.print("# J2 arriba ya estaba pulsado: solo bajo\n");
    st = St::PAUSE;
    pauseEnd = millis() + 200;
    return;
  }
  {
    hal::LockGuard g(rig.lock());
    rig.axis(AX).enable();
  }
  bottomReleased = false;
  kick(+1, SLOW_DUTY);
  legStart = lastInfo = millis();
  st = St::UP;
  rig.print("# sube hasta el final J2 arriba: PWM hasta %.2f durante %lld cuentas y luego %.2f\n",
            static_cast<double>(FAST_DUTY), static_cast<long long>(fastCounts), static_cast<double>(SLOW_DUTY));
}

void startDown() {
  {
    hal::LockGuard g(rig.lock());
    rig.axis(AX).enable();
  }
  kick(-1, SLOW_DUTY);
  legStart = lastInfo = millis();
  st = St::DOWN;
  rig.print("# baja ~%.1f mm\n", static_cast<double>(backMm));
}

void serviceUp() {
  const uint32_t now = millis();
  bool top, bottom;
  AxisMode m;
  int64_t c;
  {
    hal::LockGuard g(rig.lock());
    top = rig.axis(AX).limMax();
    bottom = rig.axis(AX).limMin();
    m = rig.axis(AX).mode();
    c = rig.axis(AX).counts();
    if (top) rig.axis(AX).disable();
  }
  if (top) {
    cTop = c;
    rig.print("# final J2 arriba detectado: %lld cuentas desde el inicio (el signo depende de encdir)\n",
              static_cast<long long>(c - c0));
    st = St::PAUSE;
    pauseEnd = now + 700;
    return;
  }
  if (!bottom) bottomReleased = true;
  else if (bottomReleased) { abortRun("se ha vuelto a pulsar el final de ABAJO subiendo (sentido o cables mal)"); return; }
  if (m == AxisMode::FAULT) { abortRun("fallo del eje (calado?): mira el evento"); return; }
  if (m != AxisMode::OPEN_LOOP) { abortRun("eje deshabilitado (x?)"); return; }
  if (c - c0 > MAX_UP_COUNTS || c0 - c > MAX_UP_COUNTS) { abortRun("recorrido máximo sin ver el final: el final no actúa"); return; }
  if (now - legStart > MAX_UP_MS) { abortRun("tiempo máximo de subida"); return; }
  if (now - lastKick >= 100) {
    const int64_t d = c > c0 ? c - c0 : c0 - c;
    float duty = SLOW_DUTY;
    if (d < fastCounts) {
      duty = SLOW_DUTY + RAMP_PER_S * static_cast<float>(now - legStart) * 0.001f;
      if (duty > FAST_DUTY) duty = FAST_DUTY;
    }
    kick(+1, duty);
  }
  if (now - lastInfo >= 2000) {
    lastInfo = now;
    rig.print("P,%lu,cuentas=%lld\n", static_cast<unsigned long>(now - legStart), static_cast<long long>(c - c0));
  }
}

void serviceDown() {
  const uint32_t now = millis();
  bool top;
  AxisMode m;
  int64_t c;
  {
    hal::LockGuard g(rig.lock());
    top = rig.axis(AX).limMax();
    m = rig.axis(AX).mode();
    c = rig.axis(AX).counts();
  }
  const int64_t moved = cTop > c ? cTop - c : c - cTop;  // |desplazamiento| desde el final (el signo depende de encdir)
  const int64_t want = static_cast<int64_t>(backMm * COUNTS_PER_MM);
  if (!top && moved >= want) {
    stopAxis();
    bool released;
    int64_t cEnd;
    {
      hal::LockGuard g(rig.lock());
      released = !rig.axis(AX).limMax();
      cEnd = rig.axis(AX).counts();
    }
    st = St::IDLE;
    const int64_t down = cTop > cEnd ? cTop - cEnd : cEnd - cTop;
    rig.print("# LISTO: final J2 arriba suelto=%s, bajado %lld cuentas desde el final (cTop=%lld)\n",
              released ? "si" : "NO", static_cast<long long>(down), static_cast<long long>(cTop));
    rig.result("z_tope", released, "Z arriba, final suelto");
    return;
  }
  if (m == AxisMode::FAULT) { abortRun("fallo del eje (calado?): mira el evento"); return; }
  if (m != AxisMode::OPEN_LOOP) { abortRun("eje deshabilitado (x?)"); return; }
  if (moved > MAX_BACK_COUNTS || now - legStart > MAX_BACK_MS) { abortRun("la bajada no libera el final"); return; }
  if (now - lastKick >= 100) kick(-1, SLOW_DUTY);
}

void help() {
  rig.print("# u [mm] [cuentas_rapidas] sube hasta J2 arriba y baja ~mm (por defecto 4 y 100000) · v en vivo · x PARAR\n");
}
}  // namespace

void setup() {
  rig.begin("subir Z hasta el final J2 arriba y bajar un poco (lazo abierto)");
  {
    hal::LockGuard g(rig.lock());
    rig.cfg.axis[AX].maxDuty = HARD_MAX_DUTY;  // solo RAM: como t12, llega al tope del firmware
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
    if (live && now - lastLive >= 300) {
      lastLive = now;
      bool pmin, pmax;
      {
        hal::LockGuard g(rig.lock());
        pmin = rig.axis(AX).limMin();
        pmax = rig.axis(AX).limMax();
      }
      rig.print("L J2 abajo=%d J2 arriba=%d\n", pmin ? 1 : 0, pmax ? 1 : 0);
    }
  } else if (st == St::UP) {
    serviceUp();
  } else if (st == St::DOWN) {
    serviceDown();
  } else if (st == St::PAUSE && static_cast<int32_t>(now - pauseEnd) >= 0) {
    startDown();
  }

  char* l = rig.readLine();
  if (!l) {  // "x" lo gestiona readLine (stopAll): la fase lo detecta como eje deshabilitado
    vTaskDelay(1);
    return;
  }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) startUp();
    return;
  }
  if (st != St::IDLE) {
    rig.print("# en marcha: x para parar\n");
    return;
  }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  if (strEq(pl.argv[0], "u")) {
    float mm = 4.0f;
    if (pl.argc > 1 && (!parseFloat(pl.argv[1], &mm) || mm < 1.0f || mm > 15.0f)) {
      rig.print("# mm fuera de rango (1 a 15)\n");
      return;
    }
    int cMax;
    bool pmin;
    {
      hal::LockGuard g(rig.lock());
      cMax = rig.axis(AX).limitMax().probe();
      pmin = rig.axis(AX).limMin();
    }
    if (!cMax) { rig.print("# el final J2 arriba (GPIO%d) aparece SUELTO: no subo\n", AXIS_PINS[AX].limMax); return; }
    if (pmin) rig.print("# J2 abajo está pulsado (Z en el fondo): se puede subir\n");
    float fast = 100000.0f;
    if (pl.argc > 2 && (!parseFloat(pl.argv[2], &fast) || fast < 0.0f || fast > 380000.0f)) {
      rig.print("# cuentas_rapidas fuera de rango (0 a 380000)\n");
      return;
    }
    fastCounts = static_cast<int64_t>(fast);
    backMm = mm;
    char q[160];
    snprintf(q, sizeof(q), "subir Z hasta el final J2 arriba (PWM hasta %.2f, %.0f cuentas) y bajar %.1f mm", static_cast<double>(FAST_DUTY),
             static_cast<double>(fast), static_cast<double>(mm));
    rig.ask(1, q);
  } else if (strEq(pl.argv[0], "v")) {
    live = !live;
  } else {
    help();
  }
}
