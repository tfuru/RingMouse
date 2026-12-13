#include <unity.h>

#include "battery_logic.h"

void test_percent_clamps_at_ends() {
  TEST_ASSERT_EQUAL_UINT8(0, batteryPercentFromMv(0));
  TEST_ASSERT_EQUAL_UINT8(0, batteryPercentFromMv(BAT_MV_EMPTY));
  TEST_ASSERT_EQUAL_UINT8(0, batteryPercentFromMv(BAT_MV_EMPTY - 1));
  TEST_ASSERT_EQUAL_UINT8(100, batteryPercentFromMv(BAT_MV_FULL));
  TEST_ASSERT_EQUAL_UINT8(100, batteryPercentFromMv(BAT_MV_FULL + 100));
}

void test_percent_linear_midpoints() {
  TEST_ASSERT_EQUAL_UINT8(50, batteryPercentFromMv(3600));   // Midpoint
  TEST_ASSERT_EQUAL_UINT8(13, batteryPercentFromMv(3150));   // Near empty
  TEST_ASSERT_EQUAL_UINT8(83, batteryPercentFromMv(4000));   // Near full
}

void test_adc_code_to_millivolts() {
  TEST_ASSERT_EQUAL_UINT16(0, batteryMvFromAdc(0));
  // 12-bit code for ~4.2 V through the onboard 1M/510k divider on 3.3 V rail
  TEST_ASSERT_EQUAL_UINT16(4190, batteryMvFromAdc(1756));
  TEST_ASSERT_EQUAL_UINT16(2443, batteryMvFromAdc(1024));
}

void test_full_charge_round_trip_percent() {
  // ADC quantization lands just under BAT_MV_FULL: 99% (not 100%) at full charge
  TEST_ASSERT_EQUAL_UINT8(99, batteryPercentFromMv(batteryMvFromAdc(1756)));
}

void test_ema_step_converges() {
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 50.0f, batteryEmaStep(0.0f, 100.0f, 0.5f));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 75.0f, batteryEmaStep(50.0f, 100.0f, 0.5f));
  TEST_ASSERT_FLOAT_WITHIN(0.001f, 50.0f, batteryEmaStep(50.0f, 50.0f, 0.5f));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_percent_clamps_at_ends);
  RUN_TEST(test_percent_linear_midpoints);
  RUN_TEST(test_adc_code_to_millivolts);
  RUN_TEST(test_full_charge_round_trip_percent);
  RUN_TEST(test_ema_step_converges);
  return UNITY_END();
}