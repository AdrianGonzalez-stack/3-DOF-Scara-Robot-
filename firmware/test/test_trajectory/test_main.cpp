// Tests del planificador de trayectorias (perfil trapezoidal sincronizado, movel, jog, stop).
#include <unity.h>

#include <cmath>

#include "Trajectory.h"
#include "geometry.h"

void setUp() {}
void tearDown() {}

static kin::Geometry geo() {
  kin::Geometry g;
  g.L1 = GEOM_L1;
  g.L3 = GEOM_L3;
  g.z0 = GEOM_Z0;
  return g;  // sin zona prohibida
}

void test_profile_trapezoid_and_triangle() {
  traj::Profile p;
  p.plan(0.5, 1.0);  // V²/A = 0,25 < 1 -> trapecio
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 0.5, p.ta);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 2.5, p.T);
  double s, sd, sdd;
  p.sample(p.T, &s, &sd, &sdd);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 1.0, s);
  p.sample(p.T / 2, &s, &sd, &sdd);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 0.5, s);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 0.5, sd);
  p.plan(10.0, 1.0);  // triangular
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 1.0, p.ta);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 2.0, p.T);
}

void test_joint_move_synchronized_and_limited() {
  traj::Planner pl;
  const double q0[3] = {0, 0, 0}, q1[3] = {90, 20, -30};
  traj::JointLimits lim;
  lim.vmax[0] = 30; lim.vmax[1] = 20; lim.vmax[2] = 30;
  lim.amax[0] = 60; lim.amax[1] = 40; lim.amax[2] = 60;
  pl.reset(q0);
  TEST_ASSERT_EQUAL(static_cast<int>(traj::Result::OK), static_cast<int>(pl.startJoint(q0, q1, lim)));
  double q[3], qd[3], prev[3] = {0, 0, 0};
  double maxV[3] = {0, 0, 0};
  const double dt = 0.005;
  int steps = 0;
  bool active = true;
  while (active && steps < 100000) {
    active = pl.step(dt, q, qd);
    for (int i = 0; i < 3; ++i) {
      if (std::fabs(qd[i]) > maxV[i]) maxV[i] = std::fabs(qd[i]);
      // Todas las articulaciones avanzan en la misma fracción del recorrido
      const double frac = (q[i] - q0[i]) / (q1[i] - q0[i]);
      TEST_ASSERT_FLOAT_WITHIN(1e-9, (q[0] - q0[0]) / (q1[0] - q0[0]), frac);
      prev[i] = q[i];
    }
    ++steps;
  }
  for (int i = 0; i < 3; ++i) {
    TEST_ASSERT_FLOAT_WITHIN(1e-9, q1[i], prev[i]);
    TEST_ASSERT_TRUE(maxV[i] <= lim.vmax[i] + 1e-6);
  }
  // Duración = la de la articulación más lenta (J1: 90° a 30°/s con 60°/s²) = 90/30 + 0,5 = 3,5 s
  TEST_ASSERT_FLOAT_WITHIN(0.011, 3.5, steps * dt);
}

void test_linear_move_is_straight() {
  traj::Planner pl;
  const kin::Geometry g = geo();
  kin::Limits kl;
  traj::JointLimits lim;
  for (int i = 0; i < 3; ++i) { lim.vmax[i] = 1000; lim.amax[i] = 1000; }
  const double q0[3] = {20, 50, 60};
  const kin::Pose p0 = kin::fk(g, kin::Joints{q0[0], q0[1], q0[2]});
  const double x1 = p0.x + 60, y1 = p0.y - 40, z1 = p0.z + 30;
  pl.reset(q0);
  TEST_ASSERT_EQUAL(static_cast<int>(traj::Result::OK),
                    static_cast<int>(pl.startLinear(g, kl, q0, x1, y1, z1, 50, 200, lim)));
  double q[3], qd[3];
  bool active = true;
  int steps = 0;
  double maxDev = 0;
  while (active && steps < 100000) {
    active = pl.step(0.005, q, qd);
    const kin::Pose p = kin::fk(g, kin::Joints{q[0], q[1], q[2]});
    // distancia del punto a la recta p0 -> p1
    const double dx = x1 - p0.x, dy = y1 - p0.y, dz = z1 - p0.z;
    const double L = std::sqrt(dx * dx + dy * dy + dz * dz);
    const double ux = dx / L, uy = dy / L, uz = dz / L;
    const double vx = p.x - p0.x, vy = p.y - p0.y, vz = p.z - p0.z;
    const double t = vx * ux + vy * uy + vz * uz;
    const double ex = vx - t * ux, ey = vy - t * uy, ez = vz - t * uz;
    const double dev = std::sqrt(ex * ex + ey * ey + ez * ez);
    if (dev > maxDev) maxDev = dev;
    ++steps;
  }
  const kin::Pose pe = kin::fk(g, kin::Joints{q[0], q[1], q[2]});
  TEST_ASSERT_FLOAT_WITHIN(1e-6, x1, pe.x);
  TEST_ASSERT_FLOAT_WITHIN(1e-6, y1, pe.y);
  TEST_ASSERT_FLOAT_WITHIN(1e-6, z1, pe.z);
  TEST_ASSERT_TRUE(maxDev < 1e-6);
}

void test_linear_rejects_unreachable_and_singular() {
  traj::Planner pl;
  const kin::Geometry g = geo();
  kin::Limits kl;
  traj::JointLimits lim;
  const double q0[3] = {0, 50, 60};
  pl.reset(q0);
  TEST_ASSERT_EQUAL(static_cast<int>(traj::Result::UNREACHABLE),
                    static_cast<int>(pl.startLinear(g, kl, q0, 500, 0, 0, 50, 100, lim)));
  // Camino que pasa por el brazo totalmente estirado (θ3 = 0): singular
  const double qs[3] = {0, 50, 20};
  pl.reset(qs);
  TEST_ASSERT_EQUAL(static_cast<int>(traj::Result::SINGULAR),
                    static_cast<int>(pl.startLinear(g, kl, qs, GEOM_L1 + GEOM_L3 - 0.01, 0, -40.6 + 50, 50, 100, lim)));
  TEST_ASSERT_FALSE(pl.active());
}

void test_stop_decelerates_on_path() {
  traj::Planner pl;
  const double q0[3] = {0, 0, 0}, q1[3] = {100, 0, 0};
  traj::JointLimits lim;
  lim.vmax[0] = 50; lim.amax[0] = 100;
  pl.reset(q0);
  pl.startJoint(q0, q1, lim);
  double q[3], qd[3];
  for (int i = 0; i < 200; ++i) pl.step(0.005, q, qd);  // 1 s: a velocidad de crucero
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 50.0, qd[0]);
  pl.stop();
  int n = 0;
  double last = q[0];
  while (pl.step(0.005, q, qd) && n < 10000) {
    TEST_ASSERT_TRUE(q[0] >= last - 1e-9);  // nunca retrocede
    last = q[0];
    ++n;
  }
  // Frenada de 50°/s con 100°/s²: 0,5 s y 12,5°
  TEST_ASSERT_FLOAT_WITHIN(0.02, 0.5, n * 0.005);
  TEST_ASSERT_TRUE(q[0] < 100.0);
  TEST_ASSERT_FALSE(pl.active());
}

void test_jog_ramps_and_respects_limits() {
  traj::Planner pl;
  const double q0[3] = {0, 0, 0};
  pl.reset(q0);
  traj::JointLimits lim;
  lim.vmax[0] = 20; lim.amax[0] = 40;
  const double v[3] = {1.0, 0, 0};
  pl.jogJoint(v, lim);
  double q[3], qd[3];
  pl.step(0.005, q, qd);
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 0.2, qd[0]);  // rampa: 40·0,005
  for (int i = 0; i < 400; ++i) pl.step(0.005, q, qd);
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 20.0, qd[0]);
  pl.stop();
  int n = 0;
  while (pl.step(0.005, q, qd) && n < 10000) ++n;
  TEST_ASSERT_FLOAT_WITHIN(0.02, 0.5, n * 0.005);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_profile_trapezoid_and_triangle);
  RUN_TEST(test_joint_move_synchronized_and_limited);
  RUN_TEST(test_linear_move_is_straight);
  RUN_TEST(test_linear_rejects_unreachable_and_singular);
  RUN_TEST(test_stop_decelerates_on_path);
  RUN_TEST(test_jog_ramps_and_respects_limits);
  return UNITY_END();
}
