// Intérprete del protocolo de la consola (C++ puro). Una instancia por transporte
// (USB, Bluetooth, TCP del simulador) y otra interna para los programas.
//
// - No bloqueante: poll() lee lo que haya, procesa líneas completas y la telemetría.
// - La respuesta se compone con el cerrojo del robot tomado y se escribe DESPUÉS de
//   soltarlo (escribir por Bluetooth puede tardar y no debe frenar la tarea de control).
// - Especificación completa: docs/PROTOCOLO.md.
#pragma once

#include <cstdarg>
#include <cstddef>
#include <cstdint>

#include "CommandParser.h"
#include "Events.h"
#include "Hal.h"
#include "Robot.h"

class Shell {
 public:
  static constexpr size_t OUT_CAP = 4096;
  static constexpr size_t UPLOAD_CAP = ProgramRunner::MAX_TEXT;

  Shell(Robot& robot, hal::ITransport* transport, uint8_t channel);

  // Lee el transporte y procesa. Llamar en cada vuelta del bucle principal.
  void poll();
  // Ejecuta una línea y deja la salida en el búfer interno (para tests / programas).
  Err execLine(char* line);
  const char* output() const { return out_; }
  size_t outputLen() const { return outLen_; }
  void flush();  // escribe el búfer de salida en el transporte

  // Gancho previo (pruebas de hardware): si devuelve true, la línea no llega al intérprete.
  using PreHook = bool (*)(Shell& sh, char* line, void* ctx);
  void setPreHook(PreHook fn, void* ctx) { preHook_ = fn; preCtx_ = ctx; }
  void write(const char* s);  // escribe directamente en el transporte

  uint8_t channel() const { return ch_; }
  hal::ITransport* transport() { return t_; }
  void setStreamMs(uint32_t ms) { streamMs_ = ms; }

  // Ejecutor de líneas de programa (Robot::setProgramExecutor)
  static Err progExec(void* ctx, char* line, char* msg, size_t cap);

  // Formatea un evento como "evt <fuente> <nombre> [args]\n"
  static int formatEvent(const Event& e, char* buf, size_t cap);
  // Línea de telemetría "D,..."
  static int formatTelemetry(Robot& r, char* buf, size_t cap);

 private:
  struct Cmd;
  using Handler = Err (Shell::*)(ParsedLine& pl);

  void processLine(char* line);
  Err dispatch(ParsedLine& pl);
  void begin(const ParsedLine& pl);
  void info(const char* fmt, ...) __attribute__((format(printf, 2, 3)));
  void okData(const char* fmt, ...) __attribute__((format(printf, 2, 3)));
  void raw(const char* s);
  Err fail(Err e, const char* msg);
  void finish(Err e);

  bool needArgs(const ParsedLine& pl, int n);
  bool argAxis(const ParsedLine& pl, int i, int* axis, bool allowAll);
  bool argF(const ParsedLine& pl, int i, float* v);
  bool argD(const ParsedLine& pl, int i, double* v);

  // Comandos
  Err cPing(ParsedLine& pl);
  Err cVer(ParsedLine& pl);
  Err cInfo(ParsedLine& pl);
  Err cHelp(ParsedLine& pl);
  Err cStatus(ParsedLine& pl);
  Err cPos(ParsedLine& pl);
  Err cEnc(ParsedLine& pl);
  Err cLim(ParsedLine& pl);
  Err cSelftest(ParsedLine& pl);
  Err cMode(ParsedLine& pl);
  Err cEn(ParsedLine& pl);
  Err cDis(ParsedLine& pl);
  Err cStop(ParsedLine& pl);
  Err cEstop(ParsedLine& pl);
  Err cClear(ParsedLine& pl);
  Err cRelease(ParsedLine& pl);
  Err cPwm(ParsedLine& pl);
  Err cZero(ParsedLine& pl);
  Err cHome(ParsedLine& pl);
  Err cCal(ParsedLine& pl);
  Err cMovej(ParsedLine& pl);
  Err cMovel(ParsedLine& pl);
  Err cMove(ParsedLine& pl);
  Err cRel(ParsedLine& pl);
  Err cSpeed(ParsedLine& pl);
  Err cJog(ParsedLine& pl);
  Err cJogc(ParsedLine& pl);
  Err cHb(ParsedLine& pl);
  Err cFk(ParsedLine& pl);
  Err cIk(ParsedLine& pl);
  Err cPoint(ParsedLine& pl);
  Err cProg(ParsedLine& pl);
  Err cStack(ParsedLine& pl);
  Err cGrip(ParsedLine& pl);
  Err cGripus(ParsedLine& pl);
  Err cGripcfg(ParsedLine& pl);
  Err cGripcal(ParsedLine& pl);
  Err cGripoff(ParsedLine& pl);
  Err cPid(ParsedLine& pl);
  Err cSet(ParsedLine& pl);
  Err cGet(ParsedLine& pl);
  Err cSave(ParsedLine& pl);
  Err cLoad(ParsedLine& pl);
  Err cDefaults(ParsedLine& pl);
  Err cGeom(ParsedLine& pl);
  Err cParams(ParsedLine& pl);
  Err cStream(ParsedLine& pl);
  Err cLog(ParsedLine& pl);
  Err cReset(ParsedLine& pl);

  static const Cmd COMMANDS[];
  static const size_t NUM_COMMANDS;

  Robot& r_;
  hal::ITransport* t_;
  uint8_t ch_;
  LineBuffer lb_;
  char out_[OUT_CAP] = {};
  size_t outLen_ = 0;
  bool hasId_ = false;
  uint32_t id_ = 0;
  bool dataWritten_ = false;
  char errMsg_[64] = {};
  char okBuf_[256] = {};
  size_t okLen_ = 0;
  bool ctrl();  // toma el control para este canal (false = otro canal lo tiene)
  // Subida de programas: "prog put <nombre>" + líneas + "."
  bool uploading_ = false;
  char upName_[24] = {};
  char upBuf_[UPLOAD_CAP] = {};
  size_t upLen_ = 0;
  bool upOverflow_ = false;
  // Telemetría
  uint32_t streamMs_ = 0;
  uint32_t lastStream_ = 0;
  bool resetPending_ = false;
  PreHook preHook_ = nullptr;
  void* preCtx_ = nullptr;
};
