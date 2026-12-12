#pragma once

#include <stdint.h>

#include "app_state.h"

struct DebouncedInput {
  uint8_t  pin;
  bool     useInternalPullup;
  bool     stableState;      // true = pressed (Active LOW)
  bool     lastRawState;
  uint32_t lastBounceMs;
  uint32_t pressedSinceMs;
  bool     justPressed;
  bool     justReleased;
};

enum class ChordEvent : uint8_t {
  None,
  Started,     // Both pressed: pending fast taps are discarded
  ToggleMode,  // Released < 2.5s
  PairReset,   // Released >= 2.5s
};

struct ChordResult {
  bool       consumed;  // true: chord owns this tick, skip single-tap capture
  ChordEvent event;
};

extern DebouncedInput g_btnLeft;
extern DebouncedInput g_btnRight;

void        initButtons();
void        pollButtons(uint32_t now);
ChordResult updateChord(uint32_t now);
bool        chordActive();
bool        chordPairArmed();
void        resetChordState();
