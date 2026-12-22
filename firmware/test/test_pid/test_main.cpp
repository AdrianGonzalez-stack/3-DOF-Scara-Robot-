// Tests del PID propio (clase Pid, C++ puro).
#include <unity.h>

#include <cmath>

#include "Pid.h"

void setUp() {}
void tearDown() {}

static PidConfig cfg(float kp, float ki, float kd) {
  PidConfig c;
  c.kp = kp;
  c.ki = ki;
  c.kd = kd;
  c.outMax = 1.0f;
  c.iMax = 0.5f;
  c.deadband = 0.0f;
  c.minDuty = 0.0f;
  return c;
}

void test_proportional() {
  Pid p(cfg(0.1f, 0, 0));
  p.reset(0);
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 0.5f, p.update(5.0f, 0.0f, 0.005f));
  TEST_ASSERT_FLOAT_WITHIN(1e-6, -0.2f, p.update(-2.0f, 0.0f, 0.005f));
}

void test_saturation() {
  Pid p(cfg(1.0f, 0, 0));
  PidConfig c = p.config();
  c.outMax = 0.4f;
  p.setConfig(c);
  p.reset(0);
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 0.4f, p.update(100.0f, 0.0f, 0.005f));
  TEST_ASSERT_TRUE(p.saturated());
  TEST_ASSERT_FLOAT_WITHIN(1e-6, -0.4f, p.update(-100.0f, 0.0f, 0.005f));
}

void test_integral_accumulates() {
  Pid p(cfg(0, 1.0f, 0));
  p.reset(0);
  float u = 0;
  for (int i = 0; i < 100; ++i) u = p.update(0.1f, 0.0f, 0.01f);  // ∫ = 1·0,1·1 s = 0,1
  TEST_ASSERT_FLOAT_WITHIN(1e-3, 0.1f, u);
}

void test_antiwindup() {
  // Saturado mucho tiempo: el integrador no debe crecer sin límite
  PidConfig c = cfg(1.0f, 10.0f, 0);
  c.outMax = 0.3f;
  c.iMax = 0.25f;
  Pid p(c);
  p.reset(0);
  for (int i = 0; i < 1000; ++i) p.update(100.0f, 0.0f, 0.005f);
  TEST_ASSERT_TRUE(std::fabs(p.integral()) <= 0.25f + 1e-6f);
  // Al invertirse el error, la salida debe cambiar de signo enseguida (sin "wind-up")
  float u = 0;
  for (int i = 0; i < 5; ++i) u = p.update(-1.0f, 0.0f, 0.005f);
  TEST_ASSERT_TRUE(u < 0.0f);
}

void test_derivative_on_measurement_no_kick() {
  // Cambio brusco de referencia con la medida quieta: el término D no da pico
  Pid p(cfg(0, 0, 1.0f));
  p.reset(0);
  p.update(0.0f, 0.0f, 0.005f);
  const float u = p.update(50.0f, 0.0f, 0.005f);
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 0.0f, u);
  // Si la medida sube, D frena (signo negativo)
  const float u2 = p.update(50.0f, 1.0f, 0.005f);
  TEST_ASSERT_TRUE(u2 < 0.0f);
}

void test_deadband_and_feedforward() {
  PidConfig c = cfg(1.0f, 1.0f, 0);
  c.deadband = 0.5f;
  Pid p(c);
  p.reset(0);
  // Dentro de la zona muerta solo queda el feedforward y no se integra
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 0.07f, p.update(0.3f, 0.0f, 0.01f, 0.07f));
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 0.0f, p.integral());
}

void test_friction_compensation() {
  PidConfig c = cfg(0.01f, 0, 0);
  c.minDuty = 0.1f;
  Pid p(c);
  p.reset(0);
  TEST_ASSERT_FLOAT_WITHIN(1e-6, 0.11f, p.update(1.0f, 0.0f, 0.01f));
  TEST_ASSERT_FLOAT_WITHIN(1e-6, -0.11f, p.update(-1.0f, 0.0f, 0.01f));
}

void test_closed_loop_first_order_plant() {
  // Planta de 1er orden (velocidad ∝ u) en lazo cerrado: converge a la referencia sin oscilar mucho
  Pid p(cfg(2.0f, 0.5f, 0.0f));
  p.reset(0);
  float y = 0.0f;
  float maxY = 0.0f;
  for (int i = 0; i < 2000; ++i) {
    const float u = p.update(1.0f, y, 0.005f);
    y += 2.0f * u * 0.005f;
    if (y > maxY) maxY = y;
  }
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 1.0f, y);
  TEST_ASSERT_TRUE(maxY < 1.2f);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_proportional);
  RUN_TEST(test_saturation);
  RUN_TEST(test_integral_accumulates);
  RUN_TEST(test_antiwindup);
  RUN_TEST(test_derivative_on_measurement_no_kick);
  RUN_TEST(test_deadband_and_feedforward);
  RUN_TEST(test_friction_compensation);
  RUN_TEST(test_closed_loop_first_order_plant);
  return UNITY_END();
}
