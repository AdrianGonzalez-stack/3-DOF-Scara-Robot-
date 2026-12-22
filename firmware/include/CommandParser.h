// Analizador de líneas del protocolo (C++ puro, sin heap).
//
// Formato: [#id ]comando [args...]\n  (se acepta \r\n; máx. PROTO_LINE_MAX caracteres)
// Respuesta: [#id ]ok [datos]  |  [#id ]err <CODIGO> <texto>
// Una línea que empieza por "# " (almohadilla + espacio), "//" o ";" es un comentario.
#pragma once

#include <cstddef>
#include <cstdint>

#include "config.h"

enum class Err : uint8_t {
  OK = 0,
  DISABLED,        // robot o eje deshabilitado
  FAULT,           // hay un fallo activo (usar clear)
  BUSY,            // ya hay un movimiento/homing/programa en curso
  NOT_HOMED,       // falta el homing
  OUT_OF_RANGE,    // fuera de límites blandos o articulares
  UNREACHABLE,     // punto fuera del espacio de trabajo
  SINGULAR,        // singularidad (θ3 ≈ 0° o ±180°)
  BAD_ARG,         // argumento inválido
  UNKNOWN_CMD,     // comando desconocido
  NOT_CONTROLLER,  // otro canal tiene el control
  NOT_FOUND,       // punto o programa inexistente
  FS_ERROR,        // error del sistema de ficheros
  ESTOP,           // parada de emergencia activa (usar clear)
  TOO_LONG,        // línea demasiado larga
  NOT_CALIBRATED,  // el eje no está calibrado
  KEEP_OUT,        // el TCP entraría en la zona prohibida sobre la base
  FULL,            // sin espacio (puntos, programas)
  SYNTAX,          // error de sintaxis en un programa
  LIMIT,           // final de carrera pulsado en el sentido pedido
};

const char* errName(Err e);
constexpr int MAX_ARGS = 16;

struct ParsedLine {
  bool hasId = false;
  uint32_t id = 0;
  int argc = 0;
  char* argv[MAX_ARGS] = {};
};

// Trocea buf (se modifica) en argumentos. Devuelve false si la línea está vacía o es un comentario.
// Si hay más de MAX_ARGS argumentos, argc = -1.
bool parseLine(char* buf, ParsedLine& out);

// Conversión estricta: la cadena entera debe ser un número finito.
bool parseFloat(const char* s, float* out);
bool parseDouble(const char* s, double* out);
bool parseLong(const char* s, long* out);

// "j1".."j3" -> 0..2 ; "all" -> 3 ; otro -> -1
int parseAxis(const char* s);

bool strEq(const char* a, const char* b);  // comparación sin mayúsculas/minúsculas

// Acumula caracteres hasta '\n'. Ignora '\r'.
class LineBuffer {
 public:
  enum class Status : uint8_t { Idle, Line, Overrun };
  Status feed(char c);
  char* line() { return buf_; }
  void clear() { len_ = 0; buf_[0] = '\0'; overflow_ = false; }

 private:
  char buf_[PROTO_LINE_MAX + 2] = {};
  int len_ = 0;
  bool overflow_ = false;
};
