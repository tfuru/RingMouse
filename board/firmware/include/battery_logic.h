#pragma once

#include <stdint.h>

// ============================================================================
// Battery level pure logic (host-testable; no hardware dependency)
// XIAO onboard divider: VBAT --1M-- P0.31(AIN7) --510k-- P0.14 (sink enable)
// ============================================================================

// Onboard divider / SAADC constants (AR_VDD4 = 0..VDD, 12-bit)
constexpr uint32_t BAT_VDD_MV  = 3300;  // SAADC full-scale rail (mV)
constexpr uint32_t BAT_ADC_FS  = 4095;  // 12-bit full-scale code
constexpr uint32_t BAT_DIV_NUM = 1510;  // divider numerator (1M + 510k)
constexpr uint32_t BAT_DIV_DEN = 510;   // divider denominator (510k)

// XL 401025 LiPo calibration points (mV)
constexpr uint32_t BAT_MV_FULL  = 4200;  // 100% (charge termination voltage)
constexpr uint32_t BAT_MV_EMPTY = 3000;  // 0% (cutoff voltage)

// 12-bit SAADC code -> battery voltage (mV)
uint16_t batteryMvFromAdc(uint16_t raw);

// Linear voltage (mV) -> percent (0..100, clamped at both ends)
uint8_t batteryPercentFromMv(uint32_t mv);

// One EMA low-pass step (alpha in 0..1)
float batteryEmaStep(float prev, float next, float alpha);