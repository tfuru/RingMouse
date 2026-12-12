#pragma once

#include <stdint.h>

#include "input_state.h"

// GATT service "RingMouse Input" (firmware README 2-8).
// Read returns the latest 13-byte state; Notify is sent at INPUT_STATE_HZ while subscribed.
void     inputServiceInit();
void     inputServiceTick(uint32_t now, InputSnapshot& snap);
uint32_t inputTxCount();
uint32_t inputTxFailCount();
