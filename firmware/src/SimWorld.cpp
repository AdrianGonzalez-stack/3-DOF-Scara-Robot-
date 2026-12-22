#include "SimWorld.h"

#include <vector>

SimWorld::SimWorld(const PlantParams& p, const char* dataDir, const char* paramFile)
    : params_(p), store_(paramFile), fs_(dataDir), gripper_(servo_, cfg_.grip), plant_(p) {
  for (int k = 0; k < 2 * NUM_AXES; ++k) {
    lim_[k].reset(new LimitSwitch(limIn_[k], p.ax[k / 2].activeLow));
  }
  Axis* raw[NUM_AXES];
  for (int i = 0; i < NUM_AXES; ++i) {
    axes_[i].reset(new Axis(static_cast<AxisId>(i), motors_[i], enc_[i], *lim_[2 * i], *lim_[2 * i + 1], cfg_.axis[i], nullptr));
    raw[i] = axes_[i].get();
  }
  RobotHw hw{clock_, lock_, store_, fs_, sys_};
  robot_.reset(new Robot(hw, raw, gripper_, cfg_));
  progShell_.reset(new Shell(*robot_, nullptr, CH_PROG));
  robot_->setProgramExecutor(&Shell::progExec, progShell_.get());
}

void SimWorld::begin() {
  // Lecturas iniciales coherentes con la planta antes de arrancar el firmware
  SimMotor* m[NUM_AXES] = {&motors_[0], &motors_[1], &motors_[2]};
  SimEncoder* e[NUM_AXES] = {&enc_[0], &enc_[1], &enc_[2]};
  SimDigitalIn* l[2 * NUM_AXES] = {&limIn_[0], &limIn_[1], &limIn_[2], &limIn_[3], &limIn_[4], &limIn_[5]};
  plant_.step(1e-4, m, e, l, servo_, clock_.millis());
  robot_->begin();
}

void SimWorld::step() {
  SimMotor* m[NUM_AXES] = {&motors_[0], &motors_[1], &motors_[2]};
  SimEncoder* e[NUM_AXES] = {&enc_[0], &enc_[1], &enc_[2]};
  SimDigitalIn* l[2 * NUM_AXES] = {&limIn_[0], &limIn_[1], &limIn_[2], &limIn_[3], &limIn_[4], &limIn_[5]};
  const uint64_t periodUs = 1000000ull / CONTROL_HZ;
  plant_.step(static_cast<double>(periodUs) * 1e-6, m, e, l, servo_, clock_.millis());
  clock_.advanceUs(periodUs);
  robot_->controlTick(CONTROL_DT);
  robot_->service();
  // Como el bucle principal del ESP32: vaciar los eventos en cada vuelta
  Event ev;
  char buf[128];
  while (robot_->popEvent(&ev)) {
    const int n = Shell::formatEvent(ev, buf, sizeof(buf));
    if (n > 0 && events_.size() < (1u << 20)) events_.append(buf, static_cast<size_t>(n) < sizeof(buf) ? static_cast<size_t>(n) : sizeof(buf) - 1);
  }
}

void SimWorld::runMs(uint32_t ms) {
  const uint32_t n = ms * CONTROL_HZ / 1000;
  for (uint32_t k = 0; k < n; ++k) step();
}

bool SimWorld::runUntilIdle(uint32_t maxMs) {
  const uint32_t n = maxMs * CONTROL_HZ / 1000;
  for (uint32_t k = 0; k < n; ++k) {
    step();
    const bool busy = robot_->busy() || robot_->runner().running() || robot_->gripper().busy(clock_.millis());
    if (!busy && k > 2) return true;
  }
  return false;
}

std::string SimWorld::cmd(const std::string& line, uint8_t channel) {
  if (channel >= CH_MAX) channel = CH_USB;
  if (!cmdShells_[channel]) cmdShells_[channel].reset(new Shell(*robot_, nullptr, channel));
  std::vector<char> buf(line.begin(), line.end());
  buf.push_back('\0');
  cmdShells_[channel]->execLine(buf.data());
  return std::string(cmdShells_[channel]->output(), cmdShells_[channel]->outputLen());
}

std::string SimWorld::drainEvents() {
  std::string out;
  out.swap(events_);
  Event e;
  char buf[128];
  while (robot_->popEvent(&e)) {
    const int n = Shell::formatEvent(e, buf, sizeof(buf));
    if (n > 0) out.append(buf, static_cast<size_t>(n) < sizeof(buf) ? static_cast<size_t>(n) : sizeof(buf) - 1);
  }
  return out;
}
