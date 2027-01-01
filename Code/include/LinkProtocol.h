// PanTiltLight V4 ESP-NOW packet with CRC-8 integrity check.
#pragma once
#include <stdint.h>
#include <stddef.h>

constexpr uint16_t LINK_MAGIC   = 0x5054;  // "PT"
constexpr uint8_t  LINK_VERSION = 4;

enum : uint8_t {
  FLAG_AIM_ENABLED = 1 << 0,  // joystick moves the pan-tilt head
  FLAG_LIGHT_ON    = 1 << 1,  // auxiliary SS3 light requested ON
};

struct __attribute__((packed)) ControlPacket {
  uint16_t magic;
  uint8_t  version;
  uint8_t  flags;
  uint32_t seq;
  int16_t  x;      // pan command,  -1000..1000
  int16_t  y;      // tilt command, -1000..1000
  uint8_t  crc8;   // CRC-8/SMBUS over all preceding bytes
};

inline uint8_t computeCrc8(const uint8_t *data, size_t len) {
  uint8_t crc = 0x00;
  for (size_t i = 0; i < len; i++) {
    crc ^= data[i];
    for (int b = 0; b < 8; b++) {
      crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x07) : (uint8_t)(crc << 1);
    }
  }
  return crc;
}

inline uint8_t packetCrc(const ControlPacket &p) {
  return computeCrc8(reinterpret_cast<const uint8_t *>(&p), sizeof(ControlPacket) - 1);
}

inline bool packetValid(const ControlPacket &p) {
  return p.magic == LINK_MAGIC && p.version == LINK_VERSION && p.crc8 == packetCrc(p);
}
