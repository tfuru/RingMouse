#pragma once

#include <stdint.h>

#include "app_state.h"

void initStatusLed();
void triggerLedPulse(uint8_t ledPin, uint32_t durationMs, uint32_t now);
void updateStatusLed(uint32_t now, bool pairArmed, bool powerArmed, InputMode mode, bool connected);
