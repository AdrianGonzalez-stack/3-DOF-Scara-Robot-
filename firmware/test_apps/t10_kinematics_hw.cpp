// t10_kinematics_hw: cinemática con el robot real. Es la aplicación completa (todos los
// comandos del protocolo: en, home all, dis, ik, movej...) más estos comandos de prueba:
//   t live [ms]       FK en vivo (θ1, d2, θ3 -> x, y, z) cada ms (200 por defecto); repetir para parar.
//                     Con 'dis' los motores quedan libres: mueve el brazo A MANO y compara con una regla.
//   t ikgo x y z      calcula la IK y, tras confirmar con "t si", hace movej al punto
//   t mark <nombre>   anota la posición actual con un nombre (para el informe)
// Requiere 'en' + 'home all' antes (la FK necesita las posiciones absolutas).
#include "ArduinoCompat.h"

#include "Esp32App.h"

namespace {
Esp32App app;
uint32_t liveMs = 0;
uint32_t lastLive = 0;
bool pendingIk = false;
double ikQ[3] = {0, 0, 0};

bool hook(Shell& sh, char* line, void*) {
  ParsedLine pl;
  char copy[PROTO_LINE_MAX + 2];
  snprintf(copy, sizeof(copy), "%s", line);
  if (!parseLine(copy, pl) || pl.argc < 2 || !strEq(pl.argv[0], "t")) return false;
  char out[200];
  Robot& r = app.robot();
  if (strEq(pl.argv[1], "live")) {
    long ms = 200;
    if (pl.argc > 2) parseLong(pl.argv[2], &ms);
    liveMs = liveMs ? 0 : static_cast<uint32_t>(ms < 50 ? 50 : ms);
    snprintf(out, sizeof(out), "# FK en vivo %s\n", liveMs ? "ON" : "OFF");
  } else if (strEq(pl.argv[1], "ikgo") && pl.argc >= 5) {
    double p[3];
    if (!parseDouble(pl.argv[2], &p[0]) || !parseDouble(pl.argv[3], &p[1]) || !parseDouble(pl.argv[4], &p[2])) return false;
    kin::Joints j;
    Err e;
    {
      hal::LockGuard g(r.lock());
      e = r.ikSolve(p[0], p[1], p[2], kin::Elbow::ANY, &j);
    }
    if (e != Err::OK) {
      snprintf(out, sizeof(out), "err %s\n", errName(e));
    } else {
      ikQ[0] = j.q1; ikQ[1] = j.d2; ikQ[2] = j.q3;
      pendingIk = true;
      snprintf(out, sizeof(out), "# IK -> j1=%.2f j2=%.2f j3=%.2f. Confirma con 't si'\n", j.q1, j.d2, j.q3);
    }
  } else if (strEq(pl.argv[1], "si") && pendingIk) {
    pendingIk = false;
    Err e;
    {
      hal::LockGuard g(r.lock());
      e = r.acquire(sh.channel()) ? r.movej(ikQ) : Err::NOT_CONTROLLER;
    }
    snprintf(out, sizeof(out), e == Err::OK ? "ok\n" : "err %s\n", errName(e));
  } else if (strEq(pl.argv[1], "mark") && pl.argc > 2) {
    hal::LockGuard g(r.lock());
    const kin::Pose p = r.currentPose();
    snprintf(out, sizeof(out), "M,%s,%.3f,%.3f,%.3f,%.2f,%.2f,%.2f\n", pl.argv[2], static_cast<double>(r.axis(0).pos()),
             static_cast<double>(r.axis(1).pos()), static_cast<double>(r.axis(2).pos()), p.x, p.y, p.z);
  } else {
    snprintf(out, sizeof(out), "# t live [ms] · t ikgo x y z · t si · t mark <nombre>\n");
  }
  sh.write(out);
  return true;
}
}  // namespace

void setup() {
  app.setup();
  app.setPreHook(hook, nullptr);
  const char msg[] = "# t10_kinematics_hw: en · home all · dis · t live · t ikgo x y z · t mark <n>\n";
  app.writeAll(msg, sizeof(msg) - 1);
}

void loop() {
  app.loop();
  if (liveMs && millis() - lastLive >= liveMs) {
    lastLive = millis();
    char buf[160];
    Robot& r = app.robot();
    int n;
    {
      hal::LockGuard g(r.lock());
      const kin::Pose p = r.currentPose();
      n = snprintf(buf, sizeof(buf), "K,%lu,%.3f,%.3f,%.3f,%.2f,%.2f,%.2f,homed=%d%d%d\n", static_cast<unsigned long>(millis()),
                   static_cast<double>(r.axis(0).pos()), static_cast<double>(r.axis(1).pos()),
                   static_cast<double>(r.axis(2).pos()), p.x, p.y, p.z, r.axis(0).homed(), r.axis(1).homed(),
                   r.axis(2).homed());
    }
    if (n > 0) app.writeAll(buf, static_cast<size_t>(n) < sizeof(buf) ? static_cast<size_t>(n) : sizeof(buf) - 1);
  }
}
