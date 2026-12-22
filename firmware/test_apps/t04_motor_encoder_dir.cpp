// t04_motor_encoder_dir: sentido del motor frente al encoder.
// Para cada eje: un pulso corto con PWM POSITIVO; se miden las cuentas y se pregunta si el
// eje se movió en su sentido POSITIVO (J1/J3 antihorario visto desde arriba; J2 hacia arriba).
// Recomienda motdir/encdir y detecta encoder sin señal (calado).
// Comandos:
//   p <eje> [pwm] pulso +0,25 (o el PWM dado, máx. 0,35) durante 0,3 s   [pide "si"]
//   s / n       respuesta: sí se movió en sentido positivo / no
//   g           guarda motdir/encdir recomendados en la flash
#include "TestKit.h"

namespace {
tk::TestRig rig;
int ax = -1;
int64_t c0 = 0;
uint32_t pulseEnd = 0;
bool waitingAnswer = false;
float pulseDuty = 0.25f;
int64_t delta = 0;
int8_t recMot[NUM_AXES] = {0, 0, 0}, recEnc[NUM_AXES] = {0, 0, 0};
}  // namespace

void setup() {
  rig.begin("sentido motor/encoder por eje (eje libre primero)");
  rig.print("# p <eje> pulso · s/n sentido positivo · g guardar · fin\n");
  for (int i = 0; i < NUM_AXES; ++i) {
    rig.print("# %s actual: motdir=%d encdir=%d\n", AXIS_NAMES[i], rig.cfg.axis[i].motDir, rig.cfg.axis[i].encDir);
  }
}

void loop() {
  rig.printEvents();
  if (ax >= 0 && pulseEnd && static_cast<int32_t>(millis() - pulseEnd) >= 50) {
    {
      hal::LockGuard g(rig.lock());
      delta = rig.axis(ax).counts() - c0;
      rig.axis(ax).disable();
    }
    pulseEnd = 0;
    rig.print("# cuentas crudas: %+lld\n", static_cast<long long>(delta));
    if (delta > -8 && delta < 8) {
      char name[24];
      snprintf(name, sizeof(name), "dir_%s", AXIS_NAMES[ax]);
      rig.result(name, false, "encoder sin señal o motor parado (calado): revisa t01/t02");
    } else {
      rig.print("# ¿Se movió en su sentido POSITIVO? (s/n)\n");
      waitingAnswer = true;
    }
  }
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) {
      {
        hal::LockGuard g(rig.lock());
        c0 = rig.axis(ax).counts();
      }
      rig.pulse(ax, pulseDuty, 300);
      pulseEnd = millis() + 300;
    }
    return;
  }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  if (strEq(pl.argv[0], "p") && pl.argc > 1) {
    const int a = parseAxis(pl.argv[1]);
    if (a < 0 || a > 2) return;
    ax = a;
    // PWM opcional: "p j2 0.35" para ejes duros que no arrancan con 0,25 (TestKit lo topa a 0,35)
    float d = 0.25f;
    if (pl.argc > 2 && (!parseFloat(pl.argv[2], &d) || d <= 0.0f || d > TEST_APP_MAX_DUTY)) {
      rig.print("# PWM fuera de rango (0 < pwm <= %.2f)\n", static_cast<double>(TEST_APP_MAX_DUTY));
      return;
    }
    pulseDuty = d;
    char q[40];
    snprintf(q, sizeof(q), "pulso +%.2f de 0,3 s", static_cast<double>(d));
    rig.ask(1, q);
  } else if ((strEq(pl.argv[0], "s") || strEq(pl.argv[0], "n")) && waitingAnswer) {
    waitingAnswer = false;
    const bool pos = strEq(pl.argv[0], "s");
    const int8_t mot = rig.cfg.axis[ax].motDir;
    recMot[ax] = pos ? mot : static_cast<int8_t>(-mot);
    // Con el motor corregido, el movimiento positivo debe dar cuentas positivas: encdir = signo
    const int sgnDelta = delta > 0 ? 1 : -1;
    recEnc[ax] = static_cast<int8_t>(pos ? sgnDelta : -sgnDelta);
    char det[64];
    snprintf(det, sizeof(det), "motdir=%d encdir=%d", recMot[ax], recEnc[ax]);
    char name[24];
    snprintf(name, sizeof(name), "dir_%s", AXIS_NAMES[ax]);
    rig.result(name, true, det);
    rig.print("# Recomendado para %s: set %s motdir %d · set %s encdir %d (g para guardar)\n", AXIS_NAMES[ax],
              AXIS_NAMES[ax], recMot[ax], AXIS_NAMES[ax], recEnc[ax]);
  } else if (strEq(pl.argv[0], "g")) {
    for (int i = 0; i < NUM_AXES; ++i) {
      if (recMot[i] != 0) {
        rig.cfg.axis[i].motDir = recMot[i];
        rig.cfg.axis[i].encDir = recEnc[i];
      }
    }
    // Restaurar los topes normales antes de guardar (las pruebas los bajan a 0,35)
    StoredConfig full;
    loadConfig(rig.store(), full);
    for (int i = 0; i < NUM_AXES; ++i) {
      full.axis[i].motDir = rig.cfg.axis[i].motDir;
      full.axis[i].encDir = rig.cfg.axis[i].encDir;
    }
    rig.print(saveConfig(rig.store(), full) ? "# guardado en flash\n" : "# ERROR al guardar\n");
  } else {
    rig.print("# p <eje> · s/n · g · fin\n");
  }
}
