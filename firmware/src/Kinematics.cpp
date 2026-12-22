#include "Kinematics.h"

#include <cmath>

namespace kin {

namespace {
constexpr double PI = 3.14159265358979323846;
constexpr double D2R = PI / 180.0;
constexpr double R2D = 180.0 / PI;
}  // namespace

const char* statusName(Status s) {
  switch (s) {
    case Status::OK: return "OK";
    case Status::UNREACHABLE: return "UNREACHABLE";
    case Status::SINGULAR: return "SINGULAR";
    case Status::OUT_OF_RANGE: return "OUT_OF_RANGE";
    case Status::KEEP_OUT: return "KEEP_OUT";
  }
  return "?";
}

double wrapDeg(double a) {
  a = std::fmod(a + 180.0, 360.0);
  if (a < 0) a += 360.0;
  return a - 180.0 == -180.0 ? 180.0 : a - 180.0;
}

Pose fk(const Geometry& g, const Joints& q) {
  const double t1 = q.q1 * D2R;
  const double t13 = (q.q1 + q.q3) * D2R;
  Pose p;
  p.x = g.L1 * std::cos(t1) + g.L3 * std::cos(t13);
  p.y = g.L1 * std::sin(t1) + g.L3 * std::sin(t13);
  p.z = g.z0 + q.d2;
  p.phi = wrapDeg(q.q1 + q.q3);
  return p;
}

void jacobian(const Geometry& g, const Joints& q, double J[3][3]) {
  const double t1 = q.q1 * D2R;
  const double t13 = (q.q1 + q.q3) * D2R;
  const double s1 = std::sin(t1), c1 = std::cos(t1);
  const double s13 = std::sin(t13), c13 = std::cos(t13);
  J[0][0] = -g.L1 * s1 - g.L3 * s13; J[0][1] = 0.0; J[0][2] = -g.L3 * s13;
  J[1][0] = g.L1 * c1 + g.L3 * c13;  J[1][1] = 0.0; J[1][2] = g.L3 * c13;
  J[2][0] = 0.0;                     J[2][1] = 1.0; J[2][2] = 0.0;
}

double jacobianDet(const Geometry& g, const Joints& q) {
  // det = J00·J12... desarrollado: L1·L3·sinθ3 (ver kinematics_derivation.py)
  return g.L1 * g.L3 * std::sin(q.q3 * D2R);
}

bool isSingular(const Geometry& g, const Joints& q) {
  return std::fabs(std::sin(q.q3 * D2R)) < std::sin(g.singularDeg * D2R);
}

double reachMin(const Geometry& g) { return std::fabs(g.L1 - g.L3); }
double reachMax(const Geometry& g) { return g.L1 + g.L3; }

int ikBoth(const Geometry& g, double x, double y, double z, Joints sol[2]) {
  const double r2 = x * x + y * y;
  double c3 = (r2 - g.L1 * g.L1 - g.L3 * g.L3) / (2.0 * g.L1 * g.L3);
  if (c3 > 1.0 + 1e-12 || c3 < -1.0 - 1e-12) return 0;
  if (c3 > 1.0) c3 = 1.0;
  if (c3 < -1.0) c3 = -1.0;
  const double s3 = std::sqrt(1.0 - c3 * c3);
  const double base = std::atan2(y, x);
  for (int k = 0; k < 2; ++k) {
    const double s = (k == 0) ? s3 : -s3;
    const double t3 = std::atan2(s, c3);
    const double t1 = base - std::atan2(g.L3 * s, g.L1 + g.L3 * c3);
    sol[k].q1 = wrapDeg(t1 * R2D);
    sol[k].q3 = t3 * R2D;
    sol[k].d2 = z - g.z0;
  }
  return 2;
}

bool inKeepOut(const Geometry& g, double x, double y, double z) {
  return x > g.keepXmin && x < g.keepXmax && y > g.keepYmin && y < g.keepYmax && z < g.keepZ;
}

Status checkJoints(const Geometry& g, const Limits& lim, const Joints& q) {
  const double v[3] = {q.q1, q.d2, q.q3};
  for (int i = 0; i < 3; ++i) {
    if (v[i] < lim.min[i] - 1e-9 || v[i] > lim.max[i] + 1e-9) return Status::OUT_OF_RANGE;
  }
  if (isSingular(g, q)) return Status::SINGULAR;
  const Pose p = fk(g, q);
  if (inKeepOut(g, p.x, p.y, p.z)) return Status::KEEP_OUT;
  return Status::OK;
}

Status ik(const Geometry& g, const Limits& lim, double x, double y, double z, Elbow elbow,
          const Joints& current, Joints* out) {
  Joints sol[2];
  if (ikBoth(g, x, y, z, sol) == 0) return Status::UNREACHABLE;
  if (inKeepOut(g, x, y, z)) return Status::KEEP_OUT;
  Status st[2];
  for (int k = 0; k < 2; ++k) {
    // θ1 admite la representación ±360 que caiga dentro de los límites
    Joints& s = sol[k];
    if (s.q1 < lim.min[0]) s.q1 += 360.0;
    if (s.q1 > lim.max[0]) s.q1 -= 360.0;
    st[k] = checkJoints(g, lim, s);
  }
  int pick = -1;
  if (elbow == Elbow::POS) {
    pick = 0;
  } else if (elbow == Elbow::NEG) {
    pick = 1;
  } else {
    const bool ok0 = st[0] == Status::OK, ok1 = st[1] == Status::OK;
    if (ok0 && ok1) {
      const double d0 = std::fabs(sol[0].q1 - current.q1) + std::fabs(sol[0].q3 - current.q3);
      const double d1 = std::fabs(sol[1].q1 - current.q1) + std::fabs(sol[1].q3 - current.q3);
      pick = d0 <= d1 ? 0 : 1;
    } else if (ok0) {
      pick = 0;
    } else if (ok1) {
      pick = 1;
    } else {
      // Ninguna vale: devolver el motivo más informativo (singular > fuera de rango)
      const Status s = (st[0] == Status::SINGULAR || st[1] == Status::SINGULAR) ? Status::SINGULAR : st[0];
      if (out) *out = sol[0];
      return s;
    }
  }
  if (out) *out = sol[pick];
  return st[pick];
}

Status inverseVelocity(const Geometry& g, const Joints& q, const double v[3], double qd[3]) {
  if (isSingular(g, q)) return Status::SINGULAR;
  double J[3][3];
  jacobian(g, q, J);
  // Bloque 2x2 de XY (θ1, θ3) y Z desacoplado
  const double a = J[0][0], b = J[0][2], c = J[1][0], d = J[1][2];
  const double det = a * d - b * c;
  if (std::fabs(det) < 1e-9) return Status::SINGULAR;
  const double w1 = (d * v[0] - b * v[1]) / det;  // rad/s
  const double w3 = (-c * v[0] + a * v[1]) / det;
  qd[0] = w1 * R2D;
  qd[1] = v[2];
  qd[2] = w3 * R2D;
  return Status::OK;
}

}  // namespace kin
