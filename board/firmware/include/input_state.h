#pragma once

// Input State GATT payload (firmware README 2-8). Pure logic, unit-tested on the host.

#include <stddef.h>
#include <stdint.h>

constexpr size_t kInputStateLen = 13;

struct InputSnapshot {
  uint16_t seq;
  bool     leftPressed;
  bool     rightPressed;
  bool     chordActive;
  bool     pairArmed;
  bool     scrollMode;
  bool     joyActive;   // outside the deadzone
  uint16_t rawX;        // 12-bit ADC average
  uint16_t rawY;
  int16_t  normX;       // filtered value x 1000 (before deadzone)
  int16_t  normY;
  uint16_t tsMs;        // low 16 bits of millis()
};

// bit0 left, bit1 right, bit2 chord active, bit3 pair armed, bit4 scroll mode, bit5 joystick active
uint8_t inputFlags(const InputSnapshot& s);

// Little-endian layout: seq(0) flags(2) rawX(3) rawY(5) normX(7) normY(9) ts(11).
// Returns the number of bytes written, or 0 when the buffer is too small.
size_t encodeInputState(const InputSnapshot& s, uint8_t* out, size_t outLen);

// Clamps a value in [-1, 1] to [-1000, 1000] with rounding.
int16_t toNorm1000(float value);
