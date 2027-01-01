// Host C++ unit tests for PanTiltLight V4 ControlMath & LinkProtocol
#include <cassert>
#include <cstdio>
#include "Config.h"
#include "LinkProtocol.h"
#include "ControlMath.h"

int main() {
  // 1. CRC-8 packet validation & bit-flip rejection
  ControlPacket p = {LINK_MAGIC, LINK_VERSION, FLAG_AIM_ENABLED | FLAG_LIGHT_ON, 42, -500, 750, 0};
  p.crc8 = packetCrc(p);
  assert(packetValid(p));
  p.x ^= 0x01;
  assert(!packetValid(p));
  p.x ^= 0x01;
  assert(packetValid(p));

  // 2. Servo pulse conversion (DS3225MG 500-2500 us / 180 deg)
  assert(ptl::degToUs(0.0f) == 500);
  assert(ptl::degToUs(90.0f) == 1500);
  assert(ptl::degToUs(180.0f) == 2500);
  assert(ptl::degToUs(-10.0f) == 500);
  assert(ptl::degToUs(200.0f) == 2500);

  // 3. Stick deadband & full-scale normalization
  assert(ptl::normalizeStick(2048, 2048, false) == 0);
  assert(ptl::normalizeStick(2048 + JOY_DEADBAND, 2048, false) == 0);
  assert(ptl::normalizeStick(4095, 2048, false) == 1000);
  assert(ptl::normalizeStick(0, 2048, false) == -1000);
  assert(ptl::normalizeStick(4095, 2048, true) == -1000);

  // 4. Slew-limited approach
  assert(ptl::approach(90.0f, 120.0f, 5.0f) == 95.0f);
  assert(ptl::approach(118.0f, 120.0f, 5.0f) == 120.0f);
  assert(ptl::approach(90.0f, 60.0f, 5.0f) == 85.0f);

  // 5. Battery voltage monitor: USB bench, nominal, overvoltage cutoff + hysteresis, undervoltage debounce
  ptl::VbatMonitor mon;
  assert(mon.update(0.0f, 0) == ptl::VbatState::USB_BENCH);
  assert(!mon.lightPermitted());
  assert(mon.update(13.8f, 100) == ptl::VbatState::OK);
  assert(mon.lightPermitted());
  // Overvoltage trips immediately at >=15.6V
  assert(mon.update(15.7f, 200) == ptl::VbatState::OVERVOLT_FAULT);
  assert(!mon.lightPermitted());
  // Hysteresis holds fault at 15.0V, clears at 14.7V
  assert(mon.update(15.0f, 300) == ptl::VbatState::OVERVOLT_FAULT);
  assert(mon.update(14.7f, 400) == ptl::VbatState::OK);
  assert(mon.lightPermitted());
  // Undervoltage debounces for 2000 ms
  assert(mon.update(11.0f, 1000) == ptl::VbatState::OK);
  assert(mon.update(11.0f, 2999) == ptl::VbatState::OK);
  assert(mon.update(11.0f, 3000) == ptl::VbatState::UNDERVOLT_FAULT);
  assert(!mon.lightPermitted());
  // Clears above 12.0V
  assert(mon.update(12.1f, 3500) == ptl::VbatState::OK);
  assert(mon.lightPermitted());

  std::printf("ALL PanTiltLight V4 firmware unit tests PASSED (5/5 suites).\n");
  return 0;
}
