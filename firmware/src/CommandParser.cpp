#include "CommandParser.h"

#include <cerrno>
#include <cmath>
#include <cstdlib>

const char* errName(Err e) {
  switch (e) {
    case Err::OK: return "OK";
    case Err::DISABLED: return "DISABLED";
    case Err::FAULT: return "FAULT";
    case Err::BUSY: return "BUSY";
    case Err::NOT_HOMED: return "NOT_HOMED";
    case Err::OUT_OF_RANGE: return "OUT_OF_RANGE";
    case Err::UNREACHABLE: return "UNREACHABLE";
    case Err::SINGULAR: return "SINGULAR";
    case Err::BAD_ARG: return "BAD_ARG";
    case Err::UNKNOWN_CMD: return "UNKNOWN_CMD";
    case Err::NOT_CONTROLLER: return "NOT_CONTROLLER";
    case Err::NOT_FOUND: return "NOT_FOUND";
    case Err::FS_ERROR: return "FS_ERROR";
    case Err::ESTOP: return "ESTOP";
    case Err::TOO_LONG: return "TOO_LONG";
    case Err::NOT_CALIBRATED: return "NOT_CALIBRATED";
    case Err::KEEP_OUT: return "KEEP_OUT";
    case Err::FULL: return "FULL";
    case Err::SYNTAX: return "SYNTAX";
    case Err::LIMIT: return "LIMIT";
  }
  return "?";
}

namespace {
inline bool isSpace(char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; }
inline char lower(char c) { return (c >= 'A' && c <= 'Z') ? static_cast<char>(c - 'A' + 'a') : c; }
}  // namespace

bool strEq(const char* a, const char* b) {
  if (!a || !b) return false;
  while (*a && *b) {
    if (lower(*a) != lower(*b)) return false;
    ++a;
    ++b;
  }
  return *a == *b;
}

bool parseLine(char* buf, ParsedLine& out) {
  out = ParsedLine();
  char* p = buf;
  while (*p && isSpace(*p)) ++p;
  if (*p == '\0') return false;
  if (p[0] == '/' && p[1] == '/') return false;
  if (p[0] == ';') return false;
  if (p[0] == '#') {
    if (p[1] < '0' || p[1] > '9') return false;  // "# ..." = comentario / información
    char* end = nullptr;
    const unsigned long id = std::strtoul(p + 1, &end, 10);
    if (end == p + 1 || (*end != '\0' && !isSpace(*end))) {
      out.argc = -1;
      return true;
    }
    out.hasId = true;
    out.id = static_cast<uint32_t>(id);
    p = end;
  }
  while (*p) {
    while (*p && isSpace(*p)) ++p;
    if (*p == '\0') break;
    if (out.argc >= MAX_ARGS) {
      out.argc = -1;
      return true;
    }
    out.argv[out.argc++] = p;
    while (*p && !isSpace(*p)) ++p;
    if (*p) *p++ = '\0';
  }
  return out.argc != 0 || out.hasId;
}

bool parseDouble(const char* s, double* out) {
  if (!s || !*s) return false;
  char* end = nullptr;
  errno = 0;
  const double v = std::strtod(s, &end);
  if (errno != 0 || end == s || *end != '\0' || !std::isfinite(v)) return false;
  *out = v;
  return true;
}

bool parseFloat(const char* s, float* out) {
  double d;
  if (!parseDouble(s, &d)) return false;
  if (d > 3.0e38 || d < -3.0e38) return false;
  *out = static_cast<float>(d);
  return true;
}

bool parseLong(const char* s, long* out) {
  if (!s || !*s) return false;
  char* end = nullptr;
  errno = 0;
  const long v = std::strtol(s, &end, 10);
  if (errno != 0 || end == s || *end != '\0') return false;
  *out = v;
  return true;
}

int parseAxis(const char* s) {
  if (strEq(s, "j1")) return 0;
  if (strEq(s, "j2")) return 1;
  if (strEq(s, "j3")) return 2;
  if (strEq(s, "all")) return 3;
  return -1;
}

LineBuffer::Status LineBuffer::feed(char c) {
  if (c == '\r') return Status::Idle;
  if (c == '\n') {
    buf_[len_] = '\0';
    const bool of = overflow_;
    len_ = 0;
    overflow_ = false;
    return of ? Status::Overrun : Status::Line;
  }
  if (len_ < PROTO_LINE_MAX) {
    buf_[len_++] = c;
  } else {
    overflow_ = true;
  }
  return Status::Idle;
}
