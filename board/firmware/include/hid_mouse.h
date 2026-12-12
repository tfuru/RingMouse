#pragma once

#include <stdint.h>

#include "app_state.h"

InputMode currentInputMode();
void      switchInputMode();
void      clearPendingTap();
void      resetHidInputState();
void      captureFastTaps(uint32_t now);
void      processMouseHid(uint32_t now, float joyX, float joyY, bool joyActive, bool chordBusy);
