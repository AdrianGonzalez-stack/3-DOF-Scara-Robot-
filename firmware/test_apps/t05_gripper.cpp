// t05_gripper: servo SG90 de la pinza. Hallar los límites mecánicos y la calibración de pulsos.
// Comandos:
//   a <grados>        mueve a ese ángulo (dentro de los límites actuales)
//   u <us>            pulso directo 400..2600 us (con cuidado: sin límites)
//   b                 barrido lento de min a max y vuelta (5° cada 150 ms)  [pide "si"]
//   cfg <min> <max>   límites mecánicos en grados (gripcfg)
//   cal <us0> <us180> pulsos para 0° y 180° (gripcal)
//   open <g> / close <g>  ángulos de pinza abierta / cerrada sobre un cubo
//   off               deja de emitir pulsos
//   ok / mal          anotar el resultado
//   g                 guarda la configuración de la pinza en flash
#include "TestKit.h"

namespace {
tk::TestRig rig;
int sweep = -1;
float sweepAngle = 0.0f;
uint32_t sweepT = 0;

void showCfg() {
  const GripperCfg& c = rig.cfg.grip;
  rig.print("# gripcfg %.0f %.0f · gripcal %.0f %.0f · open %.0f · close %.0f\n", static_cast<double>(c.minDeg),
            static_cast<double>(c.maxDeg), static_cast<double>(c.us0), static_cast<double>(c.us180),
            static_cast<double>(c.openDeg), static_cast<double>(c.closeDeg));
}
}  // namespace

void setup() {
  rig.begin("servo de la pinza: límites mecánicos y pulsos (sin carga)");
  rig.print("# El servo no recibe señal hasta el primer comando.\n");
  showCfg();
}

void loop() {
  if (sweep >= 0 && millis() - sweepT >= 150) {
    sweepT = millis();
    const GripperCfg& c = rig.cfg.grip;
    sweepAngle += sweep == 0 ? 5.0f : -5.0f;
    if (sweep == 0 && sweepAngle >= c.maxDeg) { sweepAngle = c.maxDeg; sweep = 1; }
    if (sweep == 1 && sweepAngle <= c.minDeg) { sweepAngle = c.minDeg; sweep = -1; rig.print("# barrido terminado\n"); }
    rig.gripper().setAngle(sweepAngle, millis());
    rig.print("G,%.0f,%.0f\n", static_cast<double>(sweepAngle), static_cast<double>(rig.gripper().pulseUs()));
  }
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  if (sweep >= 0) { sweep = -1; rig.print("# barrido detenido\n"); }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    if (act == 1) { sweep = 0; sweepAngle = rig.cfg.grip.minDeg; sweepT = 0; }
    return;
  }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  float a = 0, b = 0;
  if (strEq(pl.argv[0], "a") && pl.argc > 1 && parseFloat(pl.argv[1], &a)) {
    const bool in = rig.gripper().setAngle(a, millis());
    rig.print("# ángulo %.1f -> %.0f us%s\n", static_cast<double>(rig.gripper().angle()),
              static_cast<double>(rig.gripper().pulseUs()), in ? "" : " (RECORTADO a los límites)");
  } else if (strEq(pl.argv[0], "u") && pl.argc > 1 && parseFloat(pl.argv[1], &a)) {
    rig.gripper().setPulseUs(a, millis());
    rig.print("# pulso %.0f us (≈ %.1f°)\n", static_cast<double>(rig.gripper().pulseUs()), static_cast<double>(rig.gripper().angle()));
  } else if (strEq(pl.argv[0], "b")) {
    rig.ask(1, "barrido lento min->max->min");
  } else if (strEq(pl.argv[0], "cfg") && pl.argc > 2 && parseFloat(pl.argv[1], &a) && parseFloat(pl.argv[2], &b) && a < b) {
    rig.cfg.grip.minDeg = a;
    rig.cfg.grip.maxDeg = b;
    showCfg();
  } else if (strEq(pl.argv[0], "cal") && pl.argc > 2 && parseFloat(pl.argv[1], &a) && parseFloat(pl.argv[2], &b)) {
    rig.cfg.grip.us0 = a;
    rig.cfg.grip.us180 = b;
    showCfg();
  } else if (strEq(pl.argv[0], "open") && pl.argc > 1 && parseFloat(pl.argv[1], &a)) {
    rig.cfg.grip.openDeg = a;
    showCfg();
  } else if (strEq(pl.argv[0], "close") && pl.argc > 1 && parseFloat(pl.argv[1], &a)) {
    rig.cfg.grip.closeDeg = a;
    showCfg();
  } else if (strEq(pl.argv[0], "off")) {
    rig.gripper().off();
  } else if (strEq(pl.argv[0], "ok") || strEq(pl.argv[0], "mal")) {
    rig.result("pinza", strEq(pl.argv[0], "ok"), "movimiento y límites");
    showCfg();
  } else if (strEq(pl.argv[0], "g")) {
    StoredConfig full;
    loadConfig(rig.store(), full);
    full.grip = rig.cfg.grip;
    rig.print(saveConfig(rig.store(), full) ? "# guardado\n" : "# ERROR al guardar\n");
  } else {
    rig.print("# a <g> · u <us> · b · cfg <min> <max> · cal <us0> <us180> · open/close <g> · off · ok/mal · g · fin\n");
  }
}
