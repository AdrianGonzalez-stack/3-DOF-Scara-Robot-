// Implementaciones ESP32 de la HAL (excepto motor y encoder: Motor.h / Encoder.h).
// Solo se compila en los entornos ESP32.
#pragma once

#include <cstdint>

#include "Hal.h"

class Esp32Clock : public hal::IClock {
 public:
  uint32_t millis() override;
  uint32_t micros() override;
};

// Mutex de FreeRTOS (no recursivo).
class RtosLock : public hal::ILock {
 public:
  RtosLock();
  void lock() override;
  void unlock() override;

 private:
  void* sem_;
};

// Entrada de final de carrera con INPUT_PULLUP (cable suelto = nivel alto).
class Esp32DigitalIn : public hal::IDigitalIn {
 public:
  explicit Esp32DigitalIn(int8_t pin) : pin_(pin) {}
  void begin() override;
  bool readRaw() override;
  int probe() override;

 private:
  int8_t pin_;
};

// Señal del servo por LEDC a 50 Hz, 16 bits. No emite nada hasta el primer writePulseUs.
class LedcServo : public hal::IGripperHw {
 public:
  LedcServo(int8_t pin, uint8_t channel) : pin_(pin), ch_(channel) {}
  void begin() override;
  void writePulseUs(float us) override;
  void off() override;

 private:
  int8_t pin_;
  uint8_t ch_;
  bool attached_ = false;
};

// Bloque de parámetros en NVS (Preferences, espacio "robot", clave "cfg").
class NvsParamStore : public hal::IParamStore {
 public:
  bool load(void* data, size_t size) override;
  bool save(const void* data, size_t size) override;
  bool erase() override;
};

// LittleFS en la partición "spiffs" de huge_app.csv.
class LittleFsStore : public hal::IFileSystem {
 public:
  bool begin() override;
  bool ok() const override { return ok_; }
  bool readFile(const char* path, char* buf, size_t cap, size_t* len) override;
  bool writeFile(const char* path, const char* data, size_t len) override;
  bool remove(const char* path) override;
  bool exists(const char* path) override;
  int list(const char* dir, void (*fn)(const char*, size_t, void*), void* ctx) override;

 private:
  bool ok_ = false;
};

class Esp32System : public hal::ISystem {
 public:
  const char* resetReason() override;
  uint32_t freeHeap() override;
  void restart() override;
  const char* btState() override;
  void setBtState(const char* s) { bt_ = s; }

 private:
  const char* bt_ = "off";
};

// Parada de emergencia de bajo nivel: pone todos los puentes en libre escribiendo
// directamente los pines (la usa el vigilante si la tarea de control se cuelga).
void esp32EmergencyCoastAll();
