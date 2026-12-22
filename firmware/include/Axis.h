// Un eje del robot = motor + encoder + 2 finales de carrera + PID (C++ puro).
//
// Modos:
//   DISABLED   motor libre, sin control
//   IDLE       habilitado, PID manteniendo la posición de referencia
//   OPEN_LOOP  PWM fijo con caducidad (pwm <eje> <duty> [ms])
//   POSITION   movimiento propio del eje con rampa de velocidad (o escalón directo para tunear)
//   TRACK      referencia por tick desde el planificador (+ feedforward de velocidad kv)
//   JOG        velocidad con rampa (lo usan las pruebas de hardware)
//   HOMING     aproximación -> suelta -> [2ª aproximación lenta -> suelta] -> cero en el borde de suelta
//   CALIBRATE  MIN -> MAX: calcula cpu y encDir y fija los límites blandos
//   FAULT      motor libre (o freno si faultBrake) hasta clear
//
// Protecciones en cada tick: bloqueo hacia un final pulsado (por PWM y por velocidad
// medida, por si motdir está mal), límites blandos, calado, error de seguimiento,
// caducidad del lazo abierto y timeouts del homing.
#pragma once

#include <cstdint>

#include "Events.h"
#include "Hal.h"
#include "LimitSwitch.h"
#include "Params.h"
#include "Pid.h"

enum class AxisMode : uint8_t { DISABLED = 0, IDLE, OPEN_LOOP, POSITION, TRACK, JOG, HOMING, CALIBRATE, FAULT };
const char* axisModeName(AxisMode m);

// Motivo de fallo / de fracaso de homing o calibración
enum class AxisFault : uint8_t { NONE = 0, STALL, FOLLOW, TIMEOUT, WRONG_DIR, NO_ENCODER, BAD_TRAVEL, LIMIT, NO_SWITCH };
const char* axisFaultName(AxisFault f);

class Axis {
 public:
  Axis(AxisId id, hal::IMotor& motor, hal::IEncoder& enc, LimitSwitch& lmin, LimitSwitch& lmax,
       AxisParams& params, IEventSink* sink);

  void begin();
  void setSink(IEventSink* s) { sink_ = s; }
  // Límites geométricos que ni cal ni set pueden superar (J2 abajo: zona de choque; J3: CAD).
  void setHardSoftBounds(float floorV, float ceilV) { floor_ = floorV; ceil_ = ceilV; }

  // --- Tarea de control -------------------------------------------------------
  void tick(float dt, uint32_t nowMs);

  // --- Órdenes (bajo el cerrojo del robot) -------------------------------------
  bool enable();                 // DISABLED -> IDLE (no desde FAULT)
  void disable();                // -> DISABLED
  void clearFault();             // FAULT -> DISABLED
  void forceFault(AxisFault f);  // -> FAULT (lo usa el supervisor)
  void hold();                   // -> IDLE en la posición actual
  // disableAfter: al caducar, motor libre (DISABLED) en vez de mantener con el PID (pruebas)
  bool openLoop(float duty, uint32_t ms, uint32_t nowMs, bool disableAfter = false);
  bool moveTo(float target, bool ramp = true);  // POSITION
  void track(float ref, float vel);             // TRACK (una referencia por tick)
  bool jog(float vel);                          // JOG (unidades/s, con rampa)
  bool startHoming(uint32_t nowMs);
  bool startCalibration(float travel, uint32_t nowMs);
  void zeroAt(float value);      // la posición actual pasa a valer value (marca homed)
  void markUnhomed() { homed_ = false; }

  // --- Estado -------------------------------------------------------------------
  AxisId id() const { return id_; }
  AxisMode mode() const { return mode_; }
  AxisFault lastFault() const { return fault_; }
  bool enabled() const { return mode_ != AxisMode::DISABLED && mode_ != AxisMode::FAULT; }
  bool homed() const { return homed_; }
  bool busy() const;             // homing, calibración, lazo abierto o POSITION sin terminar
  float pos() const { return pos_; }
  float vel() const { return vel_; }
  float ref() const { return ref_; }
  float duty() const { return duty_; }
  int64_t counts() const { return counts_; }
  float countsPerSec() const { return velCounts_; }
  bool limMin() const { return lmin_.pressed(); }
  bool limMax() const { return lmax_.pressed(); }
  LimitSwitch& limitMin() { return lmin_; }
  LimitSwitch& limitMax() { return lmax_; }
  // true una vez tras un final pulsado inesperadamente (lo consume el supervisor)
  bool takeLimitTrip();
  bool takeSoftTrip();
  float softMinEff() const;
  float softMaxEff() const;
  Pid& pid() { return pid_; }
  const AxisParams& params() const { return p_; }
  // Cuentas -> unidades con los parámetros actuales
  float countsToUnits(int64_t c) const;

 private:
  enum class HomeStep : uint8_t { FAST, RELEASE, SLOW, RELEASE2, DONE };
  enum class CalStep : uint8_t { MIN_FAST, MIN_RELEASE, MAX_FAST, MAX_RELEASE };

  void emit(EvCode c, float a = 0.0f, float b = 0.0f);
  void enterFault(AxisFault f);
  void updatePidConfig();
  float closedLoop(float dt, float ffExtra);
  // Anticipación del movimiento: kv·v + kf·signo(v) + ka·dv/dt (v = velocidad de referencia)
  float motionFf(float v, float dt);
  float tickHoming(uint32_t nowMs);
  float tickCalibration(uint32_t nowMs);
  void finishHoming(int64_t edgeCount);
  void finishCalibration();
  void homingFail(AxisFault f, float code);
  void calFail(AxisFault f, float code);

  AxisId id_;
  hal::IMotor& motor_;
  hal::IEncoder& enc_;
  LimitSwitch& lmin_;
  LimitSwitch& lmax_;
  AxisParams& p_;
  IEventSink* sink_;
  Pid pid_;

  AxisMode mode_ = AxisMode::DISABLED;
  AxisFault fault_ = AxisFault::NONE;
  bool homed_ = false;
  bool wasHomed_ = false;
  bool leavingOther_ = false;  // el homing empezó pisando el final contrario
  int64_t counts_ = 0;
  int64_t zeroCount_ = 0;
  int64_t prevCounts_ = 0;
  int64_t edgeMin_ = 0, edgeMax_ = 0;  // cuentas en el primer flanco crudo
  float pos_ = 0.0f, vel_ = 0.0f, velCounts_ = 0.0f;
  float ref_ = 0.0f, refVel_ = 0.0f;
  float target_ = 0.0f;
  bool rampMove_ = true;
  bool moveDone_ = true;
  uint32_t settleMs_ = 0;
  uint32_t inTolMs_ = 0;
  float trackVel_ = 0.0f;
  float ffPrevVel_ = 0.0f;
  bool refMoving_ = false;  // la referencia se mueve: el rozamiento lo pone kf y no minDuty
  float jogTarget_ = 0.0f;
  float olDuty_ = 0.0f;
  uint32_t olUntil_ = 0;
  bool olDisableAfter_ = false;
  float duty_ = 0.0f;
  float stallT_ = 0.0f;
  float followT_ = 0.0f;
  bool limitTrip_ = false;
  bool softTrip_ = false;
  bool softEvMin_ = false, softEvMax_ = false;
  float floor_ = -1e9f, ceil_ = 1e9f;
  // homing / calibración
  HomeStep hstep_ = HomeStep::DONE;
  CalStep cstep_ = CalStep::MIN_FAST;
  uint32_t phaseStart_ = 0;
  float calTravel_ = 0.0f;
  int64_t cMin_ = 0, cMax_ = 0;
  uint32_t nowMs_ = 0;
};
