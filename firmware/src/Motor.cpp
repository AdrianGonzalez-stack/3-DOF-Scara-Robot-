#include "Motor.h"

#include "ArduinoCompat.h"

void Tb6612Motor::begin() {
  pinMode(pins_.in1, OUTPUT);
  pinMode(pins_.in2, OUTPUT);
  digitalWrite(pins_.in1, LOW);
  digitalWrite(pins_.in2, LOW);
  ledcSetup(pins_.ledcChannel, MOTOR_PWM_FREQ, MOTOR_PWM_BITS);
  ledcAttachPin(pins_.pwm, pins_.ledcChannel);
  ledcWrite(pins_.ledcChannel, 0);
  duty_ = 0.0f;
}

void Tb6612Motor::writePwm(float mag) {
  if (mag < 0.0f) mag = 0.0f;
  if (mag > HARD_MAX_DUTY) mag = HARD_MAX_DUTY;
  const uint32_t maxv = (1u << MOTOR_PWM_BITS) - 1u;
  ledcWrite(pins_.ledcChannel, static_cast<uint32_t>(mag * maxv + 0.5f));
}

void Tb6612Motor::setDuty(float duty) {
  if (duty > HARD_MAX_DUTY) duty = HARD_MAX_DUTY;
  if (duty < -HARD_MAX_DUTY) duty = -HARD_MAX_DUTY;
  duty_ = duty;
  if (duty > 0.0f) {
    digitalWrite(pins_.in1, HIGH);
    digitalWrite(pins_.in2, LOW);
    writePwm(duty);
  } else if (duty < 0.0f) {
    digitalWrite(pins_.in1, LOW);
    digitalWrite(pins_.in2, HIGH);
    writePwm(-duty);
  } else {
    brake();
  }
}

void Tb6612Motor::coast() {
  duty_ = 0.0f;
  digitalWrite(pins_.in1, LOW);
  digitalWrite(pins_.in2, LOW);
  writePwm(0.0f);
}

void Tb6612Motor::brake() {
  duty_ = 0.0f;
  // Tabla del TB6612: IN1=IN2=1 -> freno por cortocircuito, sea cual sea el PWM.
  digitalWrite(pins_.in1, HIGH);
  digitalWrite(pins_.in2, HIGH);
  writePwm(0.0f);
}
