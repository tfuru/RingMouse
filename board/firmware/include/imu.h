#pragma once

// Hardware-side IMU driver: LSM6DS3TR-C on the internal I2C bus (Wire1,
// SDA = P0.07 / SCL = P0.27), power rail on P1.08 (high drive required,
// firmware README 2-7). Pure logic (unit conversion, payload packing,
// register values) lives in imu_logic.h and is unit-tested on the host.

#include <stdint.h>

#include "imu_logic.h"

namespace imu {

// Boot hardware probe: power the rail, SW_RESET, read WHO_AM_I (expect 0x6A).
// The rail is powered back down afterwards (boot state = stopped). Call once
// from setup(). Returns false when the sensor is absent or does not identify
// itself; the IMU service then reports state = 2 and never notifies.
bool imuInit();

// Power the sensor on, reset it, and configure ODR / full scale for streaming
// (accel +/-4 g, gyro +/-500 dps). Returns false when WHO_AM_I does not match
// or an I2C write fails (the rail is powered down again on failure).
bool imuStart(uint8_t odrSetting);

// Re-point a streaming sensor at a new ODR without a power cycle.
bool imuSetOdr(uint8_t odrSetting);

// Stop streaming and power the sensor rail down.
void imuStop();

// Read one 12-byte output burst (gyro 0x22..0x27 then accel 0x28..0x2D, each
// axis LSB first) and decode it into raw sensor counts. False on I2C failure.
bool imuReadSample(ImuRawSample& out);

}  // namespace imu