#include "ProgramRunner.h"

#include <cstdio>
#include <cstring>

namespace {
// Copia la línea lineNo (1..) de text a out. false si no existe.
bool nthLine(const char* text, int lineNo, char* out, size_t cap) {
  int n = 1;
  const char* p = text;
  while (n < lineNo) {
    const char* e = std::strchr(p, '\n');
    if (!e) return false;
    p = e + 1;
    ++n;
  }
  if (*p == '\0' && lineNo > 1) return false;
  const char* e = std::strchr(p, '\n');
  size_t len = e ? static_cast<size_t>(e - p) : std::strlen(p);
  if (len >= cap) len = cap - 1;
  std::memcpy(out, p, len);
  out[len] = '\0';
  while (len > 0 && (out[len - 1] == '\r' || out[len - 1] == ' ' || out[len - 1] == '\t')) out[--len] = '\0';
  return true;
}

int countLines(const char* text) {
  int n = 1;
  for (const char* p = text; *p; ++p) {
    if (*p == '\n' && p[1] != '\0') ++n;
  }
  return n;
}
}  // namespace

int ProgramRunner::checkSyntax(const char* text, char* msg, size_t cap) {
  int depth = 0;
  const int total = countLines(text);
  char buf[PROTO_LINE_MAX + 2];
  for (int i = 1; i <= total; ++i) {
    if (!nthLine(text, i, buf, sizeof(buf))) break;
    ParsedLine pl;
    if (!parseLine(buf, pl)) continue;
    if (pl.argc < 0) {
      std::snprintf(msg, cap, "demasiados argumentos");
      return i;
    }
    if (strEq(pl.argv[0], "loop")) {
      long n = 0;
      if (pl.argc != 2 || !parseLong(pl.argv[1], &n) || n < 1 || n > 10000) {
        std::snprintf(msg, cap, "loop N (1..10000)");
        return i;
      }
      if (++depth > MAX_LOOPS) {
        std::snprintf(msg, cap, "demasiados loops anidados");
        return i;
      }
    } else if (strEq(pl.argv[0], "endloop")) {
      if (--depth < 0) {
        std::snprintf(msg, cap, "endloop sin loop");
        return i;
      }
    } else if (strEq(pl.argv[0], "wait")) {
      long ms = 0;
      if (pl.argc != 2 || !parseLong(pl.argv[1], &ms) || ms < 0 || ms > 600000) {
        std::snprintf(msg, cap, "wait <ms>");
        return i;
      }
    } else if (strEq(pl.argv[0], "call")) {
      if (pl.argc != 2) {
        std::snprintf(msg, cap, "call <programa>");
        return i;
      }
    }
  }
  if (depth != 0) {
    std::snprintf(msg, cap, "loop sin endloop");
    return total;
  }
  if (msg && cap) msg[0] = '\0';
  return 0;
}

Err ProgramRunner::push(const char* name, const char* text) {
  if (depth_ >= MAX_DEPTH) return Err::FULL;
  const size_t len = std::strlen(text);
  if (len >= MAX_TEXT) return Err::FULL;
  Frame& f = frames_[depth_];
  std::memset(f.name, 0, sizeof(f.name));
  std::strncpy(f.name, name, sizeof(f.name) - 1);
  std::memcpy(f.text, text, len + 1);
  f.line = 1;
  f.nLoops = 0;
  ++depth_;
  return Err::OK;
}

Err ProgramRunner::startText(const char* name, const char* text) {
  if (running()) return Err::BUSY;
  char msg[48];
  const int bad = checkSyntax(text, msg, sizeof(msg));
  if (bad) {
    errLine_ = bad;
    std::snprintf(msg_, sizeof(msg_), "linea %d: %s", bad, msg);
    err_ = Err::SYNTAX;
    return Err::SYNTAX;
  }
  depth_ = 0;
  const Err e = push(name, text);
  if (e != Err::OK) return e;
  std::strncpy(lastName_, name, sizeof(lastName_) - 1);
  state_ = State::RUNNING;
  waiting_ = false;
  needSettle_ = false;
  err_ = Err::OK;
  msg_[0] = '\0';
  executed_ = 0;
  return Err::OK;
}

Err ProgramRunner::start(const char* name) {
  if (running()) return Err::BUSY;
  // Se carga directamente en el primer marco (evita otro búfer grande)
  if (!host_.loadProgram(name, frames_[0].text, MAX_TEXT)) return Err::NOT_FOUND;
  static char copy[MAX_TEXT];  // solo hilo principal
  std::strncpy(copy, frames_[0].text, MAX_TEXT - 1);
  copy[MAX_TEXT - 1] = '\0';
  return startText(name, copy);
}

void ProgramRunner::pause() {
  if (state_ == State::RUNNING) state_ = State::PAUSED;
}

void ProgramRunner::resume() {
  if (state_ == State::PAUSED) state_ = State::RUNNING;
}

void ProgramRunner::stop() {
  if (depth_ > 0) std::strncpy(lastName_, frames_[0].name, sizeof(lastName_) - 1);
  depth_ = 0;
  waiting_ = false;
  state_ = State::IDLE;
}

void ProgramRunner::fail(Err e, const char* msg) {
  err_ = e;
  errLine_ = depth_ > 0 ? frames_[depth_ - 1].line : 0;
  // Se recorta a propósito si no cabe
  if (std::snprintf(msg_, sizeof(msg_), "%s", msg ? msg : "") < 0) msg_[0] = '\0';
  if (depth_ > 0) std::strncpy(lastName_, frames_[0].name, sizeof(lastName_) - 1);
  depth_ = 0;
  state_ = State::ERROR;
}

bool ProgramRunner::getLine(const Frame& f, int lineNo, char* out, size_t cap) const {
  return nthLine(f.text, lineNo, out, cap);
}

int ProgramRunner::findEndloop(const Frame& f, int fromLine) const {
  int depth = 0;
  char buf[PROTO_LINE_MAX + 2];
  for (int i = fromLine;; ++i) {
    if (!getLine(f, i, buf, sizeof(buf))) return -1;
    ParsedLine pl;
    if (!parseLine(buf, pl) || pl.argc <= 0) continue;
    if (strEq(pl.argv[0], "loop")) ++depth;
    if (strEq(pl.argv[0], "endloop")) {
      if (depth == 0) return i;
      --depth;
    }
  }
}

ProgramRunner::StepResult ProgramRunner::step() {
  if (state_ != State::RUNNING) return StepResult::NOTHING;
  // Esperar a que termine la orden anterior (movimiento, homing, pinza)
  if (host_.programBusy()) return StepResult::NOTHING;
  if (waiting_) {
    if (static_cast<int32_t>(host_.programNowMs() - waitUntil_) < 0) return StepResult::NOTHING;
    waiting_ = false;
  }
  if (depth_ == 0) {
    state_ = State::DONE;
    return StepResult::FINISHED;
  }
  Frame& f = frames_[depth_ - 1];
  char buf[PROTO_LINE_MAX + 2];
  if (!getLine(f, f.line, buf, sizeof(buf))) {
    // Fin de este marco: volver al llamador
    --depth_;
    if (depth_ == 0) {
      state_ = State::DONE;
      return StepResult::FINISHED;
    }
    return StepResult::NOTHING;
  }
  const int thisLine = f.line;
  char work[PROTO_LINE_MAX + 2];
  std::memcpy(work, buf, sizeof(work));
  ParsedLine pl;
  if (!parseLine(work, pl) || pl.argc == 0) {
    ++f.line;
    return StepResult::NOTHING;
  }
  const char* cmd = pl.argv[0];
  if (strEq(cmd, "loop")) {
    long n = 1;
    parseLong(pl.argv[1], &n);
    if (f.nLoops >= MAX_LOOPS) { fail(Err::SYNTAX, "loops"); return StepResult::FAILED; }
    f.loops[f.nLoops++] = Loop{thisLine + 1, n};
    ++f.line;
    return StepResult::EXECUTED;
  }
  if (strEq(cmd, "endloop")) {
    if (f.nLoops == 0) { fail(Err::SYNTAX, "endloop"); return StepResult::FAILED; }
    Loop& lp = f.loops[f.nLoops - 1];
    if (--lp.remaining > 0) {
      f.line = lp.startLine;
    } else {
      --f.nLoops;
      ++f.line;
    }
    return StepResult::EXECUTED;
  }
  if (strEq(cmd, "wait")) {
    long ms = 0;
    parseLong(pl.argv[1], &ms);
    waitUntil_ = host_.programNowMs() + static_cast<uint32_t>(ms);
    waiting_ = true;
    ++f.line;
    ++executed_;
    return StepResult::EXECUTED;
  }
  if (strEq(cmd, "end")) {
    depth_ = 0;
    state_ = State::DONE;
    return StepResult::FINISHED;
  }
  if (strEq(cmd, "call")) {
    ++f.line;
    if (depth_ >= MAX_DEPTH) { fail(Err::FULL, "call: demasiada profundidad"); return StepResult::FAILED; }
    Frame& nf = frames_[depth_];
    if (!host_.loadProgram(pl.argv[1], nf.text, MAX_TEXT)) { fail(Err::NOT_FOUND, pl.argv[1]); return StepResult::FAILED; }
    char m[48];
    if (checkSyntax(nf.text, m, sizeof(m)) != 0) { fail(Err::SYNTAX, m); return StepResult::FAILED; }
    std::memset(nf.name, 0, sizeof(nf.name));
    std::strncpy(nf.name, pl.argv[1], sizeof(nf.name) - 1);
    nf.line = 1;
    nf.nLoops = 0;
    ++depth_;
    return StepResult::EXECUTED;
  }
  // Orden normal de la consola
  ++f.line;
  char msg[64] = {};
  std::memcpy(work, buf, sizeof(work));
  const Err e = host_.execProgramLine(work, msg, sizeof(msg));
  ++executed_;
  if (e != Err::OK) {
    f.line = thisLine;
    char full[96];
    if (std::snprintf(full, sizeof(full), "%s %s", errName(e), msg) < 0) full[0] = '\0';
    fail(e, full);
    return StepResult::FAILED;
  }
  return StepResult::EXECUTED;
}
