// PanTiltLight V4 configuration — shared by both ESP32 boards.
// V4 updates:
//   - Moved PAN_SERVO_PIN off boot strapping pin GPIO12 -> GPIO25 (zero boot-lock risk)
//   - Moved TILT_SERVO_PIN -> GPIO26 for clean adjacent routing
//   - Added GPIO36 (ADC1_CH0) 12V battery voltage monitor (100k / 22k divider)
//     with overvoltage (>15.6V) and undervoltage (<11.2V) light cutoff
//   - Tuned for direct-drive DS3225MG IP66 waterproof 180-deg servos (500-2500 us)
#pragma once
#include <stdint.h>

// ============================================================================
// MAC addresses
// ============================================================================
constexpr uint8_t LIGHT_UNIT_MAC[6] = {0x34, 0x94, 0x54, 0x30, 0xD9, 0x74};
constexpr uint8_t JOYSTICK_MAC[6]   = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00};
constexpr uint8_t ESPNOW_CHANNEL    = 1;

// ============================================================================
// Link / failsafe
// ============================================================================
constexpr uint32_t SEND_INTERVAL_MS = 20;      // 50 Hz command stream
constexpr uint32_t LINK_TIMEOUT_MS  = 300;     // 15 missed packets -> failsafe
constexpr bool LIGHT_OFF_ON_LINK_LOSS = true;  // road-safety default: light OFF

// ============================================================================
// Joystick box pins (ESP32 in cabin ABS handheld enclosure)
// ============================================================================
constexpr int JOY_X_PIN          = 34;  // ADC1_CH6 (safe while Wi-Fi/ESP-NOW active)
constexpr int JOY_Y_PIN          = 35;  // ADC1_CH7
constexpr int JOY_BUTTON_PIN     = 27;  // active-LOW with internal pull-up
constexpr int JOY_STATUS_LED_PIN = 14;  // green LED via 220 ohm

constexpr int JOY_DEADBAND          = 150;
constexpr int JOY_MAX_CENTER_OFFSET = 600;
constexpr bool JOY_INVERT_X         = false;
constexpr bool JOY_INVERT_Y         = true;

constexpr uint32_t BUTTON_DEBOUNCE_MS   = 30;
constexpr uint32_t BUTTON_LONG_PRESS_MS = 800;

// ============================================================================
// Light power-box pins (ESP32 in cabin kick-panel ABS power box)
// ============================================================================
// All non-strapping GPIOs for guaranteed clean boot even with servos connected.
constexpr int PAN_SERVO_PIN        = 25;  // V4: moved off GPIO12 strapping pin
constexpr int TILT_SERVO_PIN       = 14;  // keeps GPIO26 free for relay control
constexpr int LIGHT_PIN            = 27;  // TC4427 / IRLZ44N MOSFET gate + 10k pull-down
constexpr int VBAT_ADC_PIN         = 36;  // ADC1_CH0 via 100k/22k divider + 3.3V Zener
constexpr int LIGHT_STATUS_LED_PIN = 2;   // on-board blue LED

// DS3225MG IP66 Waterproof 25 kg-cm Digital Servo (180-deg travel): 500-2500 us
constexpr int SERVO_MIN_US       = 500;
constexpr int SERVO_MAX_US       = 2500;
constexpr float SERVO_TRAVEL_DEG = 180.0f;

// Soft limits — conservative defaults clear of 2013 Pilot hood, cowl, and wiper.
// Fine-tune on the vehicle during Bring-Up Step 6.
constexpr float PAN_MIN_DEG  = 15.0f;   // -75 deg from straight ahead
constexpr float PAN_MAX_DEG  = 165.0f;  // +75 deg from straight ahead
constexpr float TILT_MIN_DEG = 65.0f;   // -25 deg downward
constexpr float TILT_MAX_DEG = 135.0f;  // +45 deg upward

constexpr float PAN_HOME_DEG  = 90.0f;  // straight ahead, stowed for road driving
constexpr float TILT_HOME_DEG = 90.0f;  // level horizon

constexpr uint32_t SERVO_START_GAP_MS = 500;  // stagger pan then tilt to limit inrush

static_assert(PAN_MIN_DEG >= 0 && PAN_MIN_DEG <= PAN_HOME_DEG &&
              PAN_HOME_DEG <= PAN_MAX_DEG && PAN_MAX_DEG <= SERVO_TRAVEL_DEG,
              "Pan limits must satisfy 0 <= MIN <= HOME <= MAX <= SERVO_TRAVEL_DEG");
static_assert(TILT_MIN_DEG >= 0 && TILT_MIN_DEG <= TILT_HOME_DEG &&
              TILT_HOME_DEG <= TILT_MAX_DEG && TILT_MAX_DEG <= SERVO_TRAVEL_DEG,
              "Tilt limits must satisfy 0 <= MIN <= HOME <= MAX <= SERVO_TRAVEL_DEG");

constexpr float MAX_SPEED_DEG_S  = 65.0f;  // smooth slew limit under stick input
constexpr float HOME_SPEED_DEG_S = 45.0f;  // controlled glide back to stowed home
constexpr float STICK_SMOOTHING  = 0.12f;

// ============================================================================
// Automotive 12 V battery voltage monitor (100 kOhm top / 22 kOhm bottom)
// ============================================================================
constexpr float VBAT_DIVIDER_RATIO    = (100.0f + 22.0f) / 22.0f;  // 5.54545
constexpr float VBAT_OVERVOLT_TRIP_V  = 15.6f;  // protect SS3 16.0 V abs max
constexpr float VBAT_OVERVOLT_CLEAR_V = 14.8f;  // hysteresis
constexpr float VBAT_UNDERVOLT_TRIP_V = 11.2f;  // protect Pilot starter battery
constexpr float VBAT_UNDERVOLT_CLEAR_V= 12.0f;
constexpr float VBAT_USB_BENCH_THRESH = 5.0f;   // <5V = USB-only bench test (no 12V bus)
constexpr uint32_t VBAT_UV_DEBOUNCE_MS = 2000;
