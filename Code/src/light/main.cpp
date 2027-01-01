// PanTiltLight V4 — Light Power-Box Unit (ESP32 behind passenger kick panel).
// Receives CRC-8-protected ControlPackets from the cabin joystick box, drives
// the IP66 DS3225MG pan/tilt servos with staggered startup and slew limiting,
// switches the Diode Dynamics SS3 LED pod via TC4427+IRLZ44N, and enforces
// link-loss, overvoltage (>15.6V), and undervoltage (<11.2V) safety cutoffs.

#include <Arduino.h>
#include <ESP32Servo.h>
#include "Config.h"
#include "LinkProtocol.h"
#include "ControlMath.h"
#include "Radio.h"

static portMUX_TYPE rxMux = portMUX_INITIALIZER_UNLOCKED;
static ControlPacket latest = {};
static uint32_t lastRxMs = 0;
static volatile uint32_t rxGood = 0, rxRejected = 0;

static bool senderAllowed(const uint8_t *mac) {
  return macIsZero(JOYSTICK_MAC) || memcmp(mac, JOYSTICK_MAC, 6) == 0;
}

static void onDataRecv(const uint8_t *mac, const uint8_t *data, int len) {
  if (len != (int)sizeof(ControlPacket) || !senderAllowed(mac)) {
    rxRejected++;
    return;
  }
  ControlPacket p;
  memcpy(&p, data, sizeof(p));
  if (!packetValid(p)) {
    rxRejected++;
    return;
  }
  p.x = ptl::clampVal<int16_t>(p.x, -1000, 1000);
  p.y = ptl::clampVal<int16_t>(p.y, -1000, 1000);

  portENTER_CRITICAL(&rxMux);
  latest = p;
  lastRxMs = millis();
  portEXIT_CRITICAL(&rxMux);
  rxGood++;
}

static Servo panServo, tiltServo;
static float panDeg = PAN_HOME_DEG, tiltDeg = TILT_HOME_DEG;
static ptl::VbatMonitor vbatMon;

static void writeServos() {
  panDeg  = ptl::clampVal(panDeg, PAN_MIN_DEG, PAN_MAX_DEG);
  tiltDeg = ptl::clampVal(tiltDeg, TILT_MIN_DEG, TILT_MAX_DEG);
  panServo.writeMicroseconds(ptl::degToUs(panDeg));
  tiltServo.writeMicroseconds(ptl::degToUs(tiltDeg));
}

static void setLight(bool on) {
  if (LIGHT_PIN >= 0) digitalWrite(LIGHT_PIN, on ? HIGH : LOW);
}

static float readBatteryVoltage() {
  uint32_t mvSum = 0;
  for (int i = 0; i < 8; i++) mvSum += analogReadMilliVolts(VBAT_ADC_PIN);
  float vAdc = (mvSum / 8.0f) / 1000.0f;
  return vAdc * VBAT_DIVIDER_RATIO;
}

static const char *vbatName(ptl::VbatState s) {
  switch (s) {
    case ptl::VbatState::OK:              return "OK";
    case ptl::VbatState::USB_BENCH:       return "USB_BENCH";
    case ptl::VbatState::OVERVOLT_FAULT:  return "OVERVOLT_CUTOFF";
    case ptl::VbatState::UNDERVOLT_FAULT: return "UNDERVOLT_CUTOFF";
    default:                              return "UNK";
  }
}

void setup() {
  // Light OFF before anything else happens.
  if (LIGHT_PIN >= 0) {
    pinMode(LIGHT_PIN, OUTPUT);
    setLight(false);
  }
  pinMode(LIGHT_STATUS_LED_PIN, OUTPUT);
  digitalWrite(LIGHT_STATUS_LED_PIN, LOW);

  analogReadResolution(12);
  analogSetPinAttenuation(VBAT_ADC_PIN, ADC_11db);

  Serial.begin(115200);
  delay(50);
  Serial.println("\n=== PanTiltLight V4: LIGHT POWER-BOX UNIT ===");
  Serial.printf("Reset reason: %s\n", resetReasonName(esp_reset_reason()));
  Serial.printf("Pins: PAN=%d TILT=%d LIGHT=%d VBAT_ADC=%d\n",
                PAN_SERVO_PIN, TILT_SERVO_PIN, LIGHT_PIN, VBAT_ADC_PIN);

  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);
  panServo.setPeriodHertz(50);
  tiltServo.setPeriodHertz(50);

  // Stagger servo attach to prevent simultaneous startup inrush.
  panServo.attach(PAN_SERVO_PIN, SERVO_MIN_US, SERVO_MAX_US);
  panServo.writeMicroseconds(ptl::degToUs(panDeg));
  delay(SERVO_START_GAP_MS);
  tiltServo.attach(TILT_SERVO_PIN, SERVO_MIN_US, SERVO_MAX_US);
  writeServos();

  initEspNowOrRestart();
  esp_now_register_recv_cb(onDataRecv);
  if (macIsZero(JOYSTICK_MAC))
    Serial.println("Accepting packets from ANY sender (set JOYSTICK_MAC in Config.h)");
  else
    printMac("Accepting packets only from: ", JOYSTICK_MAC);

  enableLoopWDT();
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

  bool linked = rxMs != 0 && (int32_t)(now - rxMs) < (int32_t)LINK_TIMEOUT_MS;
  float vbat = readBatteryVoltage();
  ptl::VbatState vState = vbatMon.update(vbat, now);

  static bool wasLinked = false;
  if (wasLinked != linked)
    Serial.println(linked ? "Link OK" : "LINK LOST - holding servos, light OFF");
  wasLinked = linked;

  static float smoothX = 0, smoothY = 0;
  static bool lightState = false;

  if (linked) {
    smoothX += (p.x - smoothX) * STICK_SMOOTHING;
    smoothY += (p.y - smoothY) * STICK_SMOOTHING;

    if (p.flags & FLAG_AIM_ENABLED) {
      panDeg  += (smoothX / 1000.0f) * MAX_SPEED_DEG_S * dt;
      tiltDeg += (smoothY / 1000.0f) * MAX_SPEED_DEG_S * dt;
    } else {
      panDeg  = ptl::approach(panDeg, PAN_HOME_DEG, HOME_SPEED_DEG_S * dt);
      tiltDeg = ptl::approach(tiltDeg, TILT_HOME_DEG, HOME_SPEED_DEG_S * dt);
    }
    lightState = (p.flags & FLAG_LIGHT_ON) != 0;
  } else {
    smoothX = smoothY = 0;
    if (LIGHT_OFF_ON_LINK_LOSS) lightState = false;
  }

  // Hardware voltage protection overrides light request.
  if (!vbatMon.lightPermitted()) {
    lightState = false;
  }

  writeServos();
  setLight(lightState);

  // LED: fast blink = fault or no link, solid = linked & healthy
  bool healthy = linked && (vState == ptl::VbatState::OK || vState == ptl::VbatState::USB_BENCH);
  digitalWrite(LIGHT_STATUS_LED_PIN, healthy ? HIGH : (now / 100) % 2);

  static uint32_t lastPrint = 0;
  if (now - lastPrint >= 500) {
    lastPrint = now;
    Serial.printf("link=%s vbat=%5.2fV(%s) pan=%5.1f tilt=%5.1f light=%d good=%lu rej=%lu\n",
                  linked ? "UP  " : "DOWN", vbat, vbatName(vState), panDeg, tiltDeg,
                  lightState, (unsigned long)rxGood, (unsigned long)rxRejected);
  }
}
