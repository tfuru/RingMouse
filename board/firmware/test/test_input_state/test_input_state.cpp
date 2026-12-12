#include <unity.h>

#include "input_state.h"

namespace {

InputSnapshot sampleSnapshot() {
  InputSnapshot s{};
  s.seq          = 0x1234;
  s.leftPressed  = true;
  s.rightPressed = false;
  s.chordActive  = true;
  s.pairArmed    = false;
  s.scrollMode   = true;
  s.joyActive    = true;
  s.rawX         = 0x0ABC;
  s.rawY         = 0x0123;
  s.normX        = -500;
  s.normY        = 1000;
  s.tsMs         = 0xBEEF;
  return s;
}

}  // namespace

void test_encode_layout_is_little_endian_13_bytes() {
  uint8_t buf[kInputStateLen] = {0};
  TEST_ASSERT_EQUAL_UINT32(13, encodeInputState(sampleSnapshot(), buf, sizeof(buf)));

  TEST_ASSERT_EQUAL_HEX8(0x34, buf[0]);  // seq low
  TEST_ASSERT_EQUAL_HEX8(0x12, buf[1]);  // seq high
  TEST_ASSERT_EQUAL_HEX8(0x35, buf[2]);  // flags: left | chord | scroll | joy
  TEST_ASSERT_EQUAL_HEX8(0xBC, buf[3]);  // rawX low
  TEST_ASSERT_EQUAL_HEX8(0x0A, buf[4]);
  TEST_ASSERT_EQUAL_HEX8(0x23, buf[5]);  // rawY low
  TEST_ASSERT_EQUAL_HEX8(0x01, buf[6]);
  TEST_ASSERT_EQUAL_HEX8(0x0C, buf[7]);  // normX = -500 (0xFE0C)
  TEST_ASSERT_EQUAL_HEX8(0xFE, buf[8]);
  TEST_ASSERT_EQUAL_HEX8(0xE8, buf[9]);  // normY = 1000 (0x03E8)
  TEST_ASSERT_EQUAL_HEX8(0x03, buf[10]);
  TEST_ASSERT_EQUAL_HEX8(0xEF, buf[11]); // ts low
  TEST_ASSERT_EQUAL_HEX8(0xBE, buf[12]);
}

void test_flags_have_one_bit_per_field() {
  InputSnapshot s{};
  TEST_ASSERT_EQUAL_HEX8(0x00, inputFlags(s));
  s.leftPressed = true;   TEST_ASSERT_EQUAL_HEX8(0x01, inputFlags(s));
  s = InputSnapshot{};
  s.rightPressed = true;  TEST_ASSERT_EQUAL_HEX8(0x02, inputFlags(s));
  s = InputSnapshot{};
  s.chordActive = true;   TEST_ASSERT_EQUAL_HEX8(0x04, inputFlags(s));
  s = InputSnapshot{};
  s.pairArmed = true;     TEST_ASSERT_EQUAL_HEX8(0x08, inputFlags(s));
  s = InputSnapshot{};
  s.scrollMode = true;    TEST_ASSERT_EQUAL_HEX8(0x10, inputFlags(s));
  s = InputSnapshot{};
  s.joyActive = true;     TEST_ASSERT_EQUAL_HEX8(0x20, inputFlags(s));
}

void test_encode_rejects_short_buffer() {
  uint8_t buf[kInputStateLen - 1] = {0};
  TEST_ASSERT_EQUAL_UINT32(0, encodeInputState(sampleSnapshot(), buf, sizeof(buf)));
  TEST_ASSERT_EQUAL_UINT32(0, encodeInputState(sampleSnapshot(), nullptr, 13));
}

void test_seq_wraps_as_u16() {
  InputSnapshot s = sampleSnapshot();
  s.seq = 0xFFFF;
  uint8_t buf[kInputStateLen] = {0};
  encodeInputState(s, buf, sizeof(buf));
  TEST_ASSERT_EQUAL_HEX8(0xFF, buf[0]);
  TEST_ASSERT_EQUAL_HEX8(0xFF, buf[1]);
}

void test_norm_is_clamped_and_rounded() {
  TEST_ASSERT_EQUAL_INT16(0, toNorm1000(0.0f));
  TEST_ASSERT_EQUAL_INT16(500, toNorm1000(0.5f));
  TEST_ASSERT_EQUAL_INT16(-250, toNorm1000(-0.25f));
  TEST_ASSERT_EQUAL_INT16(1000, toNorm1000(1.0f));
  TEST_ASSERT_EQUAL_INT16(1000, toNorm1000(2.0f));
  TEST_ASSERT_EQUAL_INT16(-1000, toNorm1000(-3.0f));
  TEST_ASSERT_EQUAL_INT16(0, toNorm1000(0.0004f));
  TEST_ASSERT_EQUAL_INT16(1, toNorm1000(0.0006f));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_encode_layout_is_little_endian_13_bytes);
  RUN_TEST(test_flags_have_one_bit_per_field);
  RUN_TEST(test_encode_rejects_short_buffer);
  RUN_TEST(test_seq_wraps_as_u16);
  RUN_TEST(test_norm_is_clamped_and_rounded);
  return UNITY_END();
}
