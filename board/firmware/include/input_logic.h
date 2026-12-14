#pragma once

// Pure input logic (no Arduino dependency) so it can be unit-tested on the host.
// See test/test_input_logic/ and `make test`.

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
  ToggleMode,  // Released < LONG_PRESS_PAIR_MS
  PairReset,   // Released >= LONG_PRESS_PAIR_MS and < CHORD_POWER_OFF_MS
  PowerOff,    // Released >= CHORD_POWER_OFF_MS: enter System OFF (README 2-6)
};

struct ChordState {
  bool       active;
  ChordStage stage;
  uint32_t   sinceMs;
};

struct ChordResult {
  bool       consumed;  // true: chord owns this tick, skip single-tap capture
  ChordEvent event;
};

// Accepts a raw level only after it has been stable for debounceMs.
void debounceUpdate(DebouncedInput& in, bool rawPressed, uint32_t now, uint32_t debounceMs);

// Two-stage long-press chord: pairMs arms bond-reset, powerMs (>= pairMs) arms
// System OFF. Release fires the event for the deepest stage reached while both
// buttons were held.
ChordResult chordUpdate(ChordState& s, bool bothPressed, bool bothReleased,
                        uint32_t now, uint32_t pairMs, uint32_t powerMs);

bool isPairArmed(const ChordState& s);
bool isPowerArmed(const ChordState& s);
