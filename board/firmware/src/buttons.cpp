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

// Wake-press guard (README 2-6): a button physically held while the chip boots
// out of System OFF is the wake press, not a user click. Suppress its press and
// release edges until it is released so the wake does not fire a stray HID click
// or recording trigger. Normal boots (no button held) are unaffected.
bool g_heldAtBoot[kButtonCount] = {false, false};

ChordState g_chord = {false, ChordStage::None, 0};

}  // namespace

// ----------------------------------------------------------------------------
// Button Input Initialization & Debouncing
// ----------------------------------------------------------------------------
void initButtons() {
  for (size_t i = 0; i < kButtonCount; ++i) {
    DebouncedInput* in = kAllButtons[i];
    pinMode(in->pin, in->useInternalPullup ? INPUT_PULLUP : INPUT);
    bool pressed = (digitalRead(in->pin) == LOW);
    in->stableState  = pressed;
    in->lastRawState = pressed;
    in->lastBounceMs = millis();
    in->pressedSinceMs = 0;
    g_heldAtBoot[i] = pressed;
    if (pressed) {
      // Held at boot: report as released so downstream (HID, chord, recording)
      // ignores it until the button is actually let go (see pollButtons).
      in->stableState = false;
    }
  }
}

void pollButtons(uint32_t now) {
  for (size_t i = 0; i < kButtonCount; ++i) {
    DebouncedInput* in = kAllButtons[i];
    bool rawPressed = (digitalRead(in->pin) == LOW);

    if (g_heldAtBoot[i]) {
      // Wake-press suppression: track the raw pin but emit no edges and keep
      // the debounced state released. End suppression on release (no edge).
      if (rawPressed) {
        in->lastRawState  = true;
        in->lastBounceMs  = now;
        in->stableState   = false;
        in->justPressed   = false;
        in->justReleased  = false;
      } else {
        g_heldAtBoot[i]   = false;
        in->lastRawState  = false;
        in->lastBounceMs  = now;
        in->stableState   = false;
        in->pressedSinceMs = 0;
        in->justPressed   = false;
        in->justReleased  = false;
      }
      continue;
    }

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
  return chordUpdate(g_chord, bothPressed, bothReleased, now,
                     LONG_PRESS_PAIR_MS, CHORD_POWER_OFF_MS);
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

bool chordPowerArmed() {
  return isPowerArmed(g_chord);
}

void resetChordState() {
  g_chord.active = false;
  g_chord.stage  = ChordStage::None;
}