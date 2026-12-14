#include "imu_logic.h"

namespace imu {
namespace {

// Signed division, rounded half away from zero (integer math only, no floats).
// roundDiv(30500, 1000) -> 31, roundDiv(-30500, 1000) -> -31.
int32_t roundDiv(int32_t v, int32_t d) {
  int32_t a = v < 0 ? -v : v;
  int32_t q = (a + d / 2) / d;
  return v < 0 ? -q : q;
}

void put16(uint8_t* p, uint16_t v) {
  p[0] = static_cast<uint8_t>(v & 0xFF);
  p[1] = static_cast<uint8_t>(v >> 8);
}

int16_t le16(uint8_t lo, uint8_t hi) {
  return static_cast<int16_t>(
      static_cast<uint16_t>(lo) | (static_cast<uint16_t>(hi) << 8));
}

}  // namespace

int32_t accelLsbToMg(int16_t lsb) {
  return roundDiv(static_cast<int32_t>(lsb) * 122, 1000);
}

int32_t gyroLsbTo01Dps(int16_t lsb) {
  return roundDiv(static_cast<int32_t>(lsb) * 175, 1000);
}

int16_t clampI16(int32_t v) {
  if (v > 32767) return 32767;
  if (v < -32768) return -32768;
  return static_cast<int16_t>(v);
}

uint8_t imuOdrField(uint8_t odrSetting) {
  switch (odrSetting) {
    case 0: return 0x20;  // 26 Hz
    case 1: return 0x30;  // 52 Hz
    case 2: return 0x40;  // 104 Hz
    default: return 0x30; // invalid -> 52 Hz
  }
}

uint32_t imuOdrIntervalMs(uint8_t odrSetting) {
  switch (odrSetting) {
    case 0: return 40;   // nominal 25 Hz
    case 1: return 20;   // nominal 50 Hz
    case 2: return 10;   // nominal 100 Hz
    default: return 20;  // invalid -> 50 Hz
  }
}

uint8_t imuCtrl1Xl(uint8_t odrSetting) {
  return static_cast<uint8_t>(imuOdrField(odrSetting) | 0x08);
  // FS_XL = 10b (+/-4 g), BW0 = 0 (default bandwidth).
}

uint8_t imuCtrl2G(uint8_t odrSetting) {
  return static_cast<uint8_t>(imuOdrField(odrSetting) | 0x04);
  // FS_G = 01b (+/-500 dps), FS_125 = 0.
}

size_t encodeImuSample(uint32_t tsMs, uint16_t seq, const ImuRawSample& raw,
                       uint8_t* out, size_t outLen) {
  if (out == nullptr || outLen < kImuSampleLen) {
    return 0;
  }
  out[0]  = static_cast<uint8_t>(tsMs);
  out[1]  = static_cast<uint8_t>(tsMs >> 8);
  out[2]  = static_cast<uint8_t>(tsMs >> 16);
  out[3]  = static_cast<uint8_t>(tsMs >> 24);
  put16(out + 4, seq);
  put16(out + 6, static_cast<uint16_t>(clampI16(accelLsbToMg(raw.ax))));
  put16(out + 8, static_cast<uint16_t>(clampI16(accelLsbToMg(raw.ay))));
  put16(out + 10, static_cast<uint16_t>(clampI16(accelLsbToMg(raw.az))));
  put16(out + 12, static_cast<uint16_t>(clampI16(gyroLsbTo01Dps(raw.gx))));
  put16(out + 14, static_cast<uint16_t>(clampI16(gyroLsbTo01Dps(raw.gy))));
  put16(out + 16, static_cast<uint16_t>(clampI16(gyroLsbTo01Dps(raw.gz))));
  return kImuSampleLen;
}

void decodeImuBurst(const uint8_t* burst12, ImuRawSample& out) {
  // Sensor order: gyro 0x22..0x27 (gx, gy, gz) then accel 0x28..0x2D (ax, ay, az),
  // each axis little-endian (LSB at the lower address).
  out.gx = le16(burst12[0], burst12[1]);
  out.gy = le16(burst12[2], burst12[3]);
  out.gz = le16(burst12[4], burst12[5]);
  out.ax = le16(burst12[6], burst12[7]);
  out.ay = le16(burst12[8], burst12[9]);
  out.az = le16(burst12[10], burst12[11]);
}

}  // namespace imu