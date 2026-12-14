#include "power_logic.h"

void idleReset(IdleTracker& t, uint32_t now) {
  t.lastActivityMs = now;
}

bool idleExpired(const IdleTracker& t, uint32_t now, uint32_t idleMs) {
  return (now - t.lastActivityMs) >= idleMs;
}