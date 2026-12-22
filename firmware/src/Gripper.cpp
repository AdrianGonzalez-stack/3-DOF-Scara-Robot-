#include "Gripper.h"

namespace {
constexpr float US_ABS_MIN = 400.0f;   // fuera de esto ningún servo estándar responde bien
constexpr float US_ABS_MAX = 2600.0f;
}  // namespace

float Gripper::angleToUs(float deg) const { return cfg_.us0 + (cfg_.us180 - cfg_.us0) * deg / 180.0f; }

float Gripper::usToAngle(float us) const {
  const float span = cfg_.us180 - cfg_.us0;
  if (span == 0.0f) return 0.0f;
  return (us - cfg_.us0) * 180.0f / span;
}

bool Gripper::setAngle(float deg, uint32_t nowMs) {
  bool inRange = true;
  if (deg < cfg_.minDeg) { deg = cfg_.minDeg; inRange = false; }
  if (deg > cfg_.maxDeg) { deg = cfg_.maxDeg; inRange = false; }
  angle_ = deg;
  us_ = angleToUs(deg);
  if (us_ < US_ABS_MIN) us_ = US_ABS_MIN;
  if (us_ > US_ABS_MAX) us_ = US_ABS_MAX;
  hw_.writePulseUs(us_);
  active_ = true;
  lastCmdMs_ = nowMs;
  return inRange;
}

bool Gripper::setPulseUs(float us, uint32_t nowMs) {
  bool inRange = true;
  if (us < US_ABS_MIN) { us = US_ABS_MIN; inRange = false; }
  if (us > US_ABS_MAX) { us = US_ABS_MAX; inRange = false; }
  us_ = us;
  angle_ = usToAngle(us);
  hw_.writePulseUs(us);
  active_ = true;
  lastCmdMs_ = nowMs;
  return inRange;
}

void Gripper::off() {
  hw_.off();
  active_ = false;
}
