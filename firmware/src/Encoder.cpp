#include "Encoder.h"

#include <ESP32Encoder.h>

#include "config.h"

PcntEncoder::~PcntEncoder() { delete enc_; }

void PcntEncoder::begin() {
  // Una sola reserva al arrancar (setup), nunca en la tarea de control.
  ESP32Encoder::useInternalWeakPullResistors = puType::none;
  if (enc_ == nullptr) enc_ = new ESP32Encoder();
  enc_->attachFullQuad(a_, b_);
  enc_->setFilter(ENCODER_GLITCH_FILTER);
  enc_->clearCount();
}

int64_t PcntEncoder::count() { return enc_ ? enc_->getCount() : 0; }
