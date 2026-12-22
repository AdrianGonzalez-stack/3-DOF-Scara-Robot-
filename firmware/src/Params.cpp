#include "Params.h"

#include <cmath>
#include <cstdio>
#include <cstring>

#include "geometry.h"

// ---------------------------------------------------------------------------
// Valores por defecto (conservadores). Ver docs/CALIBRACION.md y docs/PENDIENTES_HW.md.
// ---------------------------------------------------------------------------
void defaultAxisParams(AxisId id, AxisParams& p) {
  std::memset(static_cast<void*>(&p), 0, sizeof(p));
  p.maxDuty = DEFAULT_MAX_DUTY;
  p.minDuty = 0.06f;      // TODO(HW): PWM al que empieza a moverse cada eje
  p.iMax = 0.15f;
  p.homeDuty = 0.18f;     // TODO(HW): la velocidad real depende de la reducci�n
  p.homeSlow = 0.10f;
  p.softMargin = 2.0f;
  p.stallDuty = 0.20f;
  p.stallMs = 400;
  p.motDir = 1;           // TODO(HW): t04
  p.encDir = 1;           // TODO(HW): t04 / cal
  p.homeDir = -1;         // home en el final MIN ("inicio" / "abajo"), según el PDF
  p.softOn = 1;
  p.calibrated = 0;
  p.homeTwice = 1;
  p.faultBrake = 0;       // motores libres en fallo (regla de seguridad); ver SEGURIDAD.md para J2
  const double motorCountsPerRev = HW_ENCODER_CPR * HW_GEARBOX_RATIO;  // TODO(HW)
  switch (id) {
    case J1:
      // cuentas/grado = cuentas por vuelta del eje de salida del motor × relación 64:21 / 360
      p.cpu = static_cast<float>(motorCountsPerRev * GEOM_J1_GEAR_RATIO / 360.0);
      // PID optimizado en el simulador (ITAE, planta ESTIMADA): reajustar con t08
      p.kp = 0.0612f; p.ki = 0.0419f; p.kd = 0.00379f;  // informe/tablas/pid_comparacion.md
      p.deadband = 0.20f;
      p.vmax = 20.0f; p.amax = 40.0f;
      // Ventana entre los finales de la tapa de la base (D17); confirmar con t06/cal
      p.homeOff = static_cast<float>(GEOM_J1_SW_HOME);                     // TODO(HW): t06
      p.travel = static_cast<float>(GEOM_J1_SW_END - GEOM_J1_SW_HOME);     // TODO(HW): lo mide cal
      p.softMin = static_cast<float>(GEOM_J1_SW_HOME + GEOM_J1_SW_MARGIN);
      p.softMax = static_cast<float>(GEOM_J1_SW_END - GEOM_J1_SW_MARGIN);
      break;
    case J2:
      p.cpu = static_cast<float>(motorCountsPerRev / HW_SCREW_LEAD);
      p.kp = 0.371f; p.ki = 0.919f; p.kd = 0.0146f;  // optimizado en simulación (ITAE)
      p.deadband = 0.10f;
      p.vmax = 15.0f; p.amax = 30.0f;
      p.ff = 0.0f;           // TODO(HW): feedforward de gravedad (0 si el husillo es autoblocante)
      p.homeOff = 0.0f;      // d2 en el borde del final "J2 abajo" (TODO(HW): unos mm sobre el tope)
      p.travel = static_cast<float>(GEOM_Z_TRAVEL);
      // Límite inferior: zona de choque motor codo / motor J1 (D07): 8,6 mm + margen
      p.softMin = 12.0f;
      p.softMax = static_cast<float>(GEOM_Z_TRAVEL - 5.0);
      break;
    case J3:
    default:
      p.cpu = static_cast<float>(motorCountsPerRev * GEOM_J3_BELT_RATIO / 360.0);
      p.kp = 0.0378f; p.ki = 0.0486f; p.kd = 0.00116f;  // optimizado en simulación (ITAE)
      p.deadband = 0.20f;
      p.vmax = 25.0f; p.amax = 50.0f;
      // Valores REALES medidos en el robot el 13/12/2026 (t17_j3_ajuste), guardados en su flash con set/save y
      // no aquí, porque estos valores por defecto van emparejados con la planta estimada del simulador:
      //   kp 0.055  ki 0.02  kd 0.004  kv 0.0158  kf 0.06  ka 0.0012  maxduty 0.95  vmax 60  amax 600
      // (kv incluye lo que resta el término derivativo; a 70 °/s sostenidos el motor satura)
      // Los finales de J3 deben actuar dentro del rango geométrico del CAD [-121°, +119°]
      p.homeOff = -117.5f;   // TODO(HW): θ3 en el final "J3 inicio" (EJEMPLO)
      p.travel = 236.0f;     // TODO(HW): hasta el final "J3 fin" en +117° (EJEMPLO)
      p.softMin = -116.5f; p.softMax = 115.0f;
      break;
  }
  // Los límites blandos de J3 nunca deben superar los geométricos del CAD
  if (id == J3 && GEOM_THETA3_MIN > -360.0) {
    if (p.softMin < GEOM_THETA3_MIN) p.softMin = static_cast<float>(GEOM_THETA3_MIN);
    if (p.softMax > GEOM_THETA3_MAX) p.softMax = static_cast<float>(GEOM_THETA3_MAX);
  }
}

void defaultGeomParams(GeomParams& g) {
  g.L1 = static_cast<float>(GEOM_L1);
  g.L3 = static_cast<float>(GEOM_L3);
  g.z0 = static_cast<float>(GEOM_Z0);
  g.keepXmin = static_cast<float>(GEOM_KEEP_XMIN);
  g.keepXmax = static_cast<float>(GEOM_KEEP_XMAX);
  g.keepYmin = static_cast<float>(GEOM_KEEP_YMIN);
  g.keepYmax = static_cast<float>(GEOM_KEEP_YMAX);
  g.keepZ = static_cast<float>(GEOM_KEEP_Z);
  g.cartVmax = 40.0f;
  g.cartAmax = 80.0f;
  // Postura para bajar Z en home all: dentro de la ventana de J1 (D17), TCP fuera de la huella de
  // la base y lejos de la zona de cubos de EJEMPLO (θ1 = 175°, θ3 = −30° -> TCP en (−351, 124) mm). TODO(HW)
  g.homeSafeQ1 = 175.0f;
  g.homeSafeQ3 = -30.0f;
  g.zLift = 20.0f;
  g.speedPct = 50.0f;
  g.singularDeg = 3.0f;
}

void defaultConfig(StoredConfig& c) {
  std::memset(static_cast<void*>(&c), 0, sizeof(c));
  c.magic = CONFIG_MAGIC;
  c.version = CONFIG_VERSION;
  c.size = static_cast<uint16_t>(sizeof(StoredConfig));
  for (uint8_t i = 0; i < NUM_AXES; ++i) defaultAxisParams(static_cast<AxisId>(i), c.axis[i]);
  c.grip = GripperCfg();
  defaultGeomParams(c.geom);
  c.crc = configCrc(c);
}

namespace {
uint32_t crc32(const uint8_t* p, size_t n) {
  uint32_t crc = 0xFFFFFFFFu;
  for (size_t i = 0; i < n; ++i) {
    crc ^= p[i];
    for (int k = 0; k < 8; ++k) crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
  }
  return ~crc;
}

// --- Formato v4 (hasta el 13/12/2026): AxisParams sin kf ni ka. Solo para migrar lo guardado. ---
struct AxisParamsV4 {
  float kp, ki, kd, iMax;
  float cpu, maxDuty, minDuty, deadband;
  float vmax, amax, ff, kv;
  float homeDuty, homeSlow, homeOff, travel, softMargin, softMin, softMax;
  float stallDuty;
  uint16_t stallMs;
  int8_t motDir, encDir, homeDir;
  uint8_t softOn, calibrated, homeTwice, faultBrake;
};
struct StoredConfigV4 {
  uint32_t magic;
  uint16_t version;
  uint16_t size;
  AxisParamsV4 axis[NUM_AXES];
  GripperCfg grip;
  GeomParams geom;
  uint32_t crc;
};

bool loadV4(hal::IParamStore& store, StoredConfig& c) {
  StoredConfigV4 o;
  std::memset(static_cast<void*>(&o), 0, sizeof(o));
  if (!store.load(&o, sizeof(o))) return false;
  if (o.magic != CONFIG_MAGIC || o.version != 4 || o.size != sizeof(o)) return false;
  if (o.crc != crc32(reinterpret_cast<const uint8_t*>(&o), offsetof(StoredConfigV4, crc))) return false;
  defaultConfig(c);
  for (uint8_t i = 0; i < NUM_AXES; ++i) {
    const AxisParamsV4& s = o.axis[i];
    AxisParams& d = c.axis[i];
    d.kp = s.kp; d.ki = s.ki; d.kd = s.kd; d.iMax = s.iMax;
    d.cpu = s.cpu; d.maxDuty = s.maxDuty; d.minDuty = s.minDuty; d.deadband = s.deadband;
    d.vmax = s.vmax; d.amax = s.amax; d.ff = s.ff; d.kv = s.kv;
    d.kf = 0.0f; d.ka = 0.0f;  // lo guardado no los tenía: el eje se comporta como antes
    d.homeDuty = s.homeDuty; d.homeSlow = s.homeSlow; d.homeOff = s.homeOff; d.travel = s.travel;
    d.softMargin = s.softMargin; d.softMin = s.softMin; d.softMax = s.softMax;
    d.stallDuty = s.stallDuty; d.stallMs = s.stallMs;
    d.motDir = s.motDir; d.encDir = s.encDir; d.homeDir = s.homeDir;
    d.softOn = s.softOn; d.calibrated = s.calibrated; d.homeTwice = s.homeTwice; d.faultBrake = s.faultBrake;
  }
  c.grip = o.grip;
  c.geom = o.geom;
  c.crc = configCrc(c);
  return true;
}
}  // namespace

uint32_t configCrc(const StoredConfig& c) {
  // CRC-32 (IEEE) de todo el bloque salvo el propio campo crc
  return crc32(reinterpret_cast<const uint8_t*>(&c), offsetof(StoredConfig, crc));
}

bool loadConfig(hal::IParamStore& store, StoredConfig& c) {
  StoredConfig tmp;
  std::memset(static_cast<void*>(&tmp), 0, sizeof(tmp));
  const bool ok = store.load(&tmp, sizeof(tmp)) && tmp.magic == CONFIG_MAGIC &&
                  tmp.version == CONFIG_VERSION && tmp.size == sizeof(StoredConfig) &&
                  tmp.crc == configCrc(tmp);
  if (ok) {
    c = tmp;
    return true;
  }
  if (loadV4(store, c)) return true;  // configuración de antes de kf/ka: se conserva (en RAM; save la reescribe en v5)
  defaultConfig(c);
  return false;
}

bool saveConfig(hal::IParamStore& store, StoredConfig& c) {
  c.magic = CONFIG_MAGIC;
  c.version = CONFIG_VERSION;
  c.size = static_cast<uint16_t>(sizeof(StoredConfig));
  c.crc = configCrc(c);
  return store.save(&c, sizeof(c));
}

bool eraseConfig(hal::IParamStore& store) { return store.erase(); }

// ---------------------------------------------------------------------------
// Tablas de claves
// ---------------------------------------------------------------------------
#define AXF(k, f, lo, hi, h) {k, ParamType::F32, static_cast<uint16_t>(offsetof(AxisParams, f)), lo, hi, h}
#define AXI(k, f, lo, hi, h) {k, ParamType::I8, static_cast<uint16_t>(offsetof(AxisParams, f)), lo, hi, h}
#define AXU(k, f, lo, hi, h) {k, ParamType::U8, static_cast<uint16_t>(offsetof(AxisParams, f)), lo, hi, h}
#define AXW(k, f, lo, hi, h) {k, ParamType::U16, static_cast<uint16_t>(offsetof(AxisParams, f)), lo, hi, h}

const ParamDesc AXIS_PARAM_TABLE[] = {
    AXF("kp", kp, 0.0f, 100.0f, "ganancia proporcional [duty/unidad]"),
    AXF("ki", ki, 0.0f, 100.0f, "ganancia integral [duty/(unidad·s)]"),
    AXF("kd", kd, 0.0f, 10.0f, "ganancia derivativa [duty·s/unidad]"),
    AXF("imax", iMax, 0.0f, 1.0f, "límite del término integral [duty]"),
    AXF("cpu", cpu, 0.01f, 1e6f, "cuentas de encoder por unidad"),
    AXF("maxduty", maxDuty, 0.0f, HARD_MAX_DUTY, "PWM máximo"),
    AXF("minduty", minDuty, 0.0f, 0.5f, "compensación de fricción [duty]"),
    AXF("db", deadband, 0.0f, 10.0f, "zona muerta [unidad]"),
    AXF("vmax", vmax, 0.01f, 1000.0f, "velocidad máxima [unidad/s]"),
    AXF("amax", amax, 0.01f, 10000.0f, "aceleración máxima [unidad/s²]"),
    AXF("ff", ff, -0.5f, 0.5f, "feedforward de gravedad [duty]"),
    AXF("kv", kv, 0.0f, 1.0f, "feedforward de velocidad [duty/(unidad/s)]"),
    AXF("kf", kf, 0.0f, 0.3f, "feedforward de rozamiento seco [duty]"),
    AXF("ka", ka, 0.0f, 0.05f, "feedforward de aceleración [duty/(unidad/s²)]"),
    // Hasta el tope absoluto: Z con el codo montado solo sube con PWM alto (validateConfig exige homeduty <= maxduty)
    AXF("homeduty", homeDuty, 0.05f, HARD_MAX_DUTY, "PWM de aproximación al final"),
    AXF("homeslow", homeSlow, 0.03f, 0.6f, "PWM de suelta y 2ª aproximación"),
    AXF("homeoff", homeOff, -1000.0f, 1000.0f, "posición en el borde del final de home"),
    AXF("travel", travel, 0.0f, 2000.0f, "recorrido entre bordes de finales (cal)"),
    AXF("softmargin", softMargin, 0.0f, 50.0f, "margen de los límites blandos"),
    AXF("softmin", softMin, -1000.0f, 1000.0f, "límite blando inferior"),
    AXF("softmax", softMax, -1000.0f, 1000.0f, "límite blando superior"),
    AXF("stallduty", stallDuty, 0.05f, 1.0f, "|duty| a partir del que se vigila el calado"),
    AXW("stallms", stallMs, 50.0f, 5000.0f, "tiempo de calado [ms]"),
    AXI("motdir", motDir, -1.0f, 1.0f, "sentido del motor (1/-1)"),
    AXI("encdir", encDir, -1.0f, 1.0f, "sentido del encoder (1/-1)"),
    AXI("homedir", homeDir, -1.0f, 1.0f, "-1 = home en MIN, 1 = en MAX"),
    AXU("soft", softOn, 0.0f, 1.0f, "límites blandos activos (0/1)"),
    AXU("calibrated", calibrated, 0.0f, 1.0f, "calibrado con cal (0/1)"),
    AXU("hometwice", homeTwice, 0.0f, 1.0f, "2ª aproximación lenta (0/1)"),
    AXU("faultbrake", faultBrake, 0.0f, 1.0f, "freno en vez de libre en fallo (0/1)"),
};
const size_t AXIS_PARAM_COUNT = sizeof(AXIS_PARAM_TABLE) / sizeof(AXIS_PARAM_TABLE[0]);

#define GF(k, f, lo, hi, h) {k, ParamType::F32, static_cast<uint16_t>(offsetof(GeomParams, f)), lo, hi, h}
const ParamDesc GEOM_PARAM_TABLE[] = {
    GF("L1", L1, 10.0f, 1000.0f, "distancia J1-J3 [mm]"),
    GF("L3", L3, 10.0f, 1000.0f, "distancia J3-TCP [mm]"),
    GF("z0", z0, -500.0f, 500.0f, "z del TCP con d2=0 [mm]"),
    GF("keepxmin", keepXmin, -10000.0f, 10000.0f, "zona prohibida x mín [mm]"),
    GF("keepxmax", keepXmax, -10000.0f, 10000.0f, "zona prohibida x máx [mm]"),
    GF("keepymin", keepYmin, -10000.0f, 10000.0f, "zona prohibida y mín [mm]"),
    GF("keepymax", keepYmax, -10000.0f, 10000.0f, "zona prohibida y máx [mm]"),
    GF("keepz", keepZ, -10000.0f, 10000.0f, "z mínima del TCP en la zona prohibida [mm]"),
    GF("cartvmax", cartVmax, 1.0f, 500.0f, "velocidad cartesiana máx. [mm/s]"),
    GF("cartamax", cartAmax, 1.0f, 5000.0f, "aceleración cartesiana máx. [mm/s²]"),
    GF("homesafe", homeSafeQ1, -360.0f, 360.0f, "θ1 seguro para el homing de Z [deg]"),
    GF("homesafe3", homeSafeQ3, -360.0f, 360.0f, "θ3 seguro para el homing de Z [deg]"),
    GF("zlift", zLift, 0.0f, 100.0f, "subida previa de Z en home all [mm]"),
    GF("speed", speedPct, 1.0f, 100.0f, "velocidad global [%]"),
    GF("singular", singularDeg, 0.5f, 30.0f, "umbral de singularidad en θ3 [deg]"),
};
const size_t GEOM_PARAM_COUNT = sizeof(GEOM_PARAM_TABLE) / sizeof(GEOM_PARAM_TABLE[0]);

#define GR(k, f, lo, hi, h) {k, ParamType::F32, static_cast<uint16_t>(offsetof(GripperCfg, f)), lo, hi, h}
const ParamDesc GRIP_PARAM_TABLE[] = {
    GR("us0", us0, 400.0f, 2600.0f, "pulso a 0° [us]"),
    GR("us180", us180, 400.0f, 2600.0f, "pulso a 180° [us]"),
    GR("min", minDeg, 0.0f, 180.0f, "ángulo mínimo mecánico [deg]"),
    GR("max", maxDeg, 0.0f, 180.0f, "ángulo máximo mecánico [deg]"),
    GR("open", openDeg, 0.0f, 180.0f, "ángulo de pinza abierta [deg]"),
    GR("close", closeDeg, 0.0f, 180.0f, "ángulo de pinza cerrada [deg]"),
    {"movems", ParamType::U16, static_cast<uint16_t>(offsetof(GripperCfg, moveMs)), 0.0f, 5000.0f, "espera tras mover la pinza [ms]"},
};
const size_t GRIP_PARAM_COUNT = sizeof(GRIP_PARAM_TABLE) / sizeof(GRIP_PARAM_TABLE[0]);

const ParamDesc* findParam(const ParamDesc* table, size_t n, const char* key) {
  for (size_t i = 0; i < n; ++i) {
    if (std::strcmp(table[i].key, key) == 0) return &table[i];
  }
  // Búsqueda sin distinguir mayúsculas (L1/l1)
  for (size_t i = 0; i < n; ++i) {
    const char* a = table[i].key;
    const char* b = key;
    while (*a && *b && ((*a | 0x20) == (*b | 0x20))) { ++a; ++b; }
    if (*a == '\0' && *b == '\0') return &table[i];
  }
  return nullptr;
}

float getParam(const void* base, const ParamDesc& d) {
  const uint8_t* p = static_cast<const uint8_t*>(base) + d.offset;
  switch (d.type) {
    case ParamType::F32: { float v; std::memcpy(&v, p, sizeof(v)); return v; }
    case ParamType::I8: { int8_t v; std::memcpy(&v, p, 1); return static_cast<float>(v); }
    case ParamType::U8: return static_cast<float>(*p);
    case ParamType::U16: { uint16_t v; std::memcpy(&v, p, 2); return static_cast<float>(v); }
  }
  return 0.0f;
}

bool setParam(void* base, const ParamDesc& d, float value) {
  if (!(value >= d.minV && value <= d.maxV)) return false;
  uint8_t* p = static_cast<uint8_t*>(base) + d.offset;
  switch (d.type) {
    case ParamType::F32: std::memcpy(p, &value, sizeof(value)); break;
    case ParamType::I8: {
      int8_t v = static_cast<int8_t>(std::lround(value));
      if ((d.minV < 0) && v == 0) return false;  // los sentidos solo admiten 1 / -1
      std::memcpy(p, &v, 1);
      break;
    }
    case ParamType::U8: *p = static_cast<uint8_t>(std::lround(value)); break;
    case ParamType::U16: { uint16_t v = static_cast<uint16_t>(std::lround(value)); std::memcpy(p, &v, 2); break; }
  }
  return true;
}

bool validateConfig(const StoredConfig& c, char* msg, size_t cap) {
  for (uint8_t i = 0; i < NUM_AXES; ++i) {
    const AxisParams& a = c.axis[i];
    const char* n = AXIS_NAMES[i];
    if (!(a.cpu > 0)) { std::snprintf(msg, cap, "%s cpu<=0", n); return false; }
    if (a.maxDuty > HARD_MAX_DUTY || a.maxDuty <= 0) { std::snprintf(msg, cap, "%s maxduty", n); return false; }
    if (a.minDuty >= a.maxDuty) { std::snprintf(msg, cap, "%s minduty>=maxduty", n); return false; }
    if (a.softMin >= a.softMax) { std::snprintf(msg, cap, "%s softmin>=softmax", n); return false; }
    if (a.homeSlow > a.homeDuty) { std::snprintf(msg, cap, "%s homeslow>homeduty", n); return false; }
    if (a.homeDuty > a.maxDuty) { std::snprintf(msg, cap, "%s homeduty>maxduty", n); return false; }
    if (a.motDir != 1 && a.motDir != -1) { std::snprintf(msg, cap, "%s motdir", n); return false; }
    if (a.encDir != 1 && a.encDir != -1) { std::snprintf(msg, cap, "%s encdir", n); return false; }
  }
  if (!(c.geom.L1 > 0 && c.geom.L3 > 0)) { std::snprintf(msg, cap, "geom L1/L3"); return false; }
  if (c.grip.minDeg > c.grip.maxDeg) { std::snprintf(msg, cap, "grip min>max"); return false; }
  if (msg && cap) msg[0] = '\0';
  return true;
}
