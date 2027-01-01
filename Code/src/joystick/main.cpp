// PanTiltLight V4 — Cabin Joystick Controller (ESP32 in ABS handheld box).
// Sends CRC-8-protected ControlPackets at 50 Hz over ESP-NOW.
// Button: short press = toggle aiming on/off, hold 0.8 s = toggle SS3 light.

#include <Arduino.h>
#include "Config.h"
#include "LinkProtocol.h"
#include "ControlMath.h"
#include "Radio.h"

static volatile uint32_t lastAckMs = 0;
static volatile uint32_t sendOk = 0, sendFail = 0;

static void onDataSent(const uint8_t *, esp_now_send_status_t status) {
  if (status == ESP_NOW_SEND_SUCCESS) {
    lastAckMs = millis();
    sendOk++;
  } else {
    sendFail++;
  }
}

static bool linkUp() {
  uint32_t ack = lastAckMs;
  return ack != 0 && (int32_t)(millis() - ack) < (int32_t)LINK_TIMEOUT_MS;
}

static int centerX = 2048, centerY = 2048;

static int readAverage(int pin, int samples) {
  long sum = 0;
  for (int i = 0; i < samples; i++) sum += analogRead(pin);
  return (int)(sum / samples);
}

static void calibrateCenter() {
  int x = readAverage(JOY_X_PIN, 64);
  int y = readAverage(JOY_Y_PIN, 64);
  bool okX = abs(x - 2048) < JOY_MAX_CENTER_OFFSET;
  bool okY = abs(y - 2048) < JOY_MAX_CENTER_OFFSET;
  centerX = okX ? x : 2048;
  centerY = okY ? y : 2048;
  Serial.printf("Joystick centre: X=%d%s  Y=%d%s\n", centerX,
                okX ? "" : " (out of range, using 2048)",
                centerY,
                okY ? "" : " (out of range, using 2048)");
}

static bool aimEnabled = false;
static bool lightOn = false;

static void updateButton(uint32_t now) {
  static bool stable = HIGH, lastRead = HIGH, longFired = false;
  static uint32_t changedMs = 0, pressedMs = 0;

  bool r = digitalRead(JOY_BUTTON_PIN);
  if (r != lastRead) {
    lastRead = r;
    changedMs = now;
  }
  if (now - changedMs >= BUTTON_DEBOUNCE_MS && r != stable) {
    stable = r;
    if (stable == LOW) {
      pressedMs = now;
      longFired = false;
    } else if (!longFired) {
      aimEnabled = !aimEnabled;
      Serial.printf("Aiming %s\n", aimEnabled ? "ON" : "OFF");
    }
  }
  if (stable == LOW && !longFired && now - pressedMs >= BUTTON_LONG_PRESS_MS) {
    longFired = true;
    lightOn = !lightOn;
    Serial.printf("Light %s\n", lightOn ? "ON" : "OFF");
  }
}

static void updateLed(uint32_t now, bool linked) {
  bool on;
  if (!linked) on = (now / 100) % 2;
  else if (!aimEnabled) on = (now / 500) % 2;
  else on = true;
  digitalWrite(JOY_STATUS_LED_PIN, on);
}

void setup() {
  pinMode(JOY_STATUS_LED_PIN, OUTPUT);
  digitalWrite(JOY_STATUS_LED_PIN, LOW);
  pinMode(JOY_BUTTON_PIN, INPUT_PULLUP);

  Serial.begin(115200);
  delay(50);
  Serial.println("\n=== PanTiltLight V4: JOYSTICK BOX ===");
  Serial.printf("Reset reason: %s\n", resetReasonName(esp_reset_reason()));

  analogReadResolution(12);
  analogSetAttenuation(ADC_11db);
  calibrateCenter();

  initEspNowOrRestart();
  esp_now_register_send_cb(onDataSent);

  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, LIGHT_UNIT_MAC, 6);
  peer.channel = ESPNOW_CHANNEL;
  peer.encrypt = false;
  if (esp_now_add_peer(&peer) != ESP_OK) {
    Serial.println("Failed to add light unit as peer - restarting");
    delay(1000);
    ESP.restart();
  }
  printMac("Sending to light unit: ", LIGHT_UNIT_MAC);

  enableLoopWDT();
}

void loop() {
  feedLoopWDT();
  uint32_t now = millis();

  updateButton(now);

  bool linked = linkUp();
  static bool wasLinked = false;
  if (wasLinked && !linked) {
    Serial.println("LINK LOST to light unit");
    if (LIGHT_OFF_ON_LINK_LOSS) lightOn = false;
  } else if (!wasLinked && linked) {
    Serial.println("Link OK");
  }
  wasLinked = linked;

  updateLed(now, linked);

  static uint32_t lastSend = 0;
  static uint32_t seq = 0;
  if (now - lastSend >= SEND_INTERVAL_MS) {
    lastSend = now;

    ControlPacket p = {};
    p.magic   = LINK_MAGIC;
    p.version = LINK_VERSION;
    p.flags   = (aimEnabled ? FLAG_AIM_ENABLED : 0) | (lightOn ? FLAG_LIGHT_ON : 0);
    p.seq     = seq++;
    p.x       = ptl::normalizeStick(analogRead(JOY_X_PIN), centerX, JOY_INVERT_X);
    p.y       = ptl::normalizeStick(analogRead(JOY_Y_PIN), centerY, JOY_INVERT_Y);
    p.crc8    = packetCrc(p);
    esp_now_send(LIGHT_UNIT_MAC, (const uint8_t *)&p, sizeof(p));

    static uint32_t lastPrint = 0;
    if (now - lastPrint >= 500) {
      lastPrint = now;
      Serial.printf("link=%s aim=%d light=%d x=%5d y=%5d ok=%lu fail=%lu\n",
                    linked ? "UP  " : "DOWN", aimEnabled, lightOn, p.x, p.y,
                    (unsigned long)sendOk, (unsigned long)sendFail);
    }
  }
}
