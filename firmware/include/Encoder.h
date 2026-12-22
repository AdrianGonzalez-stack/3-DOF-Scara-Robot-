// Encoder en cuadratura x4 por hardware (periférico PCNT) con ESP32Encoder.
// Implementación ESP32 de hal::IEncoder.
//  - Sin pull-ups internos (34, 35, 36 y 39 no los tienen; los pone el módulo del encoder).
//  - Filtro de glitches del PCNT para el ruido de los motores.
//  - El signo y el cero los gestiona Axis (encDir y offset), no este módulo.
#pragma once

#include <cstdint>

#include "Hal.h"

class ESP32Encoder;

class PcntEncoder : public hal::IEncoder {
 public:
  PcntEncoder(int8_t pinA, int8_t pinB) : a_(pinA), b_(pinB) {}
  ~PcntEncoder() override;
  void begin() override;
  int64_t count() override;

 private:
  int8_t a_, b_;
  ESP32Encoder* enc_ = nullptr;
};
