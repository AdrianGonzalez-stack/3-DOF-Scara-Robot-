// Supervisor del robot (C++ puro): máquina de estados, árbitro de canales,
// planificador, puntos, programas y secuencias (home all, stack).
//
// Estados (derivados en cada service(); diagrama en docs/ARQUITECTURA.md):
//   BOOT -> DISABLED -> ENABLED (sin home) -> HOMING -> READY
//   READY -> MANUAL (jog) | MOVING | AUTO (programa) -> PAUSED
//   cualquiera -> FAULT (calado, error de seguimiento, watchdog) | ESTOP
//   FAULT / ESTOP -> clear -> DISABLED
//
// Hilos: controlTick() lo llama la tarea de control a 200 Hz; todo lo demás, el
// hilo principal. Ambos se serializan con el cerrojo `lock`.
#pragma once

#include <cstdint>

#include "Axis.h"
#include "CommandParser.h"
#include "Events.h"
#include "Gripper.h"
#include "Hal.h"
#include "Kinematics.h"
#include "Params.h"
#include "PointStore.h"
#include "ProgramRunner.h"
#include "Trajectory.h"

enum class RobotState : uint8_t { BOOT = 0, DISABLED, ENABLED, HOMING, READY, MANUAL, MOVING, AUTO, PAUSED, FAULT, ESTOP };
const char* robotStateName(RobotState s);

// Canales que pueden mandar órdenes
enum Channel : uint8_t { CH_NONE = 0, CH_USB = 1, CH_BT = 2, CH_TCP = 3, CH_PROG = 4, CH_MAX = 5 };
const char* channelName(uint8_t ch);

struct RobotHw {
  hal::IClock& clock;
  hal::ILock& lock;
  hal::IParamStore& store;
  hal::IFileSystem& fs;
  hal::ISystem& sys;
};

struct LogEntry {
  Event ev;
};

class Robot : public IEventSink, public IProgramHost {
 public:
  Robot(RobotHw hw, Axis* axes[NUM_AXES], Gripper& gripper, StoredConfig& cfg);
  // Sumidero de eventos para los ejes (los ejes publican desde la tarea de control)
  IEventSink* axisSink() { return &ctrlSink_; }

  void begin();  // carga configuración y puntos; estado DISABLED

  // --- Tarea de control (200 Hz) ---------------------------------------------
  void controlTick(float dt);
  uint32_t tickCount() const { return ticks_; }

  // --- Hilo principal ------------------------------------------------------------
  void service();                       // secuencias, hombre muerto, árbitro, programas
  bool popEvent(Event* e);  // saca eventos de ambos anillos y los guarda en el log
  void emit(EvSrc src, EvCode code, float a = 0.0f, float b = 0.0f) override;

  // Árbitro: true si `ch` puede mandar órdenes de movimiento/escritura (y lo toma)
  bool acquire(uint8_t ch);
  void release(uint8_t ch);
  uint8_t controller() const { return owner_; }
  void channelLost(uint8_t ch);         // p. ej. desconexión Bluetooth

  // Órdenes de estado
  Err enableAll();
  Err enableAxis(int i);
  void disableAll();
  void disableAxis(int i);
  void stop();                          // deceleración controlada (programas en pausa -> stop)
  void estop();                         // siempre aceptado
  Err clear();

  // Bajo nivel
  Err pwm(int axis, float duty, uint32_t ms);
  Err zero(int axis, float value);
  Err home(int axis);                   // 0..2 o 3 = all (secuencia segura)
  Err calibrate(int axis, float travel);

  // Movimiento
  Err movej(const double q[3]);
  Err movel(double x, double y, double z);
  Err moveAxis(int axis, double pos);
  Err moveRel(int axis, double delta);
  Err jog(int axis, float vNorm);       // axis 0..2
  Err jogJoints(const float v[3]);
  Err jogCart(const float v[3]);        // mm/s
  void heartbeat();
  Err setSpeed(float pct);

  // Cinemática
  kin::Geometry geometry() const;
  kin::Limits jointLimits() const;
  void currentJoints(double q[3]) const;
  kin::Pose currentPose() const;
  Err ikSolve(double x, double y, double z, kin::Elbow e, kin::Joints* out) const;

  // Pinza
  Err gripAngle(float deg);
  Err gripPulse(float us);
  Err gripOpen(bool open);
  void gripOff();

  // Puntos
  PointStore& points() { return points_; }
  Err pointSaveCurrent(const char* name);
  Err pointGo(const char* name, double dz, bool linear);
  Err pointsLoad();
  Err pointsSave();

  // Programas
  ProgramRunner& runner() { return runner_; }
  Err progRun(const char* name);
  Err progStack(const char* prefix, int n, const char* dest, double cubeH, double approach);
  const char* stackText() const { return stackText_; }

  // Parámetros
  StoredConfig& config() { return cfg_; }
  Err saveParams();
  Err loadParams();
  void defaults();
  void applyGeometry();

  // Estado
  RobotState state() const { return state_; }
  bool estopped() const { return estop_; }
  bool allHomed() const;
  bool busy() const;
  Axis& axis(int i) { return *axes_[i]; }
  Gripper& gripper() { return gripper_; }
  hal::ILock& lock() { return hw_.lock; }
  hal::IClock& clock() { return hw_.clock; }
  hal::ISystem& sys() { return hw_.sys; }
  hal::IFileSystem& fs() { return hw_.fs; }
  const traj::Planner& planner() const { return planner_; }
  uint32_t bootMs() const { return bootMs_; }
  unsigned droppedEvents() const { return ctrlRing_.dropped() + mainRing_.dropped(); }
  int homeAllStep() const { return homeStep_; }

  // Histórico de eventos (comando log)
  static constexpr int LOG_SIZE = 32;
  int logCount() const { return logN_; }
  const Event& logAt(int i) const;  // 0 = más antiguo

  // IProgramHost
  bool loadProgram(const char* name, char* buf, size_t cap) override;
  Err execProgramLine(char* line, char* msg, size_t cap) override;
  bool programBusy() override;
  uint32_t programNowMs() override;

  // El hilo principal registra aquí el ejecutor de líneas (Shell) para los programas.
  using LineExec = Err (*)(void* ctx, char* line, char* msg, size_t cap);
  void setProgramExecutor(LineExec fn, void* ctx) { execFn_ = fn; execCtx_ = ctx; }

  // Opción solo para tests/simulación: permitir mover sin homing.
  void setAllowNoHome(bool v) { allowNoHome_ = v; }

 private:
  Err checkMotionAllowed(bool needHome) const;
  Err moveOneAxis(int axis, const double qt[3]);
  traj::JointLimits planLimits() const;
  Err fromResult(traj::Result r) const;
  void updateState();
  void serviceHomeAll();
  void appendLog(const Event& e);

  RobotHw hw_;
  Axis* axes_[NUM_AXES];
  Gripper& gripper_;
  StoredConfig& cfg_;
  traj::Planner planner_;
  PointStore points_;
  ProgramRunner runner_;
  // Dos anillos SPSC: uno lo llena la tarea de control (ejes) y otro el hilo principal.
  class CtrlSink : public IEventSink {
   public:
    explicit CtrlSink(Robot& r) : r_(r) {}
    void emit(EvSrc src, EvCode code, float a, float b) override;
   private:
    Robot& r_;
  };
  void emitCtrl(EvSrc src, EvCode code, float a = 0.0f, float b = 0.0f);
  CtrlSink ctrlSink_{*this};
  EventRing<64> ctrlRing_;
  EventRing<32> mainRing_;
  bool settling_ = false;
  bool lastMovePlanned_ = false;  // el último movimiento fue movej/movel (no jog)
  uint32_t settleStartMs_ = 0;

  RobotState state_ = RobotState::BOOT;
  bool estop_ = false;
  bool faulted_ = false;
  bool enabled_ = false;
  bool allowNoHome_ = ALLOW_MOVE_WITHOUT_HOME != 0;
  bool plannerDriving_ = false;   // los ejes siguen al planificador (TRACK)
  bool wasPlannerActive_ = false;
  uint8_t owner_ = CH_NONE;
  uint32_t ownerLastMs_ = 0;
  uint32_t lastJogMs_ = 0;
  bool jogActive_ = false;
  uint32_t ticks_ = 0;
  uint32_t bootMs_ = 0;
  // home all
  int homeStep_ = 0;              // 0 = inactivo
  uint32_t homeStepMs_ = 0;
  // stack
  char stackText_[ProgramRunner::MAX_TEXT] = {};
  // log
  Event log_[LOG_SIZE] = {};
  int logHead_ = 0;
  int logN_ = 0;
  LineExec execFn_ = nullptr;
  void* execCtx_ = nullptr;
};
