#include <Arduino.h>
#include <nrf.h>

#include "app_state.h"
#include "audio.h"
#include "audio_service.h"
#include "battery.h"
#include "ble_link.h"
#include "buttons.h"
#include "config.h"
#include "hid_mouse.h"
#include "imu_service.h"
#include "input_service.h"
#include "input_state.h"
#include "joystick.h"
#include "led.h"
#include "log.h"
#include "power.h"

namespace {

constexpr uint32_t kHeartbeatMs = 5000;
constexpr uint32_t kLoopStallMs = 30;

uint32_t g_resetReason  = 0;
bool     g_bootLogged   = false;
uint32_t g_lastLoopMs   = 0;
uint32_t g_maxLoopMs    = 0;
uint32_t g_heartbeatMs  = 0;
audio::TapChain g_tapChain;  // D7 triple-press -> recording toggle

void applyChordEvent(ChordEvent event, uint32_t now) {
  switch (event) {
    case ChordEvent::Started:
      LOG_DEBUG("chord", "start");
      clearPendingTap();
      break;
    case ChordEvent::ToggleMode:
      switchInputMode();
      LOG_INFO("mode", "%s", (currentInputMode() == InputMode::Scroll) ? "scroll" : "cursor");
      triggerLedPulse((currentInputMode() == InputMode::Scroll) ? LED_BLUE : LED_GREEN, 250, now);
      break;
    case ChordEvent::PairReset:
      LOG_INFO("chord", "long press: clear bonds and re-pair");
      clearBondsAndRepair();
      triggerLedPulse(LED_BLUE, 600, now);
      break;
    case ChordEvent::PowerOff:
      LOG_INFO("chord", "long press >= %d ms: system off", static_cast<int>(CHORD_POWER_OFF_MS));
      powerSystemOff(now);
      break;
    case ChordEvent::None:
      break;
  }
}

// The host may not be reading at power-up, so the boot line is printed once the
// serial port is first opened instead of in setup().
void logBootOnce() {
  if (g_bootLogged || !Serial) {
    return;
  }
  g_bootLogged = true;
  LOG_INFO("boot", "fw=%s model=%s name=%s reset=0x%08lx", RINGMOUSE_FW_VERSION,
           BLE_MODEL_NAME, BLE_DEVICE_NAME, static_cast<unsigned long>(g_resetReason));
}

void logHeartbeat(uint32_t now) {
  if ((now - g_heartbeatMs) < kHeartbeatMs) {
    return;
  }
  g_heartbeatMs = now;
  LOG_INFO("hb", "up=%lus conn=%d mode=%s loop_max=%lums log_drop=%lu in_tx=%lu in_fail=%lu imu=%u imu_tx=%lu imu_fail=%lu",
           static_cast<unsigned long>(now / 1000), bleConnected() ? 1 : 0,
           (currentInputMode() == InputMode::Scroll) ? "scroll" : "cursor",
           static_cast<unsigned long>(g_maxLoopMs),
           static_cast<unsigned long>(logDroppedCount()),
           static_cast<unsigned long>(inputTxCount()),
           static_cast<unsigned long>(inputTxFailCount()),
           static_cast<unsigned>(imuState()),
           static_cast<unsigned long>(imuTxCount()),
           static_cast<unsigned long>(imuFailCount()));
  g_maxLoopMs = 0;
}

// Builds the Input State snapshot from the values produced in this loop.
void publishInputState(uint32_t now) {
  const JoystickSample& js = joystickSample();

  InputSnapshot snap{};
  snap.leftPressed  = leftPressed();
  snap.rightPressed = rightPressed();
  snap.chordActive  = chordActive();
  snap.pairArmed    = chordPairArmed();
  snap.scrollMode   = (currentInputMode() == InputMode::Scroll);
  snap.joyActive    = js.active;
  snap.rawX         = js.rawX;
  snap.rawY         = js.rawY;
  snap.normX        = toNorm1000(js.filtX);
  snap.normY        = toNorm1000(js.filtY);
  snap.tsMs         = static_cast<uint16_t>(now & 0xFFFF);

  inputServiceTick(now, snap);
}

}  // namespace

void setup() {
  g_resetReason        = NRF_POWER->RESETREAS;
  NRF_POWER->RESETREAS = 0xFFFFFFFF;  // write-1-to-clear
  logInit();

  initStatusLed();
  initButtons();
  initJoystickAndCalibrate();

  bleInit();
  audio::audioInit();
  audioServiceInit();
  inputServiceInit();
  imuServiceInit();  // Boot WHO_AM_I probe; rail powered down until first subscribe
  batteryInit();  // After BLE stack: first sample may notify BAS
  startAdvertising();
  powerInit(millis());  // Idle countdown for auto power-off (README 2-6)
}

void loop() {
  uint32_t now = millis();

  if (g_lastLoopMs != 0) {
    uint32_t period = now - g_lastLoopMs;
    if (period > g_maxLoopMs) {
      g_maxLoopMs = period;
    }
    if (period > kLoopStallMs) {
      LOG_WARN("perf", "loop stall %lums", static_cast<unsigned long>(period));
    }
  }
  g_lastLoopMs = now;

  logBootOnce();
  logHeartbeat(now);

  pollButtons(now);
  float joyX = 0.0f;
  float joyY = 0.0f;
  bool joyActive = readAnalogJoystick(joyX, joyY);

  // Feed the power-management idle timer on any user operation (README 2-6):
  // a button edge or joystick movement keeps the device awake.
  if (g_btnLeft.justPressed || g_btnLeft.justReleased ||
      g_btnRight.justPressed || g_btnRight.justReleased || joyActive) {
    powerNoteActivity(now);
  }

  ChordResult chord = updateChord(now);
  applyChordEvent(chord.event, now);
  if (!chord.consumed) {
    captureFastTaps(now);
    // D7 triple short press (< 300 ms each, gap <= 400 ms): toggle recording.
    // Presses 1-2 still send left clicks as usual; clicks are suppressed
    // by the HID gate while recording, but detection keeps running.
    if (g_btnLeft.justReleased) {
      uint32_t dur = now - g_btnLeft.pressedSinceMs;
      if (audio::triplePressFeed(g_tapChain, now, dur,
                                 AUDIO_TRIPLE_TAP_MS, AUDIO_TRIPLE_GAP_MS)) {
        if (audio::audioRecording()) {
          audio::audioStop();
          LOG_INFO("rec", "stop (triple press)");
        } else {
          audio::audioStart(now);
          LOG_INFO("rec", "start (triple press)");
        }
      }
    }
  }

  processMouseHid(now, joyX, joyY, joyActive, chordActive());
  updateStatusLed(now, chordPairArmed(), chordPowerArmed(), currentInputMode(), bleConnected());
  publishInputState(now);
  audio::audioTick(now);
  audioServiceTick(now);
  imuServiceTick(now);

  // Auto power-off: System OFF after IDLE_OFF_MS with no operation (README 2-6).
  // Suppressed while recording / transferring (handled inside the tick).
  if (powerAutoOffTick(now)) {
    powerSystemOff(now);
  }

  // Periodic battery refresh (BLE BAS)
  static uint32_t lastBatMs = 0;
  if (now - lastBatMs >= BAT_UPDATE_INTERVAL_MS) {
    lastBatMs = now;
    batteryUpdate();
  }

  // Light sleep tick between polls
  delay(4);
}
