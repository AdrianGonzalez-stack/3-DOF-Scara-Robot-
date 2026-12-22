// Modelo físico del robot para la simulación SIL (PC). Valores por defecto ESTIMADOS:
// se sustituyen por pc/config/plant.yaml (exportado a .ini) y se calibran con datos reales
// (pc/analysis/fit_plant.py). Ver docs/SIMULACION.md.
//
// Por eje (lado motor):
//   L di/dt = V − R i − Ke ω            V = duty·Vs (PWM promediado), freno: V = 0, libre: i = 0
//   |i| <= ipeak (TB6612: 3,2 A por canal; J3 con dos canales en paralelo: 6,4 A, desde el 08/11/2026)
//   J ω' = Kt i − b ω − Tc·sign(ω) − T_carga          (rozamiento estático: se pega si |T| < Ts)
//   J = Jm + Jcarga·k²,  k = unidades SI de salida por radián de motor
//   salida = posición del motor / reducción, con holgura (zona muerta) y retardo de correa
//   J2: husillo (avance, rendimiento η; autoblocante si η < 0,5) y gravedad m·g
//   encoder: cpr cuentas por vuelta de motor (cuantizado), finales con rebote, topes mecánicos
#pragma once

#include <cstdint>
#include <random>

#include "SimHal.h"
#include "config.h"

struct PlantAxis {
  // Motor JGB37-520 12 V (ESTIMADO, TODO(HW))
  double R = 3.0;          // ohm
  double L = 1.5e-3;       // H
  double Ke = 0.0111;      // V·s/rad
  double Kt = 0.0111;      // N·m/A
  double Jm = 2.0e-6;      // kg·m² (rotor + reductora, lado motor)
  double bm = 1.0e-6;      // N·m·s/rad
  double Tcm = 1.0e-3;     // N·m, Coulomb lado motor
  double staticFactor = 1.3;
  double gearRatio = 30.0; // TODO(HW)
  double gearEff = 0.7;
  // Transmisión: rotacional (relación) o lineal (avance del husillo en mm/vuelta)
  bool linear = false;
  double transRatio = 1.0;
  double leadMm = 8.0;
  double screwEff = 0.6;
  // Carga (salida)
  double Jload = 0.01;     // kg·m² (rotacional) o kg (lineal)
  double Tcout = 0.05;     // N·m o N, Coulomb en la salida
  double gravityMass = 0;  // kg (solo Z)
  double backlash = 0.2;   // unidades de salida (deg o mm)
  double beltTau = 0.0;    // s (retardo de la correa; 0 = rígida)
  // Driver
  double ipeak = 3.2;      // A
  double icont = 1.2;      // A
  // Encoder y finales
  double cpr = 44.0;
  int encSign = 1;
  int motSign = 1;
  double swMin = -90.0, swMax = 90.0;   // posición de actuación de los finales
  double hardMargin = 3.0;              // tope mecánico más allá del final
  double swHyst = 0.2;
  double bounceMs = 2.0;
  bool activeLow = true;   // como el robot (LIMIT_ACTIVE_LOW 1, medido el 08/11/2026)
  double q0 = 0.0;                      // posición inicial
};

struct PlantParams {
  PlantAxis ax[NUM_AXES];
  double vs = 12.0;
  double substepUs = 250.0;
  uint32_t seed = 1;
  double servoSpeedDegS = 600.0;
  PlantParams();
};

// Lee un fichero "clave = valor" (j1.R = 3.0, vs = 12, ...). Devuelve false si no existe.
bool loadPlantIni(const char* path, PlantParams& p, char* err = nullptr, size_t errCap = 0);

struct AxisPlantState {
  double theta = 0;     // rad, lado motor
  double omega = 0;     // rad/s
  double i = 0;         // A
  double qOut = 0;      // salida tras la holgura [unidades]
  double qLoad = 0;     // posición real de la carga [unidades]
  bool stuck = true;
  bool swMinState = false, swMaxState = false;
  double bounceUntilMs = 0;
  double overCurrentMs = 0;  // tiempo con |i| > icont
  double peakCurrent = 0;
  bool hitHardStop = false;
};

class SimPlant {
 public:
  explicit SimPlant(const PlantParams& p);
  void reset();
  // Avanza dt (s) con las salidas de los motores y actualiza encoders y finales.
  void step(double dt, SimMotor* motors[NUM_AXES], SimEncoder* enc[NUM_AXES], SimDigitalIn* lim[2 * NUM_AXES],
            SimServo& servo, double nowMs);
  const AxisPlantState& state(int i) const { return st_[i]; }
  double gripperAngle() const { return gripAngle_; }
  const PlantParams& params() const { return p_; }
  double unitsPerMotorRad(int i) const;  // deg/rad o mm/rad
  void setPosition(int i, double q);     // coloca la salida (y el motor) en q

 private:
  void stepAxis(int i, double h, SimMotor& m, double nowMs);
  PlantParams p_;
  AxisPlantState st_[NUM_AXES];
  double gripAngle_ = 90.0;
  std::mt19937 rng_;
};
