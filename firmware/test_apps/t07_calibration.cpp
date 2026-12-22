// t07_calibration: calibración MIN<->MAX de un eje.
// Comandos:
//   a <eje>          eje elegido
//   c <recorrido>    calibración con el recorrido conocido entre los bordes de los finales
//                    (deg en J1/J3, mm en J2; del CAD o medido)  [pide "si"]
//   g                guarda cpu, encdir, recorrido y límites blandos en la flash
// Muestra cuentas, cuentas/unidad, signo detectado y la reducción equivalente del motor
// frente al valor teórico (HW_GEARBOX_RATIO en geometry.h).
#include "TestKit.h"
#include "geometry.h"

namespace {
tk::TestRig rig;
int ax = 0;
bool haveCal = false;

double transmission(int a) {
  switch (a) {
    case 0: return GEOM_J1_GEAR_RATIO / 360.0;  // cuentas/grado = cpr·R·relación/360
    case 1: return 1.0 / HW_SCREW_LEAD;         // cuentas/mm = cpr·R/avance
    default: return GEOM_J3_BELT_RATIO / 360.0;
  }
}

void onEvent(const Event& e, void*) {
  if (static_cast<int>(e.src) != ax + 1) return;
  char name[24];
  snprintf(name, sizeof(name), "cal_%s", AXIS_NAMES[ax]);
  if (e.code == EvCode::CAL_DONE) {
    const AxisParams& p = rig.cfg.axis[ax];
    const double ratio = p.cpu / (HW_ENCODER_CPR * transmission(ax));
    rig.print("# cpu=%.4f cuentas/%s encdir=%d recorrido=%.2f soft=[%.2f, %.2f]\n", static_cast<double>(p.cpu),
              AXIS_UNITS[ax], p.encDir, static_cast<double>(p.travel), static_cast<double>(p.softMin),
              static_cast<double>(p.softMax));
    rig.print("# reducción equivalente del motor = %.2f (teórica en geometry.h: %.1f)\n", ratio, HW_GEARBOX_RATIO);
    char det[64];
    snprintf(det, sizeof(det), "cpu=%.3f R=%.2f encdir=%d", static_cast<double>(p.cpu), ratio, p.encDir);
    rig.result(name, true, det);
    haveCal = true;
  } else if (e.code == EvCode::CAL_FAIL) {
    rig.result(name, false, "cal_fail: wrong_dir -> invierte motdir (t04); no_encoder -> t02; timeout -> finales");
  }
}
}  // namespace

void setup() {
  rig.begin("calibración MIN-MAX de un eje (mecánica acoplada)");
  rig.setEventHook(onEvent, nullptr);
  rig.print("# a <eje> · c <recorrido> · g guardar · fin\n");
  rig.print("# J1: vigila la torsión del cable. J2: con Z abajo el motor del codo puede tocar el de J1\n");
  rig.print("#     (θ1 entre -16° y 24°): gira J1 fuera de esa zona antes de calibrar J2.\n");
}

void loop() {
  rig.printEvents();
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  static float travel = 0.0f;
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) {
      hal::LockGuard g(rig.lock());
      rig.axis(ax).enable();
      rig.axis(ax).startCalibration(travel, millis());
    }
    return;
  }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  if (strEq(pl.argv[0], "a") && pl.argc > 1) {
    const int a = parseAxis(pl.argv[1]);
    if (a >= 0 && a < 3) ax = a;
    rig.print("# eje %s\n", AXIS_NAMES[ax]);
  } else if (strEq(pl.argv[0], "c") && pl.argc > 1 && parseFloat(pl.argv[1], &travel) && travel > 0) {
    rig.ask(1, "calibración: el eje irá a MIN y luego a MAX");
  } else if (strEq(pl.argv[0], "g")) {
    if (!haveCal) { rig.print("# primero c <recorrido>\n"); return; }
    StoredConfig full;
    loadConfig(rig.store(), full);
    for (int i = 0; i < NUM_AXES; ++i) {
      full.axis[i].cpu = rig.cfg.axis[i].cpu;
      full.axis[i].encDir = rig.cfg.axis[i].encDir;
      full.axis[i].travel = rig.cfg.axis[i].travel;
      full.axis[i].softMin = rig.cfg.axis[i].softMin;
      full.axis[i].softMax = rig.cfg.axis[i].softMax;
      full.axis[i].calibrated = rig.cfg.axis[i].calibrated;
    }
    rig.print(saveConfig(rig.store(), full) ? "# guardado\n" : "# ERROR al guardar\n");
  } else {
    rig.print("# a <eje> · c <recorrido> · g · fin\n");
  }
}
