#include <Arduino.h>
#include <bluefruit.h>

#include "ble_link.h"
#include "config.h"
#include "imu.h"
#include "imu_logic.h"
#include "imu_service.h"
#include "log.h"

namespace {

// Generated once for this project (uuid4). Do not change after the app depends on them.
constexpr char kServiceUuid[]  = "3768f9c8-192b-4db3-b174-667f84233624";
constexpr char kDataCharUuid[] = "befe76a5-303d-45a9-a5b4-f070b23c225e";
constexpr char kConfigCharUuid[] = "f2277406-3836-4231-9059-b984d04b500b";

BLEService        g_service(kServiceUuid);
BLECharacteristic g_dataChr(kDataCharUuid);
BLECharacteristic g_configChr(kConfigCharUuid);

uint8_t  g_state      = imu::kImuStateStopped;  // 0 stopped / 1 running / 2 error
uint8_t  g_odr        = imu::kImuOdrDefault;    // 0/1/2 = 25/50/100 Hz nominal
uint16_t g_seq        = 0;
uint32_t g_nextTickMs = 0;
bool     g_scheduled  = false;
bool     g_wantRun    = false;  // last evaluated (connected && notify enabled)
bool     g_odrDirty   = false;  // Config write pending apply in tick
uint32_t g_txCount    = 0;
uint32_t g_failCount  = 0;

// Refresh the Config read value ([odr, state]). Called from tick context only
// (the write callback must not touch the BLE stack or block on I2C).
void updateConfigValue() {
  uint8_t v[2] = {g_odr, g_state};
  g_configChr.write(v, sizeof(v));
}

// Config write: record the request only. The tick applies it (imuSetOdr or a
// restart on the next subscribe) and refreshes the Config value, so a read
// stays consistent within one loop period.
void onConfigWrite(uint16_t connHdl, BLECharacteristic* chr, uint8_t* data, uint16_t len) {
  (void)connHdl;
  (void)chr;
  if (len < 1) {
    return;
  }
  uint8_t odr = data[0];
  if (odr > 2) {
    LOG_WARN("imu", "config: invalid odr=%u ignored", static_cast<unsigned>(odr));
    return;
  }
  if (odr == g_odr) {
    return;
  }
  g_odr     = odr;
  g_odrDirty = true;
  LOG_INFO("imu", "config: odr request=%u", static_cast<unsigned>(odr));
}

}  // namespace

void imuServiceInit() {
  g_service.begin();

  // Data: notify only, fixed 18-byte samples (README 2-7).
  g_dataChr.setProperties(CHR_PROPS_NOTIFY);
  g_dataChr.setPermission(SECMODE_OPEN, SECMODE_NO_ACCESS);
  g_dataChr.setFixedLen(imu::kImuSampleLen);
  g_dataChr.begin();

  // Config: read [odr, state] / write [odr]. The write permission must be
  // open; SECMODE_NO_ACCESS here made the SoftDevice reject every client
  // write with GATT_WRITE_NOT_PERMIT (status 3) -- same caveat as the audio
  // Control characteristic.
  g_configChr.setProperties(CHR_PROPS_READ | CHR_PROPS_WRITE);
  g_configChr.setPermission(SECMODE_OPEN, SECMODE_OPEN);
  g_configChr.setMaxLen(2);
  g_configChr.setWriteCallback(onConfigWrite);
  g_configChr.begin();

  bool sensorOk = imu::imuInit();  // boot probe; rail powered down afterwards
  g_state = sensorOk ? imu::kImuStateStopped : imu::kImuStateError;
  updateConfigValue();

  LOG_INFO("imu", "imu service ready sensor=%s odr=%u len=%u",
           sensorOk ? "present" : "absent", static_cast<unsigned>(g_odr),
           static_cast<unsigned>(imu::kImuSampleLen));
}

void imuServiceTick(uint32_t now) {
  // Apply a pending ODR request (write-callback context cannot block).
  if (g_odrDirty) {
    g_odrDirty = false;
    updateConfigValue();
    if (g_state == imu::kImuStateRunning) {
      if (imu::imuSetOdr(g_odr)) {
        LOG_INFO("imu", "odr applied=%u", static_cast<unsigned>(g_odr));
      } else {
        LOG_WARN("imu", "odr apply failed (keeps streaming at old ODR)");
      }
      g_scheduled = false;  // resync the scheduler to the new interval
    }
    // Stopped: the new odr is picked up by imuStart() on the next subscribe.
  }

  // Start/stop on CCCD edges and on disconnect (README 2-7: power on when
  // Notify is enabled, power off when disabled or disconnected).
  bool wantRun = Bluefruit.connected() && g_dataChr.notifyEnabled();
  if (wantRun != g_wantRun) {
    g_wantRun = wantRun;
    if (wantRun) {
      if (g_state != imu::kImuStateError) {  // error latches until reboot
        if (imu::imuStart(g_odr)) {
          g_state     = imu::kImuStateRunning;
          g_scheduled = false;
          updateConfigValue();
          LOG_INFO("imu", "sampling start odr=%u", static_cast<unsigned>(g_odr));
        } else {
          g_state = imu::kImuStateError;
          updateConfigValue();
          LOG_WARN("imu", "sampling start failed");
        }
      }
    } else if (g_state == imu::kImuStateRunning) {
      imu::imuStop();
      g_state     = imu::kImuStateStopped;
      g_scheduled = false;
      updateConfigValue();
      LOG_INFO("imu", "sampling stop (unsubscribed or disconnected)");
    }
  }

  if (g_state != imu::kImuStateRunning) {
    return;
  }

  // Sample scheduler (same pattern as input_service): keeps the average rate
  // at the nominal ODR even though the loop runs every ~5 ms.
  uint32_t intervalMs = imu::imuOdrIntervalMs(g_odr);
  if (!g_scheduled) {
    g_scheduled  = true;
    g_nextTickMs = now;
  }
  if (static_cast<int32_t>(now - g_nextTickMs) < 0) {
    return;
  }
  g_nextTickMs += intervalMs;
  if (static_cast<int32_t>(now - g_nextTickMs) > static_cast<int32_t>(intervalMs)) {
    g_nextTickMs = now + intervalMs;  // far behind (e.g. long stall): resync
  }

  // seq is consumed per tick and a notify goes out only on a full success,
  // so drops show up as seq gaps at the app (no resend, README 2-7).
  uint16_t seq = g_seq++;
  imu::ImuRawSample raw{};
  if (!imu::imuReadSample(raw)) {
    ++g_failCount;
    return;
  }
  uint8_t buf[imu::kImuSampleLen];
  imu::encodeImuSample(now, seq, raw, buf, sizeof(buf));
  if (!g_dataChr.notifyEnabled()) {
    return;  // subscription went away this tick
  }
  if (g_dataChr.notify(buf, sizeof(buf))) {
    ++g_txCount;
  } else {
    ++g_failCount;
  }
}

uint8_t imuState() {
  return g_state;
}

uint32_t imuTxCount() {
  return g_txCount;
}

uint32_t imuFailCount() {
  return g_failCount;
}