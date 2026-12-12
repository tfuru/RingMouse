#include <Arduino.h>
#include <bluefruit.h>

#include "config.h"
#include "input_service.h"
#include "log.h"

namespace {

// Generated once for this project (uuid4). Do not change after the app depends on them.
constexpr char kServiceUuid[] = "edb51352-c991-4f8d-ad3d-8df8d1b58483";
constexpr char kInputCharUuid[] = "9717ab34-c216-46c2-9cfc-e8a7377c2747";

constexpr uint32_t kIntervalMs = 1000 / INPUT_STATE_HZ;

BLEService        g_service(kServiceUuid);
BLECharacteristic g_inputChr(kInputCharUuid);

uint16_t g_seq        = 0;
uint32_t g_nextTickMs = 0;
bool     g_scheduled  = false;
uint32_t g_txCount    = 0;
uint32_t g_txFailCount = 0;

}  // namespace

void inputServiceInit() {
  g_service.begin();

  g_inputChr.setProperties(CHR_PROPS_READ | CHR_PROPS_NOTIFY);
  g_inputChr.setPermission(SECMODE_OPEN, SECMODE_NO_ACCESS);  // read/notify only, no encryption
  g_inputChr.setFixedLen(kInputStateLen);
  g_inputChr.begin();

  uint8_t zero[kInputStateLen] = {0};
  g_inputChr.write(zero, sizeof(zero));
  LOG_INFO("in", "input service ready rate=%dHz len=%d", static_cast<int>(INPUT_STATE_HZ),
           static_cast<int>(kInputStateLen));
}

// Keeps the average rate at exactly INPUT_STATE_HZ even though the loop runs every ~5 ms.
void inputServiceTick(uint32_t now, InputSnapshot& snap) {
  if (!Bluefruit.connected()) {
    g_scheduled = false;
    return;
  }

  if (!g_scheduled) {
    g_scheduled  = true;
    g_nextTickMs = now;
  }
  if (static_cast<int32_t>(now - g_nextTickMs) < 0) {
    return;
  }
  g_nextTickMs += kIntervalMs;
  if (static_cast<int32_t>(now - g_nextTickMs) > static_cast<int32_t>(kIntervalMs)) {
    g_nextTickMs = now + kIntervalMs;  // far behind (e.g. long stall): resync
  }

  snap.seq = g_seq++;
  uint8_t buf[kInputStateLen] = {0};
  encodeInputState(snap, buf, sizeof(buf));

  g_inputChr.write(buf, sizeof(buf));  // value for Read
  if (!g_inputChr.notifyEnabled()) {
    return;
  }
  if (g_inputChr.notify(buf, sizeof(buf))) {
    ++g_txCount;
  } else {
    ++g_txFailCount;
  }
}

uint32_t inputTxCount() {
  return g_txCount;
}

uint32_t inputTxFailCount() {
  return g_txFailCount;
}
