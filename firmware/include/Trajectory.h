// Generación de trayectorias (C++ puro, sin Arduino.h).
//
// - Perfil trapezoidal NORMALIZADO s(t) ∈ [0,1] compartido por las 3 articulaciones:
//   q_i(t) = q0_i + D_i·s(t). Así todas arrancan y llegan a la vez (sincronización)
//   y la velocidad/aceleración de cada una queda dentro de su límite:
//     V = máx ṡ <= min_i vmax_i/|D_i|,   A = máx s̈ <= min_i amax_i/|D_i|.
// - movel: el mismo perfil sobre la longitud del camino cartesiano, con IK en cada tick
//   (codo fijo al del punto inicial). Antes de arrancar se valida el camino muestreándolo
//   (alcance, singularidad, límites, zona prohibida, velocidades articulares).
// - stop(): deceleración siguiendo el camino (no se sale de la recta en movel).
// - jog articular (v normalizada −1..1) y cartesiano (mm/s) con rampa de aceleración.
#pragma once

#include <cstdint>

#include "Kinematics.h"

namespace traj {

// Perfil trapezoidal (o triangular) para distancia unidad.
struct Profile {
  double T = 0.0;   // duración total [s]
  double ta = 0.0;  // tiempo de aceleración (= deceleración) [s]
  double V = 0.0;   // velocidad de crucero de s [1/s]
  double A = 0.0;   // aceleración de s [1/s²]
  // Mínimo tiempo con ṡ <= vlim y s̈ <= alim.
  void plan(double vlim, double alim);
  void sample(double t, double* s, double* sd, double* sdd) const;
};

enum class Mode : uint8_t { IDLE = 0, JOINT, LINEAR, JOG_JOINT, JOG_CART, STOPPING };
const char* modeName(Mode m);

enum class Result : uint8_t { OK = 0, BAD_ARG, UNREACHABLE, SINGULAR, OUT_OF_RANGE, KEEP_OUT, ZERO_LENGTH };
const char* resultName(Result r);
Result fromKin(kin::Status s);

struct JointLimits {
  double vmax[3] = {30.0, 20.0, 30.0};   // deg/s, mm/s, deg/s
  double amax[3] = {60.0, 40.0, 60.0};
};

class Planner {
 public:
  // Reinicia en reposo en q (sin movimiento).
  void reset(const double q[3]);

  Result startJoint(const double q0[3], const double q1[3], const JointLimits& lim);

  Result startLinear(const kin::Geometry& g, const kin::Limits& klim, const double q0[3],
                     double x, double y, double z, double vCart, double aCart, const JointLimits& lim);

  // v normalizada en [-1, 1] por articulación; se escala con lim.vmax.
  void jogJoint(const double vNorm[3], const JointLimits& lim);
  // v en mm/s (x, y, z), se convierte con el Jacobiano inverso en cada tick.
  void jogCart(const double v[3], const JointLimits& lim, const kin::Geometry& g, const kin::Limits& klim);

  // Deceleración controlada hasta parar.
  void stop();
  // Parada inmediata: la referencia queda en q (p. ej. tras un final de carrera).
  void abort(const double q[3]);

  // Avanza dt y devuelve la referencia (posición y velocidad). true mientras hay movimiento.
  bool step(double dt, double qref[3], double qdref[3]);

  Mode mode() const { return mode_; }
  bool active() const { return mode_ != Mode::IDLE; }
  double progress() const;     // 0..1 en JOINT/LINEAR
  double duration() const { return prof_.T; }
  double elapsed() const { return t_; }
  // Motivo de la última parada automática (jog contra un límite o singularidad); OK si ninguno.
  Result lastFault() const { return lastFault_; }
  void clearFault() { lastFault_ = Result::OK; }
  const double* target() const { return q1_; }

 private:
  void stepJoint(double qref[3], double qdref[3]);
  bool stepLinear(double dt, double qref[3], double qdref[3]);
  bool stepJog(double dt, double qref[3], double qdref[3]);
  bool posAtS(double s, double q[3]);

  Mode mode_ = Mode::IDLE;
  Mode stoppingFrom_ = Mode::IDLE;
  Profile prof_;
  double t_ = 0.0;
  double s_ = 0.0, sd_ = 0.0;  // estado del parámetro de camino (para stop)
  double q_[3] = {0, 0, 0};
  double qd_[3] = {0, 0, 0};
  double q0_[3] = {0, 0, 0};
  double q1_[3] = {0, 0, 0};
  double D_[3] = {0, 0, 0};
  // movel
  kin::Geometry g_;
  kin::Limits klim_;
  double p0_[3] = {0, 0, 0};
  double p1_[3] = {0, 0, 0};
  kin::Elbow elbow_ = kin::Elbow::ANY;
  // jog
  double vTarget_[3] = {0, 0, 0};
  double vCart_[3] = {0, 0, 0};
  double amax_[3] = {1, 1, 1};
  double vmax_[3] = {1, 1, 1};
  Result lastFault_ = Result::OK;
};

}  // namespace traj
