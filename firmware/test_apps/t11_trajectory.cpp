// t11_trajectory: movej / movel con perfil trapezoidal y medida del error de seguimiento.
// Es la aplicación completa (en, home all, movej, movel, speed...) más:
//   t rec            empieza a medir: con cada movimiento se registra a ~100 Hz
//                    T,t_ms,q1,q2,q3,r1,r2,r3,x,y,z  y al terminar (evt robot move_done) imprime
//                    el error de seguimiento máximo y RMS por articulación y del TCP
//   t stop           deja de medir
// Requiere 'en' + 'home all'. Empieza con 'speed 20'.
#include <cmath>

#include "ArduinoCompat.h"

#include "Esp32App.h"

namespace {
Esp32App app;
bool rec = false;
bool moving = false;
uint32_t lastSample = 0;
double maxErr[4] = {0, 0, 0, 0}, sumSq[4] = {0, 0, 0, 0};
uint32_t nSamples = 0;

bool hook(Shell& sh, char* line, void*) {
  ParsedLine pl;
  char copy[PROTO_LINE_MAX + 2];
  snprintf(copy, sizeof(copy), "%s", line);
  if (!parseLine(copy, pl) || pl.argc < 2 || !strEq(pl.argv[0], "t")) return false;
  if (strEq(pl.argv[1], "rec")) {
    rec = true;
    sh.write("# registro ON: lanza movej/movel\n");
  } else if (strEq(pl.argv[1], "stop")) {
    rec = false;
    sh.write("# registro OFF\n");
  } else {
    sh.write("# t rec · t stop\n");
  }
  return true;
}

void report() {
  char buf[220];
  const double n = nSamples ? static_cast<double>(nSamples) : 1.0;
  const int k = snprintf(buf, sizeof(buf),
                         "# seguimiento (n=%lu): max |e| j1=%.3f j2=%.3f j3=%.3f TCP=%.2f mm · RMS j1=%.3f j2=%.3f j3=%.3f TCP=%.2f\n",
                         static_cast<unsigned long>(nSamples), maxErr[0], maxErr[1], maxErr[2], maxErr[3],
                         std::sqrt(sumSq[0] / n), std::sqrt(sumSq[1] / n), std::sqrt(sumSq[2] / n), std::sqrt(sumSq[3] / n));
  if (k > 0) app.writeAll(buf, static_cast<size_t>(k) < sizeof(buf) ? static_cast<size_t>(k) : sizeof(buf) - 1);
  for (int i = 0; i < 4; ++i) maxErr[i] = sumSq[i] = 0;
  nSamples = 0;
}
}  // namespace

void setup() {
  app.setup();
  app.setPreHook(hook, nullptr);
  const char msg[] = "# t11_trajectory: en · home all · speed 20 · t rec · movej/movel · t stop\n";
  app.writeAll(msg, sizeof(msg) - 1);
}

void loop() {
  app.loop();
  if (!rec || millis() - lastSample < 10) return;
  lastSample = millis();
  Robot& r = app.robot();
  char buf[200];
  int n = 0;
  bool busy;
  {
    hal::LockGuard g(r.lock());
    busy = r.busy();
    if (busy) {
      const kin::Geometry geo = r.geometry();
      const kin::Joints qm{r.axis(0).pos(), r.axis(1).pos(), r.axis(2).pos()};
      const kin::Joints qr{r.axis(0).ref(), r.axis(1).ref(), r.axis(2).ref()};
      const kin::Pose pm = kin::fk(geo, qm), pr = kin::fk(geo, qr);
      const double e[4] = {qr.q1 - qm.q1, qr.d2 - qm.d2, qr.q3 - qm.q3,
                           std::sqrt((pr.x - pm.x) * (pr.x - pm.x) + (pr.y - pm.y) * (pr.y - pm.y) + (pr.z - pm.z) * (pr.z - pm.z))};
      for (int i = 0; i < 4; ++i) {
        if (std::fabs(e[i]) > maxErr[i]) maxErr[i] = std::fabs(e[i]);
        sumSq[i] += e[i] * e[i];
      }
      ++nSamples;
      n = snprintf(buf, sizeof(buf), "T,%lu,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.2f,%.2f,%.2f\n", static_cast<unsigned long>(millis()),
                   qm.q1, qm.d2, qm.q3, qr.q1, qr.d2, qr.q3, pm.x, pm.y, pm.z);
    }
  }
  if (n > 0) app.writeAll(buf, static_cast<size_t>(n) < sizeof(buf) ? static_cast<size_t>(n) : sizeof(buf) - 1);
  if (moving && !busy) report();
  moving = busy;
}
