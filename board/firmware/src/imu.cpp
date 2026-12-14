#include <Arduino.h>
#include <Wire.h>

#include "config.h"
#include "imu.h"
#include "log.h"

namespace {

// Register map (LSM6DS3TR-C, DocID030071 Rev 3; cached in
// board/circuit/datasheets/LSM6DS3TR-C_regs.md).
constexpr uint8_t kRegWhoAmI    = 0x0F;  // read-only device ID
constexpr uint8_t kRegCtrl1Xl   = 0x10;  // accel ODR / full scale / BW
constexpr uint8_t kRegCtrl2G    = 0x11;  // gyro ODR / full scale
constexpr uint8_t kRegCtrl3c    = 0x12;  // BDU / IF_INC / SW_RESET
constexpr uint8_t kRegOutxBurst = 0x22;  // OUTX_G .. OUTZ_A (12-byte burst)

// Power-rail bring-up / teardown.
//
// README 2-7: IMU_PWR (P1.08) requires high drive. The Arduino core exposes
// drive strength through the pinMode mode constants, so OUTPUT_H0H1 sets
// DIR=Output and DRIVE=H0H1 (high drive, sink+source) in one call. A plain
// pinMode(OUTPUT) would reset DRIVE to S0S1, so the high-drive mode is used
// here. Polarity is assumed active-high; it is unverified on hardware and the
// WHO_AM_I probe is the safety net (flip the levels below if it is wrong).
void powerOn() {
  pinMode(PIN_IMU_PWR, OUTPUT_H0H1);  // P1.08, high drive (README 2-7)
  digitalWrite(PIN_IMU_PWR, HIGH);
}

void powerOff() {
  // Drive low, then release the pin (same pattern as the PDM mic rail).
  digitalWrite(PIN_IMU_PWR, LOW);
  pinMode(PIN_IMU_PWR, INPUT);
}

bool writeReg(uint8_t reg, uint8_t value) {
  Wire1.beginTransmission(IMU_I2C_ADDR);
  Wire1.write(reg);
  Wire1.write(value);
  return Wire1.endTransmission(true) == 0;
}

bool readReg(uint8_t reg, uint8_t& value) {
  Wire1.beginTransmission(IMU_I2C_ADDR);
  Wire1.write(reg);
  if (Wire1.endTransmission(true) != 0) {
    return false;
  }
  if (Wire1.requestFrom(IMU_I2C_ADDR, 1) != 1) {
    return false;
  }
  int v = Wire1.read();
  if (v < 0) {
    return false;
  }
  value = static_cast<uint8_t>(v);
  return true;
}

// SW_RESET (CTRL3_C bit0, self-clearing) then read WHO_AM_I. The rail must
// already be powered. Returns false on I2C failure; *whoAmi receives the
// register value when the read succeeds.
bool resetAndProbe(uint8_t& whoAmi) {
  if (!writeReg(kRegCtrl3c, 0x01)) {  // SW_RESET
    return false;
  }
  delay(10);  // reset takes a few ms (self-clearing)
  return readReg(kRegWhoAmI, whoAmi);
}

}  // namespace

namespace imu {

bool imuInit() {
  Wire1.begin();  // SDA = P0.07 / SCL = P0.27 (library enables internal pull-ups)
  powerOn();
  delay(15);      // rail + sensor POR settling (datasheet: >= 10 ms)
  uint8_t who = 0;
  bool i2cOk = resetAndProbe(who);
  bool ok = i2cOk && (who == kImuWhoAmi);
  powerOff();     // boot state = stopped: rail down until first subscribe
  LOG_INFO("imu", "imu probe who_am_i=0x%02x %s", who,
           ok ? "ok (LSM6DS3TR-C)" : (i2cOk ? "mismatch" : "no ACK"));
  return ok;
}

bool imuStart(uint8_t odrSetting) {
  powerOn();
  delay(15);  // rail settling
  uint8_t who = 0;
  if (!resetAndProbe(who) || who != kImuWhoAmi) {
    LOG_WARN("imu", "imu start failed who_am_i=0x%02x", who);
    powerOff();
    return false;
  }
  // CTRL3_C: BDU | IF_INC (burst reads stay coherent, address auto-increments).
  if (!writeReg(kRegCtrl3c, kImuCtrl3c)) { powerOff(); return false; }
  if (!writeReg(kRegCtrl1Xl, imuCtrl1Xl(odrSetting))) { powerOff(); return false; }
  if (!writeReg(kRegCtrl2G, imuCtrl2G(odrSetting))) { powerOff(); return false; }
  return true;
}

bool imuSetOdr(uint8_t odrSetting) {
  return writeReg(kRegCtrl1Xl, imuCtrl1Xl(odrSetting)) &&
         writeReg(kRegCtrl2G, imuCtrl2G(odrSetting));
}

void imuStop() {
  powerOff();
}

bool imuReadSample(ImuRawSample& out) {
  uint8_t burst[12];
  Wire1.beginTransmission(IMU_I2C_ADDR);
  Wire1.write(kRegOutxBurst);  // gyro 0x22..0x27 then accel 0x28..0x2D (IF_INC)
  if (Wire1.endTransmission(true) != 0) {
    return false;
  }
  if (Wire1.requestFrom(IMU_I2C_ADDR, sizeof(burst)) != sizeof(burst)) {
    return false;
  }
  for (size_t i = 0; i < sizeof(burst); ++i) {
    int v = Wire1.read();
    if (v < 0) {
      return false;
    }
    burst[i] = static_cast<uint8_t>(v);
  }
  decodeImuBurst(burst, out);
  return true;
}

}  // namespace imu