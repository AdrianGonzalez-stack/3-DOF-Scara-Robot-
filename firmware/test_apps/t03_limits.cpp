// t03_limits: lectura de los 6 finales de carrera y asistente de polaridad.
// Comandos:
//   v        vivo on/off: nivel crudo y lógico de los 6 finales (cada 300 ms)
//   w        asistente: pide pulsar cada final y deduce LIMIT_ACTIVE_LOW y cables cruzados
//   ok       (dentro del asistente) el final indicado está pulsado y mantenido
// PASS por final: al pulsarlo cambia SOLO su entrada. Al final recomienda LIMIT_ACTIVE_LOW.
#include "TestKit.h"

namespace {
tk::TestRig rig;
bool live = true;
uint32_t lastPrint = 0;
int wizard = -1;           // índice del final que se pide (0..5), -1 = inactivo
bool idle[6] = {};         // nivel crudo en reposo
int lowWhenPressed = 0, highWhenPressed = 0;

LimitSwitch& sw(int k) { return k % 2 == 0 ? rig.axis(k / 2).limitMin() : rig.axis(k / 2).limitMax(); }
const char* swName(int k) { return k % 2 == 0 ? LIMIT_MIN_NAMES[k / 2] : LIMIT_MAX_NAMES[k / 2]; }
int swGpio(int k) { return k % 2 == 0 ? AXIS_PINS[k / 2].limMin : AXIS_PINS[k / 2].limMax; }

void printLive() {
  char buf[200];
  int n = snprintf(buf, sizeof(buf), "L");
  hal::LockGuard g(rig.lock());
  for (int k = 0; k < 6; ++k) n += snprintf(buf + n, sizeof(buf) - n, " %s:%d/%d", swName(k), sw(k).rawLevel() ? 1 : 0, sw(k).pressed() ? 1 : 0);
  rig.print("%s   (nivel/pulsado)\n", buf);
}

void startWizard() {
  hal::LockGuard g(rig.lock());
  for (int k = 0; k < 6; ++k) idle[k] = sw(k).rawLevel();
  wizard = 0;
  lowWhenPressed = highWhenPressed = 0;
}
}  // namespace

void setup() {
  rig.begin("finales de carrera: lectura, polaridad y cables cruzados (no mueve)");
  rig.print("# Conexión (sondeo de pull-up/pull-down interno):\n");
  for (int k = 0; k < 6; ++k) {
    int conn;
    {
      hal::LockGuard g(rig.lock());
      conn = sw(k).probe();
    }
    rig.print("#   %-10s GPIO%-2d %s\n", swName(k), swGpio(k), conn == 0 ? "SIN CONECTAR (flotante)" : "conectado");
  }
  rig.print("# v vivo · w asistente de polaridad · fin\n");
}

void loop() {
  if (live && wizard < 0 && millis() - lastPrint >= 300) {
    lastPrint = millis();
    printLive();
  }
  if (wizard >= 0 && wizard < 6 && millis() - lastPrint >= 2000) {
    lastPrint = millis();
    rig.print("# Pulsa y MANTÉN el final \"%s\" (GPIO%d) y escribe ok\n", swName(wizard), swGpio(wizard));
  }
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  if (strEq(l, "v")) {
    live = !live;
  } else if (strEq(l, "w")) {
    startWizard();
    lastPrint = 0;
  } else if (strEq(l, "ok") && wizard >= 0) {
    bool now[6];
    {
      hal::LockGuard g(rig.lock());
      for (int k = 0; k < 6; ++k) now[k] = sw(k).rawLevel();
    }
    int changed = -1, nChanged = 0;
    for (int k = 0; k < 6; ++k) {
      if (now[k] != idle[k]) { changed = k; ++nChanged; }
    }
    char det[64];
    char name[24];
    snprintf(name, sizeof(name), "final_%d", wizard);
    if (nChanged == 1 && changed == wizard) {
      snprintf(det, sizeof(det), "%s: pulsado = nivel %s", swName(wizard), now[wizard] ? "ALTO" : "BAJO");
      if (now[wizard]) ++highWhenPressed; else ++lowWhenPressed;
      rig.result(name, true, det);
    } else if (nChanged == 0) {
      snprintf(det, sizeof(det), "%s: no cambia ninguna entrada", swName(wizard));
      rig.result(name, false, det);
    } else {
      snprintf(det, sizeof(det), "%s: cambia %s (cable cruzado)", swName(wizard), swName(changed));
      rig.result(name, false, det);
    }
    if (++wizard >= 6) {
      wizard = -1;
      if (highWhenPressed > 0 && lowWhenPressed == 0) rig.print("# RECOMENDACIÓN: LIMIT_ACTIVE_LOW = 0 (pulsado = ALTO)\n");
      else if (lowWhenPressed > 0 && highWhenPressed == 0) rig.print("# RECOMENDACIÓN: LIMIT_ACTIVE_LOW = 1 (pulsado = BAJO)\n");
      else rig.print("# Polaridad MIXTA: revisa el cableado (NC/NO) de los finales\n");
      rig.print("# Valor actual en config.h: LIMIT_ACTIVE_LOW = %d\n", LIMIT_ACTIVE_LOW);
    }
    lastPrint = 0;
  } else {
    rig.print("# v vivo · w asistente · ok (en el asistente) · fin\n");
  }
}
