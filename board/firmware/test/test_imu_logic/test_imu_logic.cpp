#include <unity.h>

#include "imu_logic.h"

using namespace imu;

namespace {

// One 12-byte sensor burst with known raw values:
//   gx = 0x1234, gy = 0, gz = 0, ax = -1, ay = 100, az = 0
constexpr uint8_t kBurst12[12] = {
  0x34, 0x12, 0x00, 0x00, 0x00, 0x00,  // gyro X/Y/Z (LSB first)
  0xFF, 0xFF, 0x64, 0x00, 0x00, 0x00,  // accel X/Y/Z (LSB first)
};

void expectBytes(const uint8_t* got, const uint8_t* want, size_t len) {
  for (size_t i = 0; i < len; ++i) {
    TEST_ASSERT_EQUAL_UINT8(want[i], got[i]);
  }
}

}  // namespace

void test_sample_len_is_18() {
  TEST_ASSERT_EQUAL_UINT32(18, kImuSampleLen);
  TEST_ASSERT_EQUAL_UINT8(kImuStateStopped, 0);
  TEST_ASSERT_EQUAL_UINT8(kImuStateRunning, 1);
  TEST_ASSERT_EQUAL_UINT8(kImuStateError, 2);
  TEST_ASSERT_EQUAL_UINT8(1, kImuOdrDefault);
}

void test_whoami_constant() {
  TEST_ASSERT_EQUAL_UINT8(0x6A, kImuWhoAmi);
  TEST_ASSERT_EQUAL_UINT8(0x44, kImuCtrl3c);
}

void test_accel_lsb_to_mg_zero_and_one_g() {
  // 8192 LSB at +/-4 g (0.122 mg/LSB) ~= 1 g -> 999 mg (rounded).
  TEST_ASSERT_EQUAL_INT32(0, accelLsbToMg(0));
  TEST_ASSERT_EQUAL_INT32(999, accelLsbToMg(8192));
  TEST_ASSERT_EQUAL_INT32(-999, accelLsbToMg(-8192));
  // Sub-LSB fractions round to 0.
  TEST_ASSERT_EQUAL_INT32(0, accelLsbToMg(1));
  TEST_ASSERT_EQUAL_INT32(0, accelLsbToMg(-1));
}

void test_accel_lsb_to_mg_rounds_half_away_from_zero() {
  // 250 LSB * 122 = 30500 -> 30.5 mg, a tie.
  TEST_ASSERT_EQUAL_INT32(31, accelLsbToMg(250));
  TEST_ASSERT_EQUAL_INT32(-31, accelLsbToMg(-250));
  // Full-scale extremes.
  TEST_ASSERT_EQUAL_INT32(3998, accelLsbToMg(32767));
  TEST_ASSERT_EQUAL_INT32(-3998, accelLsbToMg(-32768));
}

void test_gyro_lsb_to_01_dps_known_values() {
  // 100 LSB * 17.5 mdps = 1750 mdps -> 17.5 (0.1 dps), a tie.
  TEST_ASSERT_EQUAL_INT32(18, gyroLsbTo01Dps(100));
  TEST_ASSERT_EQUAL_INT32(-18, gyroLsbTo01Dps(-100));
  TEST_ASSERT_EQUAL_INT32(0, gyroLsbTo01Dps(0));
  TEST_ASSERT_EQUAL_INT32(0, gyroLsbTo01Dps(1));
  // Full scale: 28571 LSB * 17.5 mdps ~= 500 dps -> 5000 (0.1 dps).
  TEST_ASSERT_EQUAL_INT32(5000, gyroLsbTo01Dps(28571));
  TEST_ASSERT_EQUAL_INT32(-5000, gyroLsbTo01Dps(-28571));
}

void test_clamp_i16() {
  TEST_ASSERT_EQUAL_INT16(0, clampI16(0));
  TEST_ASSERT_EQUAL_INT16(32767, clampI16(32767));
  TEST_ASSERT_EQUAL_INT16(32767, clampI16(32768));
  TEST_ASSERT_EQUAL_INT16(-32768, clampI16(-32768));
  TEST_ASSERT_EQUAL_INT16(-32768, clampI16(-32769));
}

void test_odr_field_maps_settings_to_sensor_codes() {
  TEST_ASSERT_EQUAL_UINT8(0x20, imuOdrField(0));  // 26 Hz
  TEST_ASSERT_EQUAL_UINT8(0x30, imuOdrField(1));  // 52 Hz
  TEST_ASSERT_EQUAL_UINT8(0x40, imuOdrField(2));  // 104 Hz
  TEST_ASSERT_EQUAL_UINT8(0x30, imuOdrField(3));  // invalid -> 52 Hz
  TEST_ASSERT_EQUAL_UINT8(0x30, imuOdrField(255));
}

void test_odr_interval_matches_nominal_rates() {
  TEST_ASSERT_EQUAL_UINT32(40, imuOdrIntervalMs(0));  // 25 Hz
  TEST_ASSERT_EQUAL_UINT32(20, imuOdrIntervalMs(1));  // 50 Hz
  TEST_ASSERT_EQUAL_UINT32(10, imuOdrIntervalMs(2));  // 100 Hz
  TEST_ASSERT_EQUAL_UINT32(20, imuOdrIntervalMs(3));  // invalid -> 50 Hz
}

void test_control_registers_carry_fs_and_odr() {
  TEST_ASSERT_EQUAL_UINT8(0x28, imuCtrl1Xl(0));  // ODR 26 Hz | FS +/-4 g
  TEST_ASSERT_EQUAL_UINT8(0x38, imuCtrl1Xl(1));  // ODR 52 Hz | FS +/-4 g
  TEST_ASSERT_EQUAL_UINT8(0x48, imuCtrl1Xl(2));  // ODR 104 Hz | FS +/-4 g
  TEST_ASSERT_EQUAL_UINT8(0x24, imuCtrl2G(0));   // ODR 26 Hz | FS +/-500 dps
  TEST_ASSERT_EQUAL_UINT8(0x34, imuCtrl2G(1));   // ODR 52 Hz | FS +/-500 dps
  TEST_ASSERT_EQUAL_UINT8(0x44, imuCtrl2G(2));   // ODR 104 Hz | FS +/-500 dps
}

void test_encode_imu_sample_layout() {
  ImuRawSample raw{8192, -8192, 0, 100, -100, 0};
  uint8_t buf[kImuSampleLen];
  TEST_ASSERT_EQUAL_UINT32(kImuSampleLen, encodeImuSample(0x11223344u, 0xABCD, raw, buf, sizeof(buf)));

  const uint8_t want[18] = {
    0x44, 0x33, 0x22, 0x11,  // timestamp, LE
    0xCD, 0xAB,              // seq, LE
    0xE7, 0x03,              // ax = 999 mg
    0x19, 0xFC,              // ay = -999 mg
    0x00, 0x00,              // az = 0
    0x12, 0x00,              // gx = 18 (0.1 dps)
    0xEE, 0xFF,              // gy = -18
    0x00, 0x00,              // gz = 0
  };
  expectBytes(buf, want, sizeof(want));
}

void test_encode_imu_sample_rejects_small_buffer() {
  ImuRawSample raw{0, 0, 0, 0, 0, 0};
  uint8_t buf[kImuSampleLen - 1];
  TEST_ASSERT_EQUAL_UINT32(0, encodeImuSample(0, 0, raw, buf, sizeof(buf)));
  TEST_ASSERT_EQUAL_UINT32(0, encodeImuSample(0, 0, raw, nullptr, kImuSampleLen));
}

void test_decode_imu_burst_reads_gyro_then_accel() {
  ImuRawSample out{};
  decodeImuBurst(kBurst12, out);
  TEST_ASSERT_EQUAL_INT16(0x1234, out.gx);
  TEST_ASSERT_EQUAL_INT16(0, out.gy);
  TEST_ASSERT_EQUAL_INT16(0, out.gz);
  TEST_ASSERT_EQUAL_INT16(-1, out.ax);
  TEST_ASSERT_EQUAL_INT16(100, out.ay);
  TEST_ASSERT_EQUAL_INT16(0, out.az);
}

void test_decode_encode_roundtrip_preserves_conversions() {
  ImuRawSample out{};
  decodeImuBurst(kBurst12, out);
  uint8_t buf[kImuSampleLen];
  TEST_ASSERT_EQUAL_UINT32(kImuSampleLen, encodeImuSample(7, 1, out, buf, sizeof(buf)));
  // gx = 0x1234 = 4660 -> 4660 * 17.5 = 81550 mdps -> 816 (0.1 dps).
  TEST_ASSERT_EQUAL_UINT8(816 & 0xFF, buf[12]);
  TEST_ASSERT_EQUAL_UINT8(816 >> 8, buf[13]);
  // ax = -1 -> 0 mg.
  TEST_ASSERT_EQUAL_UINT8(0x00, buf[6]);
  TEST_ASSERT_EQUAL_UINT8(0x00, buf[7]);
  // ay = 100 -> 12 mg.
  TEST_ASSERT_EQUAL_UINT8(0x0C, buf[8]);
  TEST_ASSERT_EQUAL_UINT8(0x00, buf[9]);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_sample_len_is_18);
  RUN_TEST(test_whoami_constant);
  RUN_TEST(test_accel_lsb_to_mg_zero_and_one_g);
  RUN_TEST(test_accel_lsb_to_mg_rounds_half_away_from_zero);
  RUN_TEST(test_gyro_lsb_to_01_dps_known_values);
  RUN_TEST(test_clamp_i16);
  RUN_TEST(test_odr_field_maps_settings_to_sensor_codes);
  RUN_TEST(test_odr_interval_matches_nominal_rates);
  RUN_TEST(test_control_registers_carry_fs_and_odr);
  RUN_TEST(test_encode_imu_sample_layout);
  RUN_TEST(test_encode_imu_sample_rejects_small_buffer);
  RUN_TEST(test_decode_imu_burst_reads_gyro_then_accel);
  RUN_TEST(test_decode_encode_roundtrip_preserves_conversions);
  return UNITY_END();
}