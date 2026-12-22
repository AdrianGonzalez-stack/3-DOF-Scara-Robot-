#include "Esp32Transport.h"

#include "ArduinoCompat.h"
#include <BluetoothSerial.h>

namespace {
BluetoothSerial* gBt = nullptr;
volatile uint32_t gBtCloses = 0;
volatile bool gBtClient = false;

void sppCallback(esp_spp_cb_event_t event, esp_spp_cb_param_t* /*param*/) {
  if (event == ESP_SPP_SRV_OPEN_EVT) gBtClient = true;
  if (event == ESP_SPP_CLOSE_EVT) {
    gBtClient = false;
    gBtCloses = gBtCloses + 1;
  }
}
}  // namespace

// ---------------------------------------------------------------------------
void UsbTransport::begin(uint32_t baud) { Serial.begin(baud); }
int UsbTransport::available() { return Serial.available(); }
int UsbTransport::read() { return Serial.read(); }
void UsbTransport::write(const char* data, size_t len) {
  Serial.write(reinterpret_cast<const uint8_t*>(data), len);
}

// ---------------------------------------------------------------------------
bool BtTransport::begin(const char* deviceName) {
  if (gBt == nullptr) gBt = new BluetoothSerial();  // una sola reserva en setup()
  gBt->register_callback(sppCallback);
  started_ = gBt->begin(deviceName);
  return started_;
}

int BtTransport::available() { return started_ ? gBt->available() : 0; }
int BtTransport::read() { return started_ ? gBt->read() : -1; }

void BtTransport::write(const char* data, size_t len) {
  if (started_ && gBtClient) gBt->write(reinterpret_cast<const uint8_t*>(data), len);
}

bool BtTransport::connected() { return started_ && gBtClient; }
uint32_t BtTransport::disconnects() const { return gBtCloses; }
