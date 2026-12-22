// Robot completo en el PC: firmware real (Axis, Robot, Shell...) + HAL simulada + planta.
// Lo usan el simulador SIL (sim_native) y los tests nativos de integración.
#pragma once

#include <cstdint>
#include <memory>
#include <string>

#include "Axis.h"
#include "Gripper.h"
#include "LimitSwitch.h"
#include "Params.h"
#include "Robot.h"
#include "Shell.h"
#include "SimHal.h"
#include "SimPlant.h"

class SimWorld {
 public:
  // dataDir: carpeta con points.csv y programs/ (se carga y se escribe); paramFile: parámetros persistentes.
  SimWorld(const PlantParams& p, const char* dataDir = nullptr, const char* paramFile = nullptr);
  void begin();
  // Un periodo de control (5 ms): planta, tick de control y servicio del supervisor.
  void step();
  // Avanza hasta que el robot deja de estar ocupado o pasa maxMs. Devuelve true si terminó.
  bool runUntilIdle(uint32_t maxMs);
  void runMs(uint32_t ms);

  Robot& robot() { return *robot_; }
  SimClock& clock() { return clock_; }
  SimPlant& plant() { return plant_; }
  SimSystem& sys() { return sys_; }
  MemFs& fs() { return fs_; }
  Shell& progShell() { return *progShell_; }
  // Ejecuta una línea con un Shell interno (canal USB por defecto) y devuelve la salida.
  std::string cmd(const std::string& line, uint8_t channel = CH_USB);
  // Saca los eventos pendientes formateados ("evt ...\n" concatenados)
  std::string drainEvents();
  void setLimitConnected(int idx, bool c) { limIn_[idx].setConnected(c); }

 private:
  PlantParams params_;
  SimClock clock_;
  NullLock lock_;
  MemParamStore store_;
  MemFs fs_;
  SimSystem sys_;
  StoredConfig cfg_;
  SimMotor motors_[NUM_AXES];
  SimEncoder enc_[NUM_AXES];
  SimDigitalIn limIn_[2 * NUM_AXES];
  std::unique_ptr<LimitSwitch> lim_[2 * NUM_AXES];
  std::unique_ptr<Axis> axes_[NUM_AXES];
  SimServo servo_;
  Gripper gripper_;
  SimPlant plant_;
  std::unique_ptr<Robot> robot_;
  std::unique_ptr<Shell> progShell_;
  std::unique_ptr<Shell> cmdShells_[CH_MAX];
  std::string events_;  // eventos ya formateados pendientes de drainEvents()
};
