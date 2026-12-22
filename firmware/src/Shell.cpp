#include "Shell.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "config.h"
#include "geometry.h"

namespace {
constexpr uint8_t F_RO = 0;       // solo lectura: cualquier canal
constexpr uint8_t F_CTRL = 1;     // necesita el control (árbitro)
constexpr uint8_t F_MANUAL = 2;   // orden manual: no se acepta con un programa en curso
constexpr uint8_t F_ANY = 4;      // siempre aceptada (estop, stop)
}  // namespace

struct Shell::Cmd {
  const char* name;
  Handler fn;
  uint8_t flags;
  const char* usage;
  const char* help;
};

// Tabla de comandos (docs/PROTOCOLO.md se mantiene sincronizado con ella; test_protocol_doc.py lo comprueba)
const Shell::Cmd Shell::COMMANDS[] = {
    {"ping", &Shell::cPing, F_RO, "ping", "comprueba la comunicación"},
    {"ver", &Shell::cVer, F_RO, "ver", "versión del firmware"},
    {"info", &Shell::cInfo, F_RO, "info", "versión, motivo del reset, heap, BT, uptime"},
    {"help", &Shell::cHelp, F_RO, "help", "lista de comandos"},
    {"status", &Shell::cStatus, F_RO, "status", "estado del robot y de cada eje"},
    {"pos", &Shell::cPos, F_RO, "pos", "posición articular y cartesiana"},
    {"enc", &Shell::cEnc, F_RO, "enc", "cuentas crudas de los encoders"},
    {"lim", &Shell::cLim, F_RO, "lim", "estado de los 6 finales de carrera"},
    {"selftest", &Shell::cSelftest, F_RO, "selftest", "comprobaciones sin mover"},
    {"mode", &Shell::cMode, F_RO, "mode", "estado de la máquina de estados"},
    {"en", &Shell::cEn, F_CTRL | F_MANUAL, "en [eje|all]", "habilita (mantiene la posición)"},
    {"dis", &Shell::cDis, F_CTRL, "dis [eje|all]", "deshabilita (motores libres)"},
    {"stop", &Shell::cStop, F_ANY, "stop", "parada con deceleración (detiene programas)"},
    {"estop", &Shell::cEstop, F_ANY, "estop", "parada de emergencia: motores libres"},
    {"clear", &Shell::cClear, F_CTRL, "clear", "borra ESTOP/FAULT -> DISABLED"},
    {"release", &Shell::cRelease, F_ANY, "release", "libera el control del canal"},
    {"pwm", &Shell::cPwm, F_CTRL | F_MANUAL, "pwm <eje> <duty> [ms]", "lazo abierto con caducidad"},
    {"zero", &Shell::cZero, F_CTRL | F_MANUAL, "zero <eje> [valor]", "la posición actual pasa a valer valor"},
    {"home", &Shell::cHome, F_CTRL | F_MANUAL, "home <eje|all>", "homing (all: secuencia segura)"},
    {"cal", &Shell::cCal, F_CTRL | F_MANUAL, "cal <eje> <recorrido>", "calibración MIN-MAX"},
    {"movej", &Shell::cMovej, F_CTRL | F_MANUAL, "movej <j1> <j2> <j3>", "movimiento articular sincronizado"},
    {"movel", &Shell::cMovel, F_CTRL | F_MANUAL, "movel <x> <y> <z>", "movimiento lineal cartesiano"},
    {"move", &Shell::cMove, F_CTRL | F_MANUAL, "move <eje> <pos>", "mueve un eje"},
    {"rel", &Shell::cRel, F_CTRL | F_MANUAL, "rel <eje> <delta>", "movimiento relativo de un eje"},
    {"speed", &Shell::cSpeed, F_CTRL | F_MANUAL, "speed [pct]", "velocidad global 1..100 %"},
    {"jog", &Shell::cJog, F_CTRL | F_MANUAL, "jog <eje> <v>", "jog articular, v en -1..1 (hombre muerto 300 ms)"},
    {"jogc", &Shell::cJogc, F_CTRL | F_MANUAL, "jogc <vx> <vy> <vz>", "jog cartesiano en mm/s"},
    {"hb", &Shell::cHb, F_CTRL, "hb", "latido del hombre muerto"},
    {"fk", &Shell::cFk, F_RO, "fk [j1 j2 j3]", "cinemática directa"},
    {"ik", &Shell::cIk, F_RO, "ik <x> <y> <z> [+|-|auto]", "cinemática inversa"},
    {"p", &Shell::cPoint, F_RO, "p save|go|gol|list|del|put|ren ...", "puntos con nombre"},
    {"prog", &Shell::cProg, F_RO, "prog list|put|cat|run|pause|resume|stop|del|status", "programas"},
    {"stack", &Shell::cStack, F_CTRL | F_MANUAL, "stack <prefijo> <n> <destino> <altCubo> [aprox]", "apila n cubos"},
    {"grip", &Shell::cGrip, F_CTRL | F_MANUAL, "grip <grados|open|close>", "mueve la pinza"},
    {"gripus", &Shell::cGripus, F_CTRL | F_MANUAL, "gripus <us>", "pulso directo al servo"},
    {"gripcfg", &Shell::cGripcfg, F_CTRL | F_MANUAL, "gripcfg <min_deg> <max_deg>", "límites mecánicos de la pinza"},
    {"gripcal", &Shell::cGripcal, F_CTRL | F_MANUAL, "gripcal <us0> <us180>", "calibración de pulsos del servo"},
    {"gripoff", &Shell::cGripoff, F_CTRL | F_MANUAL, "gripoff", "deja de emitir pulsos"},
    {"pid", &Shell::cPid, F_RO, "pid <eje> [kp ki kd]", "ver o ajustar el PID"},
    {"set", &Shell::cSet, F_CTRL | F_MANUAL, "set <eje|grip|geom> <clave> <valor>", "ajusta un parámetro"},
    {"get", &Shell::cGet, F_RO, "get <eje|grip|geom>", "muestra parámetros"},
    {"save", &Shell::cSave, F_CTRL | F_MANUAL, "save", "guarda los parámetros en flash"},
    {"load", &Shell::cLoad, F_CTRL | F_MANUAL, "load", "recarga los parámetros de flash"},
    {"defaults", &Shell::cDefaults, F_CTRL | F_MANUAL, "defaults", "valores por defecto (sin guardar)"},
    {"geom", &Shell::cGeom, F_RO, "geom [clave valor]", "ver o ajustar la geometría"},
    {"params", &Shell::cParams, F_RO, "params", "exporta todos los parámetros como órdenes set"},
    {"stream", &Shell::cStream, F_RO, "stream <ms|off>", "telemetría CSV D,..."},
    {"log", &Shell::cLog, F_RO, "log [n]", "últimos eventos"},
    {"reset", &Shell::cReset, F_CTRL, "reset", "reinicia el controlador"},
};
const size_t Shell::NUM_COMMANDS = sizeof(Shell::COMMANDS) / sizeof(Shell::COMMANDS[0]);

Shell::Shell(Robot& robot, hal::ITransport* transport, uint8_t channel) : r_(robot), t_(transport), ch_(channel) {}

// ---------------------------------------------------------------------------
// Salida
// ---------------------------------------------------------------------------
void Shell::info(const char* fmt, ...) {
  if (outLen_ + 4 >= OUT_CAP) return;
  out_[outLen_++] = '#';
  out_[outLen_++] = ' ';
  va_list ap;
  va_start(ap, fmt);
  const int w = std::vsnprintf(out_ + outLen_, OUT_CAP - outLen_ - 1, fmt, ap);
  va_end(ap);
  if (w > 0) outLen_ += static_cast<size_t>(w) < OUT_CAP - outLen_ - 1 ? static_cast<size_t>(w) : OUT_CAP - outLen_ - 2;
  out_[outLen_++] = '\n';
  out_[outLen_] = '\0';
}

void Shell::raw(const char* s) {
  const size_t n = std::strlen(s);
  if (outLen_ + n + 1 >= OUT_CAP) return;
  std::memcpy(out_ + outLen_, s, n);
  outLen_ += n;
  out_[outLen_] = '\0';
}

void Shell::okData(const char* fmt, ...) {
  if (okLen_ + 2 >= sizeof(okBuf_)) return;
  if (okLen_ > 0) okBuf_[okLen_++] = ' ';
  va_list ap;
  va_start(ap, fmt);
  const int w = std::vsnprintf(okBuf_ + okLen_, sizeof(okBuf_) - okLen_, fmt, ap);
  va_end(ap);
  if (w > 0) {
    okLen_ += static_cast<size_t>(w);
    if (okLen_ >= sizeof(okBuf_)) okLen_ = sizeof(okBuf_) - 1;
  }
}

Err Shell::fail(Err e, const char* msg) {
  std::snprintf(errMsg_, sizeof(errMsg_), "%s", msg ? msg : "");
  return e;
}

void Shell::begin(const ParsedLine& pl) {
  outLen_ = 0;
  out_[0] = '\0';
  okLen_ = 0;
  okBuf_[0] = '\0';
  errMsg_[0] = '\0';
  hasId_ = pl.hasId;
  id_ = pl.id;
}

void Shell::finish(Err e) {
  char line[PROTO_LINE_MAX + 300];
  int n = 0;
  if (hasId_) n = std::snprintf(line, sizeof(line), "#%lu ", static_cast<unsigned long>(id_));
  if (e == Err::OK) {
    n += std::snprintf(line + n, sizeof(line) - n, okLen_ ? "ok %s\n" : "ok\n", okBuf_);
  } else {
    const char* m = errMsg_[0] ? errMsg_ : "";
    n += std::snprintf(line + n, sizeof(line) - n, "err %s%s%s\n", errName(e), m[0] ? " " : "", m);
  }
  raw(line);
}

void Shell::write(const char* s) {
  if (t_ && s) t_->write(s, std::strlen(s));
}

void Shell::flush() {
  if (t_ && outLen_ > 0) t_->write(out_, outLen_);
  outLen_ = 0;
  out_[0] = '\0';
}

// ---------------------------------------------------------------------------
// Bucle
// ---------------------------------------------------------------------------
void Shell::poll() {
  if (!t_) return;
  int guard = 512;  // no acaparar el bucle principal
  while (guard-- > 0 && t_->available() > 0) {
    const int c = t_->read();
    if (c < 0) break;
    const LineBuffer::Status st = lb_.feed(static_cast<char>(c));
    if (st == LineBuffer::Status::Line) {
      if (preHook_ && !uploading_ && preHook_(*this, lb_.line(), preCtx_)) continue;
      processLine(lb_.line());
      flush();
    } else if (st == LineBuffer::Status::Overrun) {
      ParsedLine pl;
      begin(pl);
      fail(Err::TOO_LONG, "max 120 caracteres");
      finish(Err::TOO_LONG);
      flush();
    }
  }
  // Telemetría
  if (streamMs_ > 0) {
    const uint32_t now = r_.clock().millis();
    if (now - lastStream_ >= streamMs_) {
      lastStream_ = now;
      char buf[200];
      int n;
      {
        hal::LockGuard g(r_.lock());
        n = formatTelemetry(r_, buf, sizeof(buf));
      }
      if (n > 0) t_->write(buf, static_cast<size_t>(n));
    }
  }
  if (resetPending_) {
    resetPending_ = false;
    r_.sys().restart();
  }
}

void Shell::processLine(char* line) {
  if (uploading_) {
    // Fin de la subida: una línea con un solo punto
    const char* p = line;
    while (*p == ' ' || *p == '\t') ++p;
    ParsedLine pl;
    if (p[0] == '#' && p[1] >= '0' && p[1] <= '9') {
      char* end = nullptr;
      const unsigned long id = std::strtoul(p + 1, &end, 10);
      while (*end == ' ') ++end;
      if (end[0] == '.' && end[1] == '\0') {
        pl.hasId = true;
        pl.id = static_cast<uint32_t>(id);
        p = end;
      }
    }
    if (p[0] == '.' && (p[1] == '\0' || p[1] == ' ')) {
      uploading_ = false;
      begin(pl);
      Err e = Err::OK;
      if (upOverflow_) {
        e = fail(Err::FULL, "programa > 3 KB");
      } else {
        char msg[48];
        const int bad = ProgramRunner::checkSyntax(upBuf_, msg, sizeof(msg));
        if (bad) {
          char m[64];
          std::snprintf(m, sizeof(m), "linea %d: %s", bad, msg);
          e = fail(Err::SYNTAX, m);
        } else {
          char path[48];
          std::snprintf(path, sizeof(path), "/programs/%s.rbt", upName_);
          hal::LockGuard g(r_.lock());
          if (!r_.fs().writeFile(path, upBuf_, upLen_)) e = fail(Err::FS_ERROR, path);
          else okData("bytes=%u", static_cast<unsigned>(upLen_));
        }
      }
      finish(e);
      return;
    }
    const size_t n = std::strlen(line);
    if (upLen_ + n + 2 >= UPLOAD_CAP) {
      upOverflow_ = true;
    } else {
      std::memcpy(upBuf_ + upLen_, line, n);
      upLen_ += n;
      upBuf_[upLen_++] = '\n';
      upBuf_[upLen_] = '\0';
    }
    return;
  }
  ParsedLine pl;
  if (!parseLine(line, pl)) return;
  begin(pl);
  Err e;
  if (pl.argc < 0) {
    e = fail(Err::BAD_ARG, "demasiados argumentos o id mal formado");
  } else if (pl.argc == 0) {
    e = fail(Err::UNKNOWN_CMD, "");
  } else {
    hal::LockGuard g(r_.lock());
    e = dispatch(pl);
  }
  finish(e);
}

Err Shell::execLine(char* line) {
  ParsedLine pl;
  outLen_ = 0;
  out_[0] = '\0';
  if (!parseLine(line, pl)) return Err::OK;
  begin(pl);
  Err e;
  if (pl.argc <= 0) {
    e = fail(Err::BAD_ARG, "");
  } else {
    hal::LockGuard g(r_.lock());
    e = dispatch(pl);
  }
  finish(e);
  return e;
}

Err Shell::progExec(void* ctx, char* line, char* msg, size_t cap) {
  Shell* s = static_cast<Shell*>(ctx);
  const Err e = s->execLine(line);
  if (e != Err::OK && msg && cap) std::snprintf(msg, cap, "%s", s->errMsg_);
  return e;
}

bool Shell::ctrl() { return r_.acquire(ch_); }

Err Shell::dispatch(ParsedLine& pl) {
  const Cmd* c = nullptr;
  for (size_t i = 0; i < NUM_COMMANDS; ++i) {
    if (strEq(COMMANDS[i].name, pl.argv[0])) {
      c = &COMMANDS[i];
      break;
    }
  }
  if (!c) return fail(Err::UNKNOWN_CMD, pl.argv[0]);
  if (c->flags & F_CTRL) {
    if (ch_ != CH_PROG && (c->flags & F_MANUAL) && r_.runner().running()) return fail(Err::BUSY, "programa en curso");
    if (!ctrl()) {
      char m[48];
      std::snprintf(m, sizeof(m), "controla %s", channelName(r_.controller()));
      return fail(Err::NOT_CONTROLLER, m);
    }
  }
  return (this->*(c->fn))(pl);
}

// ---------------------------------------------------------------------------
// Argumentos
// ---------------------------------------------------------------------------
bool Shell::needArgs(const ParsedLine& pl, int n) {
  if (pl.argc < n) {
    fail(Err::BAD_ARG, "faltan argumentos");
    return false;
  }
  return true;
}

bool Shell::argAxis(const ParsedLine& pl, int i, int* axis, bool allowAll) {
  if (i >= pl.argc) {
    fail(Err::BAD_ARG, "falta el eje");
    return false;
  }
  const int a = parseAxis(pl.argv[i]);
  if (a < 0 || (a == 3 && !allowAll)) {
    fail(Err::BAD_ARG, "eje: j1 j2 j3");
    return false;
  }
  *axis = a;
  return true;
}

bool Shell::argF(const ParsedLine& pl, int i, float* v) {
  if (i >= pl.argc || !parseFloat(pl.argv[i], v)) {
    fail(Err::BAD_ARG, i < pl.argc ? pl.argv[i] : "falta un número");
    return false;
  }
  return true;
}

bool Shell::argD(const ParsedLine& pl, int i, double* v) {
  if (i >= pl.argc || !parseDouble(pl.argv[i], v)) {
    fail(Err::BAD_ARG, i < pl.argc ? pl.argv[i] : "falta un número");
    return false;
  }
  return true;
}

// ---------------------------------------------------------------------------
// Diagnóstico
// ---------------------------------------------------------------------------
Err Shell::cPing(ParsedLine&) {
  okData("pong");
  return Err::OK;
}

Err Shell::cVer(ParsedLine&) {
  okData("fw=%s app=%s", FW_VERSION, APP_NAME);
  return Err::OK;
}

Err Shell::cInfo(ParsedLine&) {
  const uint32_t up = (r_.clock().millis() - r_.bootMs()) / 1000;
  okData("fw=%s app=%s reset=%s heap=%lu bt=%s uptime_s=%lu ctrl=%s ticks=%lu ev_lost=%u", FW_VERSION, APP_NAME,
         r_.sys().resetReason(), static_cast<unsigned long>(r_.sys().freeHeap()), r_.sys().btState(),
         static_cast<unsigned long>(up), channelName(r_.controller()), static_cast<unsigned long>(r_.tickCount()),
         r_.droppedEvents());
  return Err::OK;
}

Err Shell::cHelp(ParsedLine&) {
  for (size_t i = 0; i < NUM_COMMANDS; ++i) info("%-44s %s", COMMANDS[i].usage, COMMANDS[i].help);
  okData("n=%u", static_cast<unsigned>(NUM_COMMANDS));
  return Err::OK;
}

Err Shell::cStatus(ParsedLine&) {
  for (int i = 0; i < NUM_AXES; ++i) {
    Axis& a = r_.axis(i);
    info("%s mode=%s pos=%.3f ref=%.3f duty=%.3f homed=%d min=%d max=%d fault=%s cal=%d", AXIS_NAMES[i],
         axisModeName(a.mode()), static_cast<double>(a.pos()), static_cast<double>(a.ref()),
         static_cast<double>(a.duty()), a.homed() ? 1 : 0, a.limMin() ? 1 : 0, a.limMax() ? 1 : 0,
         axisFaultName(a.lastFault()), a.params().calibrated ? 1 : 0);
  }
  const ProgramRunner& pr = r_.runner();
  okData("state=%s homed=%d,%d,%d ctrl=%s speed=%.0f grip=%s%.1f prog=%s line=%d planner=%s", robotStateName(r_.state()),
         r_.axis(0).homed() ? 1 : 0, r_.axis(1).homed() ? 1 : 0, r_.axis(2).homed() ? 1 : 0,
         channelName(r_.controller()), static_cast<double>(r_.config().geom.speedPct),
         r_.gripper().active() ? "" : "off/", static_cast<double>(r_.gripper().angle()),
         pr.running() ? pr.name() : "-", pr.running() ? pr.line() : 0, traj::modeName(r_.planner().mode()));
  return Err::OK;
}

Err Shell::cPos(ParsedLine&) {
  const kin::Pose p = r_.currentPose();
  okData("j1=%.3f j2=%.3f j3=%.3f x=%.2f y=%.2f z=%.2f", static_cast<double>(r_.axis(0).pos()),
         static_cast<double>(r_.axis(1).pos()), static_cast<double>(r_.axis(2).pos()), p.x, p.y, p.z);
  return Err::OK;
}

Err Shell::cEnc(ParsedLine&) {
  okData("j1=%lld j2=%lld j3=%lld", static_cast<long long>(r_.axis(0).counts()),
         static_cast<long long>(r_.axis(1).counts()), static_cast<long long>(r_.axis(2).counts()));
  return Err::OK;
}

Err Shell::cLim(ParsedLine&) {
  int pressed = 0;
  for (int i = 0; i < NUM_AXES; ++i) {
    Axis& a = r_.axis(i);
    for (int k = 0; k < 2; ++k) {
      LimitSwitch& sw = k == 0 ? a.limitMin() : a.limitMax();
      const int gpio = k == 0 ? AXIS_PINS[i].limMin : AXIS_PINS[i].limMax;
      const char* nm = k == 0 ? LIMIT_MIN_NAMES[i] : LIMIT_MAX_NAMES[i];
      const int conn = sw.probe();
      info("%s %s gpio=%d nombre=\"%s\" pulsado=%d nivel=%d conectado=%s", AXIS_NAMES[i], k == 0 ? "min" : "max", gpio,
           nm, sw.pressed() ? 1 : 0, sw.rawLevel() ? 1 : 0, conn < 0 ? "?" : (conn ? "si" : "NO"));
      pressed += sw.pressed() ? 1 : 0;
    }
  }
  okData("pulsados=%d active_low=%d", pressed, LIMIT_ACTIVE_LOW);
  return Err::OK;
}

Err Shell::cSelftest(ParsedLine&) {
  int pass = 0, failn = 0;
  auto check = [&](bool ok, const char* what) {
    info("%s %s", ok ? "PASS" : "FAIL", what);
    if (ok) ++pass; else ++failn;
  };
  char msg[64];
  check(validateConfig(r_.config(), msg, sizeof(msg)), "parámetros coherentes");
  if (msg[0]) info("  -> %s", msg);
  for (int i = 0; i < NUM_AXES; ++i) {
    Axis& a = r_.axis(i);
    char w[64];
    std::snprintf(w, sizeof(w), "%s: MIN y MAX no pulsados a la vez", AXIS_NAMES[i]);
    check(!(a.limMin() && a.limMax()), w);
    std::snprintf(w, sizeof(w), "%s: finales conectados", AXIS_NAMES[i]);
    check(a.limitMin().probe() != 0 && a.limitMax().probe() != 0, w);
    std::snprintf(w, sizeof(w), "%s: encoder quieto con el motor parado", AXIS_NAMES[i]);
    const bool still = a.duty() != 0.0f || std::fabs(a.countsPerSec()) < STALL_COUNTS_PER_S;
    check(still, w);
  }
  check(r_.fs().ok(), "sistema de ficheros LittleFS montado");
  check(r_.tickCount() > 0, "tarea de control en marcha");
  okData("pass=%d fail=%d", pass, failn);
  return Err::OK;
}

Err Shell::cMode(ParsedLine&) {
  okData("%s", robotStateName(r_.state()));
  return Err::OK;
}

// ---------------------------------------------------------------------------
// Estado
// ---------------------------------------------------------------------------
Err Shell::cEn(ParsedLine& pl) {
  int a = 3;
  if (pl.argc > 1 && !argAxis(pl, 1, &a, true)) return Err::BAD_ARG;
  const Err e = a == 3 ? r_.enableAll() : r_.enableAxis(a);
  return e == Err::OK ? Err::OK : fail(e, "");
}

Err Shell::cDis(ParsedLine& pl) {
  int a = 3;
  if (pl.argc > 1 && !argAxis(pl, 1, &a, true)) return Err::BAD_ARG;
  if (a == 3) r_.disableAll(); else r_.disableAxis(a);
  return Err::OK;
}

Err Shell::cStop(ParsedLine&) {
  r_.stop();
  return Err::OK;
}

Err Shell::cEstop(ParsedLine&) {
  r_.estop();
  return Err::OK;
}

Err Shell::cClear(ParsedLine&) { return r_.clear(); }

Err Shell::cRelease(ParsedLine&) {
  r_.release(ch_);
  return Err::OK;
}

// ---------------------------------------------------------------------------
// Bajo nivel
// ---------------------------------------------------------------------------
Err Shell::cPwm(ParsedLine& pl) {
  int a;
  float duty;
  if (!argAxis(pl, 1, &a, false) || !argF(pl, 2, &duty)) return Err::BAD_ARG;
  if (duty < -1.0f || duty > 1.0f) return fail(Err::BAD_ARG, "duty en -1..1");
  long ms = 0;
  if (pl.argc > 3 && (!parseLong(pl.argv[3], &ms) || ms <= 0)) return fail(Err::BAD_ARG, "ms");
  const Err e = r_.pwm(a, duty, static_cast<uint32_t>(ms));
  if (e == Err::OK) {
    const float maxd = r_.config().axis[a].maxDuty;
    okData("duty=%.3f ms=%ld", static_cast<double>(duty > maxd ? maxd : (duty < -maxd ? -maxd : duty)),
           ms > 0 ? (ms > static_cast<long>(OPEN_LOOP_MAX_MS) ? static_cast<long>(OPEN_LOOP_MAX_MS) : ms)
                  : static_cast<long>(OPEN_LOOP_DEFAULT_MS));
  }
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cZero(ParsedLine& pl) {
  int a;
  float v = 0.0f;
  if (!argAxis(pl, 1, &a, false)) return Err::BAD_ARG;
  if (pl.argc > 2 && !argF(pl, 2, &v)) return Err::BAD_ARG;
  const Err e = r_.zero(a, v);
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cHome(ParsedLine& pl) {
  int a;
  if (!argAxis(pl, 1, &a, true)) return Err::BAD_ARG;
  const Err e = r_.home(a);
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cCal(ParsedLine& pl) {
  int a;
  float travel;
  if (!argAxis(pl, 1, &a, false) || !argF(pl, 2, &travel)) return Err::BAD_ARG;
  if (!(travel > 0.0f)) return fail(Err::BAD_ARG, "recorrido > 0");
  const Err e = r_.calibrate(a, travel);
  return e == Err::OK ? e : fail(e, "");
}

// ---------------------------------------------------------------------------
// Movimiento
// ---------------------------------------------------------------------------
Err Shell::cMovej(ParsedLine& pl) {
  double q[3];
  for (int i = 0; i < 3; ++i) {
    if (!argD(pl, i + 1, &q[i])) return Err::BAD_ARG;
  }
  const Err e = r_.movej(q);
  if (e == Err::OK) okData("t=%.2f", r_.planner().duration());
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cMovel(ParsedLine& pl) {
  double p[3];
  for (int i = 0; i < 3; ++i) {
    if (!argD(pl, i + 1, &p[i])) return Err::BAD_ARG;
  }
  const Err e = r_.movel(p[0], p[1], p[2]);
  if (e == Err::OK) okData("t=%.2f", r_.planner().duration());
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cMove(ParsedLine& pl) {
  int a;
  double v;
  if (!argAxis(pl, 1, &a, false) || !argD(pl, 2, &v)) return Err::BAD_ARG;
  const Err e = r_.moveAxis(a, v);
  if (e == Err::OK) okData("t=%.2f", r_.planner().duration());
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cRel(ParsedLine& pl) {
  int a;
  double v;
  if (!argAxis(pl, 1, &a, false) || !argD(pl, 2, &v)) return Err::BAD_ARG;
  const Err e = r_.moveRel(a, v);
  if (e == Err::OK) okData("t=%.2f", r_.planner().duration());
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cSpeed(ParsedLine& pl) {
  if (pl.argc > 1) {
    float v;
    if (!argF(pl, 1, &v)) return Err::BAD_ARG;
    const Err e = r_.setSpeed(v);
    if (e != Err::OK) return fail(e, "1..100");
  }
  okData("speed=%.0f", static_cast<double>(r_.config().geom.speedPct));
  return Err::OK;
}

Err Shell::cJog(ParsedLine& pl) {
  int a;
  float v;
  if (!argAxis(pl, 1, &a, false) || !argF(pl, 2, &v)) return Err::BAD_ARG;
  if (v < -1.0f || v > 1.0f) return fail(Err::BAD_ARG, "v en -1..1");
  const Err e = r_.jog(a, v);
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cJogc(ParsedLine& pl) {
  float v[3];
  for (int i = 0; i < 3; ++i) {
    if (!argF(pl, i + 1, &v[i])) return Err::BAD_ARG;
  }
  const Err e = r_.jogCart(v);
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cHb(ParsedLine&) {
  r_.heartbeat();
  return Err::OK;
}

// ---------------------------------------------------------------------------
// Cinemática
// ---------------------------------------------------------------------------
Err Shell::cFk(ParsedLine& pl) {
  kin::Joints j;
  if (pl.argc >= 4) {
    if (!argD(pl, 1, &j.q1) || !argD(pl, 2, &j.d2) || !argD(pl, 3, &j.q3)) return Err::BAD_ARG;
  } else {
    j = kin::Joints{r_.axis(0).pos(), r_.axis(1).pos(), r_.axis(2).pos()};
  }
  const kin::Geometry g = r_.geometry();
  const kin::Pose p = kin::fk(g, j);
  okData("x=%.3f y=%.3f z=%.3f phi=%.3f det=%.1f", p.x, p.y, p.z, p.phi, kin::jacobianDet(g, j));
  return Err::OK;
}

Err Shell::cIk(ParsedLine& pl) {
  double p[3];
  for (int i = 0; i < 3; ++i) {
    if (!argD(pl, i + 1, &p[i])) return Err::BAD_ARG;
  }
  kin::Elbow e = kin::Elbow::ANY;
  if (pl.argc > 4) {
    if (std::strcmp(pl.argv[4], "+") == 0) e = kin::Elbow::POS;
    else if (std::strcmp(pl.argv[4], "-") == 0) e = kin::Elbow::NEG;
    else if (!strEq(pl.argv[4], "auto")) return fail(Err::BAD_ARG, "codo: + - auto");
  }
  kin::Joints j;
  const Err r = r_.ikSolve(p[0], p[1], p[2], e, &j);
  if (r != Err::OK) return fail(r, "");
  okData("j1=%.3f j2=%.3f j3=%.3f codo=%s", j.q1, j.d2, j.q3, j.q3 >= 0 ? "+" : "-");
  return Err::OK;
}

// ---------------------------------------------------------------------------
// Puntos
// ---------------------------------------------------------------------------
Err Shell::cPoint(ParsedLine& pl) {
  if (!needArgs(pl, 2)) return Err::BAD_ARG;
  const char* sub = pl.argv[1];
  PointStore& ps = r_.points();
  if (strEq(sub, "list")) {
    for (int i = 0; i < ps.size(); ++i) {
      const Point& p = ps.at(i);
      if (p.hasGrip) info("%s,%.3f,%.3f,%.3f,%.1f", p.name, p.q[0], p.q[1], p.q[2], static_cast<double>(p.grip));
      else info("%s,%.3f,%.3f,%.3f,", p.name, p.q[0], p.q[1], p.q[2]);
    }
    okData("n=%d", ps.size());
    return Err::OK;
  }
  // El resto escribe o mueve: necesita el control
  if (ch_ != CH_PROG && r_.runner().running() && !strEq(sub, "list")) return fail(Err::BUSY, "programa en curso");
  if (!ctrl()) return fail(Err::NOT_CONTROLLER, channelName(r_.controller()));
  if (!needArgs(pl, 3)) return Err::BAD_ARG;
  const char* name = pl.argv[2];
  if (strEq(sub, "save")) {
    const Err e = r_.pointSaveCurrent(name);
    return e == Err::OK ? e : fail(e, name);
  }
  if (strEq(sub, "go") || strEq(sub, "gol")) {
    double dz = 0.0;
    if (pl.argc > 3 && !argD(pl, 3, &dz)) return Err::BAD_ARG;
    const Err e = r_.pointGo(name, dz, strEq(sub, "gol"));
    return e == Err::OK ? e : fail(e, name);
  }
  if (strEq(sub, "del")) {
    if (!ps.remove(name)) return fail(Err::NOT_FOUND, name);
    const Err e = r_.pointsSave();
    return e == Err::OK ? e : fail(e, "points.csv");
  }
  if (strEq(sub, "ren")) {
    if (!needArgs(pl, 4)) return Err::BAD_ARG;
    if (!ps.find(name)) return fail(Err::NOT_FOUND, name);
    if (!ps.rename(name, pl.argv[3])) return fail(Err::BAD_ARG, pl.argv[3]);
    const Err e = r_.pointsSave();
    return e == Err::OK ? e : fail(e, "points.csv");
  }
  if (strEq(sub, "put")) {
    double q[3];
    for (int i = 0; i < 3; ++i) {
      if (!argD(pl, 3 + i, &q[i])) return Err::BAD_ARG;
    }
    float grip = 0.0f;
    const bool hasGrip = pl.argc > 6;
    if (hasGrip && !argF(pl, 6, &grip)) return Err::BAD_ARG;
    if (!PointStore::validName(name)) return fail(Err::BAD_ARG, "nombre: 1..15 [A-Za-z0-9_]");
    if (!ps.put(name, q, hasGrip, grip)) return fail(Err::FULL, "máx. 64 puntos");
    const Err e = r_.pointsSave();
    return e == Err::OK ? e : fail(e, "points.csv");
  }
  return fail(Err::BAD_ARG, "p save|go|gol|list|del|put|ren");
}

// ---------------------------------------------------------------------------
// Programas
// ---------------------------------------------------------------------------
Err Shell::cProg(ParsedLine& pl) {
  if (!needArgs(pl, 2)) return Err::BAD_ARG;
  const char* sub = pl.argv[1];
  ProgramRunner& pr = r_.runner();
  if (strEq(sub, "list")) {
    struct Ctx { Shell* s; } ctx{this};
    const int n = r_.fs().list("/programs", [](const char* name, size_t size, void* c) {
      static_cast<Ctx*>(c)->s->info("%s %u", name, static_cast<unsigned>(size));
    }, &ctx);
    okData("n=%d", n);
    return Err::OK;
  }
  if (strEq(sub, "status")) {
    static const char* names[] = {"IDLE", "RUNNING", "PAUSED", "DONE", "ERROR"};
    okData("state=%s name=%s line=%d err=%s msg=\"%s\"", names[static_cast<int>(pr.state())], pr.name()[0] ? pr.name() : "-",
           pr.line(), errName(pr.lastErr()), pr.lastMsg());
    return Err::OK;
  }
  if (strEq(sub, "cat")) {
    if (!needArgs(pl, 3)) return Err::BAD_ARG;
    static char buf[ProgramRunner::MAX_TEXT];
    if (!r_.loadProgram(pl.argv[2], buf, sizeof(buf))) return fail(Err::NOT_FOUND, pl.argv[2]);
    int n = 0;
    char* p = buf;
    while (*p) {
      char* e = std::strchr(p, '\n');
      if (e) *e = '\0';
      info("%d: %s", ++n, p);
      if (!e) break;
      p = e + 1;
    }
    okData("lines=%d", n);
    return Err::OK;
  }
  // pause / resume / stop: también con un programa en curso
  if (!ctrl()) return fail(Err::NOT_CONTROLLER, channelName(r_.controller()));
  if (strEq(sub, "pause")) {
    if (pr.state() != ProgramRunner::State::RUNNING) return fail(Err::BAD_ARG, "no hay programa en marcha");
    pr.pause();
    r_.stop();  // deceleración del movimiento en curso
    pr.pause();
    r_.emit(EvSrc::PROG, EvCode::PROG_PAUSED, static_cast<float>(pr.line()));
    return Err::OK;
  }
  if (strEq(sub, "resume")) {
    if (pr.state() != ProgramRunner::State::PAUSED) return fail(Err::BAD_ARG, "no está en pausa");
    pr.resume();
    return Err::OK;
  }
  if (strEq(sub, "stop")) {
    r_.stop();
    pr.stop();
    return Err::OK;
  }
  if (ch_ != CH_PROG && pr.running()) return fail(Err::BUSY, "programa en curso");
  if (!needArgs(pl, 3)) return Err::BAD_ARG;
  const char* name = pl.argv[2];
  if (!PointStore::validName(name)) return fail(Err::BAD_ARG, "nombre: 1..15 [A-Za-z0-9_]");
  if (strEq(sub, "run")) {
    if (ch_ == CH_PROG) return fail(Err::BAD_ARG, "usa call dentro de un programa");
    const Err e = r_.progRun(name);
    return e == Err::OK ? e : fail(e, r_.runner().lastMsg()[0] ? r_.runner().lastMsg() : name);
  }
  if (strEq(sub, "del")) {
    char path[48];
    std::snprintf(path, sizeof(path), "/programs/%s.rbt", name);
    if (!r_.fs().exists(path)) return fail(Err::NOT_FOUND, name);
    return r_.fs().remove(path) ? Err::OK : fail(Err::FS_ERROR, path);
  }
  if (strEq(sub, "put")) {
    if (ch_ == CH_PROG || !t_) return fail(Err::BAD_ARG, "solo desde un canal");
    // A partir de aquí cada línea es texto del programa hasta una línea "." (o "#id .")
    uploading_ = true;
    upOverflow_ = false;
    upLen_ = 0;
    upBuf_[0] = '\0';
    std::snprintf(upName_, sizeof(upName_), "%s", name);
    okData("ready");
    return Err::OK;
  }
  return fail(Err::BAD_ARG, "prog list|put|cat|run|pause|resume|stop|del|status");
}

Err Shell::cStack(ParsedLine& pl) {
  if (!needArgs(pl, 5)) return Err::BAD_ARG;
  long n;
  double h, appr = 40.0;
  if (!parseLong(pl.argv[2], &n)) return fail(Err::BAD_ARG, "n");
  if (!argD(pl, 4, &h)) return Err::BAD_ARG;
  if (pl.argc > 5 && !argD(pl, 5, &appr)) return Err::BAD_ARG;
  const Err e = r_.progStack(pl.argv[1], static_cast<int>(n), pl.argv[3], h, appr);
  return e == Err::OK ? e : fail(e, r_.runner().lastMsg());
}

// ---------------------------------------------------------------------------
// Pinza
// ---------------------------------------------------------------------------
Err Shell::cGrip(ParsedLine& pl) {
  if (!needArgs(pl, 2)) return Err::BAD_ARG;
  Err e;
  if (strEq(pl.argv[1], "open")) e = r_.gripOpen(true);
  else if (strEq(pl.argv[1], "close")) e = r_.gripOpen(false);
  else {
    float deg;
    if (!argF(pl, 1, &deg)) return Err::BAD_ARG;
    e = r_.gripAngle(deg);
  }
  okData("deg=%.1f us=%.0f", static_cast<double>(r_.gripper().angle()), static_cast<double>(r_.gripper().pulseUs()));
  return e == Err::OK ? e : fail(e, "recortado a los límites");
}

Err Shell::cGripus(ParsedLine& pl) {
  float us;
  if (!argF(pl, 1, &us)) return Err::BAD_ARG;
  const Err e = r_.gripPulse(us);
  okData("us=%.0f deg=%.1f", static_cast<double>(r_.gripper().pulseUs()), static_cast<double>(r_.gripper().angle()));
  return e == Err::OK ? e : fail(e, "recortado a 400..2600");
}

Err Shell::cGripcfg(ParsedLine& pl) {
  float a, b;
  if (!argF(pl, 1, &a) || !argF(pl, 2, &b)) return Err::BAD_ARG;
  if (a < 0 || b > 180 || a >= b) return fail(Err::BAD_ARG, "0 <= min < max <= 180");
  r_.config().grip.minDeg = a;
  r_.config().grip.maxDeg = b;
  return Err::OK;
}

Err Shell::cGripcal(ParsedLine& pl) {
  float a, b;
  if (!argF(pl, 1, &a) || !argF(pl, 2, &b)) return Err::BAD_ARG;
  if (a < 400 || a > 2600 || b < 400 || b > 2600 || std::fabs(a - b) < 100) return fail(Err::BAD_ARG, "400..2600 us");
  r_.config().grip.us0 = a;
  r_.config().grip.us180 = b;
  return Err::OK;
}

Err Shell::cGripoff(ParsedLine&) {
  r_.gripOff();
  return Err::OK;
}

// ---------------------------------------------------------------------------
// Ajuste
// ---------------------------------------------------------------------------
Err Shell::cPid(ParsedLine& pl) {
  int a;
  if (!argAxis(pl, 1, &a, false)) return Err::BAD_ARG;
  AxisParams& p = r_.config().axis[a];
  if (pl.argc >= 5) {
    if (!ctrl()) return fail(Err::NOT_CONTROLLER, channelName(r_.controller()));
    float kp, ki, kd;
    if (!argF(pl, 2, &kp) || !argF(pl, 3, &ki) || !argF(pl, 4, &kd)) return Err::BAD_ARG;
    if (kp < 0 || ki < 0 || kd < 0) return fail(Err::BAD_ARG, "ganancias >= 0");
    p.kp = kp;
    p.ki = ki;
    p.kd = kd;
  } else if (pl.argc != 2) {
    return fail(Err::BAD_ARG, "pid <eje> [kp ki kd]");
  }
  okData("kp=%.5g ki=%.5g kd=%.5g", static_cast<double>(p.kp), static_cast<double>(p.ki), static_cast<double>(p.kd));
  return Err::OK;
}

namespace {
// Grupo de parámetros: eje (0..2), grip (10) o geom (11)
int paramGroup(const char* s) {
  const int a = parseAxis(s);
  if (a >= 0 && a < 3) return a;
  if (strEq(s, "grip")) return 10;
  if (strEq(s, "geom")) return 11;
  return -1;
}
}  // namespace

Err Shell::cSet(ParsedLine& pl) {
  if (!needArgs(pl, 4)) return Err::BAD_ARG;
  const int grp = paramGroup(pl.argv[1]);
  if (grp < 0) return fail(Err::BAD_ARG, "j1|j2|j3|grip|geom");
  float v;
  if (!argF(pl, 3, &v)) return Err::BAD_ARG;
  const ParamDesc* d;
  void* base;
  if (grp < 3) {
    d = findParam(AXIS_PARAM_TABLE, AXIS_PARAM_COUNT, pl.argv[2]);
    base = &r_.config().axis[grp];
  } else if (grp == 10) {
    d = findParam(GRIP_PARAM_TABLE, GRIP_PARAM_COUNT, pl.argv[2]);
    base = &r_.config().grip;
  } else {
    d = findParam(GEOM_PARAM_TABLE, GEOM_PARAM_COUNT, pl.argv[2]);
    base = &r_.config().geom;
  }
  if (!d) return fail(Err::BAD_ARG, pl.argv[2]);
  if (grp < 3 && r_.busy()) return fail(Err::BUSY, "");
  if (!setParam(base, *d, v)) {
    char m[64];
    std::snprintf(m, sizeof(m), "%s en [%g, %g]", d->key, static_cast<double>(d->minV), static_cast<double>(d->maxV));
    return fail(Err::OUT_OF_RANGE, m);
  }
  okData("%s=%g", d->key, static_cast<double>(getParam(base, *d)));
  return Err::OK;
}

Err Shell::cGet(ParsedLine& pl) {
  if (!needArgs(pl, 2)) return Err::BAD_ARG;
  const int grp = paramGroup(pl.argv[1]);
  if (grp < 0) return fail(Err::BAD_ARG, "j1|j2|j3|grip|geom");
  const ParamDesc* t;
  size_t n;
  const void* base;
  if (grp < 3) { t = AXIS_PARAM_TABLE; n = AXIS_PARAM_COUNT; base = &r_.config().axis[grp]; }
  else if (grp == 10) { t = GRIP_PARAM_TABLE; n = GRIP_PARAM_COUNT; base = &r_.config().grip; }
  else { t = GEOM_PARAM_TABLE; n = GEOM_PARAM_COUNT; base = &r_.config().geom; }
  for (size_t i = 0; i < n; ++i) info("%s=%g  (%s)", t[i].key, static_cast<double>(getParam(base, t[i])), t[i].help);
  okData("n=%u", static_cast<unsigned>(n));
  return Err::OK;
}

Err Shell::cSave(ParsedLine&) {
  const Err e = r_.saveParams();
  return e == Err::OK ? e : fail(e, "NVS");
}

Err Shell::cLoad(ParsedLine&) {
  const Err e = r_.loadParams();
  if (e == Err::NOT_FOUND) return fail(e, "sin datos válidos: valores por defecto");
  return e == Err::OK ? e : fail(e, "");
}

Err Shell::cDefaults(ParsedLine&) {
  if (r_.busy()) return fail(Err::BUSY, "");
  r_.defaults();
  return Err::OK;
}

Err Shell::cGeom(ParsedLine& pl) {
  GeomParams& g = r_.config().geom;
  if (pl.argc >= 3) {
    if (!ctrl()) return fail(Err::NOT_CONTROLLER, channelName(r_.controller()));
    const ParamDesc* d = findParam(GEOM_PARAM_TABLE, GEOM_PARAM_COUNT, pl.argv[1]);
    if (!d) return fail(Err::BAD_ARG, pl.argv[1]);
    float v;
    if (!argF(pl, 2, &v)) return Err::BAD_ARG;
    if (r_.busy()) return fail(Err::BUSY, "");
    if (!setParam(&g, *d, v)) return fail(Err::OUT_OF_RANGE, d->key);
  }
  okData("L1=%.3f L3=%.3f z0=%.3f rmin=%.1f rmax=%.1f keep=[%.0f,%.0f]x[%.0f,%.0f]@z<%.0f", static_cast<double>(g.L1),
         static_cast<double>(g.L3), static_cast<double>(g.z0), kin::reachMin(r_.geometry()), kin::reachMax(r_.geometry()),
         static_cast<double>(g.keepXmin), static_cast<double>(g.keepXmax), static_cast<double>(g.keepYmin),
         static_cast<double>(g.keepYmax), static_cast<double>(g.keepZ));
  return Err::OK;
}

Err Shell::cParams(ParsedLine&) {
  int n = 0;
  for (int a = 0; a < NUM_AXES; ++a) {
    for (size_t i = 0; i < AXIS_PARAM_COUNT; ++i, ++n) {
      info("set %s %s %.7g", AXIS_NAMES[a], AXIS_PARAM_TABLE[i].key,
           static_cast<double>(getParam(&r_.config().axis[a], AXIS_PARAM_TABLE[i])));
    }
  }
  for (size_t i = 0; i < GRIP_PARAM_COUNT; ++i, ++n) {
    info("set grip %s %.7g", GRIP_PARAM_TABLE[i].key, static_cast<double>(getParam(&r_.config().grip, GRIP_PARAM_TABLE[i])));
  }
  for (size_t i = 0; i < GEOM_PARAM_COUNT; ++i, ++n) {
    info("set geom %s %.7g", GEOM_PARAM_TABLE[i].key, static_cast<double>(getParam(&r_.config().geom, GEOM_PARAM_TABLE[i])));
  }
  okData("n=%d", n);
  return Err::OK;
}

Err Shell::cStream(ParsedLine& pl) {
  if (!needArgs(pl, 2)) return Err::BAD_ARG;
  if (strEq(pl.argv[1], "off")) {
    streamMs_ = 0;
    return Err::OK;
  }
  long ms;
  if (!parseLong(pl.argv[1], &ms) || ms < 5 || ms > 10000) return fail(Err::BAD_ARG, "5..10000 ms u off");
  streamMs_ = static_cast<uint32_t>(ms);
  okData("cols=D,t_ms,q1,q2,q3,r1,r2,r3,u1,u2,u3,x,y,z,state");
  return Err::OK;
}

Err Shell::cLog(ParsedLine& pl) {
  long n = Robot::LOG_SIZE;
  if (pl.argc > 1 && (!parseLong(pl.argv[1], &n) || n < 1)) return fail(Err::BAD_ARG, "n");
  const int total = r_.logCount();
  const int from = total > n ? total - static_cast<int>(n) : 0;
  char buf[96];
  for (int i = from; i < total; ++i) {
    const Event& e = r_.logAt(i);
    formatEvent(e, buf, sizeof(buf));
    const size_t L = std::strlen(buf);
    if (L > 0 && buf[L - 1] == '\n') buf[L - 1] = '\0';
    info("%lu %s", static_cast<unsigned long>(e.tMs), buf);
  }
  okData("n=%d", total - from);
  return Err::OK;
}

Err Shell::cReset(ParsedLine&) {
  r_.estop();
  resetPending_ = true;
  return Err::OK;
}

// ---------------------------------------------------------------------------
// Formatos
// ---------------------------------------------------------------------------
int Shell::formatEvent(const Event& e, char* buf, size_t cap) {
  const char* src = evSrcName(e.src);
  const char* nm = evCodeName(e.code);
  const double a = static_cast<double>(e.a), b = static_cast<double>(e.b);
  switch (e.code) {
    case EvCode::STATE:
      return std::snprintf(buf, cap, "evt %s state %s\n", src, robotStateName(static_cast<RobotState>(static_cast<int>(e.a))));
    case EvCode::CTRL_TAKEN:
    case EvCode::CTRL_RELEASED:
    case EvCode::BT_LOST:
      return std::snprintf(buf, cap, "evt %s %s %s\n", src, nm, channelName(static_cast<uint8_t>(e.a)));
    case EvCode::HOME_DONE:
      return std::snprintf(buf, cap, "evt %s %s off=%.3f shift=%.4f\n", src, nm, a, b);
    case EvCode::HOME_FAIL:
    case EvCode::CAL_FAIL:
      return std::snprintf(buf, cap, "evt %s %s reason=%s step=%.0f\n", src, nm, axisFaultName(static_cast<AxisFault>(static_cast<int>(e.a))), b);
    case EvCode::CAL_DONE:
      return std::snprintf(buf, cap, "evt %s %s cpu=%.4f encdir=%.0f\n", src, nm, a, b);
    case EvCode::FAULT:
      return std::snprintf(buf, cap, "evt %s %s reason=%s\n", src, nm, axisFaultName(static_cast<AxisFault>(static_cast<int>(e.a))));
    case EvCode::MOVE_DONE:
      if (e.src == EvSrc::ROBOT) return std::snprintf(buf, cap, "evt %s %s settled=%d\n", src, nm, e.a == 0.0f ? 1 : 0);
      return std::snprintf(buf, cap, "evt %s %s pos=%.3f err=%.3f\n", src, nm, a, b);
    case EvCode::PROG_ERROR:
      return std::snprintf(buf, cap, "evt %s %s line=%.0f err=%s\n", src, nm, a, errName(static_cast<Err>(static_cast<int>(e.b))));
    case EvCode::MOTION_FAULT:
      return std::snprintf(buf, cap, "evt %s %s %s\n", src, nm, traj::resultName(static_cast<traj::Result>(static_cast<int>(e.a))));
    case EvCode::ESTOP:
    case EvCode::WATCHDOG:
    case EvCode::JOG_TIMEOUT:
    case EvCode::HOMEALL_DONE:
    case EvCode::PROG_START:
      return std::snprintf(buf, cap, "evt %s %s\n", src, nm);
    default:
      return std::snprintf(buf, cap, "evt %s %s %.4g %.4g\n", src, nm, a, b);
  }
}

int Shell::formatTelemetry(Robot& r, char* buf, size_t cap) {
  const kin::Pose p = r.currentPose();
  return std::snprintf(buf, cap, "D,%lu,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.2f,%.2f,%.2f,%s\n",
                       static_cast<unsigned long>(r.clock().millis()), static_cast<double>(r.axis(0).pos()),
                       static_cast<double>(r.axis(1).pos()), static_cast<double>(r.axis(2).pos()),
                       static_cast<double>(r.axis(0).ref()), static_cast<double>(r.axis(1).ref()),
                       static_cast<double>(r.axis(2).ref()), static_cast<double>(r.axis(0).duty()),
                       static_cast<double>(r.axis(1).duty()), static_cast<double>(r.axis(2).duty()), p.x, p.y, p.z,
                       robotStateName(r.state()));
}
