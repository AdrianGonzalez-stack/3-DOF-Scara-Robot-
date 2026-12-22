// Transportes del ESP32: USB serie y Bluetooth Classic SPP ("Robot-SCARA").
// En Windows, al emparejar el ESP32 aparece un puerto COM "Standard Serial over
// Bluetooth link": el mismo software de PC sirve por USB y por Bluetooth.
// iPhone no soporta SPP (hueco previsto para BLE en el futuro, no implementado).
#pragma once

#include <cstdint>

#include "Hal.h"

class UsbTransport : public hal::ITransport {
 public:
  void begin(uint32_t baud);
  int available() override;
  int read() override;
  void write(const char* data, size_t len) override;
  bool connected() override { return true; }
  const char* name() const override { return "usb"; }
};

class BtTransport : public hal::ITransport {
 public:
  bool begin(const char* deviceName);
  int available() override;
  int read() override;
  void write(const char* data, size_t len) override;
  bool connected() override;
  const char* name() const override { return "bt"; }
  bool started() const { return started_; }
  // Número de desconexiones SPP detectadas (lo vigila el supervisor)
  uint32_t disconnects() const;

 private:
  bool started_ = false;
};
