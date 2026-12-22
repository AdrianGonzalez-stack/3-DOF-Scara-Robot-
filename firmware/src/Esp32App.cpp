#include "Esp32App.h"

#include "ArduinoCompat.h"
#include <esp_task_wdt.h>

#include "config.h"

Esp32App::Esp32App()
    : motors_{Tb6612Motor(AXIS_PINS[0]), Tb6612Motor(AXIS_PINS[1]), Tb6612Motor(AXIS_PINS[2])},
      enc_{PcntEncoder(AXIS_PINS[0].encA, AXIS_PINS[0].encB), PcntEncoder(AXIS_PINS[1].encA, AXIS_PINS[1].encB),
           PcntEncoder(AXIS_PINS[2].encA, AXIS_PINS[2].encB)},
      limIn_{Esp32DigitalIn(AXIS_PINS[0].limMin), Esp32DigitalIn(AXIS_PINS[0].limMax),
             Esp32DigitalIn(AXIS_PINS[1].limMin), Esp32DigitalIn(AXIS_PINS[1].limMax),
             Esp32DigitalIn(AXIS_PINS[2].limMin), Esp32DigitalIn(AXIS_PINS[2].limMax)},
      lim_{LimitSwitch(limIn_[0]), LimitSwitch(limIn_[1]), LimitSwitch(limIn_[2]),
           LimitSwitch(limIn_[3]), LimitSwitch(limIn_[4]), LimitSwitch(limIn_[5])},
      servo_(GRIPPER_PIN, GRIPPER_LEDC_CH),
      gripper_(servo_, cfg_.grip) {}

void Esp32App::setup() {
  // Antes que nada: puentes en libre
  for (uint8_t i = 0; i < NUM_AXES; ++i) {
    pinMode(AXIS_PINS[i].in1, OUTPUT);
    pinMode(AXIS_PINS[i].in2, OUTPUT);
    digitalWrite(AXIS_PINS[i].in1, LOW);
    digitalWrite(AXIS_PINS[i].in2, LOW);
  }
  usb_.begin(SERIAL_BAUD);
  // Reservas únicas al arrancar (nunca en la tarea de control)
  lock_ = new RtosLock();
  for (uint8_t i = 0; i < NUM_AXES; ++i) {
    axes_[i] = new Axis(static_cast<AxisId>(i), motors_[i], enc_[i], lim_[2 * i], lim_[2 * i + 1], cfg_.axis[i], nullptr);
  }
  RobotHw hw{clock_, *lock_, store_, fs_, sys_};
  robot_ = new Robot(hw, axes_, gripper_, cfg_);
  robot_->begin();

  sys_.setBtState(bt_.begin(BT_DEVICE_NAME) ? "ready" : "error");

  usbShell_ = new Shell(*robot_, &usb_, CH_USB);
  btShell_ = new Shell(*robot_, &bt_, CH_BT);
  progShell_ = new Shell(*robot_, nullptr, CH_PROG);
  robot_->setProgramExecutor(&Shell::progExec, progShell_);

  esp_task_wdt_init(TASK_WDT_TIMEOUT_S, true);
  xTaskCreatePinnedToCore(&Esp32App::controlTask, "control", CONTROL_TASK_STACK, this, configMAX_PRIORITIES - 2,
                          nullptr, CONTROL_TASK_CORE);
  printBanner();
  lastTickChangeMs_ = millis();
}

void Esp32App::controlTask(void* arg) {
  Esp32App* app = static_cast<Esp32App*>(arg);
  esp_task_wdt_add(nullptr);
  TickType_t last = xTaskGetTickCount();
  const TickType_t period = pdMS_TO_TICKS(1000 / CONTROL_HZ);
  uint32_t lastUs = micros();
  for (;;) {
    vTaskDelayUntil(&last, period > 0 ? period : 1);
    const uint32_t nowUs = micros();
    float dt = static_cast<float>(nowUs - lastUs) * 1e-6f;
    lastUs = nowUs;
    if (dt < 0.001f) dt = 0.001f;
    if (dt > 0.02f) dt = 0.02f;
    app->robot_->controlTick(dt);
    esp_task_wdt_reset();
  }
}

void Esp32App::writeAll(const char* s, size_t n) {
  usb_.write(s, n);
  if (bt_.connected()) bt_.write(s, n);
}

void Esp32App::setPreHook(Shell::PreHook fn, void* ctx) {
  usbShell_->setPreHook(fn, ctx);
  btShell_->setPreHook(fn, ctx);
}

void Esp32App::printBanner() {
  char buf[220];
  const int n = snprintf(buf, sizeof(buf),
                         "# Robot SCARA R-P-R fw %s (%s)\n# reset=%s bt=%s heap=%lu\n"
                         "# Ejes DESHABILITADOS. 'help' para ver los comandos.\n",
                         FW_VERSION, APP_NAME, sys_.resetReason(), sys_.btState(),
                         static_cast<unsigned long>(sys_.freeHeap()));
  if (n > 0) usb_.write(buf, static_cast<size_t>(n) < sizeof(buf) ? static_cast<size_t>(n) : sizeof(buf) - 1);
}

void Esp32App::loop() {
  usbShell_->poll();
  btShell_->poll();
  robot_->service();

  // Desconexión Bluetooth: parada si el canal BT tenía el control y había movimiento
  sys_.setBtState(bt_.started() ? (bt_.connected() ? "connected" : "ready") : "error");
  if (bt_.disconnects() != btDisconnects_) {
    btDisconnects_ = bt_.disconnects();
    hal::LockGuard g(robot_->lock());
    robot_->channelLost(CH_BT);
  }

  // Eventos -> todas las consolas
  Event e;
  char buf[128];
  while (robot_->popEvent(&e)) {
    const int n = Shell::formatEvent(e, buf, sizeof(buf));
    if (n > 0) writeAll(buf, static_cast<size_t>(n) < sizeof(buf) ? static_cast<size_t>(n) : sizeof(buf) - 1);
  }

  // Vigilante de la tarea de control: si deja de avanzar, puentes en libre al instante
  const uint32_t ticks = robot_->tickCount();
  const uint32_t now = millis();
  if (ticks != lastTicks_) {
    lastTicks_ = ticks;
    lastTickChangeMs_ = now;
    watchdogTripped_ = false;
  } else if (!watchdogTripped_ && now - lastTickChangeMs_ > WATCHDOG_STALE_MS) {
    watchdogTripped_ = true;
    esp32EmergencyCoastAll();
    const char msg[] = "evt robot watchdog\n";
    writeAll(msg, sizeof(msg) - 1);
  }
  vTaskDelay(1);  // cede la CPU (no es un delay() bloqueante de la aplicación)
}
