// Aplicación final del robot (entorno "robot").
//
// Esp32App reúne el hardware, el supervisor Robot, las consolas USB y Bluetooth y la
// tarea de control a 200 Hz (core 1, prioridad alta, watchdog). Todo arranca DESHABILITADO.
#include "ArduinoCompat.h"

#include "Esp32App.h"

namespace {
Esp32App gApp;
}  // namespace

void setup() { gApp.setup(); }

void loop() { gApp.loop(); }
