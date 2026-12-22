// t16_servo_rango: servo SG90 de la pinza SUELTO (desmontado). Medir cuánto gira de verdad y sacar el pulso
// con el que hay que montarlo en la pinza. No usa TestKit: solo toca el pin del servo (GPIO 2, LEDC 6) y deja
// los pines de los motores a 0 V. No emite señal hasta el primer comando.
//
// Montaje de la pinza v2 (docs/cad/pinza_v2.md §6, §7 y §9.6): el piñón solo entra con la pinza CERRADA (dedos
// tocándose) y la carrera completa (hueco 0 -> 36 mm) son 76,4° de servo. Al abrir, el piñón gira ANTIHORARIO
// visto desde abajo, que es el lado del brazo del servo (pinza_v2.py, pose(): rot(-s/RP) visto desde arriba).
// La pinza se monta cerrada con el servo a CLOSE_MARGIN_DEG de su tope del lado de cerrar: así sobra recorrido
// para abrir aunque el servo no llegue a 180° y queda margen para el diente del estriado (17,14° por diente).
//
// Comandos (una línea cada uno):
//   u <us>       ir a ese pulso (400..2600 µs), con rampa         c        centro (1500 µs)
//   + / -        un paso arriba / abajo                            p <us>   tamaño del paso (por defecto 50)
//   v <us/s>     velocidad de la rampa (0 = salto)                 off      dejar de emitir (servo suelto)
//   min / max    marcar el pulso actual como tope bajo / alto (el último en el que aún se mueve sin zumbar)
//   g <a> <b>    grados leídos en el transportador en la marca min y en la marca max
//   sent a|h     al SUBIR el pulso, con el eje hacia ti, el brazo gira antihorario (a) u horario (h)
//   b            barrido lento entre las dos marcas (ida y vuelta, 2 veces)
//   r            resumen: recorrido en grados y pulso de montaje
//   monta        ir al pulso de montaje (pinza cerrada)
//   abrir <g>    abrir <g> grados desde la posición de cerrada     cerrar   volver a la posición de cerrada
//   cerrada      marcar el pulso actual como «pinza cerrada» real (tras ajustar el estriado con + y -)
//   cubo <mm>    arista del cubo (por defecto 25)                  t <s>    apagado automático (120; 0 = nunca)
//   alto / bajo  pin del servo fijo a 3,3 V / 0 V durante 10 s (para el polímetro)
//   diag         qué mirar si el servo casi no se mueve            ?        ayuda
//   esc [lo hi [s]]  escalera: del centro hasta hi y luego hasta lo (500 y 2500 por defecto), un paso cada s
//                    segundos (1,2), diciendo cada pulso: se mira en qué pulso deja de moverse el brazo
//   info         motivo del último reinicio, pulso actual y marcas
#include <Arduino.h>
#include <cmath>
#include <cstdlib>
#include <cstring>

#include <esp_system.h>

#include "config.h"

namespace {
constexpr float US_ABS_MIN = 400.0f;
constexpr float US_ABS_MAX = 2600.0f;
constexpr float US_CENTER = 1500.0f;
constexpr float DEG_PER_US_NOMINAL = 180.0f / 1900.0f;  // hoja de datos del SG90: 180° entre 500 y 2400 µs
// Pinza v2 (docs/cad/pinza_v2.md §7)
constexpr float GAP_MM_PER_DEG = 0.472f;   // mm de hueco entre dedos por grado de servo
constexpr float STROKE_DEG = 76.4f;        // hueco 0 -> 36 mm
constexpr float OPEN_DEG = 72.0f;          // abierta de trabajo: hueco de unos 34 mm
constexpr float SQUEEZE_MM = 2.0f;         // se cierra a «cubo - 2 mm» para apretar
constexpr float CLOSE_MARGIN_DEG = 20.0f;  // del tope del lado de cerrar a la posición de pinza cerrada
constexpr float END_MARGIN_DEG = 5.0f;     // lo mínimo que debe sobrar tras abrir del todo
constexpr uint32_t TICK_MS = 20;

bool attached = false;   // el pin emite pulsos
bool active = false;     // hay una consigna
bool known = false;      // cur/target valen aunque ya no se emita (tras el apagado automático)
bool hold = false;       // sin apagado automático: se está montando la pinza (monta, abrir, cerrar)
float cur = US_CENTER;   // pulso que se emite
float target = US_CENTER;
float rate = 800.0f;     // µs/s
float stepUs = 50.0f;
float usLo = NAN, usHi = NAN;     // marcas de los topes
float angLo = NAN, angHi = NAN;   // lecturas del transportador en las marcas
int dir = 0;                      // +1: subir el pulso = antihorario con el eje hacia ti; -1: horario
float usClosed = NAN;             // pulso de «pinza cerrada» marcado con el comando cerrada
float cubeMm = 25.0f;
uint32_t idleOffMs = 120000;
uint32_t lastCmd = 0, lastTick = 0, levelUntil = 0;
int sweepLeft = 0;                // medios barridos que quedan
int esc = 0;                      // escalera: 0 parada, 1 subiendo, 2 bajando
float escLo = 500.0f, escHi = 2500.0f;
uint32_t escDwell = 1200, escT = 0;
char buf[48];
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

void writeUs(float us) {
  if (!attached) {
    ledcAttachPin(GRIPPER_PIN, GRIPPER_LEDC_CH);
    attached = true;
  }
  const float period = 1e6f / SERVO_PWM_FREQ;
  const uint32_t maxv = (1u << SERVO_PWM_BITS) - 1u;
  ledcWrite(GRIPPER_LEDC_CH, static_cast<uint32_t>(us / period * maxv + 0.5f));
}

void servoOff() {
  if (attached) {
    ledcWrite(GRIPPER_LEDC_CH, 0);
    ledcDetachPin(GRIPPER_PIN);
    attached = false;
  }
  active = false;
  sweepLeft = 0;
  esc = 0;
}

void goTo(float us) {
  if (us < US_ABS_MIN) us = US_ABS_MIN;
  if (us > US_ABS_MAX) us = US_ABS_MAX;
  target = us;
  if (!known || rate <= 0.0f) cur = us;  // la primera orden salta: no se sabe dónde está el servo
  active = true;
  known = true;
  hold = false;
  writeUs(cur);
}

bool marked() { return !std::isnan(usLo) && !std::isnan(usHi) && usHi - usLo >= 100.0f; }

// Grados por µs: medidos con el transportador si se han dado; si no, los nominales del SG90.
float degPerUs(bool* measured = nullptr) {
  const bool m = marked() && !std::isnan(angLo) && !std::isnan(angHi) && std::fabs(angHi - angLo) > 10.0f;
  if (measured) *measured = m;
  return m ? std::fabs(angHi - angLo) / (usHi - usLo) : DEG_PER_US_NOMINAL;
}

// Pulso de «pinza cerrada» recomendado para el montaje. false si faltan datos.
bool mountUs(float* us) {
  if (!marked() || dir == 0) return false;
  const float k = degPerUs();
  // Abrir = piñón antihorario visto desde el lado del brazo. Si subir el pulso gira antihorario (dir = +1),
  // abrir sube el pulso y la pinza cerrada va cerca del tope bajo; si no, cerca del alto.
  *us = dir > 0 ? usLo + CLOSE_MARGIN_DEG / k : usHi - CLOSE_MARGIN_DEG / k;
  return true;
}

// Pulso a `deg` grados de apertura desde la posición de cerrada (la marcada o, si no hay, la recomendada).
bool openUs(float deg, float* us) {
  float c;
  if (!std::isnan(usClosed)) c = usClosed;
  else if (!mountUs(&c)) return false;
  *us = c + static_cast<float>(dir) * deg / degPerUs();
  return dir != 0;
}

void report() {
  Serial.printf("# ---------------- RESUMEN t16_servo_rango ----------------\n");
  if (!marked()) {
    Serial.printf("# Faltan las marcas: lleva el servo a cada tope con + y - y escribe min y max.\n");
    return;
  }
  bool meas;
  const float k = degPerUs(&meas);
  const float range = (usHi - usLo) * k;
  Serial.printf("# Recorrido util: %.0f ... %.0f us = %.0f us -> %.0f grados (%s, %.4f grados/us)\n",
                static_cast<double>(usLo), static_cast<double>(usHi), static_cast<double>(usHi - usLo),
                static_cast<double>(range), meas ? "MEDIDO con el transportador" : "ESTIMADO con el valor nominal; usa g",
                static_cast<double>(k));
  if (dir == 0) {
    Serial.printf("# Falta el sentido: sube el pulso con + mirando el eje de frente y escribe sent a o sent h.\n");
    return;
  }
  Serial.printf("# Sentido: al subir el pulso gira %s con el eje hacia ti -> la pinza ABRE al %s el pulso.\n",
                dir > 0 ? "ANTIHORARIO" : "HORARIO", dir > 0 ? "SUBIR" : "BAJAR");
  const float need = CLOSE_MARGIN_DEG + STROKE_DEG + END_MARGIN_DEG;
  if (range < need) {
    Serial.printf("# AVISO: el recorrido (%.0f) es menor que los %.0f grados que pide la pinza con margenes.\n",
                  static_cast<double>(range), static_cast<double>(need));
    Serial.printf("#        Si no llega a unos 85, este servo no vale para la pinza (ver diag).\n");
  }
  float m = 0.0f;
  mountUs(&m);
  const bool real = !std::isnan(usClosed);
  const float c = real ? usClosed : m;
  const float closeDeg = (cubeMm - SQUEEZE_MM) / GAP_MM_PER_DEG;
  const float sgn = static_cast<float>(dir);
  const float spare = (dir > 0 ? usHi - c : c - usLo) * k - STROKE_DEG;
  Serial.printf("# MONTAJE: pinza CERRADA (dedos tocandose) con el servo en %.0f us (a %.0f grados del tope de %.0f us).\n",
                static_cast<double>(m), static_cast<double>(CLOSE_MARGIN_DEG), static_cast<double>(dir > 0 ? usLo : usHi));
  Serial.printf("# Posicion de cerrada %s: %.0f us\n", real ? "MARCADA (cerrada)" : "prevista (sin marcar)", static_cast<double>(c));
  Serial.printf("#   abierta del todo (36 mm): %.0f us | abierta de trabajo (34 mm): %.0f us | sobre el cubo de %.0f mm: %.0f us\n",
                static_cast<double>(c + sgn * STROKE_DEG / k), static_cast<double>(c + sgn * OPEN_DEG / k),
                static_cast<double>(cubeMm), static_cast<double>(c + sgn * closeDeg / k));
  Serial.printf("#   recorrido que sobra tras abrir del todo: %.0f grados%s\n", static_cast<double>(spare),
                spare < END_MARGIN_DEG ? "  <-- POCO: monta mas cerca del tope de cerrar" : "");
  // Firmware: 0..180 «grados del firmware» repartidos entre las dos marcas, creciendo al abrir.
  const float u0 = dir > 0 ? usLo : usHi;
  const float fw = 180.0f / (usHi - usLo);  // grados del firmware por µs
  const float aC = std::fabs(c - u0) * fw;
  const float fwPerDeg = fw / k;
  float aMax = aC + STROKE_DEG * fwPerDeg;
  if (aMax > 180.0f) aMax = 180.0f;
  Serial.printf("# Para el firmware (t05 o robot): gripcal %.0f %.0f | gripcfg %.0f %.0f | set grip open %.0f | set grip close %.0f\n",
                static_cast<double>(u0), static_cast<double>(dir > 0 ? usHi : usLo),
                static_cast<double>(aC > 3.0f ? aC - 3.0f : 0.0f), static_cast<double>(aMax),
                static_cast<double>(aC + OPEN_DEG * fwPerDeg), static_cast<double>(aC + closeDeg * fwPerDeg));
  if (!real) Serial.printf("# (provisional: repite r despues de marcar cerrada con la pinza montada)\n");
}

void diag() {
  Serial.printf("# Si el servo solo se mueve 2-3 grados aunque se oye el motor (08/12/2026):\n");
  Serial.printf("#  1. SIN alimentar, gira el brazo a mano despacio de tope a tope (unos 180 grados). Si gira sin fin\n");
  Serial.printf("#     o salta/rasca, los engranajes estan rotos: cambia de servo.\n");
  Serial.printf("#  2. Polimetro en continua entre rojo y marron del servo mientras mandas u 800 y u 2000: debe\n");
  Serial.printf("#     quedarse por encima de 4,5 V. Si cae, falta corriente (el SG90 pide 0,7 A al arrancar).\n");
  Serial.printf("#  3. Polimetro entre naranja y marron: con u 1500 debe marcar unos 0,25 V (media de los pulsos),\n");
  Serial.printf("#     con u 600 unos 0,10 V y con u 2400 unos 0,40 V. Con alto, 3,3 V; con bajo, 0 V.\n");
  Serial.printf("#     Si no cambia, la senal no llega: revisa el cable del GPIO 2 y la masa comun.\n");
  Serial.printf("#  4. Baja la rampa (v 300) y repite: si asi se mueve, es la alimentacion.\n");
  Serial.printf("#  5. Si este arranque dice reset=BROWNOUT, la alimentacion se cayo al mover el servo.\n");
}

void help() {
  Serial.printf("# u <us> | c | + | - | p <us> | v <us/s> | off | min | max | g <a> <b> | sent a|h | b | r\n");
  Serial.printf("# monta | abrir <g> | cerrar | cerrada | cubo <mm> | t <s> | alto | bajo | diag | ?\n");
  Serial.printf("# esc [lo hi [s]] escalera automatica | info\n");
  Serial.printf("# Orden: c, + hasta el tope (min/max), - hasta el otro, g, sent, r, monta.\n");
}

void show() {
  bool meas;
  const float k = degPerUs(&meas);
  Serial.printf("# pulso %.0f us", static_cast<double>(target));
  if (marked()) Serial.printf(" (%.0f grados desde la marca min)", static_cast<double>((target - usLo) * k));
  Serial.printf("\n");
}

const char* resetName() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "poweron";
    case ESP_RST_SW: return "software";
    case ESP_RST_PANIC: return "PANIC";
    case ESP_RST_BROWNOUT: return "BROWNOUT";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT: return "WATCHDOG";
    default: return "otro";
  }
}

void fixedLevel(bool high) {
  servoOff();
  pinMode(GRIPPER_PIN, OUTPUT);
  digitalWrite(GRIPPER_PIN, high ? HIGH : LOW);
  levelUntil = millis() + 10000;
  Serial.printf("# GPIO %d fijo a %s durante 10 s\n", GRIPPER_PIN, high ? "3,3 V" : "0 V");
}

void handle(char* l) {
  char* cmd = strtok(l, " \t");
  if (!cmd) return;
  char* a1 = strtok(nullptr, " \t");
  char* a2 = strtok(nullptr, " \t");
  const float f1 = a1 ? strtof(a1, nullptr) : NAN;
  const float f2 = a2 ? strtof(a2, nullptr) : NAN;
  char* a3 = strtok(nullptr, " \t");
  if (esc != 0) {
    esc = 0;
    target = cur;
    Serial.printf("# escalera detenida en %.0f us\n", static_cast<double>(cur));
  }
  if (sweepLeft > 0) {
    sweepLeft = 0;
    target = cur;
    Serial.printf("# barrido detenido\n");
  }
  if (levelUntil != 0) {
    levelUntil = 0;
    digitalWrite(GRIPPER_PIN, LOW);
  }
  if (!strcmp(cmd, "u") && a1) { goTo(f1); show(); }
  else if (!strcmp(cmd, "c")) { goTo(US_CENTER); show(); }
  else if (!strcmp(cmd, "+")) { goTo((known ? target : US_CENTER) + stepUs); show(); }
  else if (!strcmp(cmd, "-")) { goTo((known ? target : US_CENTER) - stepUs); show(); }
  else if (!strcmp(cmd, "p") && a1 && f1 >= 1.0f && f1 <= 500.0f) { stepUs = f1; Serial.printf("# paso %.0f us\n", static_cast<double>(stepUs)); }
  else if (!strcmp(cmd, "v") && a1 && f1 >= 0.0f) { rate = f1; Serial.printf("# rampa %.0f us/s\n", static_cast<double>(rate)); }
  else if (!strcmp(cmd, "off")) { servoOff(); Serial.printf("# sin senal: servo suelto (si lo giras a mano, vuelve a empezar con c)\n"); }
  else if (!strcmp(cmd, "min") || !strcmp(cmd, "max")) {
    if (!known && !a1) { Serial.printf("# primero mueve el servo (c, +, -)\n"); return; }
    const float v = a1 ? f1 : target;
    if (cmd[1] == 'i') usLo = v; else usHi = v;
    Serial.printf("# marca %s = %.0f us\n", cmd, static_cast<double>(v));
    if (!std::isnan(usLo) && !std::isnan(usHi) && usHi - usLo < 100.0f) Serial.printf("# AVISO: max debe ser mayor que min\n");
  }
  else if (!strcmp(cmd, "g") && a1 && a2) { angLo = f1; angHi = f2; report(); }
  else if (!strcmp(cmd, "sent") && a1 && (a1[0] == 'a' || a1[0] == 'h')) { dir = a1[0] == 'a' ? 1 : -1; report(); }
  else if (!strcmp(cmd, "b")) {
    const float lo = marked() ? usLo : 1000.0f;
    goTo(lo);
    sweepLeft = 5;  // min -> max -> min -> max -> min
    Serial.printf("# barrido %.0f <-> %.0f us (cualquier linea lo para)\n", static_cast<double>(lo), static_cast<double>(marked() ? usHi : 2000.0f));
  }
  else if (!strcmp(cmd, "r")) report();
  else if (!strcmp(cmd, "monta")) {
    float m;
    if (!mountUs(&m)) { Serial.printf("# faltan min, max o sent\n"); return; }
    goTo(m);
    hold = true;
    Serial.printf("# pulso de montaje %.0f us: monta la pinza CERRADA con el servo aqui (se mantiene hasta off)\n", static_cast<double>(m));
  }
  else if ((!strcmp(cmd, "abrir") && a1) || !strcmp(cmd, "cerrar")) {
    float u;
    const float deg = cmd[0] == 'a' ? f1 : 0.0f;
    if (deg < -5.0f || deg > STROKE_DEG || !openUs(deg, &u)) { Serial.printf("# faltan min, max o sent, o grados fuera de 0..76\n"); return; }
    goTo(u);
    hold = true;
    Serial.printf("# apertura %.0f grados (hueco %.1f mm) -> %.0f us\n", static_cast<double>(deg), static_cast<double>(deg * GAP_MM_PER_DEG), static_cast<double>(u));
  }
  else if (!strcmp(cmd, "cerrada")) {
    if (!known) { Serial.printf("# primero mueve el servo\n"); return; }
    usClosed = target;
    report();
  }
  else if (!strcmp(cmd, "cubo") && a1 && f1 > 5.0f && f1 < 36.0f) { cubeMm = f1; report(); }
  else if (!strcmp(cmd, "t") && a1 && f1 >= 0.0f) { idleOffMs = static_cast<uint32_t>(f1 * 1000.0f); Serial.printf("# apagado automatico: %.0f s\n", static_cast<double>(f1)); }
  else if (!strcmp(cmd, "alto")) fixedLevel(true);
  else if (!strcmp(cmd, "bajo")) fixedLevel(false);
  else if (!strcmp(cmd, "diag")) diag();
  else if (!strcmp(cmd, "esc")) {
    escLo = (a1 && a2 && f1 >= US_ABS_MIN && f1 < US_CENTER) ? f1 : 500.0f;
    escHi = (a1 && a2 && f2 <= US_ABS_MAX && f2 > US_CENTER) ? f2 : 2500.0f;
    const float sec = a3 ? strtof(a3, nullptr) : 1.2f;
    escDwell = static_cast<uint32_t>((sec >= 0.3f && sec <= 10.0f ? sec : 1.2f) * 1000.0f);
    goTo(US_CENTER);
    esc = 1;
    escT = millis();
    Serial.printf("# escalera: centro -> %.0f -> centro -> %.0f -> centro, pasos de %.0f us cada %.1f s (cualquier linea la para)\n",
                  static_cast<double>(escHi), static_cast<double>(escLo), static_cast<double>(stepUs), static_cast<double>(escDwell) / 1000.0);
  }
  else if (!strcmp(cmd, "info")) {
    Serial.printf("# t16_servo_rango | reset=%s | %s | pulso %.0f us | paso %.0f | rampa %.0f us/s\n", resetName(),
                  attached ? "emitiendo" : (known ? "sin senal (ultimo pulso valido)" : "sin senal"), static_cast<double>(target),
                  static_cast<double>(stepUs), static_cast<double>(rate));
    Serial.printf("# marcas: min %.0f | max %.0f | cerrada %.0f | sent %s\n", static_cast<double>(usLo), static_cast<double>(usHi),
                  static_cast<double>(usClosed), dir > 0 ? "a" : (dir < 0 ? "h" : "?"));
  }
  else help();
}
}  // namespace

void setup() {
  motorsOff();
  Serial.begin(SERIAL_BAUD);
  delay(300);
  ledcSetup(GRIPPER_LEDC_CH, SERVO_PWM_FREQ, SERVO_PWM_BITS);
  Serial.printf("\n# ==============================================================\n");
  Serial.printf("# t16_servo_rango: recorrido real del SG90 suelto y pulso de montaje · reset=%s\n", resetName());
  Serial.printf("# Senal en GPIO %d. El servo no recibe senal hasta el primer comando.\n", GRIPPER_PIN);
  Serial.printf("# Alimenta el servo con 5 V aparte (GND comun); no desde el 5V del ESP32.\n");
  help();
  Serial.printf("# ==============================================================\n");
}

void loop() {
  const uint32_t now = millis();
  if (now - lastTick >= TICK_MS) {
    lastTick = now;
    if (active && cur != target) {
      const float d = rate * (TICK_MS / 1000.0f);
      if (rate <= 0.0f || std::fabs(target - cur) <= d) cur = target;
      else cur += target > cur ? d : -d;
      writeUs(cur);
    } else if (active && esc != 0) {
      if (now - escT >= escDwell) {
        escT = now;
        const float nxt = target + (esc == 1 ? stepUs : -stepUs);
        const int phase = esc;
        if (phase == 1 && nxt > escHi) {
          goTo(US_CENTER);
          esc = 2;
          Serial.printf("# esc: vuelta al centro; ahora hacia abajo\n");
        } else if (phase == 2 && nxt < escLo) {
          goTo(US_CENTER);
          esc = 0;
          Serial.printf("# escalera terminada: servo en el centro\n");
        } else {
          goTo(nxt);
          esc = phase;
          Serial.printf("# esc %.0f us\n", static_cast<double>(nxt));
        }
      }
    } else if (active && sweepLeft > 0) {
      const float lo = marked() ? usLo : 1000.0f, hi = marked() ? usHi : 2000.0f;
      if (--sweepLeft > 0) target = (cur < (lo + hi) / 2) ? hi : lo;
      else Serial.printf("# barrido terminado\n");
    }
    if (active && !hold && idleOffMs > 0 && sweepLeft == 0 && esc == 0 && cur == target && now - lastCmd > idleOffMs) {
      servoOff();  // cur y target se conservan: + y - siguen desde aqui, y min/max/cerrada valen
      Serial.printf("# apagado automatico tras %lu s: servo suelto en %.0f us (t 0 lo desactiva)\n",
                    static_cast<unsigned long>(idleOffMs / 1000), static_cast<double>(target));
    }
    if (levelUntil != 0 && static_cast<int32_t>(now - levelUntil) >= 0) {
      levelUntil = 0;
      digitalWrite(GRIPPER_PIN, LOW);
      Serial.printf("# GPIO %d a 0 V otra vez\n", GRIPPER_PIN);
    }
  }
  while (Serial.available()) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\r' || c == '\n') {
      if (len) {
        buf[len] = 0;
        lastCmd = millis();
        handle(buf);
        len = 0;
      }
    } else if (len < sizeof(buf) - 1) {
      buf[len++] = c;
    }
  }
  delay(1);
}
