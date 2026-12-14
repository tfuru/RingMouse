#pragma once

#include <stdint.h>

// GATT service "RingMouse IMU" (firmware README 2-7).
// Data (notify): fixed 18-byte samples at the configured ODR while subscribed.
// Config (read/write): read returns [odr, state]; write sets odr (0/1/2 =
// 25/50/100 Hz nominal). Sampling runs only while the Data characteristic's
// CCCD is enabled and the device is connected; the sensor rail is powered
// down otherwise. A WHO_AM_I mismatch latches state = 2 (no notifies).
void     imuServiceInit();
void     imuServiceTick(uint32_t now);
uint8_t  imuState();      // 0 stopped / 1 running / 2 error
uint32_t imuTxCount();
uint32_t imuFailCount();