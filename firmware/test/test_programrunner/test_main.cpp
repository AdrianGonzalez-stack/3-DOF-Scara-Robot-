// Tests del ejecutor de programas .rbt (loop/endloop, wait, call, errores).
#include <unity.h>

#include <cstring>
#include <map>
#include <string>
#include <vector>

#include "ProgramRunner.h"

void setUp() {}
void tearDown() {}

class FakeHost : public IProgramHost {
 public:
  std::map<std::string, std::string> files;
  std::vector<std::string> executed;
  uint32_t now = 0;
  int busyTicks = 0;      // cada orden deja "ocupado" este número de pasos
  int busyLeft = 0;
  std::string failOn;     // orden que devuelve error

  bool loadProgram(const char* name, char* buf, size_t cap) override {
    auto it = files.find(name);
    if (it == files.end() || it->second.size() + 1 > cap) return false;
    std::memcpy(buf, it->second.c_str(), it->second.size() + 1);
    return true;
  }
  Err execProgramLine(char* line, char* msg, size_t cap) override {
    executed.push_back(line);
    busyLeft = busyTicks;
    if (!failOn.empty() && failOn == line) {
      snprintf(msg, cap, "fallo simulado");
      return Err::OUT_OF_RANGE;
    }
    return Err::OK;
  }
  bool programBusy() override {
    if (busyLeft > 0) { --busyLeft; return true; }
    return false;
  }
  uint32_t programNowMs() override { return now; }
};

static void runToEnd(ProgramRunner& r, FakeHost& h, int maxSteps = 10000) {
  for (int i = 0; i < maxSteps && r.running(); ++i) {
    r.step();
    h.now += 5;
  }
}

void test_simple_sequence_waits_for_motion() {
  FakeHost h;
  h.busyTicks = 3;
  ProgramRunner r(h);
  TEST_ASSERT_EQUAL(static_cast<int>(Err::OK), static_cast<int>(r.startText("t", "movej 0 0 0\n// c\ngrip open\n\nmovel 1 2 3\n")));
  runToEnd(r, h);
  TEST_ASSERT_EQUAL(static_cast<int>(ProgramRunner::State::DONE), static_cast<int>(r.state()));
  TEST_ASSERT_EQUAL(3, static_cast<int>(h.executed.size()));
  TEST_ASSERT_EQUAL_STRING("grip open", h.executed[1].c_str());
}

void test_nested_loops() {
  FakeHost h;
  ProgramRunner r(h);
  r.startText("t", "loop 3\n a\n loop 2\n  b\n endloop\nendloop\nc\n");
  runToEnd(r, h);
  // a b b a b b a b b c
  TEST_ASSERT_EQUAL(10, static_cast<int>(h.executed.size()));
  TEST_ASSERT_EQUAL_STRING("c", h.executed.back().c_str());
}

void test_wait_is_non_blocking() {
  FakeHost h;
  ProgramRunner r(h);
  r.startText("t", "a\nwait 100\nb\n");
  r.step();  // a
  r.step();  // wait
  for (int i = 0; i < 10; ++i) {
    TEST_ASSERT_EQUAL(static_cast<int>(ProgramRunner::StepResult::NOTHING), static_cast<int>(r.step()));
    h.now += 5;
  }
  TEST_ASSERT_EQUAL(1, static_cast<int>(h.executed.size()));
  h.now += 100;
  r.step();
  TEST_ASSERT_EQUAL(2, static_cast<int>(h.executed.size()));
}

void test_call_subprogram() {
  FakeHost h;
  h.files["sub"] = "x\ny\n";
  ProgramRunner r(h);
  r.startText("main", "a\ncall sub\nb\n");
  runToEnd(r, h);
  TEST_ASSERT_EQUAL(4, static_cast<int>(h.executed.size()));
  TEST_ASSERT_EQUAL_STRING("x", h.executed[1].c_str());
  TEST_ASSERT_EQUAL_STRING("b", h.executed[3].c_str());
}

void test_errors() {
  FakeHost h;
  ProgramRunner r(h);
  TEST_ASSERT_EQUAL(static_cast<int>(Err::SYNTAX), static_cast<int>(r.startText("t", "loop 2\na\n")));
  TEST_ASSERT_EQUAL(static_cast<int>(Err::SYNTAX), static_cast<int>(r.startText("t", "endloop\n")));
  TEST_ASSERT_EQUAL(static_cast<int>(Err::SYNTAX), static_cast<int>(r.startText("t", "wait x\n")));
  TEST_ASSERT_EQUAL(static_cast<int>(Err::NOT_FOUND), static_cast<int>(r.start("no_existe")));
  h.failOn = "mal";
  r.startText("t", "a\nmal\nb\n");
  runToEnd(r, h);
  TEST_ASSERT_EQUAL(static_cast<int>(ProgramRunner::State::ERROR), static_cast<int>(r.state()));
  TEST_ASSERT_EQUAL(2, r.line());
  TEST_ASSERT_EQUAL(static_cast<int>(Err::OUT_OF_RANGE), static_cast<int>(r.lastErr()));
  // call a un programa inexistente
  ProgramRunner r2(h);
  r2.startText("t", "call nada\n");
  runToEnd(r2, h);
  TEST_ASSERT_EQUAL(static_cast<int>(Err::NOT_FOUND), static_cast<int>(r2.lastErr()));
}

void test_pause_resume_stop() {
  FakeHost h;
  ProgramRunner r(h);
  r.startText("t", "a\nb\nc\n");
  r.step();
  r.pause();
  for (int i = 0; i < 5; ++i) r.step();
  TEST_ASSERT_EQUAL(1, static_cast<int>(h.executed.size()));
  r.resume();
  r.step();
  TEST_ASSERT_EQUAL(2, static_cast<int>(h.executed.size()));
  r.stop();
  TEST_ASSERT_FALSE(r.running());
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_simple_sequence_waits_for_motion);
  RUN_TEST(test_nested_loops);
  RUN_TEST(test_wait_is_non_blocking);
  RUN_TEST(test_call_subprogram);
  RUN_TEST(test_errors);
  RUN_TEST(test_pause_resume_stop);
  return UNITY_END();
}
