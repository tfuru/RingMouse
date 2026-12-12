#pragma once

#include <stdint.h>

// Latest joystick reading, filled by readAnalogJoystick().
struct JoystickSample {
  uint16_t rawX;    // 12-bit ADC average
  uint16_t rawY;
  float    filtX;   // after rotation and EMA, before deadzone (about -1..1)
  float    filtY;
  bool     active;  // outside the deadzone
};

void initJoystickAndCalibrate();
bool readAnalogJoystick(float& outX, float& outY);
const JoystickSample& joystickSample();
