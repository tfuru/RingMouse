#include <Arduino.h>

#include "buttons.h"
#include "config.h"

DebouncedInput g_btnLeft  = {PIN_BTN_LEFT,  true, false, false, 0, 0, false, false};
DebouncedInput g_btnRight = {PIN_BTN_RIGHT, true, false, false, 0, 0, false, false};

namespace {

DebouncedInput* const kAllButtons[] = {
    &g_btnLeft, &g_btnRight,
};

struct ChordState {
  bool       active;
  ChordStage stage;
  uint32_t   sinceMs;
};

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
  for (DebouncedInput* in : kAllButtons) {
    in->justPressed  = false;
    in->justReleased = false;

    bool rawPressed = (digitalRead(in->pin) == LOW);
    if (rawPressed != in->lastRawState) {
      in->lastRawState = rawPressed;
      in->lastBounceMs = now;
    }

    if ((now - in->lastBounceMs) >= DEBOUNCE_MS && rawPressed != in->stableState) {
      in->stableState = rawPressed;
      if (rawPressed) {
        in->pressedSinceMs = now;
        in->justPressed    = true;
      } else {
        in->justReleased = true;
      }
    }
  }
}

// ----------------------------------------------------------------------------
// Simultaneous Left + Right Chord State Machine
//   - Release < 2.5s : Toggle Cursor <-> Scroll Mode
//   - Release >= 2.5s: Clear BLE bonds & enter fresh pairing mode
// ----------------------------------------------------------------------------
ChordResult updateChord(uint32_t now) {
  bool bothPressed  = g_btnLeft.stableState && g_btnRight.stableState;
  bool bothReleased = !g_btnLeft.stableState && !g_btnRight.stableState;

  if (!g_chord.active && bothPressed) {
    g_chord.active  = true;
    g_chord.stage   = ChordStage::Armed;
    g_chord.sinceMs = now;
    return {true, ChordEvent::Started};
  }

  if (g_chord.active) {
    if (bothPressed && (now - g_chord.sinceMs) >= LONG_PRESS_PAIR_MS) {
      g_chord.stage = ChordStage::PairArmed;
    }

    if (bothReleased) {
      ChordStage stage = g_chord.stage;
      g_chord.active = false;
      g_chord.stage  = ChordStage::None;
      return {true, (stage == ChordStage::PairArmed) ? ChordEvent::PairReset
                                                     : ChordEvent::ToggleMode};
    }
    return {true, ChordEvent::None};
  }

  return {false, ChordEvent::None};
}

bool chordActive() {
  return g_chord.active;
}

bool chordPairArmed() {
  return g_chord.active && g_chord.stage == ChordStage::PairArmed;
}

void resetChordState() {
  g_chord.active = false;
  g_chord.stage  = ChordStage::None;
}
