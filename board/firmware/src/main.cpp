#include <Arduino.h>

#include "app_state.h"
#include "ble_link.h"
#include "buttons.h"
#include "config.h"
#include "hid_mouse.h"
#include "joystick.h"
#include "led.h"

namespace {

void applyChordEvent(ChordEvent event, uint32_t now) {
  switch (event) {
    case ChordEvent::Started:
      clearPendingTap();
      break;
    case ChordEvent::ToggleMode:
      switchInputMode();
      triggerLedPulse((currentInputMode() == InputMode::Scroll) ? LED_BLUE : LED_GREEN, 250, now);
      break;
    case ChordEvent::PairReset:
      clearBondsAndRepair();
      triggerLedPulse(LED_BLUE, 600, now);
      break;
    case ChordEvent::None:
      break;
  }
}

}  // namespace

void setup() {
  initStatusLed();
  initButtons();
  initJoystickAndCalibrate();

  bleInit();
  startAdvertising();
}

void loop() {
  uint32_t now = millis();

  pollButtons(now);
  float joyX = 0.0f;
  float joyY = 0.0f;
  bool joyActive = readAnalogJoystick(joyX, joyY);

  ChordResult chord = updateChord(now);
  applyChordEvent(chord.event, now);
  if (!chord.consumed) {
    captureFastTaps(now);
  }

  processMouseHid(now, joyX, joyY, joyActive, chordActive());
  updateStatusLed(now, chordPairArmed(), currentInputMode(), bleConnected());

  // Light sleep tick between polls
  delay(4);
}
