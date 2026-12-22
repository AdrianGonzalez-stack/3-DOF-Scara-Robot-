#include "SimPlant.h"

#include <cmath>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>

#include "geometry.h"

namespace {
constexpr double PI = 3.14159265358979323846;
constexpr double G = 9.81;
inline double sgn(double v) { return v > 0 ? 1.0 : (v < 0 ? -1.0 : 0.0); }
}  // namespace

PlantParams::PlantParams() {
  // J1: corona 64 : piñón 21 (CAD). Inercia de todo lo que gira con J1 (CAD, ESTIMADO).
  PlantAxis& a = ax[J1];
  a.transRatio = GEOM_J1_GEAR_RATIO;
  a.Jload = 0.0436;
  a.Tcout = 0.08;
  a.backlash = 0.3;
  a.swMin = GEOM_J1_SW_HOME;   // finales de la tapa de la base (D17) = homeoff del firmware
  a.swMax = GEOM_J1_SW_END;
  a.q0 = 175.0;                // dentro de la ventana entre finales
  // J2: husillo Ø8 (avance TODO(HW)), carro + antebrazo + pinza ≈ 1,1 kg (CAD, ESTIMADO)
  PlantAxis& z = ax[J2];
  z.linear = true;
  z.leadMm = HW_SCREW_LEAD;
  z.screwEff = 0.6;
  z.Jload = 1.10;
  z.gravityMass = 1.10;
  z.Tcout = 4.0;
  z.backlash = 0.05;
  // J2: un solo canal del driver 1 (canal B) desde el 08/11/2026 -> ipeak/icont por defecto (3,2 / 1,2 A)
  z.swMin = 0.0;
  z.swMax = GEOM_Z_TRAVEL - 2.0;
  z.q0 = 120.0;
  // J3: correa 44 : 16 (CAD), antebrazo + pinza (CAD, ESTIMADO)
  PlantAxis& c = ax[J3];
  c.transRatio = GEOM_J3_BELT_RATIO;
  c.Jload = 0.0058;
  c.Tcout = 0.03;
  c.backlash = 0.2;
  c.beltTau = 0.004;
  c.ipeak = 6.4;     // J3: driver 2 con los canales A+B en paralelo (desde el 08/11/2026)
  c.icont = 2.4;
  c.swMin = -117.5;  // antes del contacto correa-antebrazo en -118 (EJEMPLO, = homeoff del firmware)
  c.swMax = 116.0;  // antes del contacto en +116,5
  c.q0 = 60.0;
}

bool loadPlantIni(const char* path, PlantParams& p, char* err, size_t errCap) {
  std::ifstream f(path);
  if (!f) {
    if (err) std::snprintf(err, errCap, "no existe %s", path);
    return false;
  }
  std::string line;
  int n = 0;
  while (std::getline(f, line)) {
    ++n;
    const size_t hash = line.find_first_of("#;");
    if (hash != std::string::npos) line = line.substr(0, hash);
    const size_t eq = line.find('=');
    if (eq == std::string::npos) continue;
    auto trim = [](std::string s) {
      const size_t a = s.find_first_not_of(" \t\r");
      const size_t b = s.find_last_not_of(" \t\r");
      return a == std::string::npos ? std::string() : s.substr(a, b - a + 1);
    };
    const std::string key = trim(line.substr(0, eq));
    const double v = std::atof(trim(line.substr(eq + 1)).c_str());
    if (key == "vs") { p.vs = v; continue; }
    if (key == "substep_us") { p.substepUs = v; continue; }
    if (key == "seed") { p.seed = static_cast<uint32_t>(v); continue; }
    if (key == "servo_speed_deg_s") { p.servoSpeedDegS = v; continue; }
    if (key.size() < 4 || key[0] != 'j' || key[2] != '.') continue;
    const int i = key[1] - '1';
    if (i < 0 || i >= NUM_AXES) continue;
    PlantAxis& a = p.ax[i];
    const std::string k = key.substr(3);
    struct { const char* name; double* ptr; } dbl[] = {
        {"R", &a.R}, {"L", &a.L}, {"Ke", &a.Ke}, {"Kt", &a.Kt}, {"Jm", &a.Jm}, {"bm", &a.bm}, {"Tcm", &a.Tcm},
        {"static_factor", &a.staticFactor}, {"gear_ratio", &a.gearRatio}, {"gear_eff", &a.gearEff},
        {"trans_ratio", &a.transRatio}, {"lead_mm", &a.leadMm}, {"screw_eff", &a.screwEff}, {"Jload", &a.Jload},
        {"Tcout", &a.Tcout}, {"gravity_mass", &a.gravityMass}, {"backlash", &a.backlash}, {"belt_tau", &a.beltTau},
        {"ipeak", &a.ipeak}, {"icont", &a.icont}, {"cpr", &a.cpr}, {"sw_min", &a.swMin}, {"sw_max", &a.swMax},
        {"hard_margin", &a.hardMargin}, {"sw_hyst", &a.swHyst}, {"bounce_ms", &a.bounceMs}, {"q0", &a.q0}};
    bool found = false;
    for (auto& d : dbl) {
      if (k == d.name) { *d.ptr = v; found = true; break; }
    }
    if (k == "linear") { a.linear = v != 0; found = true; }
    if (k == "enc_sign") { a.encSign = v < 0 ? -1 : 1; found = true; }
    if (k == "mot_sign") { a.motSign = v < 0 ? -1 : 1; found = true; }
    if (k == "active_low") { a.activeLow = v != 0; found = true; }
    if (!found && err) std::snprintf(err, errCap, "línea %d: clave desconocida %s", n, key.c_str());
  }
  return true;
}

SimPlant::SimPlant(const PlantParams& p) : p_(p), rng_(p.seed) { reset(); }

double SimPlant::unitsPerMotorRad(int i) const {
  const PlantAxis& a = p_.ax[i];
  if (a.linear) return a.leadMm / (2.0 * PI * a.gearRatio);            // mm/rad
  return 180.0 / PI / (a.gearRatio * a.transRatio);                   // deg/rad
}

void SimPlant::setPosition(int i, double q) {
  AxisPlantState& s = st_[i];
  s.theta = (q - 0.0) / unitsPerMotorRad(i);
  s.qOut = s.qLoad = q;
  s.omega = 0;
  s.i = 0;
}

void SimPlant::reset() {
  for (int i = 0; i < NUM_AXES; ++i) {
    st_[i] = AxisPlantState();
    setPosition(i, p_.ax[i].q0);
  }
  gripAngle_ = 90.0;
}

void SimPlant::stepAxis(int i, double h, SimMotor& m, double nowMs) {
  const PlantAxis& a = p_.ax[i];
  AxisPlantState& s = st_[i];
  const double k = unitsPerMotorRad(i);
  // Unidades SI de salida por radián de motor (rad o m)
  const double kSI = a.linear ? a.leadMm * 1e-3 / (2.0 * PI * a.gearRatio) : 1.0 / (a.gearRatio * a.transRatio);
  const double eff = a.gearEff * (a.linear ? a.screwEff : 1.0);
  const double J = a.Jm + a.Jload * kSI * kSI;

  // Eléctrica
  const SimMotor::Drive d = m.drive();
  if (d == SimMotor::Drive::COAST) {
    s.i = 0.0;
  } else {
    const double V = d == SimMotor::Drive::PWM ? static_cast<double>(m.duty()) * a.motSign * p_.vs : 0.0;
    s.i += (V - a.R * s.i - a.Ke * s.omega) / a.L * h;
    if (s.i > a.ipeak) s.i = a.ipeak;
    if (s.i < -a.ipeak) s.i = -a.ipeak;
  }
  if (std::fabs(s.i) > a.icont) s.overCurrentMs += h * 1000.0;
  if (std::fabs(s.i) > s.peakCurrent) s.peakCurrent = std::fabs(s.i);
  const double Tm = a.Kt * s.i;

  // Carga: gravedad (Z). Subiendo, el motor paga m·g/η; bajando, la gravedad arrastra con
  // rendimiento inverso (2 − 1/η); si es <= 0 el husillo es autoblocante.
  double Tg = 0.0;
  if (a.gravityMass > 0) {
    const double F = a.gravityMass * G;
    const double lifting = (Tm > 0 || s.omega > 0) ? 1.0 : 0.0;
    const double backEff = 2.0 - 1.0 / (a.screwEff > 1e-3 ? a.screwEff : 1e-3);
    Tg = lifting > 0 ? F * kSI / eff : F * kSI * (backEff > 0 ? backEff * a.gearEff : 0.0);
  }
  const double Tc = a.Tcm + a.Tcout * kSI / eff;
  const double Ts = Tc * a.staticFactor;

  // Mecánica con adherencia
  const double drive = Tm - Tg;
  if (s.stuck || std::fabs(s.omega) < 1e-3) {
    if (std::fabs(drive) <= Ts) {
      s.omega = 0.0;
      s.stuck = true;
    } else {
      s.stuck = false;
      s.omega += (drive - sgn(drive) * Tc) / J * h;
    }
  } else {
    const double acc = (drive - a.bm * s.omega - sgn(s.omega) * Tc) / J;
    const double nw = s.omega + acc * h;
    // Cruce por cero: queda parado si el par no supera el estático
    if (sgn(nw) != sgn(s.omega) && std::fabs(drive) <= Ts) {
      s.omega = 0.0;
      s.stuck = true;
    } else {
      s.omega = nw;
    }
  }
  s.theta += s.omega * h;

  // Salida: posición del motor -> holgura -> correa -> topes mecánicos
  double qm = s.theta * k;
  const double half = a.backlash * 0.5;
  if (qm - s.qOut > half) s.qOut = qm - half;
  if (qm - s.qOut < -half) s.qOut = qm + half;
  if (a.beltTau > 0) s.qLoad += (s.qOut - s.qLoad) * (h / (a.beltTau + h));
  else s.qLoad = s.qOut;
  const double hardMin = a.swMin - a.hardMargin, hardMax = a.swMax + a.hardMargin;
  s.hitHardStop = false;
  if (s.qLoad < hardMin || s.qLoad > hardMax) {
    const double lim = s.qLoad < hardMin ? hardMin : hardMax;
    const double dq = lim - s.qLoad;
    s.qLoad = lim;
    s.qOut += dq;
    s.theta += dq / k;
    s.omega = 0.0;
    s.stuck = true;
    s.hitHardStop = true;
  }

  // Finales de carrera con histéresis y rebote
  const bool pm = s.swMinState ? (s.qLoad <= a.swMin + a.swHyst) : (s.qLoad <= a.swMin);
  const bool px = s.swMaxState ? (s.qLoad >= a.swMax - a.swHyst) : (s.qLoad >= a.swMax);
  if (pm != s.swMinState || px != s.swMaxState) s.bounceUntilMs = nowMs + a.bounceMs;
  s.swMinState = pm;
  s.swMaxState = px;
}

void SimPlant::step(double dt, SimMotor* motors[NUM_AXES], SimEncoder* enc[NUM_AXES], SimDigitalIn* lim[2 * NUM_AXES],
                    SimServo& servo, double nowMs) {
  const double h = p_.substepUs * 1e-6;
  int n = static_cast<int>(dt / h + 0.5);
  if (n < 1) n = 1;
  const double hh = dt / n;
  for (int k = 0; k < n; ++k) {
    for (int i = 0; i < NUM_AXES; ++i) stepAxis(i, hh, *motors[i], nowMs + k * hh * 1000.0);
  }
  std::uniform_int_distribution<int> coin(0, 1);
  for (int i = 0; i < NUM_AXES; ++i) {
    const PlantAxis& a = p_.ax[i];
    const AxisPlantState& s = st_[i];
    enc[i]->set(static_cast<int64_t>(std::floor(s.theta / (2.0 * PI) * a.cpr)) * a.encSign);
    bool vmin = s.swMinState, vmax = s.swMaxState;
    if (nowMs < s.bounceUntilMs) {  // rebote: lecturas aleatorias
      vmin = coin(rng_) != 0;
      vmax = coin(rng_) != 0 ? vmax : s.swMaxState;
    }
    lim[2 * i]->setLevel(a.activeLow ? !vmin : vmin);
    lim[2 * i + 1]->setLevel(a.activeLow ? !vmax : vmax);
  }
  // Servo: sigue al pulso con velocidad limitada (SG90 ~0,1 s/60°)
  if (servo.on()) {
    const double target = (servo.us() - 500.0) * 180.0 / 2000.0;
    const double maxStep = p_.servoSpeedDegS * dt;
    const double e = target - gripAngle_;
    gripAngle_ += std::fabs(e) < maxStep ? e : sgn(e) * maxStep;
  }
}
