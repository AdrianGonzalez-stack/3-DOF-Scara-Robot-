#include "Pid.h"

#include <cmath>

namespace {
inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float signf(float v) { return v > 0.0f ? 1.0f : (v < 0.0f ? -1.0f : 0.0f); }
}  // namespace

void Pid::reset(float measurement) {
  i_ = 0.0f;
  e_ = 0.0f;
  p_ = 0.0f;
  d_ = 0.0f;
  prevMeas_ = measurement;
  dFilt_ = 0.0f;
  init_ = true;
  sat_ = false;
}

float Pid::update(float setpoint, float measurement, float dt, float feedforward) {
  if (!init_) reset(measurement);
  if (!(dt > 0.0f)) dt = 1e-3f;

  const float e = setpoint - measurement;
  e_ = e;

  // Derivada de la medida filtrada (paso bajo de 1er orden)
  const float rawD = (measurement - prevMeas_) / dt;
  prevMeas_ = measurement;
  const float alpha = dt / (cfg_.dTau + dt);
  dFilt_ += alpha * (rawD - dFilt_);

  const bool inDeadband = std::fabs(e) < cfg_.deadband;
  p_ = inDeadband ? 0.0f : cfg_.kp * e;
  d_ = inDeadband ? 0.0f : -cfg_.kd * dFilt_;

  // Salida candidata con el integrador actual
  float u = p_ + i_ + d_;
  if (!inDeadband && u != 0.0f) u += signf(u) * cfg_.minDuty;
  u += feedforward;

  const float lim = std::fabs(cfg_.outMax);
  const bool satHigh = u > lim;
  const bool satLow = u < -lim;
  sat_ = satHigh || satLow;

  // Integración condicional (anti-windup): no integrar si satura en el sentido del error
  if (!inDeadband && cfg_.ki != 0.0f) {
    const bool pushesFurther = (satHigh && e > 0.0f) || (satLow && e < 0.0f);
    if (!pushesFurther) {
      i_ += cfg_.ki * e * dt;
      i_ = clampf(i_, -cfg_.iMax, cfg_.iMax);
    }
  }
  return clampf(u, -lim, lim);
}
