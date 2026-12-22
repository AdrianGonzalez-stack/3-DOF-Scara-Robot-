// t01b_pines: comprueba con el polímetro que las 3 señales de un eje llegan al driver, SIN mover el motor.
// Cada orden pone a 3,3 V una sola señal en una combinación que el TB6612 no convierte en giro:
//   in1  -> IN1=H, IN2=L, PWM=L  (freno: el motor no gira)
//   in2  -> IN1=L, IN2=H, PWM=L  (freno)
//   pwm  -> IN1=L, IN2=L, PWM=H  (salidas sueltas)
//   0    -> todo a 0 V
//   out+ / out-  -> salida del driver al 100 % durante 5 s (luego todo a 0). ¡SOLO con el motor DESCONECTADO
//                   de las salidas del driver! Sirve para medir ~12 V entre AO1/AO2 (o BO1/BO2).
//   a <j1|j2|j3>  eje elegido (vuelve todo a 0 V)
// Mide entre el pin del driver (AIN1/BIN1, AIN2/BIN2, PWMA/PWMB) y GND: 3,3 V el activo, 0 V los otros dos.
#include <Arduino.h>
#include <cstring>

#include "config.h"

namespace {
int ax = J2;
char buf[32];
size_t len = 0;
uint32_t outEnd = 0;  // 0 = sin salida activa

void allLow() {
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

void set(int in1, int in2, int pwm, const char* what) {
  const AxisPins& p = AXIS_PINS[ax];
  digitalWrite(p.pwm, LOW);  // primero PWM a 0 para no pasar nunca por una combinación de giro
  digitalWrite(p.in1, in1);
  digitalWrite(p.in2, in2);
  digitalWrite(p.pwm, pwm);
  Serial.printf("# %s %s: IN1(GPIO%d)=%s IN2(GPIO%d)=%s PWM(GPIO%d)=%s\n", AXIS_NAMES[ax], what, p.in1,
                in1 ? "3,3V" : "0V", p.in2, in2 ? "3,3V" : "0V", p.pwm, pwm ? "3,3V" : "0V");
}

void help() {
  Serial.printf("# t01b_pines · eje %s · in1 | in2 | pwm | 0 | a <j1|j2|j3>  (el motor NO gira)\n", AXIS_NAMES[ax]);
}

void handle(const char* l) {
  if (std::strcmp(l, "in1") == 0) {
    set(HIGH, LOW, LOW, "in1");
  } else if (std::strcmp(l, "in2") == 0) {
    set(LOW, HIGH, LOW, "in2");
  } else if (std::strcmp(l, "pwm") == 0) {
    set(LOW, LOW, HIGH, "pwm");
  } else if (std::strcmp(l, "0") == 0) {
    set(LOW, LOW, LOW, "todo a 0");
  } else if (std::strcmp(l, "out+") == 0 || std::strcmp(l, "out-") == 0) {
    const bool fwd = l[3] == '+';
    set(fwd ? HIGH : LOW, fwd ? LOW : HIGH, HIGH, fwd ? "SALIDA + (5 s)" : "SALIDA - (5 s)");
    outEnd = millis() + 5000;
  } else if (std::strncmp(l, "a j", 3) == 0 && l[3] >= '1' && l[3] <= '3') {
    allLow();
    ax = l[3] - '1';
    help();
  } else if (l[0] != '\0') {
    help();
  }
}
}  // namespace

void setup() {
  allLow();
  Serial.begin(SERIAL_BAUD);
  delay(200);
  help();
}

void loop() {
  if (outEnd != 0 && static_cast<int32_t>(millis() - outEnd) >= 0) {
    outEnd = 0;
    set(LOW, LOW, LOW, "fin de la salida, todo a 0");
  }
  while (Serial.available()) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\n' || c == '\r') {
      buf[len] = '\0';
      handle(buf);
      len = 0;
    } else if (len < sizeof(buf) - 1) {
      buf[len++] = c;
    }
  }
}
