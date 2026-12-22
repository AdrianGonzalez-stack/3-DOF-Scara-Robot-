// Tests del almacén de puntos (PointStore) y su serialización CSV.
#include <unity.h>

#include <cstdio>
#include <cstring>

#include "PointStore.h"

void setUp() {}
void tearDown() {}

void test_names() {
  TEST_ASSERT_TRUE(PointStore::validName("c1"));
  TEST_ASSERT_TRUE(PointStore::validName("base_pila"));
  TEST_ASSERT_FALSE(PointStore::validName(""));
  TEST_ASSERT_FALSE(PointStore::validName("con espacio"));
  TEST_ASSERT_FALSE(PointStore::validName("demasiado_largo_1"));
  TEST_ASSERT_FALSE(PointStore::validName("a,b"));
}

void test_put_find_overwrite_remove() {
  PointStore ps;
  const double q[3] = {10, 20, 30};
  TEST_ASSERT_TRUE(ps.put("p1", q, true, 45.0f));
  TEST_ASSERT_EQUAL_INT(1, ps.size());
  const double q2[3] = {1, 2, 3};
  TEST_ASSERT_TRUE(ps.put("p1", q2, false, 0));
  TEST_ASSERT_EQUAL_INT(1, ps.size());
  TEST_ASSERT_FLOAT_WITHIN(1e-9, 2.0, ps.find("p1")->q[1]);
  TEST_ASSERT_FALSE(ps.find("p1")->hasGrip);
  TEST_ASSERT_TRUE(ps.rename("p1", "p2"));
  TEST_ASSERT_NULL(ps.find("p1"));
  TEST_ASSERT_TRUE(ps.remove("p2"));
  TEST_ASSERT_EQUAL_INT(0, ps.size());
  TEST_ASSERT_FALSE(ps.remove("p2"));
}

void test_capacity() {
  PointStore ps;
  const double q[3] = {0, 0, 0};
  char n[16];
  for (int i = 0; i < PointStore::CAPACITY; ++i) {
    snprintf(n, sizeof(n), "p%d", i);
    TEST_ASSERT_TRUE(ps.put(n, q, false, 0));
  }
  TEST_ASSERT_FALSE(ps.put("extra", q, false, 0));
}

void test_csv_roundtrip() {
  PointStore a;
  const double q1[3] = {12.5, 100.25, -45.125};
  const double q2[3] = {-90, 12, 0};
  a.put("c1", q1, true, 30.0f);
  a.put("pila", q2, false, 0);
  char buf[1024];
  const int n = a.toCsv(buf, sizeof(buf));
  TEST_ASSERT_TRUE(n > 0);
  PointStore b;
  TEST_ASSERT_EQUAL_INT(2, b.fromCsv(buf));
  TEST_ASSERT_FLOAT_WITHIN(1e-3, -45.125, b.find("c1")->q[2]);
  TEST_ASSERT_TRUE(b.find("c1")->hasGrip);
  TEST_ASSERT_FALSE(b.find("pila")->hasGrip);
}

void test_csv_errors_keep_old_content() {
  PointStore ps;
  const double q[3] = {1, 2, 3};
  ps.put("ok1", q, false, 0);
  int bad = 0;
  TEST_ASSERT_EQUAL_INT(-1, ps.fromCsv("# cabecera\nbien,1,2,3,\nmal,1,dos,3,\n", &bad));
  TEST_ASSERT_EQUAL_INT(3, bad);
  TEST_ASSERT_NOT_NULL(ps.find("ok1"));  // sin cambios
  TEST_ASSERT_EQUAL_INT(1, ps.fromCsv("\r\n# x\nc9,1,2,3\r\n"));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_names);
  RUN_TEST(test_put_find_overwrite_remove);
  RUN_TEST(test_capacity);
  RUN_TEST(test_csv_roundtrip);
  RUN_TEST(test_csv_errors_keep_old_content);
  return UNITY_END();
}
