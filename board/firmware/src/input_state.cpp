#include "input_state.h"

namespace {

void put16(uint8_t* p, uint16_t v) {
  p[0] = static_cast<uint8_t>(v & 0xFF);
  p[1] = static_cast<uint8_t>(v >> 8);
}

}  // namespace

uint8_t inputFlags(const InputSnapshot& s) {
  uint8_t flags = 0;
  if (s.leftPressed)  flags |= 0x01;
  if (s.rightPressed) flags |= 0x02;
  if (s.chordActive)  flags |= 0x04;
  if (s.pairArmed)    flags |= 0x08;
  if (s.scrollMode)   flags |= 0x10;
  if (s.joyActive)    flags |= 0x20;
  return flags;
}

size_t encodeInputState(const InputSnapshot& s, uint8_t* out, size_t outLen) {
  if (out == nullptr || outLen < kInputStateLen) {
    return 0;
  }
  put16(out + 0, s.seq);
  out[2] = inputFlags(s);
  put16(out + 3, s.rawX);
  put16(out + 5, s.rawY);
  put16(out + 7, static_cast<uint16_t>(s.normX));
  put16(out + 9, static_cast<uint16_t>(s.normY));
  put16(out + 11, s.tsMs);
  return kInputStateLen;
}

int16_t toNorm1000(float value) {
  if (value != value) {  // NaN guard
    return 0;
  }
  float scaled = value * 1000.0f;
  if (scaled > 1000.0f) scaled = 1000.0f;
  if (scaled < -1000.0f) scaled = -1000.0f;
  return static_cast<int16_t>(scaled >= 0.0f ? scaled + 0.5f : scaled - 0.5f);
}
