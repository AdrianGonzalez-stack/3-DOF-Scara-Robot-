#include "Axis.h"

#include <cmath>

namespace {
inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float absf(float v) { return v < 0 ? -v : v; }
inline float sgnf(float v) { return v > 0 ? 1.0f : (v < 0 ? -1.0f : 0.0f); }

constexpr float FOLLOW_ERR_MAX[NUM_AXES] = {15.0f, 10.0f, 15.0f};  // deg, mm, deg
constexpr float FOLLOW_ERR_TIME = 0.5f;                            // s
// Tiempo máximo de cada fase de home/cal por eje (Z es mucho más lento que los giros)
constexpr uint32_t PHASE_TIMEOUT_MS[NUM_AXES] = {HOMING_PHASE_TIMEOUT_MS, HOMING_PHASE_TIMEOUT_J2_MS, HOMING_PHASE_TIMEOUT_MS};
constexpr uint32_t SETTLE_HOLD_MS = 60;
constexpr uint32_t SETTLE_TIMEOUT_MS = 3000;
constexpr float MOVING_COUNTS_PER_S = 40.0f;  // para el bloqueo por velocidad hacia un final
}  // namespace

const char* axisModeName(AxisMode m) {
  switch (m) {
    case AxisMode::DISABLED: return "DISABLED";
    case AxisMode::IDLE: return "IDLE";
    case AxisMode::OPEN_LOOP: return "OPEN_LOOP";
    case AxisMode::POSITION: return "POSITION";
    case AxisMode::TRACK: return "TRACK";
    case AxisMode::JOG: return "JOG";
    case AxisMode::HOMING: return "HOMING";
    case AxisMode::CALIBRATE: return "CALIBRATE";
    case AxisMode::FAULT: return "FAULT";
  }
  return "?";
}

const char* axisFaultName(AxisFault f) {
  switch (f) {
    case AxisFault::NONE: return "none";
    case AxisFault::STALL: return "stall";
    case AxisFault::FOLLOW: return "follow";
    case AxisFault::TIMEOUT: return "timeout";
    case AxisFault::WRONG_DIR: return "wrong_dir";
    case AxisFault::NO_SWITCH: return "no_switch";
    case AxisFault::NO_ENCODER: return "no_encoder";
    case AxisFault::BAD_TRAVEL: return "bad_travel";
    case AxisFault::LIMIT: return "limit";
  }
  return "?";
}

Axis::Axis(AxisId id, hal::IMotor& motor, hal::IEncoder& enc, LimitSwitch& lmin, LimitSwitch& lmax,
           AxisParams& params, IEventSink* sink)
    : id_(id), motor_(motor), enc_(enc), lmin_(lmin), lmax_(lmax), p_(params), sink_(sink) {}

void Axis::begin() {
  motor_.begin();
  motor_.coast();
  enc_.begin();
  lmin_.begin();
  lmax_.begin();
  counts_ = prevCounts_ = enc_.count();
  zeroCount_ = counts_;
  pos_ = 0.0f;
  ref_ = 0.0f;
  mode_ = AxisMode::DISABLED;
  updatePidConfig();
}

void Axis::emit(EvCode c, float a, float b) {
  if (sink_) sink_->emit(static_cast<EvSrc>(static_cast<uint8_t>(id_) + 1), c, a, b);
}

float Axis::countsToUnits(int64_t c) const {
  const float cpu = p_.cpu > 0 ? p_.cpu : 1.0f;
  return static_cast<float>(p_.encDir) * static_cast<float>(c - zeroCount_) / cpu;
}

float Axis::softMinEff() const {
  float v = p_.softMin;
  if (v < floor_) v = floor_;
  return v;
}

float Axis::softMaxEff() const {
  float v = p_.softMax;
  if (v > ceil_) v = ceil_;
  return v;
}

bool Axis::takeLimitTrip() {
  const bool t = limitTrip_;
  limitTrip_ = false;
  return t;
}

bool Axis::takeSoftTrip() {
  const bool t = softTrip_;
  softTrip_ = false;
  return t;
}

bool Axis::busy() const {
  switch (mode_) {
    case AxisMode::HOMING:
    case AxisMode::CALIBRATE:
    case AxisMode::OPEN_LOOP:
      return true;
    case AxisMode::POSITION:
      return !moveDone_;
    case AxisMode::JOG:
      return jogTarget_ != 0.0f || refVel_ != 0.0f;
    default:
      return false;
  }
}

void Axis::updatePidConfig() {
  PidConfig c;
  c.kp = p_.kp;
  c.ki = p_.ki;
  c.kd = p_.kd;
  c.iMax = p_.iMax;
  c.outMax = clampf(p_.maxDuty, 0.0f, HARD_MAX_DUTY);
  c.deadband = p_.deadband;
  // Con kf, minDuty solo actúa con la referencia parada (vence el rozamiento al asentar). En marcha lo
  // sustituye kf: minDuty toma el signo de P+I+D, que con el error pequeño lo domina la derivada y frena.
  c.minDuty = (p_.kf > 0.0f && refMoving_) ? 0.0f : p_.minDuty;
  pid_.setConfig(c);
}

// ---------------------------------------------------------------------------
// Órdenes
// ---------------------------------------------------------------------------
bool Axis::enable() {
  if (mode_ == AxisMode::FAULT) return false;
  if (mode_ == AxisMode::DISABLED) {
    ref_ = pos_;
    refVel_ = 0.0f;
    pid_.reset(pos_);
    mode_ = AxisMode::IDLE;
  }
  return true;
}

void Axis::disable() {
  mode_ = AxisMode::DISABLED;
  duty_ = 0.0f;
  motor_.coast();
}

void Axis::clearFault() {
  if (mode_ == AxisMode::FAULT) {
    mode_ = AxisMode::DISABLED;
    fault_ = AxisFault::NONE;
    stallT_ = followT_ = 0.0f;
  }
}

void Axis::enterFault(AxisFault f) {
  fault_ = f;
  mode_ = AxisMode::FAULT;
  duty_ = 0.0f;
  if (p_.faultBrake) motor_.brake(); else motor_.coast();
}

void Axis::forceFault(AxisFault f) {
  enterFault(f);
  emit(EvCode::FAULT, static_cast<float>(f));
}

void Axis::hold() {
  if (mode_ == AxisMode::DISABLED || mode_ == AxisMode::FAULT) return;
  ref_ = pos_;
  refVel_ = 0.0f;
  jogTarget_ = 0.0f;
  pid_.reset(pos_);
  mode_ = AxisMode::IDLE;
  moveDone_ = true;
}

bool Axis::openLoop(float duty, uint32_t ms, uint32_t nowMs, bool disableAfter) {
  if (mode_ == AxisMode::DISABLED || mode_ == AxisMode::FAULT) return false;
  if (ms == 0) ms = OPEN_LOOP_DEFAULT_MS;
  if (ms > OPEN_LOOP_MAX_MS) ms = OPEN_LOOP_MAX_MS;
  olDuty_ = clampf(duty, -p_.maxDuty, p_.maxDuty);
  olUntil_ = nowMs + ms;
  olDisableAfter_ = disableAfter;
  mode_ = AxisMode::OPEN_LOOP;
  return true;
}

bool Axis::moveTo(float target, bool ramp) {
  if (mode_ == AxisMode::DISABLED || mode_ == AxisMode::FAULT) return false;
  if (homed_ && p_.softOn) target = clampf(target, softMinEff(), softMaxEff());
  if (mode_ != AxisMode::POSITION) {
    ref_ = (mode_ == AxisMode::IDLE || mode_ == AxisMode::TRACK) ? ref_ : pos_;
    refVel_ = 0.0f;
  }
  target_ = target;
  rampMove_ = ramp;
  if (!ramp) ref_ = target;
  moveDone_ = false;
  settleMs_ = 0;
  inTolMs_ = 0;
  mode_ = AxisMode::POSITION;
  return true;
}

void Axis::track(float ref, float vel) {
  if (mode_ == AxisMode::DISABLED || mode_ == AxisMode::FAULT) return;
  if (mode_ != AxisMode::TRACK) {
    pid_.reset(pos_);
    mode_ = AxisMode::TRACK;
  }
  ref_ = ref;
  trackVel_ = vel;
}

bool Axis::jog(float vel) {
  if (mode_ == AxisMode::DISABLED || mode_ == AxisMode::FAULT) return false;
  if (mode_ != AxisMode::JOG) {
    ref_ = pos_;
    refVel_ = 0.0f;
    pid_.reset(pos_);
    mode_ = AxisMode::JOG;
  }
  jogTarget_ = clampf(vel, -p_.vmax, p_.vmax);
  return true;
}

bool Axis::startHoming(uint32_t nowMs) {
  if (mode_ == AxisMode::DISABLED || mode_ == AxisMode::FAULT) return false;
  // Sin el final de home no hay nada que pare el eje: si su entrada está al aire (cable suelto), no se empieza
  LimitSwitch& homeSw = p_.homeDir < 0 ? lmin_ : lmax_;
  LimitSwitch& otherSw = p_.homeDir < 0 ? lmax_ : lmin_;
  if (homeSw.probe() == 0) {
    homingFail(AxisFault::NO_SWITCH, 0.0f);
    return false;
  }
  // Si se parte pisando el final contrario, no es un sentido equivocado: se tolera hasta que se suelte
  leavingOther_ = otherSw.pressed();
  hstep_ = HomeStep::FAST;
  phaseStart_ = nowMs;
  mode_ = AxisMode::HOMING;
  // Mientras dura el homing (y si falla) el eje no se considera referenciado
  wasHomed_ = homed_;
  homed_ = false;
  return true;
}

bool Axis::startCalibration(float travel, uint32_t nowMs) {
  if (mode_ == AxisMode::DISABLED || mode_ == AxisMode::FAULT) return false;
  if (!(travel > 0.0f)) return false;
  calTravel_ = travel;
  cstep_ = CalStep::MIN_FAST;
  homed_ = false;
  phaseStart_ = nowMs;
  mode_ = AxisMode::CALIBRATE;
  return true;
}

void Axis::zeroAt(float value) {
  const float cpu = p_.cpu > 0 ? p_.cpu : 1.0f;
  zeroCount_ = counts_ - static_cast<int64_t>(std::llround(static_cast<double>(p_.encDir) * value * cpu));
  pos_ = countsToUnits(counts_);
  ref_ = pos_;
  pid_.reset(pos_);
  homed_ = true;
}

// ---------------------------------------------------------------------------
// Homing y calibración
// ---------------------------------------------------------------------------
void Axis::homingFail(AxisFault f, float code) {
  fault_ = f;
  mode_ = AxisMode::IDLE;
  ref_ = pos_;
  pid_.reset(pos_);
  emit(EvCode::HOME_FAIL, static_cast<float>(f), code);
}

void Axis::calFail(AxisFault f, float code) {
  fault_ = f;
  mode_ = AxisMode::IDLE;
  ref_ = pos_;
  pid_.reset(pos_);
  emit(EvCode::CAL_FAIL, static_cast<float>(f), code);
}

void Axis::finishHoming(int64_t edgeCount) {
  const float cpu = p_.cpu > 0 ? p_.cpu : 1.0f;
  const int64_t newZero = edgeCount - static_cast<int64_t>(std::llround(static_cast<double>(p_.encDir) * p_.homeOff * cpu));
  // Desplazamiento del cero respecto al homing anterior (repetibilidad)
  const float shift = wasHomed_ ? static_cast<float>(p_.encDir) * static_cast<float>(newZero - zeroCount_) / cpu : 0.0f;
  zeroCount_ = newZero;
  pos_ = countsToUnits(counts_);
  homed_ = true;
  fault_ = AxisFault::NONE;
  ref_ = pos_;
  refVel_ = 0.0f;
  pid_.reset(pos_);
  mode_ = AxisMode::IDLE;
  hstep_ = HomeStep::DONE;
  emit(EvCode::HOME_DONE, p_.homeOff, shift);
  // El borde del final suele quedar fuera de los límites blandos: entrar en el rango
  if (p_.softOn && (pos_ < softMinEff() || pos_ > softMaxEff())) moveTo(pos_, true);
}

float Axis::tickHoming(uint32_t nowMs) {
  const float d = static_cast<float>(p_.homeDir < 0 ? -1 : 1);
  LimitSwitch& sw = d < 0 ? lmin_ : lmax_;
  LimitSwitch& other = d < 0 ? lmax_ : lmin_;
  const int64_t edge = d < 0 ? edgeMin_ : edgeMax_;

  if (nowMs - phaseStart_ > PHASE_TIMEOUT_MS[id_]) {
    homingFail(AxisFault::TIMEOUT, static_cast<float>(hstep_));
    return 0.0f;
  }
  // Si se pulsa el final contrario mientras se busca el de home, el sentido está mal
  if (!other.pressed()) leavingOther_ = false;
  if (other.pressed() && !leavingOther_ && (hstep_ == HomeStep::FAST || hstep_ == HomeStep::SLOW)) {
    homingFail(AxisFault::WRONG_DIR, static_cast<float>(hstep_));
    return 0.0f;
  }
  switch (hstep_) {
    case HomeStep::FAST:
      if (sw.pressed()) {
        hstep_ = HomeStep::RELEASE;
        phaseStart_ = nowMs;
        return 0.0f;
      }
      return d * p_.homeDuty;
    case HomeStep::RELEASE:
      if (!sw.pressed()) {
        if (p_.homeTwice) {
          hstep_ = HomeStep::SLOW;
          phaseStart_ = nowMs;
          return 0.0f;
        }
        finishHoming(edge);
        return 0.0f;
      }
      return -d * p_.homeSlow;
    case HomeStep::SLOW:
      if (sw.pressed()) {
        hstep_ = HomeStep::RELEASE2;
        phaseStart_ = nowMs;
        return 0.0f;
      }
      return d * p_.homeSlow;
    case HomeStep::RELEASE2:
      if (!sw.pressed()) {
        finishHoming(edge);
        return 0.0f;
      }
      return -d * p_.homeSlow;
    case HomeStep::DONE:
      break;
  }
  return 0.0f;
}

void Axis::finishCalibration() {
  const int64_t dc = cMax_ - cMin_;
  if (dc > -10 && dc < 10) {
    calFail(AxisFault::NO_ENCODER, static_cast<float>(dc));
    return;
  }
  p_.encDir = dc > 0 ? 1 : -1;
  p_.cpu = static_cast<float>(dc > 0 ? dc : -dc) / calTravel_;
  p_.travel = calTravel_;
  p_.calibrated = 1;
  const float posAtMin = p_.homeDir < 0 ? p_.homeOff : p_.homeOff - calTravel_;
  zeroCount_ = cMin_ - static_cast<int64_t>(std::llround(static_cast<double>(p_.encDir) * posAtMin * p_.cpu));
  pos_ = countsToUnits(counts_);
  p_.softMin = posAtMin + p_.softMargin;
  p_.softMax = posAtMin + calTravel_ - p_.softMargin;
  if (p_.softMin < floor_) p_.softMin = floor_;
  if (p_.softMax > ceil_) p_.softMax = ceil_;
  homed_ = true;
  fault_ = AxisFault::NONE;
  ref_ = pos_;
  pid_.reset(pos_);
  mode_ = AxisMode::IDLE;
  emit(EvCode::CAL_DONE, p_.cpu, static_cast<float>(p_.encDir));
  if (p_.softOn && (pos_ < softMinEff() || pos_ > softMaxEff())) moveTo(pos_, true);
}

float Axis::tickCalibration(uint32_t nowMs) {
  if (nowMs - phaseStart_ > PHASE_TIMEOUT_MS[id_]) {
    calFail(AxisFault::TIMEOUT, static_cast<float>(cstep_));
    return 0.0f;
  }
  switch (cstep_) {
    case CalStep::MIN_FAST:
      if (lmax_.pressed()) { calFail(AxisFault::WRONG_DIR, 0.0f); return 0.0f; }
      if (lmin_.pressed()) { cstep_ = CalStep::MIN_RELEASE; phaseStart_ = nowMs; return 0.0f; }
      return -p_.homeDuty;
    case CalStep::MIN_RELEASE:
      if (!lmin_.pressed()) { cMin_ = edgeMin_; cstep_ = CalStep::MAX_FAST; phaseStart_ = nowMs; return 0.0f; }
      return p_.homeSlow;
    case CalStep::MAX_FAST:
      if (lmin_.pressed()) { calFail(AxisFault::WRONG_DIR, 2.0f); return 0.0f; }
      if (lmax_.pressed()) { cstep_ = CalStep::MAX_RELEASE; phaseStart_ = nowMs; return 0.0f; }
      return p_.homeDuty;
    case CalStep::MAX_RELEASE:
      if (!lmax_.pressed()) { cMax_ = edgeMax_; finishCalibration(); return 0.0f; }
      return -p_.homeSlow;
  }
  return 0.0f;
}

// ---------------------------------------------------------------------------
// Lazo
// ---------------------------------------------------------------------------
float Axis::motionFf(float v, float dt) {
  float acc = dt > 0.0f ? (v - ffPrevVel_) / dt : 0.0f;
  ffPrevVel_ = v;
  acc = clampf(acc, -2.0f * p_.amax, 2.0f * p_.amax);
  const float vEdge = 0.03f * p_.vmax + 1e-6f;  // signo suavizado cerca de v = 0
  const float sg = clampf(v / vEdge, -1.0f, 1.0f);
  refMoving_ = absf(v) > 0.5f * vEdge;
  return p_.kv * v + p_.kf * sg + p_.ka * acc;
}

float Axis::closedLoop(float dt, float ffExtra) {
  float r = ref_;
  if (homed_ && p_.softOn) r = clampf(r, softMinEff(), softMaxEff());
  return pid_.update(r, pos_, dt, p_.ff + ffExtra);
}

void Axis::tick(float dt, uint32_t nowMs) {
  nowMs_ = nowMs;
  updatePidConfig();

  // 1) Entradas
  counts_ = enc_.count();
  lmin_.update();
  lmax_.update();
  if (lmin_.firstEdgeNow()) edgeMin_ = counts_;
  if (lmax_.firstEdgeNow()) edgeMax_ = counts_;
  const float newPos = countsToUnits(counts_);
  const float alpha = dt / (VEL_FILTER_TAU + dt);
  if (dt > 0) {
    vel_ += alpha * ((newPos - pos_) / dt - vel_);
    velCounts_ += alpha * (static_cast<float>(counts_ - prevCounts_) / dt - velCounts_);
  }
  pos_ = newPos;
  prevCounts_ = counts_;

  // 2) Modo
  float duty = 0.0f;
  bool powered = true;
  switch (mode_) {
    case AxisMode::DISABLED:
    case AxisMode::FAULT:
      powered = false;
      break;

    case AxisMode::IDLE:
      ffPrevVel_ = 0.0f;
      refMoving_ = false;
      duty = closedLoop(dt, 0.0f);
      break;

    case AxisMode::OPEN_LOOP:
      if (static_cast<int32_t>(nowMs - olUntil_) >= 0) {
        emit(EvCode::OPEN_LOOP_DONE, pos_);
        if (olDisableAfter_) {
          disable();
          return;
        }
        hold();
        duty = closedLoop(dt, 0.0f);
      } else {
        duty = olDuty_;
      }
      break;

    case AxisMode::POSITION: {
      if (rampMove_) {
        // Rampa de mínimo tiempo: v_cmd = min(vmax, sqrt(2·amax·|e|)), aceleración limitada
        const float e = target_ - ref_;
        const float vcmd = sgnf(e) * std::fmin(p_.vmax, std::sqrt(2.0f * p_.amax * absf(e)));
        const float dv = clampf(vcmd - refVel_, -p_.amax * dt, p_.amax * dt);
        refVel_ += dv;
        float nref = ref_ + refVel_ * dt;
        if ((e > 0 && nref >= target_) || (e < 0 && nref <= target_) || e == 0.0f) {
          nref = target_;
          refVel_ = 0.0f;
        }
        ref_ = nref;
      }
      duty = closedLoop(dt, motionFf(refVel_, dt));
      if (!moveDone_ && ref_ == target_) {
        // Asentamiento: dentro de tolerancia SETTLE_HOLD_MS seguidos, o se da por
        // terminado tras SETTLE_TIMEOUT_MS (el evento lleva el error final).
        const float tol = std::fmax(2.0f * p_.deadband, 0.3f);
        if (settleMs_ == 0) settleMs_ = nowMs | 1u;
        if (absf(pos_ - target_) < tol) {
          if (inTolMs_ == 0) inTolMs_ = nowMs | 1u;
        } else {
          inTolMs_ = 0;
        }
        if ((inTolMs_ != 0 && nowMs - inTolMs_ >= SETTLE_HOLD_MS) || nowMs - settleMs_ > SETTLE_TIMEOUT_MS) {
          moveDone_ = true;
          emit(EvCode::MOVE_DONE, pos_, pos_ - target_);
        }
      }
      break;
    }

    case AxisMode::TRACK:
      duty = closedLoop(dt, motionFf(trackVel_, dt));
      break;

    case AxisMode::JOG: {
      const float dv = clampf(jogTarget_ - refVel_, -p_.amax * dt, p_.amax * dt);
      refVel_ += dv;
      ref_ += refVel_ * dt;
      if (homed_ && p_.softOn) {
        if (ref_ < softMinEff()) { ref_ = softMinEff(); refVel_ = 0.0f; jogTarget_ = 0.0f; }
        if (ref_ > softMaxEff()) { ref_ = softMaxEff(); refVel_ = 0.0f; jogTarget_ = 0.0f; }
      }
      duty = closedLoop(dt, motionFf(refVel_, dt));
      break;
    }

    case AxisMode::HOMING:
      duty = tickHoming(nowMs);
      break;

    case AxisMode::CALIBRATE:
      duty = tickCalibration(nowMs);
      break;
  }

  if (!powered) {
    duty_ = 0.0f;
    if (mode_ == AxisMode::FAULT && p_.faultBrake) motor_.brake(); else motor_.coast();
    stallT_ = followT_ = 0.0f;
    return;
  }

  // 3) Protecciones
  const bool searching = mode_ == AxisMode::HOMING || mode_ == AxisMode::CALIBRATE;
  // Buscando un final: en cuanto su nivel crudo indica "pulsado" se deja de empujar hacia él
  // (freno), sin esperar al antirrebote: evita sobrepasarlo y llegar al tope mecánico.
  if (searching) {
    const bool rawMin = lmin_.activeLow() ? !lmin_.rawLevel() : lmin_.rawLevel();
    const bool rawMax = lmax_.activeLow() ? !lmax_.rawLevel() : lmax_.rawLevel();
    if (rawMin && !lmin_.pressed() && duty < 0.0f) duty = 0.0f;
    if (rawMax && !lmax_.pressed() && duty > 0.0f) duty = 0.0f;
  }
  const bool towardMin = duty < 0.0f || velCounts_ * p_.encDir < -MOVING_COUNTS_PER_S * 4;
  const bool towardMax = duty > 0.0f || velCounts_ * p_.encDir > MOVING_COUNTS_PER_S * 4;
  if (lmin_.pressed() && duty < 0.0f) duty = 0.0f;
  if (lmax_.pressed() && duty > 0.0f) duty = 0.0f;
  if (!searching) {
    const bool tripMin = lmin_.changed() && lmin_.pressed() && towardMin;
    const bool tripMax = lmax_.changed() && lmax_.pressed() && towardMax;
    if (tripMin || tripMax) {
      emit(tripMin ? EvCode::LIMIT_MIN : EvCode::LIMIT_MAX, pos_);
      limitTrip_ = true;
      hold();
      duty = 0.0f;
    }
    // Límites blandos: no se empuja hacia fuera; aviso una vez (solo en los modos en los que
    // salirse indica un problema; POSITION/IDLE ya recortan la referencia al rango)
    const bool softWatch = mode_ == AxisMode::TRACK || mode_ == AxisMode::JOG || mode_ == AxisMode::OPEN_LOOP;
    if (homed_ && p_.softOn && softWatch) {
      const float tol = 1.0f;
      if (pos_ < softMinEff() - tol) {
        if (duty < 0.0f) duty = 0.0f;
        if (!softEvMin_) { emit(EvCode::SOFT_MIN, pos_); softEvMin_ = true; softTrip_ = true; }
      } else {
        softEvMin_ = false;
      }
      if (pos_ > softMaxEff() + tol) {
        if (duty > 0.0f) duty = 0.0f;
        if (!softEvMax_) { emit(EvCode::SOFT_MAX, pos_); softEvMax_ = true; softTrip_ = true; }
      } else {
        softEvMax_ = false;
      }
    }
    // Error de seguimiento (golpe, atasco, transmisión patinando)
    const bool following = mode_ == AxisMode::TRACK || (mode_ == AxisMode::POSITION && rampMove_) || mode_ == AxisMode::JOG;
    if (following && absf(ref_ - pos_) > FOLLOW_ERR_MAX[id_]) {
      followT_ += dt;
      if (followT_ > FOLLOW_ERR_TIME) {
        emit(EvCode::FOLLOW_ERR, ref_ - pos_);
        enterFault(AxisFault::FOLLOW);
        emit(EvCode::FAULT, static_cast<float>(AxisFault::FOLLOW));
        return;
      }
    } else {
      followT_ = 0.0f;
    }
  }

  // Calado: PWM alto y el encoder no se mueve. Buscando un final (homing/cal) se vigila también con el PWM de
  // búsqueda, que puede ser menor que stallDuty: si el eje no arranca o el final no conmuta, no se queda
  // empujando hasta el tiempo límite de la fase (PROPUESTAS_FIRMWARE.md P2).
  const float stallThr = searching && 0.9f * p_.homeSlow < p_.stallDuty ? 0.9f * p_.homeSlow : p_.stallDuty;
  if (absf(duty) >= stallThr && absf(velCounts_) < STALL_COUNTS_PER_S) {
    stallT_ += dt;
    if (stallT_ * 1000.0f > static_cast<float>(p_.stallMs)) {
      emit(EvCode::STALL, pos_, duty);
      enterFault(AxisFault::STALL);
      emit(EvCode::FAULT, static_cast<float>(AxisFault::STALL));
      return;
    }
  } else {
    stallT_ = 0.0f;
  }

  duty = clampf(duty, -p_.maxDuty, p_.maxDuty);
  duty_ = duty;
  motor_.setDuty(static_cast<float>(p_.motDir) * duty);
}
