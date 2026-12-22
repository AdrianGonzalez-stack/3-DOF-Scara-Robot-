// t02_encoders: cuentas en vivo de los 3 encoders girando a mano (motores libres).
// Comandos:
//   v              vivo on/off (cada 200 ms)
//   z              pone a cero la referencia de las 3 cuentas
//   d <eje>        gira el eje A MANO en su sentido POSITIVO (J1/J3 antihorario visto desde
//                  arriba, J2 hacia arriba) y escribe d: comprueba el signo (A/B intercambiados)
//   r <eje> [n]    tras 'z', gira el EJE DE SALIDA del motor n vueltas exactas y escribe r:
//                  calcula cuentas/vuelta y la reducción equivalente (44 cuentas por vuelta de motor)
// PASS por eje: cuentas en los dos sentidos y más de 4 cuentas por giro (los dos canales vivos).
#include "TestKit.h"
#include "geometry.h"

namespace {
tk::TestRig rig;
bool live = true;
uint32_t lastPrint = 0;
int64_t base[NUM_AXES] = {0, 0, 0};
int64_t minSeen[NUM_AXES] = {0, 0, 0}, maxSeen[NUM_AXES] = {0, 0, 0};

int64_t cnt(int i) {
  hal::LockGuard g(rig.lock());
  return rig.axis(i).counts() - base[i];
}

void help() {
  rig.print("# v vivo · z cero · d <eje> signo · r <eje> [vueltas] cuentas/vuelta · fin\n");
}
}  // namespace

void setup() {
  rig.begin("encoders en vivo girando a mano (motores libres)");
  for (int i = 0; i < NUM_AXES; ++i) base[i] = cnt(i);
  help();
}

void loop() {
  for (int i = 0; i < NUM_AXES; ++i) {
    const int64_t c = cnt(i);
    if (c < minSeen[i]) minSeen[i] = c;
    if (c > maxSeen[i]) maxSeen[i] = c;
  }
  if (live && millis() - lastPrint >= 200) {
    lastPrint = millis();
    rig.print("E,%lu,%lld,%lld,%lld\n", static_cast<unsigned long>(millis()), static_cast<long long>(cnt(0)),
              static_cast<long long>(cnt(1)), static_cast<long long>(cnt(2)));
  }
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  if (strEq(pl.argv[0], "v")) {
    live = !live;
  } else if (strEq(pl.argv[0], "z")) {
    for (int i = 0; i < NUM_AXES; ++i) {
      hal::LockGuard g(rig.lock());
      base[i] = rig.axis(i).counts();
      minSeen[i] = maxSeen[i] = 0;
    }
    rig.print("# cuentas a cero\n");
  } else if (strEq(pl.argv[0], "d") && pl.argc > 1) {
    const int a = parseAxis(pl.argv[1]);
    if (a < 0 || a > 2) return;
    const int64_t c = cnt(a);
    const bool both = minSeen[a] < -4 && maxSeen[a] > 4;
    char det[64];
    snprintf(det, sizeof(det), "cuentas=%lld (min %lld, max %lld)", static_cast<long long>(c),
             static_cast<long long>(minSeen[a]), static_cast<long long>(maxSeen[a]));
    char name[24];
    snprintf(name, sizeof(name), "enc_%s_vivo", AXIS_NAMES[a]);
    rig.result(name, both || (c > 4 || c < -4), det);
    if (c > 4) rig.print("# %s: sentido positivo -> cuentas POSITIVAS: encdir = 1\n", AXIS_NAMES[a]);
    else if (c < -4) rig.print("# %s: cuentas NEGATIVAS: canales A/B intercambiados -> set %s encdir -1 (o cruza C1/C2)\n",
                               AXIS_NAMES[a], AXIS_NAMES[a]);
    else rig.print("# %s: menos de 4 cuentas: un canal muerto o encoder sin alimentación (3V3)\n", AXIS_NAMES[a]);
  } else if (strEq(pl.argv[0], "r") && pl.argc > 1) {
    const int a = parseAxis(pl.argv[1]);
    if (a < 0 || a > 2) return;
    float turns = 1.0f;
    if (pl.argc > 2) parseFloat(pl.argv[2], &turns);
    const double c = static_cast<double>(cnt(a));
    const double perTurn = c / (turns != 0.0f ? turns : 1.0f);
    rig.print("# %s: %.1f cuentas por vuelta del eje de salida del motor -> reducción ≈ %.2f (con %g cuentas/vuelta de motor)\n",
              AXIS_NAMES[a], perTurn, perTurn / HW_ENCODER_CPR, HW_ENCODER_CPR);
    rig.print("# Anótalo en docs/pruebas/registro_pruebas.md; cal lo confirmará con el recorrido real.\n");
  } else {
    help();
  }
}
