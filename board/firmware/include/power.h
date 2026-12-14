#pragma once

// Power management (firmware README 2-6): auto System OFF after idle, and
// manual System OFF via the L+R long-press chord. Wake is handled in hardware
// (D7/D8 SENSE -> global DETECT), which resets the chip; RAM (stored recording)
// is therefore lost on wake, matching the spec.

#include <stdint.h>

// Reset the idle countdown (call once in setup() after the other subsystems).
void powerInit(uint32_t now);

// Record user activity (a button edge or joystick movement) to stay awake.
void powerNoteActivity(uint32_t now);

// Auto-off tick. Returns true exactly once, right before System OFF, when the
// device has been idle for IDLE_OFF_MS. Suppressed while recording or while an
// audio transfer is in progress so neither is interrupted.
bool powerAutoOffTick(uint32_t now);

// Enter System OFF. Does not return (the chip resets on wake). Discards the
// stored recording, powers down the peripheral rails, arms D7/D8 wake, then
// sleeps.
void powerSystemOff(uint32_t now);