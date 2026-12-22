// Pinza con servo SG90 (lógica pura; la señal la genera hal::IGripperHw).
//
// - Conversión ángulo <-> ancho de pulso lineal entre us0 (0°) y us180 (180°): gripcal.
// - Límites mecánicos del ángulo [minDeg, maxDeg]: gripcfg. Nunca se manda fuera.
// - No emite señal hasta el primer comando (el servo no da un salto al arrancar).
// - off(): deja de emitir (servo suelto).
// - busy(): durante moveMs tras cada orden (para que los programas esperen al servo).
#pragma once

#include <cstdint>

#include "Hal.h"

struct GripperCfg {
  float us0 = 500.0f;      // TODO(HW): calibrar con t05 (gripcal)
  float us180 = 2500.0f;   // TODO(HW)
  float minDeg = 0.0f;     // TODO(HW): límites mecánicos de la pinza (gripcfg)
  float maxDeg = 180.0f;   // TODO(HW)
  float openDeg = 90.0f;   // TODO(HW): EJEMPLO, ángulo de pinza abierta
  float closeDeg = 30.0f;  // TODO(HW): EJEMPLO, ángulo de pinza cerrada sobre el cubo
  uint16_t moveMs = 500;   // tiempo de espera tras una orden
  uint16_t pad = 0;
};

class Gripper {
 public:
  Gripper(hal::IGripperHw& hw, GripperCfg& cfg) : hw_(hw), cfg_(cfg) {}
  void begin() { hw_.begin(); }

  // Devuelven false si el valor estaba fuera de rango (se recorta igualmente).
  bool setAngle(float deg, uint32_t nowMs);
  bool setPulseUs(float us, uint32_t nowMs);
  void off();

  float angleToUs(float deg) const;
  float usToAngle(float us) const;

  bool active() const { return active_; }
  float angle() const { return angle_; }
  float pulseUs() const { return us_; }
  bool busy(uint32_t nowMs) const { return active_ && (nowMs - lastCmdMs_) < cfg_.moveMs; }

 private:
  hal::IGripperHw& hw_;
  GripperCfg& cfg_;
  bool active_ = false;
  float angle_ = 0.0f;
  float us_ = 0.0f;
  uint32_t lastCmdMs_ = 0;
};
