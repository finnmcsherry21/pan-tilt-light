// Everything you are likely to tune lives here. Both boards include this file.
#pragma once
#include <stdint.h>

// ============================================================================
// MAC addresses
// ============================================================================
// Each board prints its own MAC on the serial monitor at boot
// ("My MAC: 34:94:54:..."). Copy them in here and re-flash both boards.

// The light unit (servo board). The joystick box sends only to this address.
constexpr uint8_t LIGHT_UNIT_MAC[6] = {0x34, 0x94, 0x54, 0x30, 0xD9, 0x74};

// The joystick box. The light unit ignores packets from any other sender.
// All zeros = accept any sender (fine for bench testing; fill it in for the car).
constexpr uint8_t JOYSTICK_MAC[6] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00};

// Both boards must use the same Wi-Fi channel (1-13).
constexpr uint8_t ESPNOW_CHANNEL = 1;

// ============================================================================
// Link / failsafe
// ============================================================================
constexpr uint32_t SEND_INTERVAL_MS = 20;  // joystick sends at 50 Hz
// No valid packet for this long = link lost. ~15 missed packets in a row.
constexpr uint32_t LINK_TIMEOUT_MS = 300;
// What the light does when the link is lost. true = switch it off (recommended:
// a light that can't be turned off is the worse failure on a public road).
// false = leave it in whatever state it was in.
constexpr bool LIGHT_OFF_ON_LINK_LOSS = true;

// ============================================================================
// Joystick box pins (ESP32 in the cabin)
// ============================================================================
// Keep the joystick on ADC1 pins (32-39). ADC2 pins do not work while the
// radio is on.
constexpr int JOY_X_PIN = 34;           // VRx
constexpr int JOY_Y_PIN = 35;           // VRy
constexpr int JOY_BUTTON_PIN = 27;      // SW (to GND when pressed; internal pull-up)
constexpr int JOY_STATUS_LED_PIN = 14;  // green LED through 220 ohm, HIGH = on

// Joystick tuning (raw ADC counts, 0-4095)
constexpr int JOY_DEADBAND = 150;          // ignore wobble around centre
constexpr int JOY_MAX_CENTER_OFFSET = 600; // boot calibration sanity limit
constexpr bool JOY_INVERT_X = false;
constexpr bool JOY_INVERT_Y = true;

// Button: short press = toggle aiming, hold = toggle light
constexpr uint32_t BUTTON_DEBOUNCE_MS = 30;
constexpr uint32_t BUTTON_LONG_PRESS_MS = 800;

// ============================================================================
// Light unit pins (ESP32 on the hood)
// ============================================================================
// NOTE: GPIO12 is a boot "strapping" pin. If anything pulls it HIGH while the
// ESP32 powers up, the board will not boot. Servo signal inputs usually don't,
// but if the light unit ever refuses to boot with the servos plugged in, move
// the pan servo to GPIO25 and change this to 25.
constexpr int PAN_SERVO_PIN = 12;
constexpr int TILT_SERVO_PIN = 13;
// Gate of the light MOSFET (through ~100 ohm, with a 10k pull-down to GND).
// Set to -1 if the light is not switched by the ESP32.
constexpr int LIGHT_PIN = 27;
constexpr int LIGHT_STATUS_LED_PIN = 2;  // blue on-board LED on DevKit V1

// Servo pulse range. MG996R (180 deg): 500-2400 us over 180 deg.
// DS3218MG 270 deg version: 500-2500 us over 270 deg.
constexpr int SERVO_MIN_US = 500;
constexpr int SERVO_MAX_US = 2400;
constexpr float SERVO_TRAVEL_DEG = 180.0f;

// Soft limits — set these so the head can never hit the hood, the mount, or
// wind up its wires. Measure them on the car with the belt fitted.
constexpr float PAN_MIN_DEG = 0.0f;
constexpr float PAN_MAX_DEG = 180.0f;
constexpr float TILT_MIN_DEG = 0.0f;
constexpr float TILT_MAX_DEG = 180.0f;

constexpr float PAN_HOME_DEG = 90.0f;   // position at power-up and when aiming is off
constexpr float TILT_HOME_DEG = 90.0f;

constexpr uint32_t SERVO_START_GAP_MS = 500;  // pan moves first at power-up, then tilt

// Catch a bad limit while compiling, not on the car.
static_assert(PAN_MIN_DEG >= 0 && PAN_MIN_DEG <= PAN_HOME_DEG && PAN_HOME_DEG <= PAN_MAX_DEG && PAN_MAX_DEG <= SERVO_TRAVEL_DEG,
              "Pan needs 0 <= MIN <= HOME <= MAX <= SERVO_TRAVEL_DEG");
static_assert(TILT_MIN_DEG >= 0 && TILT_MIN_DEG <= TILT_HOME_DEG && TILT_HOME_DEG <= TILT_MAX_DEG && TILT_MAX_DEG <= SERVO_TRAVEL_DEG,
              "Tilt needs 0 <= MIN <= HOME <= MAX <= SERVO_TRAVEL_DEG");

constexpr float MAX_SPEED_DEG_S = 70.0f;   // full stick deflection
constexpr float HOME_SPEED_DEG_S = 45.0f;  // glide back to home when aiming is off
constexpr float STICK_SMOOTHING = 0.12f;   // 0..1, lower = smoother/slower response
