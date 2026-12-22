// Ejecutor de programas de texto .rbt (C++ puro).
//
// Un programa es una lista de comandos de la consola, uno por línea, más:
//   loop N / endloop    repetir N veces (anidable hasta 4 niveles)
//   wait <ms>           espera sin bloquear
//   call <programa>     ejecuta otro programa y vuelve (hasta 4 niveles)
//   end                 termina el programa
//   // comentario   ; comentario   # comentario
// Cada orden de movimiento se espera a que termine (host.busy()) antes de la siguiente.
// step() se llama desde el bucle principal: nunca bloquea.
#pragma once

#include <cstddef>
#include <cstdint>

#include "CommandParser.h"

class IProgramHost {
 public:
  virtual ~IProgramHost() = default;
  // Carga el texto del programa `name` en buf (terminado en '\0').
  virtual bool loadProgram(const char* name, char* buf, size_t cap) = 0;
  // Ejecuta una línea (comando de consola). Devuelve Err::OK o el error, con texto en msg.
  virtual Err execProgramLine(char* line, char* msg, size_t cap) = 0;
  // Hay un movimiento, homing o pinza en curso.
  virtual bool programBusy() = 0;
  virtual uint32_t programNowMs() = 0;
};

class ProgramRunner {
 public:
  static constexpr int MAX_DEPTH = 4;
  static constexpr int MAX_LOOPS = 4;
  static constexpr size_t MAX_TEXT = 3072;

  enum class State : uint8_t { IDLE = 0, RUNNING, PAUSED, DONE, ERROR };
  enum class StepResult : uint8_t { NOTHING = 0, EXECUTED, FINISHED, FAILED };

  explicit ProgramRunner(IProgramHost& host) : host_(host) {}

  Err start(const char* name);
  Err startText(const char* name, const char* text);
  void pause();
  void resume();
  void stop();

  StepResult step();

  State state() const { return state_; }
  bool running() const { return state_ == State::RUNNING || state_ == State::PAUSED; }
  const char* name() const { return depth_ > 0 ? frames_[0].name : lastName_; }
  int line() const { return depth_ > 0 ? frames_[depth_ - 1].line : errLine_; }
  int depth() const { return depth_; }
  uint32_t executed() const { return executed_; }
  Err lastErr() const { return err_; }
  const char* lastMsg() const { return msg_; }

  // Comprueba la sintaxis (loops equilibrados, N válido). Devuelve la línea errónea o 0.
  static int checkSyntax(const char* text, char* msg, size_t cap);

 private:
  struct Loop {
    int startLine;   // primera línea del cuerpo
    long remaining;  // vueltas que quedan (incluida la actual)
  };
  struct Frame {
    char name[24];
    char text[MAX_TEXT];
    int line;        // próxima línea a ejecutar (1..)
    int nLoops;
    Loop loops[MAX_LOOPS];
  };

  Err push(const char* name, const char* text);
  bool getLine(const Frame& f, int lineNo, char* out, size_t cap) const;
  void fail(Err e, const char* msg);
  int findEndloop(const Frame& f, int fromLine) const;

  IProgramHost& host_;
  Frame frames_[MAX_DEPTH];
  int depth_ = 0;
  State state_ = State::IDLE;
  uint32_t waitUntil_ = 0;
  bool waiting_ = false;
  bool needSettle_ = false;
  Err err_ = Err::OK;
  char msg_[64] = {};
  char lastName_[24] = {};
  int errLine_ = 0;
  uint32_t executed_ = 0;
};
