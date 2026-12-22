// t09_bluetooth: enlace Bluetooth SPP ("Robot-SCARA"). NO mueve motores: el "movimiento"
// del hombre muerto es simulado.
// Comandos (por USB o por BT):
//   ping             responde "ok pong" (la latencia la mide el PC: python -m robotctl latency --port COMx)
//   hm               arranca un jog SIMULADO: hay que mandar "hb" cada < 300 ms; si deja de llegar
//                    se detiene y lo anota (PASS si se detecta la parada)
//   hb               latido del hombre muerto
//   dc               arranca la prueba de desconexión: con el jog simulado en marcha, apaga el
//                    Bluetooth del PC o aléjate; PASS si el ESP32 detecta la desconexión SPP
#include "TestKit.h"

namespace {
tk::TestRig rig;
bool jogSim = false;
uint32_t lastHb = 0;
uint32_t hbCount = 0;
bool dcTest = false;
uint32_t disc0 = 0;
bool btWasConnected = false;
}  // namespace

void setup() {
  rig.begin("Bluetooth: eco, latencia, hombre muerto y desconexión (sin mover)", true);
  rig.print("# Empareja \"%s\" en el PC (aparece un puerto COM) y abre ese puerto a 115200.\n", BT_DEVICE_NAME);
  rig.print("# ping · hm (hombre muerto) · hb · dc (desconexión) · fin\n");
  disc0 = rig.bt().disconnects();
}

void loop() {
  const bool conn = rig.bt().connected();
  if (conn != btWasConnected) {
    btWasConnected = conn;
    rig.print("# Bluetooth %s\n", conn ? "CONECTADO" : "desconectado");
    if (conn) rig.result("bt_conexion", true, "cliente SPP conectado");
  }
  // Hombre muerto simulado
  if (jogSim && millis() - lastHb > DEADMAN_MS) {
    jogSim = false;
    char det[48];
    snprintf(det, sizeof(det), "parada tras %lu latidos", static_cast<unsigned long>(hbCount));
    rig.print("evt robot jog_timeout (simulado)\n");
    if (!dcTest) rig.result("hombre_muerto", true, det);
  }
  // Desconexión durante el jog simulado
  if (dcTest && rig.bt().disconnects() != disc0) {
    dcTest = false;
    disc0 = rig.bt().disconnects();
    jogSim = false;
    rig.print("evt robot bt_lost (simulado: se pararía el robot)\n");
    rig.result("bt_desconexion", true, "evento SPP close detectado");
  }
  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  char out[96];
  if (strEq(l, "ping")) {
    snprintf(out, sizeof(out), "ok pong\n");
  } else if (strEq(l, "hb")) {
    lastHb = millis();
    ++hbCount;
    return;  // sin respuesta para no saturar
  } else if (strEq(l, "hm")) {
    jogSim = true;
    lastHb = millis();
    hbCount = 0;
    snprintf(out, sizeof(out), "ok jog simulado: manda hb cada <300 ms y luego deja de mandarlo\n");
  } else if (strEq(l, "dc")) {
    dcTest = true;
    jogSim = true;
    lastHb = millis() + 600000;  // sin hombre muerto durante esta prueba
    disc0 = rig.bt().disconnects();
    snprintf(out, sizeof(out), "ok desconecta ahora el Bluetooth del PC\n");
  } else {
    snprintf(out, sizeof(out), "eco: %s\n", l);
  }
  if (rig.lastFromBt()) rig.writeBt(out); else rig.writeUsb(out);
}
