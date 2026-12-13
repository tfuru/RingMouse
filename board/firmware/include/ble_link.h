#pragma once

#include <stdint.h>

void bleInit();
void startAdvertising();
void clearBondsAndRepair();
bool bleConnected();
void bleSendMouseReport(uint8_t buttons, int8_t dx, int8_t dy, int8_t wheel, int8_t pan);
void bleSetBatteryPercent(uint8_t percent);  // BLE BAS (0x180F/0x2A19) write + notify
