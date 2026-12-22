#include "Events.h"

const char* evSrcName(EvSrc s) {
  switch (s) {
    case EvSrc::ROBOT: return "robot";
    case EvSrc::J1: return "j1";
    case EvSrc::J2: return "j2";
    case EvSrc::J3: return "j3";
    case EvSrc::GRIP: return "grip";
    case EvSrc::PROG: return "prog";
    case EvSrc::CTRL: return "ctrl";
  }
  return "?";
}

const char* evCodeName(EvCode c) {
  switch (c) {
    case EvCode::MOVE_DONE: return "move_done";
    case EvCode::HOME_DONE: return "home_done";
    case EvCode::HOME_FAIL: return "home_fail";
    case EvCode::CAL_DONE: return "cal_done";
    case EvCode::CAL_FAIL: return "cal_fail";
    case EvCode::LIMIT_MIN: return "limit_min";
    case EvCode::LIMIT_MAX: return "limit_max";
    case EvCode::SOFT_MIN: return "soft_min";
    case EvCode::SOFT_MAX: return "soft_max";
    case EvCode::STALL: return "stall";
    case EvCode::OPEN_LOOP_DONE: return "pwm_done";
    case EvCode::STATE: return "state";
    case EvCode::ESTOP: return "estop";
    case EvCode::FAULT: return "fault";
    case EvCode::WATCHDOG: return "watchdog";
    case EvCode::JOG_TIMEOUT: return "jog_timeout";
    case EvCode::BT_LOST: return "bt_lost";
    case EvCode::CTRL_TAKEN: return "taken";
    case EvCode::CTRL_RELEASED: return "released";
    case EvCode::PROG_START: return "start";
    case EvCode::PROG_LINE: return "line";
    case EvCode::PROG_DONE: return "done";
    case EvCode::PROG_ERROR: return "error";
    case EvCode::PROG_PAUSED: return "paused";
    case EvCode::MOTION_FAULT: return "motion_fault";
    case EvCode::HOMEALL_STEP: return "homeall_step";
    case EvCode::HOMEALL_DONE: return "homeall_done";
    case EvCode::HOMEALL_FAIL: return "homeall_fail";
    case EvCode::FOLLOW_ERR: return "follow_err";
  }
  return "?";
}
