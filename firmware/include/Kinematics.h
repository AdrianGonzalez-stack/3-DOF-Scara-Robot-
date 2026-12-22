// Cinemática del SCARA R-P-R (C++ puro, sin Arduino.h).
//
// Derivada en pc/analysis/kinematics_derivation.py (sympy) a partir de los ejes
// extraídos del CAD; ver docs/KINEMATICS.md. Tabla DH estándar (θ, d, a, α):
//   1: (θ1, 0,  0,  0)     2: (0, d2, L1, 0)     3: (θ3, 0, L3, 0)
// con z del TCP = z0 + d2 (z0 = altura del TCP con d2 = 0).
//
// FK:  x = L1·cosθ1 + L3·cos(θ1+θ3)
//      y = L1·sinθ1 + L3·sin(θ1+θ3)
//      z = z0 + d2
//      φ = θ1 + θ3 (orientación del antebrazo en el plano)
// det J = L1·L3·sinθ3  -> singular con θ3 = 0° (brazo estirado) o ±180° (plegado).
//
// Interfaz en grados y mm. Internamente en double.
#pragma once

#include <cstdint>

namespace kin {

struct Geometry {
  double L1 = 200.0;
  double L3 = 185.0;
  double z0 = 0.0;
  // Zona prohibida sobre la base fija (rectángulo XY ya inflado con el radio de la pinza):
  // si el TCP cae dentro, z debe ser >= keepZ.
  double keepXmin = 0.0, keepXmax = 0.0, keepYmin = 0.0, keepYmax = 0.0, keepZ = -1e9;
  double singularDeg = 3.0;  // |sinθ3| < sin(singularDeg) se considera singular
};

struct Joints {
  double q1 = 0.0;  // θ1 [deg]
  double d2 = 0.0;  // [mm]
  double q3 = 0.0;  // θ3 [deg]
};

struct Pose {
  double x = 0.0, y = 0.0, z = 0.0;  // TCP [mm]
  double phi = 0.0;                  // orientación del antebrazo [deg] (informativa)
};

struct Limits {
  double min[3] = {-180.0, 0.0, -180.0};
  double max[3] = {180.0, 1000.0, 180.0};
};

enum class Status : uint8_t { OK = 0, UNREACHABLE, SINGULAR, OUT_OF_RANGE, KEEP_OUT };

// Codo: POS = θ3 > 0, NEG = θ3 < 0, ANY = elegir (dentro de límites, el más cercano al actual).
enum class Elbow : int8_t { NEG = -1, ANY = 0, POS = 1 };

const char* statusName(Status s);

Pose fk(const Geometry& g, const Joints& q);

// Jacobiano 3x3 de posición (columnas: ∂/∂θ1 [mm/rad], ∂/∂d2 [-], ∂/∂θ3 [mm/rad]).
void jacobian(const Geometry& g, const Joints& q, double J[3][3]);
double jacobianDet(const Geometry& g, const Joints& q);
bool isSingular(const Geometry& g, const Joints& q);

// IK analítica. Rellena sol[0] (θ3 >= 0) y sol[1] (θ3 < 0); devuelve cuántas existen (0..2).
int ikBoth(const Geometry& g, double x, double y, double z, Joints sol[2]);

// IK con selección de codo y validación (alcance, singularidad, límites, zona prohibida).
// `current` se usa para elegir la solución más cercana con Elbow::ANY.
Status ik(const Geometry& g, const Limits& lim, double x, double y, double z, Elbow elbow,
          const Joints& current, Joints* out);

// Validación de una configuración articular.
Status checkJoints(const Geometry& g, const Limits& lim, const Joints& q);
bool inKeepOut(const Geometry& g, double x, double y, double z);

// Velocidad articular para una velocidad cartesiana (vx, vy, vz) [mm/s] -> [deg/s, mm/s, deg/s].
Status inverseVelocity(const Geometry& g, const Joints& q, const double v[3], double qd[3]);

// Radio alcanzable [rmin, rmax] (corona del espacio de trabajo).
double reachMin(const Geometry& g);
double reachMax(const Geometry& g);

double wrapDeg(double a);  // a (-180, 180]

}  // namespace kin
