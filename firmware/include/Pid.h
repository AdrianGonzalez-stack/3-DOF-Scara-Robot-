// PID de posición propio (C++ puro, sin Arduino.h; se prueba en test/test_pid).
//
// u = Kp·e + I − Kd·dy/dt + ff
//  - Derivada sobre la MEDIDA (no sobre el error): sin picos al cambiar la referencia.
//    La derivada se filtra con un paso bajo de 1er orden (dTau).
//  - Anti-windup: el integrador se congela cuando la salida satura en el mismo
//    sentido que el error, y además se limita a ±iMax.
//  - Zona muerta: si |e| < deadband no se integra y el término P+D no se aplica
//    (solo queda el feedforward), para evitar oscilaciones de ciclo límite por la holgura.
//  - Compensación de fricción: fuera de la zona muerta se suma minDuty en el sentido de u.
//  - ff: feedforward externo (gravedad en Z, velocidad en TRACK).
#pragma once

struct PidConfig {
  float kp = 0.0f;
  float ki = 0.0f;
  float kd = 0.0f;
  float outMax = 0.4f;     // saturación |u| <= outMax
  float iMax = 0.2f;       // límite del término integral (en unidades de duty)
  float deadband = 0.0f;   // en unidades del eje
  float minDuty = 0.0f;    // compensación de fricción estática
  float dTau = 0.01f;      // s, filtro de la derivada
};

class Pid {
 public:
  Pid() = default;
  explicit Pid(const PidConfig& c) : cfg_(c) {}

  void setConfig(const PidConfig& c) { cfg_ = c; }
  const PidConfig& config() const { return cfg_; }

  // Reinicia el estado sin salto (bumpless): integrador a cero y derivada desde la medida actual.
  void reset(float measurement);

  // Un paso del regulador. dt en segundos (> 0).
  float update(float setpoint, float measurement, float dt, float feedforward = 0.0f);

  float integral() const { return i_; }
  float lastError() const { return e_; }
  bool saturated() const { return sat_; }
  float pTerm() const { return p_; }
  float dTerm() const { return d_; }

 private:
  PidConfig cfg_;
  float i_ = 0.0f;
  float e_ = 0.0f;
  float p_ = 0.0f;
  float d_ = 0.0f;
  float prevMeas_ = 0.0f;
  float dFilt_ = 0.0f;
  bool init_ = false;
  bool sat_ = false;
};
