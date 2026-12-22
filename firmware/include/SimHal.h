// Implementaciones de la HAL para el PC (simulación SIL y tests nativos).
// Un solo hilo: el reloj lo avanza quien simula (SimWorld).
#pragma once

#include <cstdint>
#include <map>
#include <string>

#include "Hal.h"

class SimClock : public hal::IClock {
 public:
  uint32_t millis() override { return static_cast<uint32_t>(us_ / 1000); }
  uint32_t micros() override { return static_cast<uint32_t>(us_); }
  void advanceUs(uint64_t us) { us_ += us; }
  uint64_t nowUs() const { return us_; }

 private:
  uint64_t us_ = 1000000;  // empieza en t = 1 s (como un arranque real)
};

class NullLock : public hal::ILock {
 public:
  void lock() override {}
  void unlock() override {}
};

// Motor: guarda lo que manda el control; la planta lo lee.
class SimMotor : public hal::IMotor {
 public:
  enum class Drive : uint8_t { COAST, BRAKE, PWM };
  void begin() override { drive_ = Drive::COAST; duty_ = 0; }
  void setDuty(float d) override {
    duty_ = d;
    drive_ = d == 0.0f ? Drive::BRAKE : Drive::PWM;
  }
  void coast() override { duty_ = 0; drive_ = Drive::COAST; }
  void brake() override { duty_ = 0; drive_ = Drive::BRAKE; }
  float duty() const override { return duty_; }
  Drive drive() const { return drive_; }

 private:
  float duty_ = 0.0f;
  Drive drive_ = Drive::COAST;
};

class SimEncoder : public hal::IEncoder {
 public:
  void begin() override {}
  int64_t count() override { return count_; }
  void set(int64_t c) { count_ = c; }

 private:
  int64_t count_ = 0;
};

class SimDigitalIn : public hal::IDigitalIn {
 public:
  void begin() override {}
  bool readRaw() override { return level_; }
  int probe() override { return connected_ ? 1 : 0; }
  void setLevel(bool v) { level_ = v; }
  void setConnected(bool c) { connected_ = c; }

 private:
  bool level_ = false;
  bool connected_ = true;
};

class SimServo : public hal::IGripperHw {
 public:
  void begin() override {}
  void writePulseUs(float us) override { us_ = us; on_ = true; }
  void off() override { on_ = false; }
  float us() const { return us_; }
  bool on() const { return on_; }

 private:
  float us_ = 0.0f;
  bool on_ = false;
};

// Parámetros en memoria (opcionalmente persistidos en un fichero binario)
class MemParamStore : public hal::IParamStore {
 public:
  explicit MemParamStore(const char* file = nullptr) : file_(file ? file : "") {}
  bool load(void* data, size_t size) override;
  bool save(const void* data, size_t size) override;
  bool erase() override;

 private:
  std::string file_;
  std::string blob_;
  bool has_ = false;
};

// Sistema de ficheros en memoria; si se da un directorio, se carga y se escribe en él.
class MemFs : public hal::IFileSystem {
 public:
  explicit MemFs(const char* dir = nullptr) : dir_(dir ? dir : "") {}
  bool begin() override;
  bool ok() const override { return true; }
  bool readFile(const char* path, char* buf, size_t cap, size_t* len) override;
  bool writeFile(const char* path, const char* data, size_t len) override;
  bool remove(const char* path) override;
  bool exists(const char* path) override;
  int list(const char* dir, void (*fn)(const char*, size_t, void*), void* ctx) override;
  void put(const std::string& path, const std::string& content) { files_[path] = content; }

 private:
  std::string dir_;
  std::map<std::string, std::string> files_;
};

class SimSystem : public hal::ISystem {
 public:
  const char* resetReason() override { return "sim"; }
  uint32_t freeHeap() override { return 200000; }
  void restart() override { restartRequested = true; }
  const char* btState() override { return "sim"; }
  bool restartRequested = false;
};
