#include "input_logic.h"

void debounceUpdate(DebouncedInput& in, bool rawPressed, uint32_t now, uint32_t debounceMs) {
  in.justPressed  = false;
  in.justReleased = false;

  if (rawPressed != in.lastRawState) {
    in.lastRawState = rawPressed;
    in.lastBounceMs = now;
  }

  if ((now - in.lastBounceMs) >= debounceMs && rawPressed != in.stableState) {
    in.stableState = rawPressed;
    if (rawPressed) {
      in.pressedSinceMs = now;
      in.justPressed    = true;
    } else {
      in.justReleased = true;
    }
  }
}

ChordResult chordUpdate(ChordState& s, bool bothPressed, bool bothReleased,
                        uint32_t now, uint32_t longPressMs) {
  if (!s.active && bothPressed) {
    s.active  = true;
    s.stage   = ChordStage::Armed;
    s.sinceMs = now;
    return {true, ChordEvent::Started};
  }

  if (s.active) {
    if (bothPressed && (now - s.sinceMs) >= longPressMs) {
      s.stage = ChordStage::PairArmed;
    }

    if (bothReleased) {
      ChordStage stage = s.stage;
      s.active = false;
      s.stage  = ChordStage::None;
      return {true, (stage == ChordStage::PairArmed) ? ChordEvent::PairReset
                                                     : ChordEvent::ToggleMode};
    }
    return {true, ChordEvent::None};
  }

  return {false, ChordEvent::None};
}

bool isPairArmed(const ChordState& s) {
  return s.active && s.stage == ChordStage::PairArmed;
}
