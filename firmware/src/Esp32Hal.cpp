#include "Esp32Hal.h"

#include "ArduinoCompat.h"
#include <LittleFS.h>
#include <Preferences.h>
#include <esp_system.h>
#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>

#include "config.h"

// ---------------------------------------------------------------------------
uint32_t Esp32Clock::millis() { return ::millis(); }
uint32_t Esp32Clock::micros() { return ::micros(); }

// ---------------------------------------------------------------------------
RtosLock::RtosLock() : sem_(xSemaphoreCreateMutex()) {}
void RtosLock::lock() { xSemaphoreTake(static_cast<SemaphoreHandle_t>(sem_), portMAX_DELAY); }
void RtosLock::unlock() { xSemaphoreGive(static_cast<SemaphoreHandle_t>(sem_)); }

// ---------------------------------------------------------------------------
void Esp32DigitalIn::begin() { pinMode(pin_, INPUT_PULLUP); }

bool Esp32DigitalIn::readRaw() { return digitalRead(pin_) == HIGH; }

int Esp32DigitalIn::probe() {
  // Con el módulo conectado, su salida fija el nivel (switch a GND o pull-up de 10 k);
  // si el cable está suelto, el pin sigue a la resistencia interna (~45 k).
  pinMode(pin_, INPUT_PULLDOWN);
  delayMicroseconds(60);
  const int a = digitalRead(pin_);
  pinMode(pin_, INPUT_PULLUP);
  delayMicroseconds(60);
  const int b = digitalRead(pin_);
  return (a == LOW && b == HIGH) ? 0 : 1;
}

// ---------------------------------------------------------------------------
void LedcServo::begin() {
  ledcSetup(ch_, SERVO_PWM_FREQ, SERVO_PWM_BITS);
  // No se conecta el pin hasta el primer comando: el servo no da un salto al arrancar.
}

void LedcServo::writePulseUs(float us) {
  if (!attached_) {
    ledcAttachPin(pin_, ch_);
    attached_ = true;
  }
  const float period = 1e6f / SERVO_PWM_FREQ;
  const uint32_t maxv = (1u << SERVO_PWM_BITS) - 1u;
  ledcWrite(ch_, static_cast<uint32_t>(us / period * maxv + 0.5f));
}

void LedcServo::off() {
  ledcWrite(ch_, 0);
  if (attached_) {
    ledcDetachPin(pin_);
    attached_ = false;
  }
  pinMode(pin_, INPUT);
}

// ---------------------------------------------------------------------------
bool NvsParamStore::load(void* data, size_t size) {
  Preferences p;
  if (!p.begin("robot", true)) return false;
  const size_t n = p.getBytesLength("cfg");
  bool ok = false;
  if (n == size) ok = p.getBytes("cfg", data, size) == size;
  p.end();
  return ok;
}

bool NvsParamStore::save(const void* data, size_t size) {
  Preferences p;
  if (!p.begin("robot", false)) return false;
  const bool ok = p.putBytes("cfg", data, size) == size;
  p.end();
  return ok;
}

bool NvsParamStore::erase() {
  Preferences p;
  if (!p.begin("robot", false)) return false;
  const bool ok = p.remove("cfg");
  p.end();
  return ok;
}

// ---------------------------------------------------------------------------
bool LittleFsStore::begin() {
  ok_ = LittleFS.begin(true);  // formatea si la partición está vacía
  if (ok_ && !LittleFS.exists("/programs")) LittleFS.mkdir("/programs");
  return ok_;
}

bool LittleFsStore::readFile(const char* path, char* buf, size_t cap, size_t* len) {
  if (!ok_ || cap == 0) return false;
  File f = LittleFS.open(path, "r");
  if (!f) return false;
  const size_t sz = f.size();
  if (sz + 1 > cap) {
    f.close();
    return false;
  }
  const size_t n = f.read(reinterpret_cast<uint8_t*>(buf), sz);
  f.close();
  buf[n] = '\0';
  if (len) *len = n;
  return n == sz;
}

bool LittleFsStore::writeFile(const char* path, const char* data, size_t len) {
  if (!ok_) return false;
  File f = LittleFS.open(path, "w");
  if (!f) return false;
  const size_t n = f.write(reinterpret_cast<const uint8_t*>(data), len);
  f.close();
  return n == len;
}

bool LittleFsStore::remove(const char* path) { return ok_ && LittleFS.remove(path); }
bool LittleFsStore::exists(const char* path) { return ok_ && LittleFS.exists(path); }

int LittleFsStore::list(const char* dir, void (*fn)(const char*, size_t, void*), void* ctx) {
  if (!ok_) return 0;
  File d = LittleFS.open(dir);
  if (!d || !d.isDirectory()) return 0;
  int n = 0;
  File f = d.openNextFile();
  while (f) {
    if (!f.isDirectory()) {
      fn(f.name(), f.size(), ctx);
      ++n;
    }
    f = d.openNextFile();
  }
  return n;
}

// ---------------------------------------------------------------------------
const char* Esp32System::resetReason() {
  switch (esp_reset_reason()) {
    case ESP_RST_POWERON: return "poweron";
    case ESP_RST_EXT: return "ext";
    case ESP_RST_SW: return "software";
    case ESP_RST_PANIC: return "panic";
    case ESP_RST_INT_WDT: return "int_wdt";
    case ESP_RST_TASK_WDT: return "task_wdt";
    case ESP_RST_WDT: return "wdt";
    case ESP_RST_DEEPSLEEP: return "deepsleep";
    case ESP_RST_BROWNOUT: return "BROWNOUT";
    case ESP_RST_SDIO: return "sdio";
    default: return "unknown";
  }
}

uint32_t Esp32System::freeHeap() { return ESP.getFreeHeap(); }
void Esp32System::restart() { ESP.restart(); }
const char* Esp32System::btState() { return bt_; }

void esp32EmergencyCoastAll() {
  for (uint8_t i = 0; i < NUM_AXES; ++i) {
    digitalWrite(AXIS_PINS[i].in1, LOW);
    digitalWrite(AXIS_PINS[i].in2, LOW);
    ledcWrite(AXIS_PINS[i].ledcChannel, 0);
  }
}
