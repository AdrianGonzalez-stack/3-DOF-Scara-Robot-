// Base común de las pruebas de hardware (test_apps/tXX_*.cpp).
//
// Todas las pruebas:
//   - imprimen un banner con versión y nombre,
//   - se manejan con un menú por serie USB (y por Bluetooth si la prueba lo activa),
//   - solo mueven tras confirmar escribiendo "si",
//   - limitan el PWM a TEST_APP_MAX_DUTY (0,35) y los pulsos a 1 s,
//   - paran todo con "x" en cualquier momento,
//   - imprimen un resumen PASS/FAIL con "fin".
// La configuración (cpu, sentidos, PID...) se lee de la flash: lo que se guarda en
// t04/t07 lo usan las pruebas siguientes y la aplicación final.
#pragma once

#include <cstdarg>
#include <cstdio>
#include <cstring>

#include "ArduinoCompat.h"
#include <esp_task_wdt.h>

#include "Axis.h"
#include "CommandParser.h"
#include "Encoder.h"
#include "Esp32Hal.h"
#include "Esp32Transport.h"
#include "Gripper.h"
#include "LimitSwitch.h"
#include "Motor.h"
#include "Params.h"
#include "config.h"

#ifndef APP_NAME
#define APP_NAME "test"
#endif

namespace tk {

constexpr uint32_t MAX_PULSE_MS = 1000;

class TestRig {
 public:
  TestRig()
      : motors_{Tb6612Motor(AXIS_PINS[0]), Tb6612Motor(AXIS_PINS[1]), Tb6612Motor(AXIS_PINS[2])},
        enc_{PcntEncoder(AXIS_PINS[0].encA, AXIS_PINS[0].encB), PcntEncoder(AXIS_PINS[1].encA, AXIS_PINS[1].encB),
             PcntEncoder(AXIS_PINS[2].encA, AXIS_PINS[2].encB)},
        limIn_{Esp32DigitalIn(AXIS_PINS[0].limMin), Esp32DigitalIn(AXIS_PINS[0].limMax),
               Esp32DigitalIn(AXIS_PINS[1].limMin), Esp32DigitalIn(AXIS_PINS[1].limMax),
               Esp32DigitalIn(AXIS_PINS[2].limMin), Esp32DigitalIn(AXIS_PINS[2].limMax)},
        lim_{LimitSwitch(limIn_[0]), LimitSwitch(limIn_[1]), LimitSwitch(limIn_[2]),
             LimitSwitch(limIn_[3]), LimitSwitch(limIn_[4]), LimitSwitch(limIn_[5])},
        servo_(GRIPPER_PIN, GRIPPER_LEDC_CH),
        gripper_(servo_, cfg.grip) {}

  StoredConfig cfg;

  // name/objective: para el banner. withBt: activar también la consola Bluetooth.
  void begin(const char* objective, bool withBt = false) {
    for (uint8_t i = 0; i < NUM_AXES; ++i) {
      pinMode(AXIS_PINS[i].in1, OUTPUT);
      pinMode(AXIS_PINS[i].in2, OUTPUT);
      digitalWrite(AXIS_PINS[i].in1, LOW);
      digitalWrite(AXIS_PINS[i].in2, LOW);
    }
    usb_.begin(SERIAL_BAUD);
    loaded_ = loadConfig(store_, cfg);
    for (uint8_t i = 0; i < NUM_AXES; ++i) {
      if (cfg.axis[i].maxDuty > TEST_APP_MAX_DUTY) cfg.axis[i].maxDuty = TEST_APP_MAX_DUTY;
      if (cfg.axis[i].homeDuty > TEST_APP_MAX_DUTY) cfg.axis[i].homeDuty = TEST_APP_MAX_DUTY;
    }
    lock_ = new RtosLock();
    for (uint8_t i = 0; i < NUM_AXES; ++i) {
      axes_[i] = new Axis(static_cast<AxisId>(i), motors_[i], enc_[i], lim_[2 * i], lim_[2 * i + 1], cfg.axis[i], &sink_);
      axes_[i]->begin();
    }
    gripper_.begin();
    if (withBt) btOk_ = bt_.begin(BT_DEVICE_NAME);
    useBt_ = withBt;
    xTaskCreatePinnedToCore(&TestRig::controlTask, "ctl", CONTROL_TASK_STACK, this, configMAX_PRIORITIES - 2, nullptr,
                            CONTROL_TASK_CORE);
    banner(objective);
  }

  void banner(const char* objective) {
    print("\n# ==============================================================\n");
    print("# Prueba de hardware %s  ·  fw %s\n", APP_NAME, FW_VERSION);
    print("# Objetivo: %s\n", objective);
    print("# Config. de flash: %s · PWM máx. pruebas %.2f · reset=%s\n", loaded_ ? "cargada" : "POR DEFECTO",
          static_cast<double>(TEST_APP_MAX_DUTY), sys_.resetReason());
    if (useBt_) print("# Bluetooth \"%s\": %s\n", BT_DEVICE_NAME, btOk_ ? "listo" : "ERROR");
    print("# Comandos comunes: x = PARAR TODO · fin = resumen PASS/FAIL · ? = ayuda\n");
    print("# ==============================================================\n");
  }

  // --- E/S ---------------------------------------------------------------------
  void print(const char* fmt, ...) __attribute__((format(printf, 2, 3))) {
    char buf[256];
    va_list ap;
    va_start(ap, fmt);
    const int n = vsnprintf(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    if (n <= 0) return;
    const size_t len = static_cast<size_t>(n) < sizeof(buf) ? static_cast<size_t>(n) : sizeof(buf) - 1;
    usb_.write(buf, len);
    if (useBt_ && bt_.connected()) bt_.write(buf, len);
  }

  // Devuelve una línea completa (USB o BT) o nullptr. Gestiona "x" (parada) por sí misma.
  char* readLine() {
    char* l = pollTransport(usb_, usbLb_);
    lastBt_ = false;
    if (!l && useBt_) {
      l = pollTransport(bt_, btLb_);
      lastBt_ = l != nullptr;
    }
    if (!l) return nullptr;
    while (*l == ' ') ++l;
    if (strEq(l, "x")) {
      stopAll();
      print("# PARADA: motores libres\n");
      return nullptr;
    }
    if (strEq(l, "fin")) {
      summary();
      return nullptr;
    }
    return l;
  }

  // Pide confirmación para la acción `id`. La acción se devuelve con confirmed() al recibir "si".
  void ask(int id, const char* what) {
    pending_ = id;
    print("# ¿%s? Escribe 'si' para continuar (otra cosa cancela)\n", what);
  }
  // Si hay una confirmación pendiente, consume la línea y devuelve el id confirmado (0 = nada).
  int confirmed(char* line, bool* consumed) {
    *consumed = false;
    if (pending_ == 0) return 0;
    *consumed = true;
    const int id = pending_;
    pending_ = 0;
    if (strEq(line, "si") || strEq(line, "sí")) return id;
    print("# Cancelado\n");
    return 0;
  }

  // --- Resultados ----------------------------------------------------------------
  void result(const char* name, bool pass, const char* detail = "") {
    if (nRes_ < MAX_RES) {
      snprintf(res_[nRes_].name, sizeof(res_[nRes_].name), "%s", name);
      snprintf(res_[nRes_].detail, sizeof(res_[nRes_].detail), "%s", detail);
      res_[nRes_].pass = pass;
      ++nRes_;
    }
    print("# %s %s %s\n", pass ? "PASS" : "FAIL", name, detail);
  }

  void summary() {
    int p = 0;
    print("# ---------------- RESUMEN %s ----------------\n", APP_NAME);
    for (int i = 0; i < nRes_; ++i) {
      print("# %-4s %-28s %s\n", res_[i].pass ? "PASS" : "FAIL", res_[i].name, res_[i].detail);
      p += res_[i].pass ? 1 : 0;
    }
    print("# TOTAL: %d PASS, %d FAIL -> %s\n", p, nRes_ - p, (nRes_ > 0 && p == nRes_) ? "PASS" : "FAIL");
  }

  // --- Movimiento ----------------------------------------------------------------
  Axis& axis(int i) { return *axes_[i]; }
  hal::ILock& lock() { return *lock_; }
  Gripper& gripper() { return gripper_; }
  hal::IParamStore& store() { return store_; }
  Esp32System& sys() { return sys_; }
  BtTransport& bt() { return bt_; }
  uint32_t ticks() const { return ticks_; }
  bool lastFromBt() const { return lastBt_; }
  void writeUsb(const char* s) { usb_.write(s, strlen(s)); }
  void writeBt(const char* s) { if (bt_.connected()) bt_.write(s, strlen(s)); }

  void stopAll() {
    hal::LockGuard g(*lock_);
    for (int i = 0; i < NUM_AXES; ++i) axes_[i]->disable();
  }

  // Pulso en lazo abierto limitado (duty <= 0,35, ms <= 1000)
  bool pulse(int i, float duty, uint32_t ms) {
    if (duty > TEST_APP_MAX_DUTY) duty = TEST_APP_MAX_DUTY;
    if (duty < -TEST_APP_MAX_DUTY) duty = -TEST_APP_MAX_DUTY;
    if (ms > MAX_PULSE_MS) ms = MAX_PULSE_MS;
    hal::LockGuard g(*lock_);
    axes_[i]->enable();
    return axes_[i]->openLoop(duty, ms, millis(), true);
  }

  // Imprime los eventos de los ejes (homing, calado, finales...)
  void printEvents() {
    Event e;
    while (ring_.pop(&e)) {
      print("evt %s %s %.4g %.4g\n", evSrcName(e.src), evCodeName(e.code), static_cast<double>(e.a),
            static_cast<double>(e.b));
      if (onEvent_) onEvent_(e, onEventCtx_);
    }
  }
  void setEventHook(void (*fn)(const Event&, void*), void* ctx) {
    onEvent_ = fn;
    onEventCtx_ = ctx;
  }

  // Muestreo para CSV (lo llama la tarea de control si está activo)
  void setTickHook(void (*fn)(void*), void* ctx) {
    hal::LockGuard g(*lock_);
    tickHook_ = fn;
    tickCtx_ = ctx;
  }

 private:
  static constexpr int MAX_RES = 24;
  struct Res {
    char name[32];
    char detail[64];
    bool pass;
  };
  class Sink : public IEventSink {
   public:
    explicit Sink(TestRig& r) : r_(r) {}
    void emit(EvSrc s, EvCode c, float a, float b) override { r_.ring_.push(Event{millis(), s, c, a, b}); }
   private:
    TestRig& r_;
  };

  static void controlTask(void* arg) {
    TestRig* r = static_cast<TestRig*>(arg);
    TickType_t last = xTaskGetTickCount();
    uint32_t lastUs = micros();
    for (;;) {
      vTaskDelayUntil(&last, pdMS_TO_TICKS(1000 / CONTROL_HZ));
      const uint32_t now = micros();
      float dt = static_cast<float>(now - lastUs) * 1e-6f;
      lastUs = now;
      if (dt < 0.001f) dt = 0.001f;
      if (dt > 0.02f) dt = 0.02f;
      hal::LockGuard g(*r->lock_);
      for (int i = 0; i < NUM_AXES; ++i) r->axes_[i]->tick(dt, millis());
      if (r->tickHook_) r->tickHook_(r->tickCtx_);
      ++r->ticks_;
    }
  }

  char* pollTransport(hal::ITransport& t, LineBuffer& lb) {
    int guard = 256;
    while (guard-- > 0 && t.available() > 0) {
      const int c = t.read();
      if (c < 0) break;
      const LineBuffer::Status s = lb.feed(static_cast<char>(c));
      if (s == LineBuffer::Status::Line) return lb.line();
      if (s == LineBuffer::Status::Overrun) print("# línea demasiado larga\n");
    }
    return nullptr;
  }

  Tb6612Motor motors_[NUM_AXES];
  PcntEncoder enc_[NUM_AXES];
  Esp32DigitalIn limIn_[2 * NUM_AXES];
  LimitSwitch lim_[2 * NUM_AXES];
  LedcServo servo_;
  Gripper gripper_;
  Axis* axes_[NUM_AXES] = {};
  RtosLock* lock_ = nullptr;
  NvsParamStore store_;
  Esp32System sys_;
  UsbTransport usb_;
  BtTransport bt_;
  LineBuffer usbLb_, btLb_;
  Sink sink_{*this};
  EventRing<64> ring_;
  void (*onEvent_)(const Event&, void*) = nullptr;
  void* onEventCtx_ = nullptr;
  void (*tickHook_)(void*) = nullptr;
  void* tickCtx_ = nullptr;
  volatile uint32_t ticks_ = 0;
  bool loaded_ = false;
  bool btOk_ = false;
  bool useBt_ = false;
  bool lastBt_ = false;
  int pending_ = 0;
  Res res_[MAX_RES] = {};
  int nRes_ = 0;
};

}  // namespace tk
