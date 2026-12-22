#include "PointStore.h"

#include <cstdio>
#include <cstring>

#include "CommandParser.h"

bool PointStore::validName(const char* name) {
  if (!name) return false;
  const size_t n = std::strlen(name);
  if (n == 0 || n > 15) return false;
  for (size_t i = 0; i < n; ++i) {
    const char c = name[i];
    const bool ok = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_';
    if (!ok) return false;
  }
  return true;
}

const Point* PointStore::find(const char* name) const {
  for (int i = 0; i < n_; ++i) {
    if (std::strcmp(pts_[i].name, name) == 0) return &pts_[i];
  }
  return nullptr;
}

bool PointStore::put(const char* name, const double q[3], bool hasGrip, float grip) {
  if (!validName(name)) return false;
  Point* p = const_cast<Point*>(find(name));
  if (!p) {
    if (n_ >= CAPACITY) return false;
    p = &pts_[n_++];
    std::memset(p, 0, sizeof(*p));
    std::strncpy(p->name, name, sizeof(p->name) - 1);
  }
  for (int i = 0; i < 3; ++i) p->q[i] = q[i];
  p->hasGrip = hasGrip;
  p->grip = hasGrip ? grip : 0.0f;
  return true;
}

bool PointStore::remove(const char* name) {
  for (int i = 0; i < n_; ++i) {
    if (std::strcmp(pts_[i].name, name) == 0) {
      for (int k = i; k < n_ - 1; ++k) pts_[k] = pts_[k + 1];
      --n_;
      return true;
    }
  }
  return false;
}

bool PointStore::rename(const char* from, const char* to) {
  if (!validName(to) || find(to)) return false;
  Point* p = const_cast<Point*>(find(from));
  if (!p) return false;
  std::memset(p->name, 0, sizeof(p->name));
  std::strncpy(p->name, to, sizeof(p->name) - 1);
  return true;
}

int PointStore::toCsv(char* buf, size_t cap) const {
  size_t len = 0;
  int w = std::snprintf(buf, cap, "# nombre,j1_deg,j2_mm,j3_deg,pinza_deg\n");
  if (w < 0 || static_cast<size_t>(w) >= cap) return -1;
  len = static_cast<size_t>(w);
  for (int i = 0; i < n_; ++i) {
    const Point& p = pts_[i];
    char grip[24] = "";
    if (p.hasGrip) std::snprintf(grip, sizeof(grip), "%.1f", static_cast<double>(p.grip));
    w = std::snprintf(buf + len, cap - len, "%s,%.3f,%.3f,%.3f,%s\n", p.name, p.q[0], p.q[1], p.q[2], grip);
    if (w < 0 || static_cast<size_t>(w) >= cap - len) return -1;
    len += static_cast<size_t>(w);
  }
  return static_cast<int>(len);
}

int PointStore::fromCsv(const char* text, int* badLine) {
  PointStore tmp;
  int lineNo = 0;
  const char* p = text;
  char line[128];
  while (*p) {
    const char* e = std::strchr(p, '\n');
    size_t n = e ? static_cast<size_t>(e - p) : std::strlen(p);
    ++lineNo;
    if (n >= sizeof(line)) {
      if (badLine) *badLine = lineNo;
      return -1;
    }
    std::memcpy(line, p, n);
    line[n] = '\0';
    p = e ? e + 1 : p + n;
    // quitar \r y espacios finales
    while (n > 0 && (line[n - 1] == '\r' || line[n - 1] == ' ')) line[--n] = '\0';
    if (n == 0 || line[0] == '#') continue;
    char* fields[5] = {};
    int nf = 0;
    char* s = line;
    fields[nf++] = s;
    while (*s && nf < 5) {
      if (*s == ',') {
        *s = '\0';
        fields[nf++] = s + 1;
      }
      ++s;
    }
    if (nf < 4) {
      if (badLine) *badLine = lineNo;
      return -1;
    }
    double q[3];
    for (int i = 0; i < 3; ++i) {
      if (!parseDouble(fields[i + 1], &q[i])) {
        if (badLine) *badLine = lineNo;
        return -1;
      }
    }
    float grip = 0.0f;
    const bool hasGrip = nf >= 5 && fields[4][0] != '\0';
    if (hasGrip && !parseFloat(fields[4], &grip)) {
      if (badLine) *badLine = lineNo;
      return -1;
    }
    if (!tmp.put(fields[0], q, hasGrip, grip)) {
      if (badLine) *badLine = lineNo;
      return -1;
    }
  }
  *this = tmp;
  return n_;
}
