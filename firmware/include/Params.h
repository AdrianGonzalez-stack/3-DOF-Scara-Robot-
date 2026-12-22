// Parámetros ajustables en ejecución y persistentes en flash (C++ puro).
//
// StoredConfig es un bloque POD con magic + versión + tamaño + CRC: si al cargar
// no coinciden (otra versión del firmware o datos corruptos) se descartan y se usan
// los valores por defecto. La persistencia la hace hal::IParamStore (NVS en el ESP32).
//
// Todos los valores marcados TODO(HW) se ajustan el día de las pruebas (docs/PENDIENTES_HW.md).
#pragma once

#include <cstddef>
#include <cstdint>

#include "Gripper.h"
#include "Hal.h"
#include "config.h"

struct AxisParams {
  // PID
  float kp, ki, kd, iMax;
  // Escala y salida
  float cpu;        // cuentas de encoder por unidad (deg o mm)
  float maxDuty;    // PWM máximo
  float minDuty;    // compensación de fricción estática
  float deadband;   // zona muerta de error [unidad]
  // Movimiento
  float vmax;       // [unidad/s]
  float amax;       // [unidad/s²]
  float ff;         // feedforward constante (gravedad, J2) [duty]
  float kv;         // feedforward de velocidad [duty por unidad/s]
  float kf;         // feedforward de rozamiento seco, con el signo de la velocidad de referencia [duty]
  float ka;         // feedforward de aceleración [duty por unidad/s²]
  // Homing / calibración
  float homeDuty;   // PWM de la aproximación rápida
  float homeSlow;   // PWM de la suelta / 2ª aproximación
  float homeOff;    // posición asignada al borde de suelta del final de home
  float travel;     // recorrido entre bordes de los finales (lo mide cal)
  float softMargin; // margen de los límites blandos respecto a los bordes
  float softMin, softMax;
  // Calado
  float stallDuty;  // por encima de este |duty| se vigila el calado
  uint16_t stallMs;
  int8_t motDir;    // 1 / -1: sentido del motor
  int8_t encDir;    // 1 / -1: sentido del encoder
  int8_t homeDir;   // -1 = home en MIN, 1 = home en MAX
  uint8_t softOn;   // límites blandos activos
  uint8_t calibrated;
  uint8_t homeTwice;   // 2ª aproximación lenta
  uint8_t faultBrake;  // 1 = freno en fallo (en vez de libre)
};

// Geometría y opciones del robot (valores por defecto desde geometry.h = CAD)
struct GeomParams {
  float L1, L3, z0;
  float keepXmin, keepXmax, keepYmin, keepYmax, keepZ;
  float cartVmax, cartAmax;   // movel / jogc [mm/s, mm/s²]
  float homeSafeQ1;           // θ1 seguro para hacer el homing de Z
  float homeSafeQ3;           // θ3 seguro para hacer el homing de Z (TCP fuera de la base)
  float zLift;                // subida previa de Z en home all [mm]
  float speedPct;             // velocidad global 1..100 %
  float singularDeg;
};

struct StoredConfig {
  uint32_t magic;
  uint16_t version;
  uint16_t size;
  AxisParams axis[NUM_AXES];
  GripperCfg grip;
  GeomParams geom;
  uint32_t crc;
};

constexpr uint32_t CONFIG_MAGIC = 0x52425431;  // "RBT1"
constexpr uint16_t CONFIG_VERSION = 5;  // 5: kf y ka por eje (una configuración v4 guardada se migra al cargar)

void defaultAxisParams(AxisId id, AxisParams& p);
void defaultGeomParams(GeomParams& g);
void defaultConfig(StoredConfig& c);
uint32_t configCrc(const StoredConfig& c);

// Persistencia. load(): false si no había datos válidos (c queda con los valores por defecto).
bool loadConfig(hal::IParamStore& store, StoredConfig& c);
bool saveConfig(hal::IParamStore& store, StoredConfig& c);
bool eraseConfig(hal::IParamStore& store);

// --- Tabla de claves para set/get ------------------------------------------
enum class ParamType : uint8_t { F32, I8, U8, U16 };

struct ParamDesc {
  const char* key;
  ParamType type;
  uint16_t offset;
  float minV, maxV;
  const char* help;
};

// Grupo "eje" (set j1 kp 1.2), grupo "geom" (geom L3 185) y grupo "grip" (set grip open 80).
extern const ParamDesc AXIS_PARAM_TABLE[];
extern const size_t AXIS_PARAM_COUNT;
extern const ParamDesc GEOM_PARAM_TABLE[];
extern const size_t GEOM_PARAM_COUNT;
extern const ParamDesc GRIP_PARAM_TABLE[];
extern const size_t GRIP_PARAM_COUNT;

const ParamDesc* findParam(const ParamDesc* table, size_t n, const char* key);
float getParam(const void* base, const ParamDesc& d);
// Devuelve false si el valor está fuera de [minV, maxV] (no se escribe).
bool setParam(void* base, const ParamDesc& d, float value);

// Comprobación de coherencia (selftest): escribe el primer problema en msg.
bool validateConfig(const StoredConfig& c, char* msg, size_t cap);
