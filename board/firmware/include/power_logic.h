#pragma once

// Pure idle-time tracking for auto power-off (firmware README 2-6).
// No Arduino dependency so it can be unit-tested on the host.
// See test/test_power_logic/ and `make test`.

#include <stdint.h>

// Last time the device was "operated" (a button edge or joystick movement).
struct IdleTracker {
  uint32_t lastActivityMs;
};

// Mark activity at `now` (resets the idle countdown).
void idleReset(IdleTracker& t, uint32_t now);

// True once `now` is at least `idleMs` past the last activity. Unsigned
// subtraction makes this millis()-wrap safe for intervals < 2^32 ms.
bool idleExpired(const IdleTracker& t, uint32_t now, uint32_t idleMs);