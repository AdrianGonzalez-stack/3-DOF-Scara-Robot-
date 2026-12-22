// Tests de la cinemática (Kinematics.cpp). Además de los casos a mano, usa los vectores
// compartidos con pytest (kinematics_cases.h, generado desde pc/tests/data/kinematics_cases.json).
#include <unity.h>

#include <cmath>

#include "Kinematics.h"
#include "geometry.h"
#include "kinematics_cases.h"

void setUp() {}
void tearDown() {}

static kin::Geometry geo(bool keep = false) {
  kin::Geometry g;
  g.L1 = GEOM_L1;
  g.L3 = GEOM_L3;
  g.z0 = GEOM_Z0;
  if (keep) {
    g.keepXmin = GEOM_KEEP_XMIN; g.keepXmax = GEOM_KEEP_XMAX;
    g.keepYmin = GEOM_KEEP_YMIN; g.keepYmax = GEOM_KEEP_YMAX; g.keepZ = GEOM_KEEP_Z;
  }
  return g;
}

void test_geometry_matches_cases() {
  TEST_ASSERT_FLOAT_WITHIN(1e-9, CASES_L1, GEOM_L1);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, CASES_L3, GEOM_L3);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, CASES_Z0, GEOM_Z0);
}

void test_fk_hand_cases() {
  const kin::Geometry g = geo();
  // θ1 = 0, θ3 = 0 -> (L1 + L3, 0)
  kin::Pose p = kin::fk(g, kin::Joints{0, 0, 0});
  TEST_ASSERT_FLOAT_WITHIN(1e-9, GEOM_L1 + GEOM_L3, p.x);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 0.0, p.y);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, GEOM_Z0, p.z);
  // θ1 = 90°, θ3 = 0 -> (0, L1 + L3)
  p = kin::fk(g, kin::Joints{90, 0, 0});
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 0.0, p.x);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, GEOM_L1 + GEOM_L3, p.y);
  // θ3 = 180° -> |L1 − L3| sobre el eje del brazo
  p = kin::fk(g, kin::Joints{0, 50, 180});
  TEST_ASSERT_FLOAT_WITHIN(1e-9, GEOM_L1 - GEOM_L3, p.x);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 0.0, p.y);
  TEST_ASSERT_FLOAT_WITHIN(1e-9, GEOM_Z0 + 50, p.z);
  // d2 solo mueve z
  p = kin::fk(g, kin::Joints{30, 123.5, -40});
  TEST_ASSERT_FLOAT_WITHIN(1e-9, GEOM_Z0 + 123.5, p.z);
}

void test_fk_shared_vectors() {
  const kin::Geometry g = geo();
  for (const FkCase& c : FK_CASES) {
    const kin::Pose p = kin::fk(g, kin::Joints{c.q[0], c.q[1], c.q[2]});
    TEST_ASSERT_FLOAT_WITHIN(1e-6, c.p[0], p.x);
    TEST_ASSERT_FLOAT_WITHIN(1e-6, c.p[1], p.y);
    TEST_ASSERT_FLOAT_WITHIN(1e-6, c.p[2], p.z);
  }
}

void test_ik_shared_vectors() {
  const kin::Geometry g = geo();
  for (const IkCase& c : IK_CASES) {
    kin::Joints s[2];
    TEST_ASSERT_EQUAL_INT(2, kin::ikBoth(g, c.p[0], c.p[1], c.p[2], s));
    for (int i = 0; i < 3; ++i) {
      const double a[3] = {s[0].q1, s[0].d2, s[0].q3};
      const double b[3] = {s[1].q1, s[1].d2, s[1].q3};
      TEST_ASSERT_FLOAT_WITHIN(1e-6, c.qPos[i], a[i]);
      TEST_ASSERT_FLOAT_WITHIN(1e-6, c.qNeg[i], b[i]);
    }
  }
}

void test_roundtrip_grid() {
  // FK(IK(p)) con error < 1e-3 mm en una malla de puntos alcanzables, ambos codos
  const kin::Geometry g = geo();
  const double rmin = kin::reachMin(g) + 1.0, rmax = kin::reachMax(g) - 1.0;
  double maxErr = 0;
  for (double r = rmin; r <= rmax; r += 7.3) {
    for (double a = -180; a < 180; a += 11.0) {
      const double x = r * std::cos(a * M_PI / 180), y = r * std::sin(a * M_PI / 180);
      for (double z = -40; z <= 200; z += 60) {
        kin::Joints s[2];
        TEST_ASSERT_EQUAL_INT(2, kin::ikBoth(g, x, y, z, s));
        for (int k = 0; k < 2; ++k) {
          const kin::Pose p = kin::fk(g, s[k]);
          const double e = std::sqrt((p.x - x) * (p.x - x) + (p.y - y) * (p.y - y) + (p.z - z) * (p.z - z));
          if (e > maxErr) maxErr = e;
        }
      }
    }
  }
  TEST_ASSERT_TRUE(maxErr < 1e-3);
}

void test_unreachable_rejected() {
  const kin::Geometry g = geo();
  kin::Limits lim;
  kin::Joints out;
  for (const auto& p : UNREACHABLE_CASES) {
    TEST_ASSERT_EQUAL(static_cast<int>(kin::Status::UNREACHABLE),
                      static_cast<int>(kin::ik(g, lim, p[0], p[1], p[2], kin::Elbow::ANY, kin::Joints{}, &out)));
  }
}

void test_singular_detected() {
  const kin::Geometry g = geo();
  for (const auto& q : SINGULAR_CASES) {
    TEST_ASSERT_TRUE(kin::isSingular(g, kin::Joints{q[0], q[1], q[2]}));
    double v[3] = {10, 0, 0}, qd[3];
    TEST_ASSERT_EQUAL(static_cast<int>(kin::Status::SINGULAR),
                      static_cast<int>(kin::inverseVelocity(g, kin::Joints{q[0], q[1], q[2]}, v, qd)));
  }
  // det = L1·L3·sinθ3
  TEST_ASSERT_FLOAT_WITHIN(1e-6, GEOM_L1 * GEOM_L3, kin::jacobianDet(g, kin::Joints{0, 0, 90}));
  // Punto en el borde exterior: IK singular
  kin::Limits lim;
  kin::Joints out;
  TEST_ASSERT_EQUAL(static_cast<int>(kin::Status::SINGULAR),
                    static_cast<int>(kin::ik(g, lim, GEOM_L1 + GEOM_L3 - 0.001, 0, 0, kin::Elbow::ANY, kin::Joints{}, &out)));
}

void test_elbow_selection_and_limits() {
  const kin::Geometry g = geo();
  kin::Limits lim;
  lim.min[2] = -117; lim.max[2] = 115;
  const kin::Pose p = kin::fk(g, kin::Joints{20, 50, 60});
  kin::Joints out;
  TEST_ASSERT_EQUAL(0, static_cast<int>(kin::ik(g, lim, p.x, p.y, p.z, kin::Elbow::POS, kin::Joints{}, &out)));
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 60.0, out.q3);
  TEST_ASSERT_EQUAL(0, static_cast<int>(kin::ik(g, lim, p.x, p.y, p.z, kin::Elbow::NEG, kin::Joints{}, &out)));
  TEST_ASSERT_FLOAT_WITHIN(1e-6, -60.0, out.q3);
  // ANY elige la más cercana a la posición actual
  TEST_ASSERT_EQUAL(0, static_cast<int>(kin::ik(g, lim, p.x, p.y, p.z, kin::Elbow::ANY, kin::Joints{80, 50, -50}, &out)));
  TEST_ASSERT_TRUE(out.q3 < 0);
  // Fuera de límites articulares
  lim.max[0] = 10;
  lim.min[0] = -10;
  TEST_ASSERT_EQUAL(static_cast<int>(kin::Status::OUT_OF_RANGE),
                    static_cast<int>(kin::ik(g, lim, p.x, p.y, p.z, kin::Elbow::POS, kin::Joints{}, &out)));
}

void test_keepout() {
  const kin::Geometry g = geo(true);
  kin::Limits lim;
  kin::Joints out;
  TEST_ASSERT_EQUAL(static_cast<int>(kin::Status::KEEP_OUT),
                    static_cast<int>(kin::ik(g, lim, 230, 0, 0, kin::Elbow::ANY, kin::Joints{}, &out)));
  TEST_ASSERT_EQUAL(0, static_cast<int>(kin::ik(g, lim, 230, 0, GEOM_KEEP_Z + 1, kin::Elbow::ANY, kin::Joints{}, &out)));
  TEST_ASSERT_EQUAL(0, static_cast<int>(kin::ik(g, lim, 300, 0, 0, kin::Elbow::ANY, kin::Joints{}, &out)));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_geometry_matches_cases);
  RUN_TEST(test_fk_hand_cases);
  RUN_TEST(test_fk_shared_vectors);
  RUN_TEST(test_ik_shared_vectors);
  RUN_TEST(test_roundtrip_grid);
  RUN_TEST(test_unreachable_rejected);
  RUN_TEST(test_singular_detected);
  RUN_TEST(test_elbow_selection_and_limits);
  RUN_TEST(test_keepout);
  return UNITY_END();
}
