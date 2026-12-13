#include <Arduino.h>

#include "battery.h"
#include "battery_logic.h"
#include "ble_link.h"
#include "config.h"
#include "log.h"

namespace {

constexpr int   BAT_OVERSAMPLE_N = 4;    // Samples averaged per reading
constexpr float BAT_EMA_ALPHA    = 0.5f; // Low-pass smoothing factor

float g_batFiltMv  = 0.0f;
uint8_t g_batPct   = 0;

// Enable the onboard divider sink, settle, then oversample the tap node.
uint16_t readBatteryAdc() {
  digitalWrite(PIN_BAT_EN, LOW);  // P0.14 sink -> 1M/510k divider active
  delay(2);                       // High-Z node settle (source Z ~340k)
  uint32_t sum = 0;
  for (int i = 0; i < BAT_OVERSAMPLE_N; ++i) {
    sum += analogRead(PIN_BAT_SENSE);
  }
  return static_cast<uint16_t>(sum / BAT_OVERSAMPLE_N);
}

void applyBatteryMv(uint32_t mv) {
  uint8_t pct = batteryPercentFromMv(mv);
  if (pct != g_batPct) {
    g_batPct = pct;
    bleSetBatteryPercent(pct);
    LOG_INFO("bat", "level %u%% (%u mV)", static_cast<unsigned>(pct), static_cast<unsigned>(mv));
  } else {
    LOG_DEBUG("bat", "level %u%% (%u mV)", static_cast<unsigned>(pct), static_cast<unsigned>(mv));
  }
}

}  // namespace

void batteryInit() {
  pinMode(PIN_BAT_EN, OUTPUT);
  digitalWrite(PIN_BAT_EN, LOW);  // Keep sink enabled: safe & always readable

  // AR_VDD4 + 12-bit resolution are already configured by joystick init
  // (zero ADC reference switching).
  g_batFiltMv = static_cast<float>(batteryMvFromAdc(readBatteryAdc()));
  applyBatteryMv(static_cast<uint32_t>(g_batFiltMv + 0.5f));
}

void batteryUpdate() {
  float mv = static_cast<float>(batteryMvFromAdc(readBatteryAdc()));
  g_batFiltMv = batteryEmaStep(g_batFiltMv, mv, BAT_EMA_ALPHA);
  applyBatteryMv(static_cast<uint32_t>(g_batFiltMv + 0.5f));
}

uint8_t batteryPercent() {
  return g_batPct;
}