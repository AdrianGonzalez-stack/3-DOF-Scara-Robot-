#include "Trajectory.h"

#include <cmath>

namespace traj {

namespace {
constexpr int PATH_SAMPLES = 64;  // muestras para validar un movel
inline double sgn(double v) { return v > 0 ? 1.0 : (v < 0 ? -1.0 : 0.0); }
inline double clampd(double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }
}  // namespace

const char* modeName(Mode m) {
  switch (m) {
    case Mode::IDLE: return "IDLE";
    case Mode::JOINT: return "JOINT";
    case Mode::LINEAR: return "LINEAR";
    case Mode::JOG_JOINT: return "JOG_JOINT";
    case Mode::JOG_CART: return "JOG_CART";
    case Mode::STOPPING: return "STOPPING";
  }
  return "?";
}

const char* resultName(Result r) {
  switch (r) {
    case Result::OK: return "OK";
    case Result::BAD_ARG: return "BAD_ARG";
    case Result::UNREACHABLE: return "UNREACHABLE";
    case Result::SINGULAR: return "SINGULAR";
    case Result::OUT_OF_RANGE: return "OUT_OF_RANGE";
    case Result::KEEP_OUT: return "KEEP_OUT";
    case Result::ZERO_LENGTH: return "ZERO_LENGTH";
  }
  return "?";
}

Result fromKin(kin::Status s) {
  switch (s) {
    case kin::Status::OK: return Result::OK;
    case kin::Status::UNREACHABLE: return Result::UNREACHABLE;
    case kin::Status::SINGULAR: return Result::SINGULAR;
    case kin::Status::OUT_OF_RANGE: return Result::OUT_OF_RANGE;
    case kin::Status::KEEP_OUT: return Result::KEEP_OUT;
  }
  return Result::BAD_ARG;
}

// ---------------------------------------------------------------------------
void Profile::plan(double vlim, double alim) {
  if (!(vlim > 0) || !(alim > 0)) {
    T = ta = V = A = 0.0;
    return;
  }
  if (vlim * vlim / alim >= 1.0) {
    // Triangular: no llega a la velocidad de crucero
    ta = std::sqrt(1.0 / alim);
    T = 2.0 * ta;
    A = alim;
    V = A * ta;
  } else {
    V = vlim;
    A = alim;
    ta = V / A;
    T = 1.0 / V + ta;
  }
}

void Profile::sample(double t, double* s, double* sd, double* sdd) const {
  double ss, v, a;
  if (T <= 0.0 || t >= T) {
    ss = 1.0; v = 0.0; a = 0.0;
  } else if (t <= 0.0) {
    ss = 0.0; v = 0.0; a = 0.0;
  } else if (t < ta) {
    ss = 0.5 * A * t * t; v = A * t; a = A;
  } else if (t <= T - ta) {
    ss = 0.5 * A * ta * ta + V * (t - ta); v = V; a = 0.0;
  } else {
    const double r = T - t;
    ss = 1.0 - 0.5 * A * r * r; v = A * r; a = -A;
  }
  if (s) *s = ss;
  if (sd) *sd = v;
  if (sdd) *sdd = a;
}

// ---------------------------------------------------------------------------
void Planner::reset(const double q[3]) {
  for (int i = 0; i < 3; ++i) {
    q_[i] = q0_[i] = q1_[i] = q[i];
    qd_[i] = 0.0;
    D_[i] = 0.0;
    vTarget_[i] = 0.0;
    vCart_[i] = 0.0;
  }
  mode_ = Mode::IDLE;
  t_ = s_ = sd_ = 0.0;
  prof_ = Profile();
}

Result Planner::startJoint(const double q0[3], const double q1[3], const JointLimits& lim) {
  double vlim = 1e12, alim = 1e12;
  bool any = false;
  for (int i = 0; i < 3; ++i) {
    if (!(lim.vmax[i] > 0) || !(lim.amax[i] > 0)) return Result::BAD_ARG;
    q0_[i] = q0[i];
    q1_[i] = q1[i];
    D_[i] = q1[i] - q0[i];
    const double ad = std::fabs(D_[i]);
    if (ad > 1e-9) {
      any = true;
      if (lim.vmax[i] / ad < vlim) vlim = lim.vmax[i] / ad;
      if (lim.amax[i] / ad < alim) alim = lim.amax[i] / ad;
    }
  }
  if (!any) {
    reset(q1);
    return Result::ZERO_LENGTH;
  }
  prof_.plan(vlim, alim);
  t_ = 0.0;
  s_ = sd_ = 0.0;
  mode_ = Mode::JOINT;
  return Result::OK;
}

bool Planner::posAtS(double s, double q[3]) {
  const double x = p0_[0] + s * (p1_[0] - p0_[0]);
  const double y = p0_[1] + s * (p1_[1] - p0_[1]);
  const double z = p0_[2] + s * (p1_[2] - p0_[2]);
  kin::Joints cur{q_[0], q_[1], q_[2]};
  kin::Joints out;
  const kin::Status st = kin::ik(g_, klim_, x, y, z, elbow_, cur, &out);
  if (st != kin::Status::OK) return false;
  // Continuidad de θ1 (evitar saltos de 360°)
  while (out.q1 - q_[0] > 180.0) out.q1 -= 360.0;
  while (out.q1 - q_[0] < -180.0) out.q1 += 360.0;
  q[0] = out.q1;
  q[1] = out.d2;
  q[2] = out.q3;
  return true;
}

Result Planner::startLinear(const kin::Geometry& g, const kin::Limits& klim, const double q0[3],
                            double x, double y, double z, double vCart, double aCart,
                            const JointLimits& lim) {
  if (!(vCart > 0) || !(aCart > 0)) return Result::BAD_ARG;
  g_ = g;
  klim_ = klim;
  const kin::Joints j0{q0[0], q0[1], q0[2]};
  if (kin::isSingular(g, j0)) return Result::SINGULAR;
  elbow_ = q0[2] >= 0 ? kin::Elbow::POS : kin::Elbow::NEG;
  const kin::Pose p0 = kin::fk(g, j0);
  p0_[0] = p0.x; p0_[1] = p0.y; p0_[2] = p0.z;
  p1_[0] = x; p1_[1] = y; p1_[2] = z;
  const double L = std::sqrt((x - p0.x) * (x - p0.x) + (y - p0.y) * (y - p0.y) + (z - p0.z) * (z - p0.z));
  if (L < 1e-6) return Result::ZERO_LENGTH;

  // Validación del camino muestreado y velocidad articular máxima por unidad de s
  for (int i = 0; i < 3; ++i) q_[i] = q0[i];
  double prev[3] = {q0[0], q0[1], q0[2]};
  double maxRate[3] = {0, 0, 0};
  for (int k = 1; k <= PATH_SAMPLES; ++k) {
    const double s = static_cast<double>(k) / PATH_SAMPLES;
    double q[3];
    const double xs = p0_[0] + s * (p1_[0] - p0_[0]);
    const double ys = p0_[1] + s * (p1_[1] - p0_[1]);
    const double zs = p0_[2] + s * (p1_[2] - p0_[2]);
    kin::Joints cur{q_[0], q_[1], q_[2]};
    kin::Joints out;
    const kin::Status st = kin::ik(g, klim, xs, ys, zs, elbow_, cur, &out);
    if (st != kin::Status::OK) {
      for (int i = 0; i < 3; ++i) q_[i] = q0[i];
      return fromKin(st);
    }
    while (out.q1 - q_[0] > 180.0) out.q1 -= 360.0;
    while (out.q1 - q_[0] < -180.0) out.q1 += 360.0;
    q[0] = out.q1; q[1] = out.d2; q[2] = out.q3;
    for (int i = 0; i < 3; ++i) {
      const double rate = std::fabs(q[i] - prev[i]) * PATH_SAMPLES;  // dq/ds
      if (rate > maxRate[i]) maxRate[i] = rate;
      prev[i] = q[i];
      q_[i] = q[i];
    }
  }
  for (int i = 0; i < 3; ++i) {
    q_[i] = q0[i];
    q0_[i] = q0[i];
    q1_[i] = prev[i];
  }
  double vlim = vCart / L, alim = aCart / L;
  for (int i = 0; i < 3; ++i) {
    if (maxRate[i] > 1e-9) {
      if (lim.vmax[i] / maxRate[i] < vlim) vlim = lim.vmax[i] / maxRate[i];
      if (lim.amax[i] / maxRate[i] < alim) alim = lim.amax[i] / maxRate[i];
    }
  }
  prof_.plan(vlim, alim);
  t_ = 0.0;
  s_ = sd_ = 0.0;
  mode_ = Mode::LINEAR;
  return Result::OK;
}

void Planner::jogJoint(const double vNorm[3], const JointLimits& lim) {
  if (mode_ == Mode::JOINT || mode_ == Mode::LINEAR) return;  // no se mezcla con un movimiento planificado
  for (int i = 0; i < 3; ++i) {
    vmax_[i] = lim.vmax[i];
    amax_[i] = lim.amax[i];
    vTarget_[i] = clampd(vNorm[i], -1.0, 1.0) * lim.vmax[i];
  }
  if (mode_ != Mode::JOG_JOINT) {
    for (int i = 0; i < 3; ++i) qd_[i] = 0.0;
  }
  mode_ = Mode::JOG_JOINT;
}

void Planner::jogCart(const double v[3], const JointLimits& lim, const kin::Geometry& g,
                      const kin::Limits& klim) {
  if (mode_ == Mode::JOINT || mode_ == Mode::LINEAR) return;
  g_ = g;
  klim_ = klim;
  for (int i = 0; i < 3; ++i) {
    vmax_[i] = lim.vmax[i];
    amax_[i] = lim.amax[i];
    vCart_[i] = v[i];
  }
  if (mode_ != Mode::JOG_CART) {
    for (int i = 0; i < 3; ++i) qd_[i] = 0.0;
  }
  mode_ = Mode::JOG_CART;
}

void Planner::stop() {
  if (mode_ == Mode::IDLE || mode_ == Mode::STOPPING) return;
  stoppingFrom_ = mode_;
  if (mode_ == Mode::JOG_JOINT || mode_ == Mode::JOG_CART) {
    for (int i = 0; i < 3; ++i) vTarget_[i] = 0.0;
    for (int i = 0; i < 3; ++i) vCart_[i] = 0.0;
  }
  mode_ = Mode::STOPPING;
}

void Planner::abort(const double q[3]) { reset(q); }

double Planner::progress() const {
  if (mode_ == Mode::JOINT || mode_ == Mode::LINEAR) return prof_.T > 0 ? clampd(t_ / prof_.T, 0, 1) : 1.0;
  return mode_ == Mode::IDLE ? 1.0 : 0.0;
}

void Planner::stepJoint(double qref[3], double qdref[3]) {
  for (int i = 0; i < 3; ++i) {
    q_[i] = q0_[i] + D_[i] * s_;
    qd_[i] = D_[i] * sd_;
    qref[i] = q_[i];
    qdref[i] = qd_[i];
  }
}

bool Planner::stepLinear(double dt, double qref[3], double qdref[3]) {
  double q[3];
  if (!posAtS(s_, q)) {
    // No debería ocurrir (camino validado); parada en seco por seguridad
    lastFault_ = Result::UNREACHABLE;
    for (int i = 0; i < 3; ++i) { qref[i] = q_[i]; qdref[i] = 0.0; qd_[i] = 0.0; }
    mode_ = Mode::IDLE;
    return false;
  }
  for (int i = 0; i < 3; ++i) {
    qd_[i] = dt > 0 ? (q[i] - q_[i]) / dt : 0.0;
    q_[i] = q[i];
    qref[i] = q[i];
    qdref[i] = qd_[i];
  }
  return true;
}

bool Planner::stepJog(double dt, double qref[3], double qdref[3]) {
  double vt[3];
  if (mode_ == Mode::JOG_CART || (mode_ == Mode::STOPPING && stoppingFrom_ == Mode::JOG_CART)) {
    const kin::Joints cur{q_[0], q_[1], q_[2]};
    const double vc[3] = {vCart_[0], vCart_[1], vCart_[2]};
    const bool moving = vc[0] != 0.0 || vc[1] != 0.0 || vc[2] != 0.0;
    if (moving) {
      const kin::Status st = kin::inverseVelocity(g_, cur, vc, vt);
      if (st != kin::Status::OK) {
        lastFault_ = fromKin(st);
        for (int i = 0; i < 3; ++i) vCart_[i] = 0.0;
        for (int i = 0; i < 3; ++i) vt[i] = 0.0;
      } else {
        // Escalar para respetar vmax por articulación
        double k = 1.0;
        for (int i = 0; i < 3; ++i) {
          if (std::fabs(vt[i]) > vmax_[i] && std::fabs(vt[i]) > 0) {
            const double r = vmax_[i] / std::fabs(vt[i]);
            if (r < k) k = r;
          }
        }
        for (int i = 0; i < 3; ++i) vt[i] *= k;
      }
    } else {
      for (int i = 0; i < 3; ++i) vt[i] = 0.0;
    }
  } else {
    for (int i = 0; i < 3; ++i) vt[i] = vTarget_[i];
  }

  bool anyMoving = false;
  for (int i = 0; i < 3; ++i) {
    // Rampa de velocidad
    const double dv = vt[i] - qd_[i];
    const double maxDv = amax_[i] * dt;
    qd_[i] += clampd(dv, -maxDv, maxDv);
    double qn = q_[i] + qd_[i] * dt;
    // Límites articulares: no se pasa; para ese eje
    if (qn < klim_.min[i] || qn > klim_.max[i]) {
      qn = clampd(qn, klim_.min[i], klim_.max[i]);
      if (qd_[i] != 0.0) lastFault_ = Result::OUT_OF_RANGE;
      qd_[i] = 0.0;
      vTarget_[i] = 0.0;
    }
    q_[i] = qn;
    qref[i] = q_[i];
    qdref[i] = qd_[i];
    if (std::fabs(qd_[i]) > 1e-6 || std::fabs(vt[i]) > 1e-6) anyMoving = true;
  }
  // En jog cartesiano, comprobar la zona prohibida y la singularidad en la nueva posición
  if (mode_ == Mode::JOG_CART) {
    const kin::Joints qn{q_[0], q_[1], q_[2]};
    const kin::Status st = kin::checkJoints(g_, klim_, qn);
    if (st != kin::Status::OK) {
      lastFault_ = fromKin(st);
      for (int i = 0; i < 3; ++i) { vCart_[i] = 0.0; qd_[i] = 0.0; qdref[i] = 0.0; }
      mode_ = Mode::STOPPING;
      stoppingFrom_ = Mode::JOG_CART;
    }
  }
  return anyMoving;
}

bool Planner::step(double dt, double qref[3], double qdref[3]) {
  switch (mode_) {
    case Mode::IDLE:
      for (int i = 0; i < 3; ++i) { qref[i] = q_[i]; qdref[i] = 0.0; }
      return false;

    case Mode::JOINT:
    case Mode::LINEAR: {
      t_ += dt;
      double sdd;
      prof_.sample(t_, &s_, &sd_, &sdd);
      if (mode_ == Mode::JOINT) {
        stepJoint(qref, qdref);
      } else if (!stepLinear(dt, qref, qdref)) {
        return false;
      }
      if (t_ >= prof_.T) {
        mode_ = Mode::IDLE;
        for (int i = 0; i < 3; ++i) { qd_[i] = 0.0; qdref[i] = 0.0; }
        return false;
      }
      return true;
    }

    case Mode::JOG_JOINT:
    case Mode::JOG_CART:
      stepJog(dt, qref, qdref);
      return true;

    case Mode::STOPPING: {
      if (stoppingFrom_ == Mode::JOINT || stoppingFrom_ == Mode::LINEAR) {
        // Decelerar el parámetro de camino con la aceleración del perfil
        const double A = prof_.A > 0 ? prof_.A : 1.0;
        const double nsd = sd_ - A * dt;
        if (nsd <= 0.0) {
          s_ += 0.5 * sd_ * sd_ / A;
          sd_ = 0.0;
        } else {
          s_ += 0.5 * (sd_ + nsd) * dt;
          sd_ = nsd;
        }
        if (s_ > 1.0) s_ = 1.0;
        if (stoppingFrom_ == Mode::JOINT) {
          stepJoint(qref, qdref);
        } else if (!stepLinear(dt, qref, qdref)) {
          return false;
        }
        if (sd_ <= 0.0) {
          mode_ = Mode::IDLE;
          for (int i = 0; i < 3; ++i) { qd_[i] = 0.0; qdref[i] = 0.0; }
          return false;
        }
        return true;
      }
      // Jog: rampa hasta velocidad cero
      for (int i = 0; i < 3; ++i) { vTarget_[i] = 0.0; vCart_[i] = 0.0; }
      const Mode saved = stoppingFrom_;
      mode_ = saved == Mode::JOG_CART ? Mode::JOG_CART : Mode::JOG_JOINT;
      stepJog(dt, qref, qdref);
      bool still = false;
      for (int i = 0; i < 3; ++i) still = still || std::fabs(qd_[i]) > 1e-9;
      if (still) {
        mode_ = Mode::STOPPING;
        stoppingFrom_ = saved;
        return true;
      }
      mode_ = Mode::IDLE;
      return false;
    }
  }
  return false;
}

}  // namespace traj
