// Pure portable math & fault-state logic shared by firmware and host unit tests.
#pragma once
#include <stdint.h>
#include <math.h>
#include "Config.h"

namespace ptl {

template <typename T>
inline T clampVal(T v, T lo, T hi) {
  return v < lo ? lo : (v > hi ? hi : v);
}

inline int degToUs(float deg) {
  float d = clampVal(deg, 0.0f, SERVO_TRAVEL_DEG);
  float us = SERVO_MIN_US + (d / SERVO_TRAVEL_DEG) * (SERVO_MAX_US - SERVO_MIN_US);
  return clampVal((int)lroundf(us), SERVO_MIN_US, SERVO_MAX_US);
}

inline float approach(float value, float target, float maxStep) {
  if (value < target) return (value + maxStep < target) ? (value + maxStep) : target;
  return (value - maxStep > target) ? (value - maxStep) : target;
}

inline int16_t normalizeStick(int raw, int center, bool invert) {
  int d = raw - center;
  int mag = d < 0 ? -d : d;
  if (mag <= JOY_DEADBAND) return 0;
  int span = (d > 0 ? 4095 - center : center) - JOY_DEADBAND;
  if (span < 1) span = 1;
  long out = (long)(mag - JOY_DEADBAND) * 1000L / span;
  if (out > 1000) out = 1000;
  if (d < 0) out = -out;
  return (int16_t)(invert ? -out : out);
}

enum class VbatState : uint8_t {
  OK = 0,
  USB_BENCH = 1,
  OVERVOLT_FAULT = 2,
  UNDERVOLT_FAULT = 3
};

struct VbatMonitor {
  VbatState state = VbatState::OK;
  uint32_t uvStartMs = 0;

  VbatState update(float vbatV, uint32_t nowMs) {
    if (vbatV < VBAT_USB_BENCH_THRESH) {
      uvStartMs = 0;
      state = VbatState::USB_BENCH;
      return state;
    }
    if (vbatV >= VBAT_OVERVOLT_TRIP_V) {
      uvStartMs = 0;
      state = VbatState::OVERVOLT_FAULT;
      return state;
    }
    if (state == VbatState::OVERVOLT_FAULT) {
      if (vbatV <= VBAT_OVERVOLT_CLEAR_V) state = VbatState::OK;
      else return state;
    }
    if (vbatV <= VBAT_UNDERVOLT_TRIP_V) {
      if (uvStartMs == 0) uvStartMs = nowMs;
      if ((nowMs - uvStartMs) >= VBAT_UV_DEBOUNCE_MS) {
        state = VbatState::UNDERVOLT_FAULT;
      }
      return state;
    } else {
      uvStartMs = 0;
      if (state == VbatState::UNDERVOLT_FAULT && vbatV >= VBAT_UNDERVOLT_CLEAR_V) {
        state = VbatState::OK;
      } else if (state == VbatState::USB_BENCH) {
        state = VbatState::OK;
      }
    }
    return state;
  }

  bool lightPermitted() const {
    return state == VbatState::OK;
  }
};

}  // namespace ptl
