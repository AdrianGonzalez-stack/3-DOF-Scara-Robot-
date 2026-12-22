// Aplicación completa del robot en el ESP32 (hardware + Robot + consolas USB/BT +
// tarea de control). La usan src/main.cpp y las pruebas t10/t11.
// No define objetos globales: se instancia una vez donde se necesite.
#pragma once

#include <cstdint>

#include "Axis.h"
#include "Encoder.h"
#include "Esp32Hal.h"
#include "Esp32Transport.h"
#include "Gripper.h"
#include "LimitSwitch.h"
#include "Motor.h"
#include "Params.h"
#include "Robot.h"
#include "Shell.h"

class Esp32App {
 public:
  Esp32App();
  void setup();
  void loop();

  Robot& robot() { return *robot_; }
  Shell& usbShell() { return *usbShell_; }
  Shell& btShell() { return *btShell_; }
  void setPreHook(Shell::PreHook fn, void* ctx);
  void writeAll(const char* s, size_t n);

 private:
  static void controlTask(void* arg);
  void printBanner();

  StoredConfig cfg_;
  Tb6612Motor motors_[NUM_AXES];
  PcntEncoder enc_[NUM_AXES];
  Esp32DigitalIn limIn_[2 * NUM_AXES];
  LimitSwitch lim_[2 * NUM_AXES];
  Axis* axes_[NUM_AXES] = {};
  LedcServo servo_;
  Gripper gripper_;
  Esp32Clock clock_;
  NvsParamStore store_;
  LittleFsStore fs_;
  Esp32System sys_;
  UsbTransport usb_;
  BtTransport bt_;
  RtosLock* lock_ = nullptr;
  Robot* robot_ = nullptr;
  Shell* usbShell_ = nullptr;
  Shell* btShell_ = nullptr;
  Shell* progShell_ = nullptr;
  uint32_t lastTicks_ = 0;
  uint32_t lastTickChangeMs_ = 0;
  bool watchdogTripped_ = false;
  uint32_t btDisconnects_ = 0;
};
