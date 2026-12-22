// Un canal del TB6612FNG (implementación ESP32 de hal::IMotor).
//
// PWM por LEDC en el pin PWMx (20 kHz, 10 bits) y sentido con INx1/INx2:
//   duty > 0 : IN1=1 IN2=0        duty < 0 : IN1=0 IN2=1
//   duty = 0 : freno (IN1=IN2=1)  coast()  : libre (IN1=IN2=0, PWM=0)
// STBY está puenteado a 3V3: no hay desconexión del driver por software.
#pragma once

#include "Hal.h"
#include "config.h"

class Tb6612Motor : public hal::IMotor {
 public:
  explicit Tb6612Motor(const AxisPins& pins) : pins_(pins) {}
  void begin() override;
  void setDuty(float duty) override;
  void coast() override;
  void brake() override;
  float duty() const override { return duty_; }

 private:
  void writePwm(float mag);
  AxisPins pins_;
  float duty_ = 0.0f;
};
