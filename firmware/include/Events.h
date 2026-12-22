// Eventos del control hacia la consola (C++ puro).
//
// La tarea de control solo PUBLICA estructuras POD en un anillo SPSC sin bloqueo
// (sin heap, sin printf); el hilo principal las saca y las imprime como
// "evt <fuente> <nombre> [args]" en todos los canales.
#pragma once

#include <atomic>
#include <cstdint>

enum class EvSrc : uint8_t { ROBOT = 0, J1 = 1, J2 = 2, J3 = 3, GRIP = 4, PROG = 5, CTRL = 6 };

enum class EvCode : uint8_t {
  MOVE_DONE = 0,
  HOME_DONE,
  HOME_FAIL,
  CAL_DONE,
  CAL_FAIL,
  LIMIT_MIN,
  LIMIT_MAX,
  SOFT_MIN,
  SOFT_MAX,
  STALL,
  OPEN_LOOP_DONE,
  STATE,          // a = nuevo estado (RobotState)
  ESTOP,
  FAULT,
  WATCHDOG,
  JOG_TIMEOUT,
  BT_LOST,
  CTRL_TAKEN,     // a = canal
  CTRL_RELEASED,
  PROG_START,
  PROG_LINE,      // a = número de línea
  PROG_DONE,
  PROG_ERROR,     // a = línea, b = código de error
  PROG_PAUSED,
  MOTION_FAULT,   // a = traj::Result (jog contra límite, singularidad...)
  HOMEALL_STEP,   // a = paso de la secuencia
  HOMEALL_DONE,
  HOMEALL_FAIL,
  FOLLOW_ERR,     // error de seguimiento excesivo (a = error)
};

const char* evCodeName(EvCode c);
const char* evSrcName(EvSrc s);

struct Event {
  uint32_t tMs;
  EvSrc src;
  EvCode code;
  float a;
  float b;
};

// Anillo de un productor y un consumidor. Si se llena, se pierden los eventos nuevos
// y se cuenta en dropped().
template <unsigned N>
class EventRing {
 public:
  bool push(const Event& e) {
    const unsigned h = head_.load(std::memory_order_relaxed);
    const unsigned n = (h + 1) % N;
    if (n == tail_.load(std::memory_order_acquire)) {
      dropped_.fetch_add(1, std::memory_order_relaxed);
      return false;
    }
    buf_[h] = e;
    head_.store(n, std::memory_order_release);
    return true;
  }
  bool pop(Event* e) {
    const unsigned t = tail_.load(std::memory_order_relaxed);
    if (t == head_.load(std::memory_order_acquire)) return false;
    *e = buf_[t];
    tail_.store((t + 1) % N, std::memory_order_release);
    return true;
  }
  unsigned dropped() const { return dropped_.load(std::memory_order_relaxed); }

 private:
  Event buf_[N];
  std::atomic<unsigned> head_{0};
  std::atomic<unsigned> tail_{0};
  std::atomic<unsigned> dropped_{0};
};

// Interfaz para publicar eventos (la implementa Robot).
class IEventSink {
 public:
  virtual ~IEventSink() = default;
  virtual void emit(EvSrc src, EvCode code, float a = 0.0f, float b = 0.0f) = 0;
};
