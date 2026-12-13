#include "battery_logic.h"

uint16_t batteryMvFromAdc(uint16_t raw) {
  // Divider tap (mV on the 0..VDD SAADC range), rounded
  uint32_t node = ((uint32_t)raw * BAT_VDD_MV + BAT_ADC_FS / 2) / BAT_ADC_FS;
  // Undo the 1M/510k divider, rounded
  return static_cast<uint16_t>((node * BAT_DIV_NUM + BAT_DIV_DEN / 2) / BAT_DIV_DEN);
}

uint8_t batteryPercentFromMv(uint32_t mv) {
  if (mv >= BAT_MV_FULL) {
    return 100;
  }
  if (mv <= BAT_MV_EMPTY) {
    return 0;
  }
  constexpr uint32_t span = BAT_MV_FULL - BAT_MV_EMPTY;
  return static_cast<uint8_t>(((mv - BAT_MV_EMPTY) * 100 + span / 2) / span);
}

float batteryEmaStep(float prev, float next, float alpha) {
  return prev + alpha * (next - prev);
}