#include "Robot.h"

#include <cmath>
#include <cstdio>
#include <cstring>

#include "geometry.h"

namespace {
constexpr uint32_t SETTLE_TIMEOUT_MS = 1500;
constexpr float SETTLE_TOL[NUM_AXES] = {0.5f, 0.3f, 0.5f};
constexpr float JOG_UNHOMED_MAX = 0.25f;  // jog sin homing: como mucho el 25 % de vmax
constexpr int PATH_CHECK_SAMPLES = 24;    // movej: comprobación de la zona prohibida a lo largo del camino
}  // namespace

const char* robotStateName(RobotState s) {
  switch (s) {
    case RobotState::BOOT: return "BOOT";
    case RobotState::DISABLED: return "DISABLED";
    case RobotState::ENABLED: return "ENABLED";
    case RobotState::HOMING: return "HOMING";
    case RobotState::READY: return "READY";
    case RobotState::MANUAL: return "MANUAL";
    case RobotState::MOVING: return "MOVING";
    case RobotState::AUTO: return "AUTO";
    case RobotState::PAUSED: return "PAUSED";
    case RobotState::FAULT: return "FAULT";
    case RobotState::ESTOP: return "ESTOP";
  }
  return "?";
}

const char* channelName(uint8_t ch) {
  switch (ch) {
    case CH_NONE: return "none";
    case CH_USB: return "usb";
    case CH_BT: return "bt";
    case CH_TCP: return "tcp";
    case CH_PROG: return "prog";
    default: return "?";
  }
}

Robot::Robot(RobotHw hw, Axis* axes[NUM_AXES], Gripper& gripper, StoredConfig& cfg)
    : hw_(hw), gripper_(gripper), cfg_(cfg), runner_(*this) {
  for (int i = 0; i < NUM_AXES; ++i) {
    axes_[i] = axes[i];
    axes_[i]->setSink(&ctrlSink_);
  }
}

// ---------------------------------------------------------------------------
// Eventos
// ---------------------------------------------------------------------------
void Robot::CtrlSink::emit(EvSrc src, EvCode code, float a, float b) { r_.emitCtrl(src, code, a, b); }

void Robot::emitCtrl(EvSrc src, EvCode code, float a, float b) {
  ctrlRing_.push(Event{hw_.clock.millis(), src, code, a, b});
}

void Robot::emit(EvSrc src, EvCode code, float a, float b) {
  mainRing_.push(Event{hw_.clock.millis(), src, code, a, b});
}

bool Robot::popEvent(Event* e) {
  if (ctrlRing_.pop(e) || mainRing_.pop(e)) {
    appendLog(*e);
    return true;
  }
  return false;
}

void Robot::appendLog(const Event& e) {
  log_[logHead_] = e;
  logHead_ = (logHead_ + 1) % LOG_SIZE;
  if (logN_ < LOG_SIZE) ++logN_;
}

const Event& Robot::logAt(int i) const {
  const int start = (logHead_ - logN_ + LOG_SIZE) % LOG_SIZE;
  return log_[(start + i) % LOG_SIZE];
}

// ---------------------------------------------------------------------------
// Arranque y parámetros
// ---------------------------------------------------------------------------
void Robot::begin() {
  bootMs_ = hw_.clock.millis();
  loadConfig(hw_.store, cfg_);
  for (int i = 0; i < NUM_AXES; ++i) axes_[i]->begin();
  applyGeometry();
  gripper_.begin();
  hw_.fs.begin();
  pointsLoad();
  double q[3];
  currentJoints(q);
  planner_.reset(q);
  state_ = RobotState::DISABLED;
  emit(EvSrc::ROBOT, EvCode::STATE, static_cast<float>(state_));
}

void Robot::applyGeometry() {
  // Límites que ni cal ni set pueden superar (procedencia en geometry.h)
  axes_[J1]->setHardSoftBounds(-1e9f, 1e9f);
  axes_[J2]->setHardSoftBounds(static_cast<float>(GEOM_D2_MIN_SAFE), static_cast<float>(GEOM_Z_TRAVEL));
  if (GEOM_THETA3_MIN > -360.0) {
    axes_[J3]->setHardSoftBounds(static_cast<float>(GEOM_THETA3_MIN), static_cast<float>(GEOM_THETA3_MAX));
  }
}

Err Robot::saveParams() { return saveConfig(hw_.store, cfg_) ? Err::OK : Err::FS_ERROR; }

Err Robot::loadParams() {
  if (busy()) return Err::BUSY;
  const bool ok = loadConfig(hw_.store, cfg_);
  applyGeometry();
  return ok ? Err::OK : Err::NOT_FOUND;
}

void Robot::defaults() {
  defaultConfig(cfg_);
  applyGeometry();
}

// ---------------------------------------------------------------------------
// Tarea de control
// ---------------------------------------------------------------------------
void Robot::controlTick(float dt) {
  hal::LockGuard g(hw_.lock);
  const uint32_t now = hw_.clock.millis();
  ++ticks_;

  if (plannerDriving_) {
    double qr[3], qd[3];
    const bool active = planner_.step(dt, qr, qd);
    for (int i = 0; i < NUM_AXES; ++i) axes_[i]->track(static_cast<float>(qr[i]), static_cast<float>(qd[i]));
    if (planner_.lastFault() != traj::Result::OK) {
      emitCtrl(EvSrc::ROBOT, EvCode::MOTION_FAULT, static_cast<float>(planner_.lastFault()));
      planner_.clearFault();
    }
    if (!active) {
      plannerDriving_ = false;   // los ejes quedan en TRACK sobre la referencia final
      // Asentamiento solo tras movimientos planificados (no tras un jog)
      settling_ = lastMovePlanned_;
      settleStartMs_ = now;
    }
  }

  for (int i = 0; i < NUM_AXES; ++i) axes_[i]->tick(dt, now);

  // Final de carrera o límite blando durante un movimiento: parar todo el movimiento
  bool trip = false;
  for (int i = 0; i < NUM_AXES; ++i) {
    if (axes_[i]->takeLimitTrip()) trip = true;
    if (axes_[i]->takeSoftTrip() && planner_.active()) trip = true;
  }
  if (trip && (planner_.active() || plannerDriving_)) {
    double q[3];
    for (int i = 0; i < NUM_AXES; ++i) q[i] = axes_[i]->pos();
    planner_.abort(q);
    plannerDriving_ = false;
    for (int i = 0; i < NUM_AXES; ++i) axes_[i]->hold();
    emitCtrl(EvSrc::ROBOT, EvCode::MOTION_FAULT, static_cast<float>(traj::Result::OUT_OF_RANGE));
  }

  // Fallo de un eje: todo el robot a FAULT (motores libres)
  bool anyFault = false;
  for (int i = 0; i < NUM_AXES; ++i) anyFault = anyFault || axes_[i]->mode() == AxisMode::FAULT;
  if (anyFault && !faulted_) {
    faulted_ = true;
    plannerDriving_ = false;
    settling_ = false;
    double q[3];
    for (int i = 0; i < NUM_AXES; ++i) q[i] = axes_[i]->pos();
    planner_.abort(q);
    for (int i = 0; i < NUM_AXES; ++i) {
      if (axes_[i]->mode() != AxisMode::FAULT) axes_[i]->forceFault(AxisFault::NONE);
    }
    emitCtrl(EvSrc::ROBOT, EvCode::FAULT);
  }
}

// ---------------------------------------------------------------------------
// Hilo principal
// ---------------------------------------------------------------------------
bool Robot::allHomed() const {
  for (int i = 0; i < NUM_AXES; ++i) {
    if (!axes_[i]->homed()) return false;
  }
  return true;
}

bool Robot::busy() const {
  if (planner_.active() || plannerDriving_ || settling_ || homeStep_ != 0) return true;
  for (int i = 0; i < NUM_AXES; ++i) {
    if (axes_[i]->busy()) return true;
  }
  return false;
}

bool Robot::acquire(uint8_t ch) {
  if (ch == CH_PROG) return true;
  const uint32_t now = hw_.clock.millis();
  if (owner_ == CH_NONE) {
    owner_ = ch;
    ownerLastMs_ = now;
    emit(EvSrc::CTRL, EvCode::CTRL_TAKEN, static_cast<float>(ch));
    return true;
  }
  if (owner_ == ch) {
    ownerLastMs_ = now;
    return true;
  }
  return false;
}

void Robot::release(uint8_t ch) {
  if (owner_ == ch && owner_ != CH_NONE) {
    owner_ = CH_NONE;
    emit(EvSrc::CTRL, EvCode::CTRL_RELEASED, static_cast<float>(ch));
  }
}

void Robot::channelLost(uint8_t ch) {
  if (owner_ != ch) return;
  if (busy() || runner_.running() || planner_.active()) {
    stop();
    emit(EvSrc::ROBOT, EvCode::BT_LOST, static_cast<float>(ch));
  }
  release(ch);
}

void Robot::service() {
  {
    hal::LockGuard g(hw_.lock);
    const uint32_t now = hw_.clock.millis();

    // Hombre muerto del jog
    if (jogActive_ && now - lastJogMs_ > DEADMAN_MS) {
      planner_.stop();
      jogActive_ = false;
      emit(EvSrc::ROBOT, EvCode::JOG_TIMEOUT);
    }
    if (jogActive_ && !planner_.active()) jogActive_ = false;

    // Liberar el control tras 5 s sin órdenes (si no hay nada en marcha)
    if (owner_ != CH_NONE && !busy() && !runner_.running() && now - ownerLastMs_ > CONTROLLER_IDLE_MS) {
      release(owner_);
    }

    // Asentamiento tras un movimiento planificado
    if (settling_) {
      bool ok = true;
      for (int i = 0; i < NUM_AXES; ++i) {
        if (std::fabs(axes_[i]->ref() - axes_[i]->pos()) > SETTLE_TOL[i]) ok = false;
      }
      if (ok || now - settleStartMs_ > SETTLE_TIMEOUT_MS) {
        settling_ = false;
        emit(EvSrc::ROBOT, EvCode::MOVE_DONE, ok ? 0.0f : 1.0f);
      }
    }

    // Un fallo detiene secuencias y programas
    if (faulted_ || estop_) {
      if (homeStep_ != 0) {
        homeStep_ = 0;
        emit(EvSrc::ROBOT, EvCode::HOMEALL_FAIL, -1.0f);
      }
      if (runner_.running()) {
        runner_.stop();
        emit(EvSrc::PROG, EvCode::PROG_ERROR, 0.0f, static_cast<float>(estop_ ? Err::ESTOP : Err::FAULT));
      }
      jogActive_ = false;
      settling_ = false;
    }

    serviceHomeAll();
    updateState();
  }

  // Programas (fuera del cerrojo: execProgramLine lo toma por su cuenta)
  if (runner_.state() == ProgramRunner::State::RUNNING) {
    const ProgramRunner::StepResult r = runner_.step();
    if (r == ProgramRunner::StepResult::FINISHED) {
      emit(EvSrc::PROG, EvCode::PROG_DONE, static_cast<float>(runner_.executed()));
    } else if (r == ProgramRunner::StepResult::FAILED) {
      emit(EvSrc::PROG, EvCode::PROG_ERROR, static_cast<float>(runner_.line()), static_cast<float>(runner_.lastErr()));
      hal::LockGuard g(hw_.lock);
      planner_.stop();
    } else if (r == ProgramRunner::StepResult::EXECUTED) {
      emit(EvSrc::PROG, EvCode::PROG_LINE, static_cast<float>(runner_.line()));
    }
  }
}

void Robot::updateState() {
  RobotState s;
  bool anyEnabled = false;
  for (int i = 0; i < NUM_AXES; ++i) anyEnabled = anyEnabled || axes_[i]->enabled();
  bool homing = homeStep_ != 0;
  for (int i = 0; i < NUM_AXES; ++i) {
    const AxisMode m = axes_[i]->mode();
    if (m == AxisMode::HOMING || m == AxisMode::CALIBRATE) homing = true;
  }
  if (estop_) s = RobotState::ESTOP;
  else if (faulted_) s = RobotState::FAULT;
  else if (!anyEnabled) s = RobotState::DISABLED;
  else if (homing) s = RobotState::HOMING;
  else if (runner_.state() == ProgramRunner::State::PAUSED) s = RobotState::PAUSED;
  else if (runner_.state() == ProgramRunner::State::RUNNING) s = RobotState::AUTO;
  else if (jogActive_ || planner_.mode() == traj::Mode::JOG_JOINT || planner_.mode() == traj::Mode::JOG_CART) s = RobotState::MANUAL;
  else if (busy()) s = RobotState::MOVING;
  else if (allHomed()) s = RobotState::READY;
  else s = RobotState::ENABLED;
  if (s != state_) {
    state_ = s;
    emit(EvSrc::ROBOT, EvCode::STATE, static_cast<float>(s));
  }
}

// ---------------------------------------------------------------------------
// Estado
// ---------------------------------------------------------------------------
Err Robot::enableAll() {
  if (estop_) return Err::ESTOP;
  if (faulted_) return Err::FAULT;
  for (int i = 0; i < NUM_AXES; ++i) axes_[i]->enable();
  enabled_ = true;
  double q[3];
  currentJoints(q);
  planner_.reset(q);
  return Err::OK;
}

Err Robot::enableAxis(int i) {
  if (estop_) return Err::ESTOP;
  if (faulted_) return Err::FAULT;
  if (!axes_[i]->enable()) return Err::FAULT;
  return Err::OK;
}

void Robot::disableAll() {
  double q[3];
  for (int i = 0; i < NUM_AXES; ++i) q[i] = axes_[i]->pos();
  planner_.reset(q);
  plannerDriving_ = false;
  settling_ = false;
  jogActive_ = false;
  homeStep_ = 0;
  runner_.stop();
  for (int i = 0; i < NUM_AXES; ++i) axes_[i]->disable();
  enabled_ = false;
}

void Robot::disableAxis(int i) {
  if (plannerDriving_) {
    double q[3];
    for (int k = 0; k < NUM_AXES; ++k) q[k] = axes_[k]->pos();
    planner_.abort(q);
    plannerDriving_ = false;
    for (int k = 0; k < NUM_AXES; ++k) axes_[k]->hold();
  }
  axes_[i]->disable();
}

void Robot::stop() {
  if (homeStep_ != 0) {
    homeStep_ = 0;
    emit(EvSrc::ROBOT, EvCode::HOMEALL_FAIL, 0.0f);
  }
  if (runner_.running()) runner_.stop();
  jogActive_ = false;
  if (planner_.active()) {
    planner_.stop();  // deceleración controlada; los ejes siguen en TRACK
  }
  for (int i = 0; i < NUM_AXES; ++i) {
    const AxisMode m = axes_[i]->mode();
    if (m == AxisMode::HOMING || m == AxisMode::CALIBRATE || m == AxisMode::OPEN_LOOP ||
        m == AxisMode::POSITION || m == AxisMode::JOG) {
      axes_[i]->hold();
    }
  }
}

void Robot::estop() {
  estop_ = true;
  homeStep_ = 0;
  runner_.stop();
  jogActive_ = false;
  settling_ = false;
  plannerDriving_ = false;
  double q[3];
  for (int i = 0; i < NUM_AXES; ++i) q[i] = axes_[i]->pos();
  planner_.reset(q);
  for (int i = 0; i < NUM_AXES; ++i) axes_[i]->disable();
  enabled_ = false;
  emit(EvSrc::ROBOT, EvCode::ESTOP);
}

Err Robot::clear() {
  estop_ = false;
  faulted_ = false;
  for (int i = 0; i < NUM_AXES; ++i) {
    axes_[i]->clearFault();
    axes_[i]->disable();
  }
  enabled_ = false;
  updateState();
  return Err::OK;
}

// ---------------------------------------------------------------------------
// Comprobaciones comunes
// ---------------------------------------------------------------------------
Err Robot::checkMotionAllowed(bool needHome) const {
  if (estop_) return Err::ESTOP;
  if (faulted_) return Err::FAULT;
  for (int i = 0; i < NUM_AXES; ++i) {
    if (!axes_[i]->enabled()) return Err::DISABLED;
  }
  if (homeStep_ != 0) return Err::BUSY;
  for (int i = 0; i < NUM_AXES; ++i) {
    const AxisMode m = axes_[i]->mode();
    if (m == AxisMode::HOMING || m == AxisMode::CALIBRATE) return Err::BUSY;
  }
  if (needHome && !allHomed() && !allowNoHome_) return Err::NOT_HOMED;
  return Err::OK;
}

Err Robot::fromResult(traj::Result r) const {
  switch (r) {
    case traj::Result::OK: return Err::OK;
    case traj::Result::BAD_ARG: return Err::BAD_ARG;
    case traj::Result::UNREACHABLE: return Err::UNREACHABLE;
    case traj::Result::SINGULAR: return Err::SINGULAR;
    case traj::Result::OUT_OF_RANGE: return Err::OUT_OF_RANGE;
    case traj::Result::KEEP_OUT: return Err::KEEP_OUT;
    case traj::Result::ZERO_LENGTH: return Err::OK;
  }
  return Err::BAD_ARG;
}

traj::JointLimits Robot::planLimits() const {
  traj::JointLimits l;
  const double k = cfg_.geom.speedPct / 100.0;
  for (int i = 0; i < NUM_AXES; ++i) {
    l.vmax[i] = cfg_.axis[i].vmax * k;
    l.amax[i] = cfg_.axis[i].amax * k;
  }
  return l;
}

kin::Geometry Robot::geometry() const {
  kin::Geometry g;
  g.L1 = cfg_.geom.L1;
  g.L3 = cfg_.geom.L3;
  g.z0 = cfg_.geom.z0;
  g.keepXmin = cfg_.geom.keepXmin;
  g.keepXmax = cfg_.geom.keepXmax;
  g.keepYmin = cfg_.geom.keepYmin;
  g.keepYmax = cfg_.geom.keepYmax;
  g.keepZ = cfg_.geom.keepZ;
  g.singularDeg = cfg_.geom.singularDeg;
  return g;
}

kin::Limits Robot::jointLimits() const {
  kin::Limits l;
  for (int i = 0; i < NUM_AXES; ++i) {
    const Axis& a = *axes_[i];
    if (a.homed() && a.params().softOn) {
      l.min[i] = a.softMinEff();
      l.max[i] = a.softMaxEff();
    } else {
      l.min[i] = -1e6;
      l.max[i] = 1e6;
    }
  }
  return l;
}

void Robot::currentJoints(double q[3]) const {
  for (int i = 0; i < NUM_AXES; ++i) {
    const AxisMode m = axes_[i]->mode();
    q[i] = (m == AxisMode::IDLE || m == AxisMode::TRACK) ? axes_[i]->ref() : axes_[i]->pos();
  }
}

kin::Pose Robot::currentPose() const {
  kin::Joints j{axes_[0]->pos(), axes_[1]->pos(), axes_[2]->pos()};
  return kin::fk(geometry(), j);
}

Err Robot::ikSolve(double x, double y, double z, kin::Elbow e, kin::Joints* out) const {
  double q[3];
  currentJoints(q);
  const kin::Joints cur{q[0], q[1], q[2]};
  return fromResult(traj::fromKin(kin::ik(geometry(), jointLimits(), x, y, z, e, cur, out)));
}

// ---------------------------------------------------------------------------
// Bajo nivel
// ---------------------------------------------------------------------------
Err Robot::pwm(int axis, float duty, uint32_t ms) {
  if (estop_) return Err::ESTOP;
  if (faulted_) return Err::FAULT;
  if (planner_.active() || plannerDriving_ || homeStep_) return Err::BUSY;
  if (!axes_[axis]->enabled()) return Err::DISABLED;
  if (duty < 0 && axes_[axis]->limMin()) return Err::LIMIT;
  if (duty > 0 && axes_[axis]->limMax()) return Err::LIMIT;
  return axes_[axis]->openLoop(duty, ms, hw_.clock.millis()) ? Err::OK : Err::DISABLED;
}

Err Robot::zero(int axis, float value) {
  if (busy()) return Err::BUSY;
  axes_[axis]->zeroAt(value);
  double q[3];
  currentJoints(q);
  planner_.reset(q);
  return Err::OK;
}

Err Robot::home(int axis) {
  if (estop_) return Err::ESTOP;
  if (faulted_) return Err::FAULT;
  if (busy()) return Err::BUSY;
  if (axis == 3) {
    for (int i = 0; i < NUM_AXES; ++i) {
      if (!axes_[i]->enabled()) return Err::DISABLED;
    }
    plannerDriving_ = false;
    homeStep_ = 1;
    homeStepMs_ = hw_.clock.millis();
    emit(EvSrc::ROBOT, EvCode::HOMEALL_STEP, 1.0f);
    return Err::OK;
  }
  if (!axes_[axis]->enabled()) return Err::DISABLED;
  plannerDriving_ = false;
  return axes_[axis]->startHoming(hw_.clock.millis()) ? Err::OK : Err::DISABLED;
}

void Robot::serviceHomeAll() {
  if (homeStep_ == 0) return;
  const uint32_t now = hw_.clock.millis();
  auto next = [&](int step) {
    homeStep_ = step;
    homeStepMs_ = now;
    emit(EvSrc::ROBOT, EvCode::HOMEALL_STEP, static_cast<float>(step));
  };
  auto fail = [&](float why) {
    homeStep_ = 0;
    for (int i = 0; i < NUM_AXES; ++i) axes_[i]->hold();
    emit(EvSrc::ROBOT, EvCode::HOMEALL_FAIL, why);
  };
  Axis& a1 = *axes_[J1];
  Axis& a2 = *axes_[J2];
  Axis& a3 = *axes_[J3];
  switch (homeStep_) {
    case 1:  // subir Z en relativo si J2 está calibrado (sin homing aún)
      if (cfg_.axis[J2].calibrated && cfg_.geom.zLift > 0 && !a2.limMax()) {
        a2.moveTo(a2.pos() + cfg_.geom.zLift, true);
        next(2);
      } else {
        next(3);
      }
      break;
    case 2:
      if (!a2.busy()) next(3);
      break;
    case 3:
      if (!a1.startHoming(now)) { fail(3); break; }
      next(4);
      break;
    case 4:
      if (a1.mode() != AxisMode::HOMING) {
        if (!a1.homed()) { fail(4); break; }
        if (!a3.startHoming(now)) { fail(4); break; }
        next(5);
      }
      break;
    case 5:
      if (a3.mode() != AxisMode::HOMING) {
        if (!a3.homed()) { fail(5); break; }
        // J1 y J3 a una postura segura antes de bajar Z: fuera de la zona de choque de
        // los motores (D07) y con el TCP fuera de la huella de la base (D08)
        a1.moveTo(cfg_.geom.homeSafeQ1, true);
        a3.moveTo(cfg_.geom.homeSafeQ3, true);
        next(6);
      }
      break;
    case 6:
      if (!a1.busy() && !a3.busy()) {
        if (!a2.startHoming(now)) { fail(6); break; }
        next(7);
      }
      break;
    case 7:
      if (a2.mode() != AxisMode::HOMING) {
        if (!a2.homed()) { fail(7); break; }
        {
          // Z termina en su postura de reposo (centro del recorrido), dentro de los límites blandos
          float rest = HOME_ALL_Z_REST;
          if (rest < a2.softMinEff()) rest = a2.softMinEff();
          if (rest > a2.softMaxEff()) rest = a2.softMaxEff();
          a2.moveTo(rest, true);
        }
        next(8);
      }
      break;
    case 8:
      if (!a2.busy()) {
        homeStep_ = 0;
        double q[3];
        currentJoints(q);
        planner_.reset(q);
        emit(EvSrc::ROBOT, EvCode::HOMEALL_DONE);
      }
      break;
    default:
      fail(static_cast<float>(homeStep_));
      break;
  }
}

Err Robot::calibrate(int axis, float travel) {
  if (estop_) return Err::ESTOP;
  if (faulted_) return Err::FAULT;
  if (busy()) return Err::BUSY;
  if (!(travel > 0)) return Err::BAD_ARG;
  if (!axes_[axis]->enabled()) return Err::DISABLED;
  plannerDriving_ = false;
  return axes_[axis]->startCalibration(travel, hw_.clock.millis()) ? Err::OK : Err::DISABLED;
}

// ---------------------------------------------------------------------------
// Movimiento
// ---------------------------------------------------------------------------
Err Robot::movej(const double qt[3]) {
  Err e = checkMotionAllowed(true);
  if (e != Err::OK) return e;
  if (planner_.active() || settling_) return Err::BUSY;
  const kin::Limits lim = jointLimits();
  for (int i = 0; i < NUM_AXES; ++i) {
    if (qt[i] < lim.min[i] - 1e-6 || qt[i] > lim.max[i] + 1e-6) return Err::OUT_OF_RANGE;
  }
  double q0[3];
  currentJoints(q0);
  // Zona prohibida a lo largo del camino articular
  const kin::Geometry g = geometry();
  for (int k = 0; k <= PATH_CHECK_SAMPLES; ++k) {
    const double s = static_cast<double>(k) / PATH_CHECK_SAMPLES;
    const kin::Joints j{q0[0] + s * (qt[0] - q0[0]), q0[1] + s * (qt[1] - q0[1]), q0[2] + s * (qt[2] - q0[2])};
    const kin::Pose p = kin::fk(g, j);
    if (kin::inKeepOut(g, p.x, p.y, p.z)) return Err::KEEP_OUT;
  }
  const traj::Result r = planner_.startJoint(q0, qt, planLimits());
  if (r == traj::Result::ZERO_LENGTH) return Err::OK;
  if (r != traj::Result::OK) return fromResult(r);
  plannerDriving_ = true;
  lastMovePlanned_ = true;
  return Err::OK;
}

Err Robot::movel(double x, double y, double z) {
  Err e = checkMotionAllowed(true);
  if (e != Err::OK) return e;
  if (planner_.active() || settling_) return Err::BUSY;
  double q0[3];
  currentJoints(q0);
  const double k = cfg_.geom.speedPct / 100.0;
  const traj::Result r = planner_.startLinear(geometry(), jointLimits(), q0, x, y, z, cfg_.geom.cartVmax * k,
                                              cfg_.geom.cartAmax * k, planLimits());
  if (r == traj::Result::ZERO_LENGTH) return Err::OK;
  if (r != traj::Result::OK) return fromResult(r);
  plannerDriving_ = true;
  lastMovePlanned_ = true;
  return Err::OK;
}

// Un solo eje. Con todo referenciado es un movej normal (límites y zona prohibida completos). Si faltan
// otros ejes por referenciar (p. ej. J1 sin su final de carrera), basta con que lo esté el eje que se mueve:
// se comprueban solo sus límites, porque sin la posición real de los demás no hay cinemática que comprobar.
Err Robot::moveOneAxis(int axis, const double qt[3]) {
  if (allHomed() || allowNoHome_) {
    // Los ejes que no se mueven pueden estar parados unas décimas fuera de su límite blando (tras el homing quedan
    // a una zona muerta del borde): se llevan al borde en vez de rechazar el movimiento del otro eje.
    const kin::Limits lim = jointLimits();
    double q[3] = {qt[0], qt[1], qt[2]};
    for (int i = 0; i < NUM_AXES; ++i) {
      if (i == axis) continue;
      if (q[i] < lim.min[i] && q[i] > lim.min[i] - 1.0) q[i] = lim.min[i];
      if (q[i] > lim.max[i] && q[i] < lim.max[i] + 1.0) q[i] = lim.max[i];
    }
    return movej(q);
  }
  Err e = checkMotionAllowed(false);
  if (e != Err::OK) return e;
  if (!axes_[axis]->homed()) return Err::NOT_HOMED;
  if (planner_.active() || settling_) return Err::BUSY;
  const kin::Limits lim = jointLimits();
  if (qt[axis] < lim.min[axis] - 1e-6 || qt[axis] > lim.max[axis] + 1e-6) return Err::OUT_OF_RANGE;
  double q0[3];
  currentJoints(q0);
  const traj::Result r = planner_.startJoint(q0, qt, planLimits());
  if (r == traj::Result::ZERO_LENGTH) return Err::OK;
  if (r != traj::Result::OK) return fromResult(r);
  plannerDriving_ = true;
  lastMovePlanned_ = true;
  return Err::OK;
}

Err Robot::moveAxis(int axis, double pos) {
  double q[3];
  currentJoints(q);
  q[axis] = pos;
  return moveOneAxis(axis, q);
}

Err Robot::moveRel(int axis, double delta) {
  double q[3];
  currentJoints(q);
  q[axis] += delta;
  return moveOneAxis(axis, q);
}

Err Robot::jogJoints(const float v[3]) {
  Err e = checkMotionAllowed(false);
  if (e != Err::OK) return e;
  if (planner_.mode() == traj::Mode::JOINT || planner_.mode() == traj::Mode::LINEAR) return Err::BUSY;
  settling_ = false;  // un jog cancela el asentamiento pendiente
  lastMovePlanned_ = false;
  double vn[3];
  const bool homed = allHomed() || allowNoHome_;
  for (int i = 0; i < NUM_AXES; ++i) {
    float vi = v[i];
    if (vi > 1.0f) vi = 1.0f;
    if (vi < -1.0f) vi = -1.0f;
    if (!homed && !axes_[i]->homed()) {
      if (vi > JOG_UNHOMED_MAX) vi = JOG_UNHOMED_MAX;
      if (vi < -JOG_UNHOMED_MAX) vi = -JOG_UNHOMED_MAX;
    }
    vn[i] = vi;
  }
  if (!planner_.active()) {
    double q[3];
    currentJoints(q);
    planner_.reset(q);
  }
  traj::JointLimits lim = planLimits();
  planner_.jogJoint(vn, lim);
  // El jog articular respeta los límites blandos de los ejes referenciados
  plannerDriving_ = true;
  jogActive_ = true;
  lastJogMs_ = hw_.clock.millis();
  return Err::OK;
}

Err Robot::jog(int axis, float vNorm) {
  float v[3] = {0, 0, 0};
  v[axis] = vNorm;
  return jogJoints(v);
}

Err Robot::jogCart(const float v[3]) {
  Err e = checkMotionAllowed(true);
  if (e != Err::OK) return e;
  if (planner_.mode() == traj::Mode::JOINT || planner_.mode() == traj::Mode::LINEAR) return Err::BUSY;
  settling_ = false;
  lastMovePlanned_ = false;
  double q[3];
  currentJoints(q);
  const kin::Joints j{q[0], q[1], q[2]};
  if (kin::isSingular(geometry(), j)) return Err::SINGULAR;
  if (!planner_.active()) planner_.reset(q);
  const double k = cfg_.geom.speedPct / 100.0;
  double vc[3];
  for (int i = 0; i < 3; ++i) {
    double vi = v[i];
    const double lim = cfg_.geom.cartVmax * k;
    if (vi > lim) vi = lim;
    if (vi < -lim) vi = -lim;
    vc[i] = vi;
  }
  planner_.jogCart(vc, planLimits(), geometry(), jointLimits());
  plannerDriving_ = true;
  jogActive_ = true;
  lastJogMs_ = hw_.clock.millis();
  return Err::OK;
}

void Robot::heartbeat() { lastJogMs_ = hw_.clock.millis(); }

Err Robot::setSpeed(float pct) {
  if (!(pct >= 1.0f && pct <= 100.0f)) return Err::BAD_ARG;
  cfg_.geom.speedPct = pct;
  return Err::OK;
}

// ---------------------------------------------------------------------------
// Pinza
// ---------------------------------------------------------------------------
Err Robot::gripAngle(float deg) {
  if (estop_) return Err::ESTOP;
  return gripper_.setAngle(deg, hw_.clock.millis()) ? Err::OK : Err::OUT_OF_RANGE;
}

Err Robot::gripPulse(float us) {
  if (estop_) return Err::ESTOP;
  return gripper_.setPulseUs(us, hw_.clock.millis()) ? Err::OK : Err::OUT_OF_RANGE;
}

Err Robot::gripOpen(bool open) { return gripAngle(open ? cfg_.grip.openDeg : cfg_.grip.closeDeg); }

void Robot::gripOff() { gripper_.off(); }

// ---------------------------------------------------------------------------
// Puntos
// ---------------------------------------------------------------------------
Err Robot::pointsLoad() {
  static char buf[PointStore::CAPACITY * 64 + 64];
  size_t len = 0;
  if (!hw_.fs.ok()) return Err::FS_ERROR;
  if (!hw_.fs.readFile(PointStore::PATH, buf, sizeof(buf), &len)) return Err::NOT_FOUND;
  return points_.fromCsv(buf) >= 0 ? Err::OK : Err::FS_ERROR;
}

Err Robot::pointsSave() {
  static char buf[PointStore::CAPACITY * 64 + 64];
  if (!hw_.fs.ok()) return Err::FS_ERROR;
  const int n = points_.toCsv(buf, sizeof(buf));
  if (n < 0) return Err::FULL;
  return hw_.fs.writeFile(PointStore::PATH, buf, static_cast<size_t>(n)) ? Err::OK : Err::FS_ERROR;
}

Err Robot::pointSaveCurrent(const char* name) {
  if (!PointStore::validName(name)) return Err::BAD_ARG;
  if (!allHomed() && !allowNoHome_) return Err::NOT_HOMED;
  double q[3];
  for (int i = 0; i < NUM_AXES; ++i) q[i] = axes_[i]->pos();
  if (!points_.put(name, q, gripper_.active(), gripper_.angle())) return Err::FULL;
  return pointsSave();
}

Err Robot::pointGo(const char* name, double dz, bool linear) {
  const Point* p = points_.find(name);
  if (!p) return Err::NOT_FOUND;
  const kin::Geometry g = geometry();
  const kin::Joints j{p->q[0], p->q[1], p->q[2]};
  kin::Pose pose = kin::fk(g, j);
  pose.z += dz;
  if (linear) return movel(pose.x, pose.y, pose.z);
  if (dz == 0.0) return movej(p->q);
  // movej al punto desplazado en z: misma configuración de codo (d2 cambia en dz)
  double q[3] = {p->q[0], p->q[1] + dz, p->q[2]};
  return movej(q);
}

// ---------------------------------------------------------------------------
// Programas
// ---------------------------------------------------------------------------
bool Robot::loadProgram(const char* name, char* buf, size_t cap) {
  char path[48];
  std::snprintf(path, sizeof(path), "/programs/%s.rbt", name);
  size_t len = 0;
  return hw_.fs.readFile(path, buf, cap, &len);
}

Err Robot::execProgramLine(char* line, char* msg, size_t cap) {
  if (!execFn_) return Err::UNKNOWN_CMD;
  return execFn_(execCtx_, line, msg, cap);
}

bool Robot::programBusy() {
  hal::LockGuard g(hw_.lock);
  return busy() || gripper_.busy(hw_.clock.millis());
}

uint32_t Robot::programNowMs() { return hw_.clock.millis(); }

Err Robot::progRun(const char* name) {
  // Cada orden del programa comprueba sus propias condiciones (homing, límites...):
  // así un programa puede empezar con "en" y "home all".
  if (estop_) return Err::ESTOP;
  if (faulted_) return Err::FAULT;
  if (busy()) return Err::BUSY;
  const Err e = runner_.start(name);
  if (e == Err::OK) emit(EvSrc::PROG, EvCode::PROG_START);
  return e;
}

Err Robot::progStack(const char* prefix, int n, const char* dest, double cubeH, double approach) {
  if (n < 1 || n > 8 || !(cubeH > 0) || !(approach > 0)) return Err::BAD_ARG;
  if (!points_.find(dest)) return Err::NOT_FOUND;
  char nm[24];
  for (int i = 1; i <= n; ++i) {
    std::snprintf(nm, sizeof(nm), "%s%d", prefix, i);
    if (!points_.find(nm)) return Err::NOT_FOUND;
  }
  Err e = checkMotionAllowed(true);
  if (e != Err::OK) return e;
  if (busy()) return Err::BUSY;
  // Programa generado: por cada cubo, aproximación, bajada lineal, cierre, subida,
  // traslado sobre el destino (a la altura del nivel i), bajada, apertura y subida.
  size_t len = 0;
  bool overflow = false;
  auto line = [&](const char* cmd, const char* pt, double dz) {
    const size_t room = sizeof(stackText_) - len;
    const int w = pt ? std::snprintf(stackText_ + len, room, "%s %s %.2f\n", cmd, pt, dz)
                     : std::snprintf(stackText_ + len, room, "%s\n", cmd);
    if (w < 0 || static_cast<size_t>(w) >= room) {
      overflow = true;
      return;
    }
    len += static_cast<size_t>(w);
  };
  stackText_[0] = '\0';
  for (int i = 1; i <= n && !overflow; ++i) {
    std::snprintf(nm, sizeof(nm), "%s%d", prefix, i);
    const double level = (i - 1) * cubeH;
    line("p go", nm, approach);
    line("grip open", nullptr, 0.0);
    line("p gol", nm, 0.0);
    line("grip close", nullptr, 0.0);
    line("p gol", nm, approach);
    line("p go", dest, level + approach);
    line("p gol", dest, level);
    line("grip open", nullptr, 0.0);
    line("p gol", dest, level + approach);
  }
  if (overflow) return Err::FULL;
  e = runner_.startText("_stack", stackText_);
  if (e == Err::OK) emit(EvSrc::PROG, EvCode::PROG_START);
  return e;
}
