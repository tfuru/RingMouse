#pragma once

#include <stdint.h>

enum class InputMode : uint8_t {
  Cursor = 0,
  Scroll = 1,
};

enum class ChordStage : uint8_t {
  None       = 0,
  Armed      = 1,  // Both pressed (< 2.5s -> release toggles Cursor/Scroll)
  PairArmed  = 2,  // Held >= 2.5s -> release clears BLE bonds & re-pairs
  PowerArmed = 3,  // Held >= 5s -> release enters System OFF (power management)
};
