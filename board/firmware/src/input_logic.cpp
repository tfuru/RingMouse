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
                        uint32_t now, uint32_t pairMs, uint32_t powerMs) {
  if (!s.active && bothPressed) {
    s.active  = true;
    s.stage   = ChordStage::Armed;
    s.sinceMs = now;
    return {true, ChordEvent::Started};
  }

  if (s.active) {
    // Stage only deepens while both buttons stay held (a partial release before
    // the threshold keeps the shallower stage, matching the original behaviour).
    if (bothPressed) {
      uint32_t held = now - s.sinceMs;
      if (held >= powerMs) {
        s.stage = ChordStage::PowerArmed;
      } else if (held >= pairMs) {
        s.stage = ChordStage::PairArmed;
      }
    }

    if (bothReleased) {
      ChordStage stage = s.stage;
      s.active = false;
      s.stage  = ChordStage::None;
      ChordEvent ev;
      if (stage == ChordStage::PowerArmed) {
        ev = ChordEvent::PowerOff;
      } else if (stage == ChordStage::PairArmed) {
        ev = ChordEvent::PairReset;
      } else {
        ev = ChordEvent::ToggleMode;
      }
      return {true, ev};
    }
    return {true, ChordEvent::None};
  }

  return {false, ChordEvent::None};
}

bool isPairArmed(const ChordState& s) {
  return s.active && s.stage == ChordStage::PairArmed;
}

bool isPowerArmed(const ChordState& s) {
  return s.active && s.stage == ChordStage::PowerArmed;
}