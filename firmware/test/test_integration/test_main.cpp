// Integración: firmware completo (Robot + Shell + Axis + planificador) sobre la planta
// simulada (SimWorld). Mismo código que en el ESP32.
#include <unity.h>

#include <cmath>
#include <cstdio>
#include <string>

#include "SimWorld.h"
#include "geometry.h"

void setUp() {}
void tearDown() {}

static bool has(const std::string& s, const char* sub) { return s.find(sub) != std::string::npos; }

static void homeAll(SimWorld& w) {
  TEST_ASSERT_TRUE(has(w.cmd("en"), "ok"));
  TEST_ASSERT_TRUE(has(w.cmd("home all"), "ok"));
  TEST_ASSERT_TRUE(w.runUntilIdle(180000));
  const std::string ev = w.drainEvents();
  TEST_ASSERT_TRUE(has(ev, "homeall_done"));
  TEST_ASSERT_EQUAL(static_cast<int>(RobotState::READY), static_cast<int>(w.robot().state()));
}

void test_home_all_sequence_and_accuracy() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  homeAll(w);
  // Tras el homing, la posición estimada coincide con la real de la planta
  for (int i = 0; i < NUM_AXES; ++i) {
    const double est = w.robot().axis(i).pos();
    const double real = w.plant().state(i).qLoad;
    TEST_ASSERT_FLOAT_WITHIN(1.0, real, est);
  }
  // Z por encima de la zona de choque de los motores
  TEST_ASSERT_TRUE(w.robot().axis(J2).pos() >= GEOM_D2_MIN_SAFE);
}

void test_movej_movel_reach_target() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  homeAll(w);
  // J1 dentro de la ventana entre los finales de la tapa (D17)
  TEST_ASSERT_TRUE(has(w.cmd("movej 175 100 45"), "ok"));
  TEST_ASSERT_TRUE(w.runUntilIdle(30000));
  w.runMs(3000);  // la carga de J3 aún asienta tras declararse parado (holgura y correa)
  TEST_ASSERT_FLOAT_WITHIN(1.0, 175.0, w.plant().state(J1).qLoad);
  TEST_ASSERT_FLOAT_WITHIN(1.5, 100.0, w.plant().state(J2).qLoad);
  TEST_ASSERT_FLOAT_WITHIN(1.0, 45.0, w.plant().state(J3).qLoad);
  TEST_ASSERT_TRUE(has(w.cmd("movel -300 -120 60"), "ok"));
  TEST_ASSERT_TRUE(w.runUntilIdle(30000));
  const kin::Pose pz = w.robot().currentPose();
  TEST_ASSERT_FLOAT_WITHIN(3.0, -300.0, pz.x);
  TEST_ASSERT_FLOAT_WITHIN(3.0, -120.0, pz.y);
  TEST_ASSERT_FLOAT_WITHIN(2.0, 60.0, pz.z);
  // Rechazos
  TEST_ASSERT_TRUE(has(w.cmd("movel -900 0 50"), "err UNREACHABLE"));
  TEST_ASSERT_TRUE(has(w.cmd("movej 175 50 160"), "err OUT_OF_RANGE"));
  TEST_ASSERT_TRUE(has(w.cmd("movej 30 50 45"), "err OUT_OF_RANGE"));  // J1 fuera de la ventana
  TEST_ASSERT_TRUE(has(w.cmd("movel -120 -170 0"), "err KEEP_OUT"));  // sobre la base a baja altura
}

void test_teach_points_and_stack_program() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  homeAll(w);
  // Enseñar: c1, c2 (cubos) y pila (destino) con p put (como haría la GUI)
  TEST_ASSERT_TRUE(has(w.cmd("p put c1 162.431 20 31.767"), "ok"));
  TEST_ASSERT_TRUE(has(w.cmd("p put c2 177.936 20 57.430"), "ok"));
  TEST_ASSERT_TRUE(has(w.cmd("p put pila 170.190 20 44.048"), "ok"));
  TEST_ASSERT_TRUE(has(w.cmd("p list"), "n=3"));
  TEST_ASSERT_TRUE(has(w.cmd("stack c 2 pila 25 40"), "ok"));
  TEST_ASSERT_TRUE(w.runUntilIdle(300000));
  const std::string ev = w.drainEvents();
  TEST_ASSERT_TRUE(has(ev, "evt prog done"));
  TEST_ASSERT_FALSE(has(ev, "evt prog error"));
  // Termina sobre el destino, en la altura del 2º cubo + aproximación
  const Point* d = w.robot().points().find("pila");
  TEST_ASSERT_NOT_NULL(d);
  TEST_ASSERT_FLOAT_WITHIN(1.5, d->q[1] + 25 + 40, w.plant().state(J2).qLoad);
}

void test_program_file_and_error_reporting() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  w.fs().put("/programs/demo.rbt", "loop 2\nmove j1 170\nmove j1 180\nendloop\nmove j3 999\n");
  homeAll(w);
  TEST_ASSERT_TRUE(has(w.cmd("prog run demo"), "ok"));
  TEST_ASSERT_TRUE(has(w.cmd("move j1 175"), "err BUSY"));  // manual con programa en marcha
  w.runUntilIdle(120000);
  const std::string ev = w.drainEvents();
  TEST_ASSERT_TRUE(has(ev, "evt prog error line=5 err=OUT_OF_RANGE"));
}

void test_deadman_stops_jog() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  homeAll(w);
  TEST_ASSERT_TRUE(has(w.cmd("jog j1 0.5"), "ok"));
  w.runMs(200);
  TEST_ASSERT_TRUE(w.robot().planner().active());
  w.runMs(DEADMAN_MS + 600);  // sin latidos: parada
  TEST_ASSERT_FALSE(w.robot().planner().active());
  TEST_ASSERT_TRUE(has(w.drainEvents(), "jog_timeout"));
  // Con latidos sigue moviéndose
  w.cmd("jog j1 -0.5");
  for (int i = 0; i < 10; ++i) {
    w.runMs(100);
    w.cmd("hb");
  }
  TEST_ASSERT_TRUE(w.robot().planner().active());
  w.cmd("stop");
  w.runMs(1000);
  TEST_ASSERT_FALSE(w.robot().planner().active());
}

void test_estop_coasts_and_requires_clear() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  homeAll(w);
  w.cmd("movej 185 150 -60");
  w.runMs(300);
  w.cmd("estop", CH_BT);  // desde otro canal: siempre aceptado
  w.runMs(20);
  for (int i = 0; i < NUM_AXES; ++i) TEST_ASSERT_EQUAL(static_cast<int>(AxisMode::DISABLED), static_cast<int>(w.robot().axis(i).mode()));
  TEST_ASSERT_TRUE(has(w.cmd("movej 0 50 0"), "err ESTOP"));
  TEST_ASSERT_TRUE(has(w.cmd("clear"), "ok"));
  w.runMs(20);
  TEST_ASSERT_EQUAL(static_cast<int>(RobotState::DISABLED), static_cast<int>(w.robot().state()));
}

void test_unexpected_limit_stops_motion() {
  PlantParams p;
  p.ax[J1].swMax = 185.0;  // final "mal colocado": salta antes de lo esperado
  SimWorld w(p);
  w.begin();
  w.robot().setAllowNoHome(true);
  w.cmd("en");
  w.cmd("zero j1 175");    // = q0 de la planta
  w.cmd("zero j2 100");
  w.cmd("zero j3 60");
  TEST_ASSERT_TRUE(has(w.cmd("move j1 192"), "ok"));
  w.runUntilIdle(20000);
  const std::string ev = w.drainEvents();
  TEST_ASSERT_TRUE(has(ev, "evt j1 limit_max"));
  TEST_ASSERT_TRUE(w.plant().state(J1).qLoad < 189.0);  // no llega al tope mecánico (+3)
}

void test_stall_detected_on_hard_stop() {
  PlantParams p;
  p.ax[J1].swMin = -105;      // final "más allá" del tope: nunca actúa
  p.ax[J1].hardMargin = -5;   // tope mecánico en -100
  p.ax[J1].q0 = -95;
  SimWorld w(p);
  w.begin();
  w.cmd("en j1");
  // El tope mecánico está en -100 (-400+300)
  w.cmd("pwm j1 -0.4 2000");
  w.runMs(2500);
  TEST_ASSERT_TRUE(has(w.drainEvents(), "evt j1 stall"));
  TEST_ASSERT_EQUAL(static_cast<int>(RobotState::FAULT), static_cast<int>(w.robot().state()));
}

// Homing con un final que no conmuta: debe saltar el calado enseguida, no esperar al tiempo límite de la fase
void test_homing_stalls_when_switch_never_trips() {
  PlantParams p;
  p.ax[J1].swMin = -105;      // final "más allá" del tope: nunca actúa
  p.ax[J1].hardMargin = -5;   // tope mecánico en -100
  p.ax[J1].q0 = -95;
  SimWorld w(p);
  w.begin();
  w.cmd("en j1");
  TEST_ASSERT_TRUE(has(w.cmd("home j1"), "ok"));
  w.runMs(8000);
  const std::string ev = w.drainEvents();
  TEST_ASSERT_TRUE(has(ev, "evt j1 stall"));
  TEST_ASSERT_FALSE(has(ev, "home_fail"));
}

// Z lento (como el real: más de 30 s de final a final): cal j2 termina; antes cortaba el tiempo límite de 30 s
void test_slow_z_calibration_outlasts_30s() {
  PlantParams p;
  p.ax[J2].leadMm = 2.0;      // 4 veces más lento que el husillo del simulador
  SimWorld w(p);
  w.begin();
  w.cmd("en j2");
  TEST_ASSERT_TRUE(has(w.cmd("cal j2 246.6"), "ok"));
  std::string ev;
  int secs = 0;
  for (; secs < 400 && !has(ev, "cal_done") && !has(ev, "cal_fail") && !has(ev, "stall"); ++secs) {
    w.runMs(1000);
    ev += w.drainEvents();
  }
  TEST_ASSERT_TRUE_MESSAGE(has(ev, "cal_done"), ev.c_str());
  char msg[32];
  std::snprintf(msg, sizeof msg, "secs=%d", secs);
  TEST_ASSERT_TRUE_MESSAGE(secs > 40, msg);
  TEST_ASSERT_TRUE(secs < 2 * 180);
}

// Un eje parado unas décimas fuera de su límite blando no debe bloquear el movimiento de otro eje
void test_move_axis_tolerates_other_axis_just_outside_limit() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  homeAll(w);
  const float j2 = w.robot().axis(J2).pos();
  char cmd[48];
  std::snprintf(cmd, sizeof cmd, "set j2 softmin %.3f", static_cast<double>(j2 + 0.09f));  // Z queda 0,09 mm por debajo
  TEST_ASSERT_TRUE(has(w.cmd(cmd), "ok"));
  const float j1 = w.robot().axis(J1).pos();
  std::snprintf(cmd, sizeof cmd, "move j1 %.2f", static_cast<double>(j1 + 3.0f));
  TEST_ASSERT_TRUE_MESSAGE(has(w.cmd(cmd), "ok"), "move j1 rechazado");
  TEST_ASSERT_TRUE(w.runUntilIdle(20000));
  TEST_ASSERT_FLOAT_WITHIN(0.5, j1 + 3.0f, w.robot().axis(J1).pos());
}

// Final de home con el cable suelto (entrada al aire): el homing no debe empezar ni mover el eje
void test_homing_refused_when_home_switch_disconnected() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  w.setLimitConnected(2 * J1, false);   // J1 min
  w.cmd("en j1");
  const float q0 = w.robot().axis(J1).pos();
  w.cmd("home j1");
  w.runMs(2000);
  TEST_ASSERT_TRUE(has(w.drainEvents(), "no_switch"));
  TEST_ASSERT_FLOAT_WITHIN(0.01, q0, w.robot().axis(J1).pos());
  TEST_ASSERT_FALSE(w.robot().axis(J1).homed());
}

// Z arranca pisando el final superior: el homing baja igualmente (antes fallaba con wrong_dir)
void test_homing_starts_from_opposite_switch() {
  PlantParams p;
  p.ax[J2].q0 = p.ax[J2].swMax + 0.5;
  SimWorld w(p);
  w.begin();
  w.cmd("en j2");
  TEST_ASSERT_TRUE(has(w.cmd("home j2"), "ok"));
  w.runMs(120000);
  const std::string ev = w.drainEvents();
  TEST_ASSERT_FALSE_MESSAGE(has(ev, "wrong_dir"), ev.c_str());
  TEST_ASSERT_TRUE(w.robot().axis(J2).homed());
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_home_all_sequence_and_accuracy);
  RUN_TEST(test_movej_movel_reach_target);
  RUN_TEST(test_teach_points_and_stack_program);
  RUN_TEST(test_program_file_and_error_reporting);
  RUN_TEST(test_deadman_stops_jog);
  RUN_TEST(test_estop_coasts_and_requires_clear);
  RUN_TEST(test_unexpected_limit_stops_motion);
  RUN_TEST(test_stall_detected_on_hard_stop);
  RUN_TEST(test_homing_stalls_when_switch_never_trips);
  RUN_TEST(test_slow_z_calibration_outlasts_30s);
  RUN_TEST(test_move_axis_tolerates_other_axis_just_outside_limit);
  RUN_TEST(test_homing_refused_when_home_switch_disconnected);
  RUN_TEST(test_homing_starts_from_opposite_switch);
  return UNITY_END();
}
