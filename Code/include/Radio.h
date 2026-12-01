// ESP-NOW setup shared by both boards.
#pragma once
#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "Config.h"

inline void printMac(const char *label, const uint8_t *mac) {
  Serial.printf("%s%02X:%02X:%02X:%02X:%02X:%02X\n", label, mac[0], mac[1],
                mac[2], mac[3], mac[4], mac[5]);
}

inline bool macIsZero(const uint8_t *mac) {
  for (int i = 0; i < 6; i++)
    if (mac[i] != 0) return false;
  return true;
}

inline const char *resetReasonName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON: return "power-on";
    case ESP_RST_SW: return "software restart";
    case ESP_RST_PANIC: return "crash (panic)";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT: return "watchdog (code hung)";
    case ESP_RST_BROWNOUT: return "BROWNOUT (supply voltage dipped - check servo power)";
    case ESP_RST_DEEPSLEEP: return "deep sleep wake";
    default: return "other";
  }
}

// Bring up the radio in station mode on a fixed channel and start ESP-NOW.
// On failure, restart the board rather than hanging forever.
inline void initEspNowOrRestart() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_channel(ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);

  uint8_t mac[6];
  WiFi.macAddress(mac);
  printMac("My MAC: ", mac);

  if (esp_now_init() != ESP_OK) {
    Serial.println("ESP-NOW init failed - restarting in 1 s");
    delay(1000);
    ESP.restart();
  }
}
