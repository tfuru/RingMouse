#include <Arduino.h>

#include "buttons.h"
#include "config.h"
#include "log.h"

DebouncedInput g_btnLeft  = {PIN_BTN_LEFT,  true, false, false, 0, 0, false, false};
DebouncedInput g_btnRight = {PIN_BTN_RIGHT, true, false, false, 0, 0, false, false};

namespace {

DebouncedInput* const kAllButtons[] = {
    &g_btnLeft, &g_btnRight,
};
const char* const kButtonNames[] = {"left", "right"};
constexpr size_t kButtonCount = sizeof(kAllButtons) / sizeof(kAllButtons[0]);

ChordState g_chord = {false, ChordStage::None, 0};

}  // namespace

// ----------------------------------------------------------------------------
// Button Input Initialization & Debouncing
// ----------------------------------------------------------------------------
void initButtons() {
  for (DebouncedInput* in : kAllButtons) {
    pinMode(in->pin, in->useInternalPullup ? INPUT_PULLUP : INPUT);
    bool pressed = (digitalRead(in->pin) == LOW);
    in->stableState  = pressed;
    in->lastRawState = pressed;
    in->lastBounceMs = millis();
  }
}

void pollButtons(uint32_t now) {
  for (size_t i = 0; i < kButtonCount; ++i) {
    DebouncedInput* in = kAllButtons[i];
    bool rawPressed = (digitalRead(in->pin) == LOW);
    debounceUpdate(*in, rawPressed, now, DEBOUNCE_MS);
    if (in->justPressed) {
      LOG_INFO("btn", "%s down", kButtonNames[i]);
    }
    if (in->justReleased) {
      LOG_INFO("btn", "%s up", kButtonNames[i]);
    }
  }
}

// ----------------------------------------------------------------------------
// Simultaneous Left + Right Chord (state machine lives in input_logic)
// ----------------------------------------------------------------------------
ChordResult updateChord(uint32_t now) {
  bool bothPressed  = g_btnLeft.stableState && g_btnRight.stableState;
  bool bothReleased = !g_btnLeft.stableState && !g_btnRight.stableState;
  return chordUpdate(g_chord, bothPressed, bothReleased, now, LONG_PRESS_PAIR_MS);
}

bool leftPressed() {
  return g_btnLeft.stableState;
}

bool rightPressed() {
  return g_btnRight.stableState;
}

bool chordActive() {
  return g_chord.active;
}

bool chordPairArmed() {
  return isPairArmed(g_chord);
}

void resetChordState() {
  g_chord.active = false;
  g_chord.stage  = ChordStage::None;
}
