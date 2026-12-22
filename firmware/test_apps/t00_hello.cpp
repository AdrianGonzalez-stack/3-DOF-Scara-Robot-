// t00_hello: comprobación básica de la placa sin mover nada.
// - Banner con versión, motivo del último reset (detecta BROWNOUT) y heap.
// - Eco de líneas por USB y por Bluetooth ("Robot-SCARA").
// PASS: llega una línea por USB y otra por Bluetooth, y el reset no es BROWNOUT.
#include "TestKit.h"

namespace {
tk::TestRig rig;
bool usbOk = false;
bool btOk = false;

void help() {
  rig.print("# info  -> versión, reset, heap, BT, uptime\n");
  rig.print("# cualquier otra línea se devuelve como eco por el canal que la envió\n");
  rig.print("# fin   -> resumen PASS/FAIL\n");
}
}  // namespace

void setup() {
  rig.begin("placa viva, consola USB y Bluetooth (no mueve nada)", true);
  const bool brownout = strcmp(rig.sys().resetReason(), "BROWNOUT") == 0;
  rig.result("reset_no_brownout", !brownout, rig.sys().resetReason());
  help();
  rig.print("# Escribe algo por USB y luego por Bluetooth (puerto COM del emparejamiento)\n");
}

void loop() {
  char* l = rig.readLine();
  if (l) {
    if (strEq(l, "info")) {
      rig.print("# fw=%s app=%s reset=%s heap=%lu bt=%s uptime_s=%lu ticks=%lu\n", FW_VERSION, APP_NAME,
                rig.sys().resetReason(), static_cast<unsigned long>(rig.sys().freeHeap()),
                rig.bt().connected() ? "conectado" : (rig.bt().started() ? "listo" : "error"),
                static_cast<unsigned long>(millis() / 1000), static_cast<unsigned long>(rig.ticks()));
    } else if (strEq(l, "?") || strEq(l, "help")) {
      help();
    } else {
      char buf[160];
      snprintf(buf, sizeof(buf), "eco[%s]: %s\n", rig.lastFromBt() ? "bt" : "usb", l);
      if (rig.lastFromBt()) {
        rig.writeBt(buf);
        if (!btOk) { btOk = true; rig.result("eco_bluetooth", true, "línea recibida por BT"); }
      } else {
        rig.writeUsb(buf);
        if (!usbOk) { usbOk = true; rig.result("eco_usb", true, "línea recibida por USB"); }
      }
    }
  }
  vTaskDelay(1);
}
