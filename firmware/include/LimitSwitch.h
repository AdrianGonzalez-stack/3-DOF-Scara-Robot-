// Final de carrera con antirrebote por muestras consecutivas (solo cabecera, C++ puro).
//
// update() se llama en cada tick del lazo de control. El estado "pulsado" cambia
// cuando LIMIT_DEBOUNCE_SAMPLES lecturas seguidas coinciden. Además se anota el
// tick del PRIMER cambio crudo, para que el homing pueda poner el cero en el
// borde real y no LIMIT_DEBOUNCE_SAMPLES ticks después.
#pragma once

#include <cstdint>

#include "Hal.h"
#include "config.h"

class LimitSwitch {
 public:
  LimitSwitch(hal::IDigitalIn& in, bool activeLow = LIMIT_ACTIVE_LOW)
      : in_(in), activeLow_(activeLow) {}

  void begin() {
    in_.begin();
    raw_ = in_.readRaw();
    pressed_ = toPressed(raw_);
    candidate_ = pressed_;
    count_ = 0;
  }

  // Devuelve true si el estado con antirrebote ha cambiado en este tick.
  bool update() {
    raw_ = in_.readRaw();
    const bool p = toPressed(raw_);
    changed_ = false;
    if (p == pressed_) {
      count_ = 0;
      candidate_ = pressed_;
      edgePending_ = false;
      return false;
    }
    if (p != candidate_ || count_ == 0) {
      candidate_ = p;
      count_ = 1;
      edgePending_ = true;   // primer cambio crudo: quien lo use guarda su posición ahora
      firstEdgeNow_ = true;
    } else {
      ++count_;
      firstEdgeNow_ = false;
    }
    if (count_ >= LIMIT_DEBOUNCE_SAMPLES) {
      pressed_ = candidate_;
      count_ = 0;
      changed_ = true;
      edgePending_ = false;
    }
    return changed_;
  }

  bool pressed() const { return pressed_; }
  bool changed() const { return changed_; }
  // true solo en el tick del primer cambio crudo de un posible flanco
  bool firstEdgeNow() const { return firstEdgeNow_ && edgePending_; }
  bool rawLevel() const { return raw_; }
  void setActiveLow(bool v) { activeLow_ = v; }
  bool activeLow() const { return activeLow_; }
  // 1 conectado, 0 flotante, -1 desconocido (usa IDigitalIn::probe)
  int probe() { return in_.probe(); }

 private:
  bool toPressed(bool level) const { return activeLow_ ? !level : level; }

  hal::IDigitalIn& in_;
  bool activeLow_;
  bool raw_ = false;
  bool pressed_ = false;
  bool candidate_ = false;
  bool changed_ = false;
  bool edgePending_ = false;
  bool firstEdgeNow_ = false;
  uint8_t count_ = 0;
};
