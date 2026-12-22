// Capa de abstracción de hardware (HAL).
//
// Todo el control (Axis, Pid, Kinematics, Trajectory, Robot, Shell, PointStore,
// ProgramRunner) trabaja contra estas interfaces y NO incluye Arduino.h.
// Hay dos implementaciones:
//   - ESP32 (Motor.cpp, Encoder.cpp, Esp32Hal.cpp, Esp32Transport.cpp)
//   - simulación en PC (SimHal.cpp + SimPlant.cpp), entorno sim_native y tests nativos.
#pragma once

#include <cstddef>
#include <cstdint>

namespace hal {

// Un canal de puente H (TB6612FNG). duty en [-1, 1]; 0 = freno.
class IMotor {
 public:
  virtual ~IMotor() = default;
  virtual void begin() = 0;
  virtual void setDuty(float duty) = 0;
  virtual void coast() = 0;   // motor libre (IN1 = IN2 = 0)
  virtual void brake() = 0;   // freno por cortocircuito (IN1 = IN2 = 1)
  virtual float duty() const = 0;
};

// Encoder incremental en cuadratura x4.
class IEncoder {
 public:
  virtual ~IEncoder() = default;
  virtual void begin() = 0;
  virtual int64_t count() = 0;
};

// Entrada digital (final de carrera).
class IDigitalIn {
 public:
  virtual ~IDigitalIn() = default;
  virtual void begin() = 0;
  virtual bool readRaw() = 0;  // nivel eléctrico: true = alto
  // Sondeo de conexión cambiando las resistencias internas:
  // 1 = conectado, 0 = flotante (desconectado), -1 = no se puede saber.
  virtual int probe() { return -1; }
};

// Salida de pulsos para el servo de la pinza.
class IGripperHw {
 public:
  virtual ~IGripperHw() = default;
  virtual void begin() = 0;
  virtual void writePulseUs(float us) = 0;
  virtual void off() = 0;
};

class IClock {
 public:
  virtual ~IClock() = default;
  virtual uint32_t millis() = 0;
  virtual uint32_t micros() = 0;
};

class ILock {
 public:
  virtual ~ILock() = default;
  virtual void lock() = 0;
  virtual void unlock() = 0;
};

// Guarda RAII para ILock.
class LockGuard {
 public:
  explicit LockGuard(ILock& l) : l_(l) { l_.lock(); }
  ~LockGuard() { l_.unlock(); }
  LockGuard(const LockGuard&) = delete;
  LockGuard& operator=(const LockGuard&) = delete;

 private:
  ILock& l_;
};

// Bloque binario de parámetros (Preferences/NVS en el ESP32, fichero en el PC).
class IParamStore {
 public:
  virtual ~IParamStore() = default;
  virtual bool load(void* data, size_t size) = 0;
  virtual bool save(const void* data, size_t size) = 0;
  virtual bool erase() = 0;
};

// Sistema de ficheros mínimo (LittleFS en el ESP32, carpeta o memoria en el PC).
class IFileSystem {
 public:
  virtual ~IFileSystem() = default;
  virtual bool begin() = 0;
  virtual bool ok() const = 0;
  // Lee el fichero completo en buf (terminado en '\0'). Devuelve false si no existe o no cabe.
  virtual bool readFile(const char* path, char* buf, size_t cap, size_t* len) = 0;
  virtual bool writeFile(const char* path, const char* data, size_t len) = 0;
  virtual bool remove(const char* path) = 0;
  virtual bool exists(const char* path) = 0;
  // Llama a fn(nombre, tamaño, ctx) por cada fichero del directorio. Devuelve el número de ficheros.
  virtual int list(const char* dir, void (*fn)(const char* name, size_t size, void* ctx), void* ctx) = 0;
};

// Canal de comunicación por líneas (USB serie, Bluetooth SPP, TCP del simulador).
class ITransport {
 public:
  virtual ~ITransport() = default;
  virtual int available() = 0;
  virtual int read() = 0;
  virtual void write(const char* data, size_t len) = 0;
  virtual bool connected() = 0;
  virtual const char* name() const = 0;
};

// Información del sistema.
class ISystem {
 public:
  virtual ~ISystem() = default;
  virtual const char* resetReason() = 0;
  virtual uint32_t freeHeap() = 0;
  virtual void restart() = 0;
  virtual const char* btState() = 0;
};

}  // namespace hal
