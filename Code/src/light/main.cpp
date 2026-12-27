// Light unit (on the hood).
// Receives ControlPackets from the joystick box and drives the pan/tilt servos
// and the light MOSFET.
//
// Failsafe: if no valid packet arrives for LINK_TIMEOUT_MS the servos HOLD
// their current position (no sudden moves) and the light turns off
// (configurable in Config.h). Normal control resumes as soon as packets return.
//
// On-board blue LED: fast blink = no link, solid = linked.

#include <Arduino.h>
#include <ESP32Servo.h>
#include "Config.h"
#include "LinkProtocol.h"
#include "Radio.h"

// ---------------- Received data (shared with the radio callback) ----------------
static portMUX_TYPE rxMux = portMUX_INITIALIZER_UNLOCKED;
static ControlPacket latest = {};
static uint32_t lastRxMs = 0;  // 0 = never received anything
static volatile uint32_t rxGood = 0, rxRejected = 0;

static bool senderAllowed(const uint8_t *mac) {
  return macIsZero(JOYSTICK_MAC) || memcmp(mac, JOYSTICK_MAC, 6) == 0;
}

// Runs in the Wi-Fi task, not loop(). Validate everything before trusting it.
static void onDataRecv(const uint8_t *mac, const uint8_t *data, int len) {
  if (len != (int)sizeof(ControlPacket) || !senderAllowed(mac)) {
    rxRejected++;
    return;
  }
  ControlPacket p;
  memcpy(&p, data, sizeof(p));
  if (p.magic != LINK_MAGIC || p.version != LINK_VERSION) {
    rxRejected++;
    return;
  }
  p.x = constrain(p.x, -1000, 1000);
  p.y = constrain(p.y, -1000, 1000);

  portENTER_CRITICAL(&rxMux);
  latest = p;
  lastRxMs = millis();
  portEXIT_CRITICAL(&rxMux);
  rxGood++;
}

// ---------------- Outputs ----------------
static Servo panServo, tiltServo;
static float panDeg = PAN_HOME_DEG, tiltDeg = TILT_HOME_DEG;

static int degToUs(float deg) {
  float us = SERVO_MIN_US + (deg / SERVO_TRAVEL_DEG) * (SERVO_MAX_US - SERVO_MIN_US);
  return constrain((int)lroundf(us), SERVO_MIN_US, SERVO_MAX_US);
}

static void writeServos() {
  panDeg = constrain(panDeg, PAN_MIN_DEG, PAN_MAX_DEG);
  tiltDeg = constrain(tiltDeg, TILT_MIN_DEG, TILT_MAX_DEG);
  panServo.writeMicroseconds(degToUs(panDeg));
  tiltServo.writeMicroseconds(degToUs(tiltDeg));
}

static void setLight(bool on) {
  if (LIGHT_PIN >= 0) digitalWrite(LIGHT_PIN, on ? HIGH : LOW);
}

// Move `value` toward `target` by at most `maxStep`.
static float approach(float value, float target, float maxStep) {
  if (value < target) return min(value + maxStep, target);
  return max(value - maxStep, target);
}

void setup() {
  // Light OFF before anything else happens.
  if (LIGHT_PIN >= 0) {
    pinMode(LIGHT_PIN, OUTPUT);
    setLight(false);
  }
  pinMode(LIGHT_STATUS_LED_PIN, OUTPUT);
  digitalWrite(LIGHT_STATUS_LED_PIN, LOW);

  Serial.begin(115200);
  delay(50);
  Serial.println("\n=== PanTiltLight: LIGHT UNIT ===");
  Serial.printf("Reset reason: %s\n", resetReasonName(esp_reset_reason()));

  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  panServo.setPeriodHertz(50);
  tiltServo.setPeriodHertz(50);
  // Home one servo at a time. Both jump at full speed here, and two start-up
  // currents together can pull the 6 V rail down and reset the ESP32.
  panServo.attach(PAN_SERVO_PIN, SERVO_MIN_US, SERVO_MAX_US);
  panServo.writeMicroseconds(degToUs(panDeg));
  delay(SERVO_START_GAP_MS);
  tiltServo.attach(TILT_SERVO_PIN, SERVO_MIN_US, SERVO_MAX_US);
  writeServos();  // go to home

  initEspNowOrRestart();
  esp_now_register_recv_cb(onDataRecv);
  if (macIsZero(JOYSTICK_MAC))
    Serial.println("Accepting packets from ANY sender (set JOYSTICK_MAC in Config.h)");
  else
    printMac("Accepting packets only from: ", JOYSTICK_MAC);

  enableLoopWDT();  // reboot automatically if loop() ever hangs
}

void loop() {
  feedLoopWDT();

  static uint32_t lastLoop = millis();
  uint32_t now = millis();
  if (now - lastLoop < 20) return;  // 50 Hz control loop
  float dt = (now - lastLoop) / 1000.0f;
  lastLoop = now;

  ControlPacket p;
  uint32_t rxMs;
  portENTER_CRITICAL(&rxMux);
  p = latest;
  rxMs = lastRxMs;
  portEXIT_CRITICAL(&rxMux);

  // Signed: a packet can land after `now` was read, which makes the age -1 ms.
  // Unsigned, that wrapped to 49 days and dropped the link for one cycle (the light blinked).
  bool linked = rxMs != 0 && (int32_t)(now - rxMs) < (int32_t)LINK_TIMEOUT_MS;

  static bool wasLinked = false;
  if (wasLinked != linked)
    Serial.println(linked ? "Link OK" : "LINK LOST - holding position");
  wasLinked = linked;

  // Smooth the stick so the head doesn't jerk.
  static float smoothX = 0, smoothY = 0;
  static bool lightState = false;

  if (linked) {
    smoothX += (p.x - smoothX) * STICK_SMOOTHING;
    smoothY += (p.y - smoothY) * STICK_SMOOTHING;

    if (p.flags & FLAG_AIM_ENABLED) {
      // Rate control: stick deflection = speed, centred stick = stay put.
      panDeg += (smoothX / 1000.0f) * MAX_SPEED_DEG_S * dt;
      tiltDeg += (smoothY / 1000.0f) * MAX_SPEED_DEG_S * dt;
    } else {
      // Aiming switched off: glide back to home.
      panDeg = approach(panDeg, PAN_HOME_DEG, HOME_SPEED_DEG_S * dt);
      tiltDeg = approach(tiltDeg, TILT_HOME_DEG, HOME_SPEED_DEG_S * dt);
    }
    lightState = p.flags & FLAG_LIGHT_ON;
  } else {
    // FAILSAFE: forget the last stick position (so it can't keep driving the
    // servos) and hold where we are.
    smoothX = smoothY = 0;
    if (LIGHT_OFF_ON_LINK_LOSS) lightState = false;
  }

  writeServos();
  setLight(lightState);
  digitalWrite(LIGHT_STATUS_LED_PIN, linked ? HIGH : (now / 100) % 2);

  static uint32_t lastPrint = 0;
  if (now - lastPrint >= 500) {
    lastPrint = now;
    Serial.printf("link=%s pan=%6.1f tilt=%6.1f light=%d  good=%lu rejected=%lu\n",
                  linked ? "UP  " : "DOWN", panDeg, tiltDeg, lightState,
                  (unsigned long)rxGood, (unsigned long)rxRejected);
  }
}
