// Tests del analizador del protocolo (CommandParser) y del Shell sobre el simulador.
#include <unity.h>

#include <cstring>
#include <string>

#include "CommandParser.h"
#include "SimWorld.h"

void setUp() {}
void tearDown() {}

void test_tokenize_and_id() {
  char b[] = "#12 move j1 45.5\r";
  ParsedLine pl;
  TEST_ASSERT_TRUE(parseLine(b, pl));
  TEST_ASSERT_TRUE(pl.hasId);
  TEST_ASSERT_EQUAL_UINT32(12, pl.id);
  TEST_ASSERT_EQUAL_INT(3, pl.argc);
  TEST_ASSERT_EQUAL_STRING("move", pl.argv[0]);
  TEST_ASSERT_EQUAL_STRING("45.5", pl.argv[2]);
}

void test_comments_and_empty() {
  ParsedLine pl;
  char a[] = "   ";
  char b[] = "# comentario";
  char c[] = "// otro";
  char d[] = "; y otro";
  TEST_ASSERT_FALSE(parseLine(a, pl));
  TEST_ASSERT_FALSE(parseLine(b, pl));
  TEST_ASSERT_FALSE(parseLine(c, pl));
  TEST_ASSERT_FALSE(parseLine(d, pl));
}

void test_bad_id_and_too_many_args() {
  ParsedLine pl;
  char a[] = "#12x ping";
  TEST_ASSERT_TRUE(parseLine(a, pl));
  TEST_ASSERT_EQUAL_INT(-1, pl.argc);
  char b[] = "a b c d e f g h i j k l m n o p q r";
  TEST_ASSERT_TRUE(parseLine(b, pl));
  TEST_ASSERT_EQUAL_INT(-1, pl.argc);
}

void test_numbers_strict() {
  float f;
  long l;
  TEST_ASSERT_TRUE(parseFloat("-12.5", &f));
  TEST_ASSERT_FLOAT_WITHIN(1e-6, -12.5f, f);
  TEST_ASSERT_TRUE(parseFloat("1e2", &f));
  TEST_ASSERT_FALSE(parseFloat("12abc", &f));
  TEST_ASSERT_FALSE(parseFloat("", &f));
  TEST_ASSERT_FALSE(parseFloat("nan", &f));
  TEST_ASSERT_TRUE(parseLong("300", &l));
  TEST_ASSERT_FALSE(parseLong("3.5", &l));
  TEST_ASSERT_EQUAL_INT(0, parseAxis("J1"));
  TEST_ASSERT_EQUAL_INT(3, parseAxis("all"));
  TEST_ASSERT_EQUAL_INT(-1, parseAxis("j4"));
}

void test_line_buffer_overflow() {
  LineBuffer lb;
  for (int i = 0; i < PROTO_LINE_MAX + 10; ++i) TEST_ASSERT_EQUAL(static_cast<int>(LineBuffer::Status::Idle), static_cast<int>(lb.feed('a')));
  TEST_ASSERT_EQUAL(static_cast<int>(LineBuffer::Status::Overrun), static_cast<int>(lb.feed('\n')));
  lb.feed('o');
  lb.feed('k');
  lb.feed('\r');
  TEST_ASSERT_EQUAL(static_cast<int>(LineBuffer::Status::Line), static_cast<int>(lb.feed('\n')));
  TEST_ASSERT_EQUAL_STRING("ok", lb.line());
}

static bool contains(const std::string& s, const char* sub) { return s.find(sub) != std::string::npos; }

void test_shell_responses_and_errors() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  TEST_ASSERT_TRUE(contains(w.cmd("#7 ping"), "#7 ok pong"));
  TEST_ASSERT_TRUE(contains(w.cmd("nada"), "err UNKNOWN_CMD"));
  TEST_ASSERT_TRUE(contains(w.cmd("move j1 10"), "err DISABLED"));
  TEST_ASSERT_TRUE(contains(w.cmd("move j9 10"), "err BAD_ARG"));
  w.cmd("en");
  TEST_ASSERT_TRUE(contains(w.cmd("movej 0 50 60"), "err NOT_HOMED"));
  TEST_ASSERT_TRUE(contains(w.cmd("ik 1000 0 0"), "err UNREACHABLE"));
  TEST_ASSERT_TRUE(contains(w.cmd("set j1 kp -5"), "err OUT_OF_RANGE"));
  TEST_ASSERT_TRUE(contains(w.cmd("set j1 kp 0.05"), "ok kp=0.05"));
  TEST_ASSERT_TRUE(contains(w.cmd("help"), "movel <x> <y> <z>"));
  TEST_ASSERT_TRUE(contains(w.cmd("estop"), "ok"));
  TEST_ASSERT_TRUE(contains(w.cmd("en"), "err ESTOP"));
  TEST_ASSERT_TRUE(contains(w.cmd("clear"), "ok"));
}

void test_arbiter_single_controller() {
  PlantParams p;
  SimWorld w(p);
  w.begin();
  TEST_ASSERT_TRUE(contains(w.cmd("en", CH_USB), "ok"));
  // Otro canal no puede mover ni habilitar, pero sí leer y hacer estop
  TEST_ASSERT_TRUE(contains(w.cmd("en", CH_BT), "err NOT_CONTROLLER"));
  TEST_ASSERT_TRUE(contains(w.cmd("pos", CH_BT), "ok j1="));
  TEST_ASSERT_TRUE(contains(w.cmd("release", CH_USB), "ok"));
  TEST_ASSERT_TRUE(contains(w.cmd("en", CH_BT), "ok"));
  TEST_ASSERT_TRUE(contains(w.cmd("estop", CH_USB), "ok"));
  // Tras 5 s sin órdenes el control se libera
  w.cmd("clear", CH_BT);
  w.runMs(CONTROLLER_IDLE_MS + 200);
  TEST_ASSERT_TRUE(contains(w.cmd("en", CH_USB), "ok"));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_tokenize_and_id);
  RUN_TEST(test_comments_and_empty);
  RUN_TEST(test_bad_id_and_too_many_args);
  RUN_TEST(test_numbers_strict);
  RUN_TEST(test_line_buffer_overflow);
  RUN_TEST(test_shell_responses_and_errors);
  RUN_TEST(test_arbiter_single_controller);
  return UNITY_END();
}
