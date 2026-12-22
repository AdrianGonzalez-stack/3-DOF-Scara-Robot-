// Puntos enseñados con nombre (C++ puro). Persistencia en data/points.csv (LittleFS).
//
// CSV: una línea por punto  "nombre,j1,j2,j3,pinza"  (pinza vacía = sin pinza)
// Las líneas que empiezan por '#' son comentarios. Nombres: 1..15 caracteres [A-Za-z0-9_].
#pragma once

#include <cstddef>
#include <cstdint>

struct Point {
  char name[16];
  double q[3];      // θ1 [deg], d2 [mm], θ3 [deg]
  bool hasGrip;
  float grip;       // ángulo de la pinza [deg]
};

class PointStore {
 public:
  static constexpr int CAPACITY = 64;
  static constexpr const char* PATH = "/points.csv";

  static bool validName(const char* name);

  int size() const { return n_; }
  const Point& at(int i) const { return pts_[i]; }
  const Point* find(const char* name) const;
  // Crea o sobrescribe. false si no hay sitio o el nombre no vale.
  bool put(const char* name, const double q[3], bool hasGrip, float grip);
  bool remove(const char* name);
  bool rename(const char* from, const char* to);
  void clear() { n_ = 0; }

  // Serializa a CSV en buf. Devuelve la longitud o -1 si no cabe.
  int toCsv(char* buf, size_t cap) const;
  // Carga desde CSV (sustituye el contenido). Devuelve el nº de puntos o -1 si hay error;
  // en badLine se indica la línea errónea.
  int fromCsv(const char* text, int* badLine = nullptr);

 private:
  Point pts_[CAPACITY] = {};
  int n_ = 0;
};
