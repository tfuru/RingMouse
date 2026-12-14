#pragma once

#include <stdint.h>

// GATT service "RingMouse Audio" (firmware README 2-5).
// Status (read/notify) / Control (write) / Data (notify) with 128-bit UUIDs;
// no encryption or bonding required to read/write. App-driven pull retrieval:
//   1) read Status -> 2) write Control GET -> 3) receive Data notifies
//   4) verify CRC32 from Status -> 5) optional DELETE.
// RESEND re-streams the WAV from a given seq.
void     audioServiceInit();
void     audioServiceTick(uint32_t now);
bool     audioServiceBusy();  // Transfer in progress (drives green-blink LED)
uint32_t audioTxCount();
uint32_t audioTxFailCount();