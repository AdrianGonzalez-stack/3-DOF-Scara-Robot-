// t03b_identificar: averigua qué final de carrera va en cada GPIO cuando se han conectado al azar.
// No mueve nada (todos los pines de motor a 0 V). Vigila los 6 pines de finales y avisa de cada cambio:
// acciona los finales A MANO uno a uno y apunta qué GPIO salta.
// Al arrancar: nivel en reposo y si el pin está conectado o flotante (sondeo pull-down / pull-up).
// Comandos:
//   s   resumen: veces que ha saltado cada GPIO, nivel en reposo y polaridad deducida
//   r   vuelve a tomar los niveles de reposo (con todos los finales SIN pulsar)
//   v   vivo on/off: niveles de los 6 pines cada 500 ms
//   ?   ayuda
#include <Arduino.h>
#include <cstring>

#include "config.h"

namespace {
constexpr int N = 2 * NUM_AXES;
constexpr uint32_t SCAN_MS = 5;
constexpr int DEBOUNCE = 4;  // lecturas iguales seguidas (20 ms)

int gpio[N];
const char* name[N];
bool connectedPin[N];
bool idle[N];      // nivel en reposo
bool stable[N];    // nivel estable actual (tras el filtro)
int same[N];       // contador del filtro
bool cand[N];
int hits[N];       // veces que ha salido de reposo
bool live = false;
uint32_t lastScan = 0, lastLive = 0;
char buf[32];
size_t len = 0;

void motorsOff() {
  for (int i = 0; i < NUM_AXES; ++i) {
    const AxisPins& p = AXIS_PINS[i];
    pinMode(p.pwm, OUTPUT);
    pinMode(p.in1, OUTPUT);
    pinMode(p.in2, OUTPUT);
    digitalWrite(p.pwm, LOW);
    digitalWrite(p.in1, LOW);
    digitalWrite(p.in2, LOW);
  }
}

// Igual que Esp32DigitalIn::probe(): si el pin sigue a la resistencia interna, está suelto.
bool probe(int pin) {
  pinMode(pin, INPUT_PULLDOWN);
  delayMicroseconds(60);
  const int a = digitalRead(pin);
  pinMode(pin, INPUT_PULLUP);
  delayMicroseconds(60);
  const int b = digitalRead(pin);
  return !(a == LOW && b == HIGH);
}

bool rd(int k) { return digitalRead(gpio[k]) == HIGH; }

void takeIdle() {
  for (int k = 0; k < N; ++k) {
    idle[k] = stable[k] = cand[k] = rd(k);
    same[k] = 0;
  }
  Serial.printf("# Reposo tomado:");
  for (int k = 0; k < N; ++k) Serial.printf(" GPIO%d=%d", gpio[k], idle[k] ? 1 : 0);
  Serial.printf("\n");
}

void help() {
  Serial.printf("# Acciona los finales A MANO uno a uno: cada cambio sale como >>> GPIOxx.\n");
  Serial.printf("# s resumen · r retomar reposo (nada pulsado) · v vivo on/off · ? ayuda\n");
}

void summary() {
  Serial.printf("# ---------------- RESUMEN ----------------\n");
  int hi = 0, lo = 0;
  for (int k = 0; k < N; ++k) {
    Serial.printf("# GPIO%-2d (sitio de \"%s\")  %-9s reposo=%d  accionado %d veces\n", gpio[k], name[k],
                  connectedPin[k] ? "conectado" : "SUELTO", idle[k] ? 1 : 0, hits[k]);
    if (hits[k] > 0) (idle[k] ? lo : hi)++;
  }
  if (hi > 0 && lo == 0) Serial.printf("# Polaridad: pulsado = ALTO -> LIMIT_ACTIVE_LOW = 0 (el valor de config.h)\n");
  else if (lo > 0 && hi == 0) Serial.printf("# Polaridad: pulsado = BAJO -> LIMIT_ACTIVE_LOW = 1\n");
  else if (hi > 0 && lo > 0) Serial.printf("# Polaridad MIXTA: algún final va distinto (NC/NO o cableado)\n");
  else Serial.printf("# Ningún final accionado todavía\n");
}

void handle(const char* l) {
  if (strcmp(l, "s") == 0) summary();
  else if (strcmp(l, "r") == 0) takeIdle();
  else if (strcmp(l, "v") == 0) live = !live;
  else help();
}
}  // namespace

void setup() {
  motorsOff();
  Serial.begin(SERIAL_BAUD);
  delay(300);
  for (int i = 0; i < NUM_AXES; ++i) {
    gpio[2 * i] = AXIS_PINS[i].limMin;
    gpio[2 * i + 1] = AXIS_PINS[i].limMax;
    name[2 * i] = LIMIT_MIN_NAMES[i];
    name[2 * i + 1] = LIMIT_MAX_NAMES[i];
  }
  Serial.printf("\n# ==============================================================\n");
  Serial.printf("# t03b_identificar: qué final va en cada GPIO (no mueve nada)\n");
  for (int k = 0; k < N; ++k) {
    connectedPin[k] = probe(gpio[k]);
    pinMode(gpio[k], INPUT_PULLUP);  // como en el firmware real
    Serial.printf("#   GPIO%-2d (sitio de \"%s\"): %s\n", gpio[k], name[k],
                  connectedPin[k] ? "conectado" : "SUELTO (flotante)");
  }
  delay(5);
  takeIdle();
  help();
  Serial.printf("# ==============================================================\n");
}

void loop() {
  const uint32_t now = millis();
  if (now - lastScan >= SCAN_MS) {
    lastScan = now;
    for (int k = 0; k < N; ++k) {
      const bool v = rd(k);
      if (v != cand[k]) { cand[k] = v; same[k] = 0; continue; }
      if (v == stable[k] || ++same[k] < DEBOUNCE) continue;
      stable[k] = v;
      same[k] = 0;
      if (v != idle[k]) {
        ++hits[k];
        Serial.printf(">>> GPIO%d ACCIONADO (nivel %d, reposo %d) · sitio de \"%s\" · vez %d\n", gpio[k], v ? 1 : 0,
                      idle[k] ? 1 : 0, name[k], hits[k]);
      } else {
        Serial.printf("    GPIO%d suelto otra vez\n", gpio[k]);
      }
    }
  }
  if (live && now - lastLive >= 500) {
    lastLive = now;
    Serial.printf("L");
    for (int k = 0; k < N; ++k) Serial.printf(" %d:%d", gpio[k], rd(k) ? 1 : 0);
    Serial.printf("\n");
  }
  while (Serial.available()) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\r' || c == '\n') {
      if (len) {
        buf[len] = 0;
        while (len && buf[len - 1] == ' ') buf[--len] = 0;
        handle(buf);
        len = 0;
      }
    } else if (len < sizeof(buf) - 1) {
      buf[len++] = c;
    }
  }
  delay(1);
}
