// The packet the joystick box sends to the light unit over ESP-NOW.
// Both boards are built from this one file, so they always agree on the format.
// If you change this struct, bump LINK_VERSION and re-flash BOTH boards.
#pragma once
#include <stdint.h>

constexpr uint16_t LINK_MAGIC = 0x5054;  // "PT" — rejects stray ESP-NOW traffic
constexpr uint8_t LINK_VERSION = 2;

enum : uint8_t {
  FLAG_AIM_ENABLED = 1 << 0,  // joystick moves the light
  FLAG_LIGHT_ON = 1 << 1,     // light output requested on
};

struct __attribute__((packed)) ControlPacket {
  uint16_t magic;
  uint8_t version;
  uint8_t flags;
  uint32_t seq;  // increments every packet; used for link-quality stats
  int16_t x;     // pan command,  -1000..1000, 0 = stick centred (deadband applied)
  int16_t y;     // tilt command, -1000..1000
};
