#pragma once

#include <stdint.h>

// ============================================================================
// Battery sensing (XL 401025 LiPo via XIAO onboard 1M/510k divider)
// P0.14 (VBAT_ENABLE) driven LOW sinks the divider bottom to enable reading
// (Seeed XIAO battery-charging wiki Q3 safe state; ~2.8uA while enabled).
// ============================================================================

void batteryInit();    // Enable divider sink + first sample (after joystick ADC config)
void batteryUpdate();  // Sample -> EMA -> percent -> BLE BAS write+notify
uint8_t batteryPercent();