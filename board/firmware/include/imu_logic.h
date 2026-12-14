#pragma once

// Pure IMU logic (no Arduino dependency) so it can be unit-tested on the host.
// See test/test_imu_logic/ and `make test`.
//
// Sensor: LSM6DS3TR-C (I2C address 0x6A). WHO_AM_I = 0x6A.
// Output registers (16-bit signed, LSB at the lower address / little-endian):
//   gyro  0x22..0x27  (X_L,X_H, Y_L,Y_H, Z_L,Z_H)
//   accel 0x28..0x2D  (X_L,X_H, Y_L,Y_H, Z_L,Z_H)
// Full scale: accel +/-4 g, gyro +/-500 dps.
// Sensitivity (datasheet Table 3, typ.): accel 0.122 mg/LSB, gyro 17.5 mdps/LSB.

#include <stddef.h>
#include <stdint.h>

namespace imu {

// ----------------------------------------------------------------------------
// GATT payload: one sample = 18 bytes, little-endian (firmware README 2-7):
//   timestamp (u32, ms since boot) + seq (u16)
//   + ax, ay, az (i16, mg) + gx, gy, gz (i16, 0.1 dps)
// ----------------------------------------------------------------------------
constexpr size_t kImuSampleLen = 18;

// Config `odr` setting: 0 = 25 Hz, 1 = 50 Hz, 2 = 100 Hz.
// The sensor's real output rate is the nearest standard ODR: 26 / 52 / 104 Hz.
constexpr uint8_t kImuOdrDefault = 1;  // 50 Hz

// Config `state`: 0 = stopped, 1 = running (notifying), 2 = error (WHO_AM_I mismatch).
constexpr uint8_t kImuStateStopped = 0;
constexpr uint8_t kImuStateRunning = 1;
constexpr uint8_t kImuStateError   = 2;

// Raw sensor counts (16-bit signed, sensor LSB) before unit conversion.
struct ImuRawSample {
  int16_t ax, ay, az;  // accelerometer LSB, full scale +/-4 g
  int16_t gx, gy, gz;  // gyroscope LSB, full scale +/-500 dps
};

// ----------------------------------------------------------------------------
// Unit conversion (integer, rounded half away from zero)
// ----------------------------------------------------------------------------
// Accelerometer LSB -> mg.  +/-4 g: 0.122 mg/LSB  (122/1000).
int32_t accelLsbToMg(int16_t lsb);

// Gyro LSB -> 0.1 dps.  +/-500 dps: 17.5 mdps/LSB; 0.1 dps = 100 mdps,
// so the factor is 17.5/100 = 0.175  (175/1000).
int32_t gyroLsbTo01Dps(int16_t lsb);

// Clamp an int32 to the int16 range carried in the GATT payload.
int16_t clampI16(int32_t v);

// ----------------------------------------------------------------------------
// Sensor control-register values (LSM6DS3TR-C)
// ----------------------------------------------------------------------------
// WHO_AM_I expected value for the LSM6DS3TR-C.
constexpr uint8_t kImuWhoAmi = 0x6A;

// CTRL3_C: BDU (block data update) | IF_INC (address auto-increment). 0x44.
constexpr uint8_t kImuCtrl3c = 0x44;

// ODR setting (0/1/2) -> ODR field value for CTRL1_XL / CTRL2_G bits [7:4].
// 0 -> 26 Hz (0x20), 1 -> 52 Hz (0x30), 2 -> 104 Hz (0x40). Invalid -> 52 Hz.
uint8_t imuOdrField(uint8_t odrSetting);

// ODR setting (0/1/2) -> sample/notify interval [ms] at the nominal rates
// 25 / 50 / 100 Hz. Invalid -> 20 ms.
uint32_t imuOdrIntervalMs(uint8_t odrSetting);

// CTRL1_XL value: ODR[7:4] | FS_XL[3:2]=10b (+/-4 g) | BW0[0]=0.
uint8_t imuCtrl1Xl(uint8_t odrSetting);

// CTRL2_G value: ODR[7:4] | FS_G[3:2]=01b (+/-500 dps) | FS_125[1]=0 | [0]=0.
uint8_t imuCtrl2G(uint8_t odrSetting);

// ----------------------------------------------------------------------------
// Packing / unpacking
// ----------------------------------------------------------------------------
// Pack one sample into an 18-byte little-endian GATT payload.
// Returns bytes written, or 0 when the buffer is too small.
size_t encodeImuSample(uint32_t tsMs, uint16_t seq, const ImuRawSample& raw,
                       uint8_t* out, size_t outLen);

// Decode a 12-byte sensor burst (gyro 0x22..0x27 then accel 0x28..0x2D,
// each axis LSB-first) into an ImuRawSample.
void decodeImuBurst(const uint8_t* burst12, ImuRawSample& out);

}  // namespace imu