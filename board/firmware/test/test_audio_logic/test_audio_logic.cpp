#include <unity.h>

#include <math.h>
#include <string.h>

#include "audio_logic.h"

using namespace audio;

void test_crc32_known_vector() {
  TEST_ASSERT_EQUAL_HEX32(0xCBF43926,
                          crc32(reinterpret_cast<const uint8_t*>("123456789"), 9));
}

void test_crc32_streaming_matches_one_shot() {
  uint8_t data[64];
  for (int i = 0; i < 64; ++i) data[i] = uint8_t(i * 7);
  uint32_t oneShot = crc32(data, 64);
  uint32_t streamed = crc32Finish(crc32Update(crc32Update(kCrc32Init, data, 30),
                                              data + 30, 34));
  TEST_ASSERT_EQUAL_HEX32(oneShot, streamed);
}

void test_adpcm_nibble_range() {
  // Encoder emits 4-bit nibbles for a wide amplitude sweep.
  AdpcmCodec enc;
  adpcmReset(enc);
  for (int i = -4; i <= 4; ++i) {
    uint8_t n = adpcmEncode(enc, int16_t(i * 9000));
    TEST_ASSERT_LESS_OR_EQUAL(15, n);
  }
}

void test_adpcm_sine_round_trip() {
  AdpcmCodec enc;
  AdpcmCodec dec;
  adpcmReset(enc);
  adpcmReset(dec);
  int sumAbs = 0;
  int maxAbs = 0;
  const int n = 512;
  const int warmup = 32;  // ADPCM ramps the step index from 0 at reset; skip
                          // the startup transient (the recording pipeline also
                          // discards the mic lead-in).
  int16_t src[n];
  for (int i = 0; i < n; ++i) {
    src[i] = int16_t(12000.0f * sinf(2.0f * 3.14159265f * i / 32.0f));
  }
  for (int i = 0; i < n; ++i) {
    int16_t got = adpcmDecode(dec, adpcmEncode(enc, src[i]));
    if (i < warmup) continue;
    int diff = abs(int(got) - int(src[i]));
    sumAbs += diff;
    if (diff > maxAbs) maxAbs = diff;
  }
  // 4-bit ADPCM on a loud sine: coarse but bounded error.
  TEST_ASSERT_LESS_THAN(1500, sumAbs / (n - warmup));
  TEST_ASSERT_LESS_THAN(4000, maxAbs);
}

void test_adpcm_quiet_input_has_no_idle_tone() {
  // Regression test for the 8 kHz "ピー" noise: the old all-nonnegative
  // kAdjust pinned the step index at 8, so a constant mic input decoded to
  // an endless +-step oscillation (peak ~5270, rms ~2283 on real recordings).
  // Standard IMA must decay the index and track DC closely.
  AdpcmCodec enc;
  AdpcmCodec dec;
  adpcmReset(enc);
  adpcmReset(dec);
  int peak = 0;
  int sumSq = 0;
  const int n = 4096;
  const int warmup = 512;
  for (int i = 0; i < n; ++i) {
    int16_t got = adpcmDecode(dec, adpcmEncode(enc, int16_t(-26)));
    if (i < warmup) continue;
    int v = abs(int(got) + 26);  // deviation from the DC input
    if (v > peak) peak = v;
    sumSq += v * v;
  }
  TEST_ASSERT_LESS_THAN(64, peak);  // tight around DC, no oscillation tone
  TEST_ASSERT_LESS_THAN(20, (int)(sumSq / (n - warmup)));  // rms deviation
}

void test_wav_header_layout() {
  uint8_t buf[64];
  TEST_ASSERT_EQUAL(0, buildAdpcmWavHeader(80000, 160000, buf, 10));
  TEST_ASSERT_EQUAL(kAdpcmWavHeaderSize,
                    buildAdpcmWavHeader(80000, 160000, buf, sizeof(buf)));
  TEST_ASSERT_EQUAL_UINT8(0x52, buf[0]);  // R
  TEST_ASSERT_EQUAL_UINT8(0x49, buf[1]);  // I
  TEST_ASSERT_EQUAL_UINT8(0x46, buf[2]);  // F
  TEST_ASSERT_EQUAL_UINT8(0x46, buf[3]);  // F
  // fmt tag 0x0011 little-endian at offset 20
  TEST_ASSERT_EQUAL_UINT8(0x11, buf[20]);
  TEST_ASSERT_EQUAL_UINT8(0x00, buf[21]);
  // mono, 16000 Hz
  TEST_ASSERT_EQUAL_UINT8(0x01, buf[22]);
  TEST_ASSERT_EQUAL_UINT8(0x80, buf[24]);
  TEST_ASSERT_EQUAL_UINT8(0x3E, buf[25]);
  // data size 80000 (0x13880 LE) at offset 52
  TEST_ASSERT_EQUAL_UINT8(0x80, buf[52]);
  TEST_ASSERT_EQUAL_UINT8(0x38, buf[53]);
  TEST_ASSERT_EQUAL_UINT8(0x01, buf[54]);
}

void test_rec_machine_transitions() {
  RecMachine m;
  TEST_ASSERT_EQUAL(int(RecPhase::Idle), int(m.phase));
  TEST_ASSERT_TRUE(recStart(m, 1000));
  TEST_ASSERT_FALSE(recTick(m, 5000, 10000));
  TEST_ASSERT_TRUE(recTick(m, 11000, 10000));  // 10 s cap reached
  TEST_ASSERT_EQUAL(int(RecPhase::Ready), int(m.phase));
  TEST_ASSERT_FALSE(recStop(m));               // already stopped
  TEST_ASSERT_TRUE(recStart(m, 20000));        // overwrite allowed
  TEST_ASSERT_TRUE(recStop(m));
  TEST_ASSERT_EQUAL(int(RecPhase::Ready), int(m.phase));
}

void test_triple_press_fires_on_third() {
  TapChain t;
  TEST_ASSERT_FALSE(triplePressFeed(t, 100, 80, 300, 400));   // 1st
  TEST_ASSERT_FALSE(triplePressFeed(t, 250, 80, 300, 400));   // 2nd
  TEST_ASSERT_TRUE(triplePressFeed(t, 400, 80, 300, 400));    // 3rd
  TEST_ASSERT_FALSE(triplePressFeed(t, 500, 80, 300, 400));   // chain reset
}

void test_triple_press_resets_on_long_or_gap() {
  TapChain t;
  triplePressFeed(t, 100, 80, 300, 400);
  triplePressFeed(t, 200, 80, 300, 400);
  TEST_ASSERT_FALSE(triplePressFeed(t, 300, 500, 300, 400));  // long press
  TEST_ASSERT_FALSE(triplePressFeed(t, 400, 80, 300, 400));   // count was 0 -> 1
  TEST_ASSERT_FALSE(triplePressFeed(t, 500, 80, 300, 400));   // 2
  TEST_ASSERT_FALSE(triplePressFeed(t, 1000, 80, 300, 400));  // gap > 400 ms -> 1
  TEST_ASSERT_FALSE(triplePressFeed(t, 1100, 80, 300, 400));  // 2
  TEST_ASSERT_TRUE(triplePressFeed(t, 1200, 80, 300, 400));   // 3 -> fire
}

void test_chunk_from_mtu() {
  TEST_ASSERT_EQUAL(241, audioChunkFromMtu(247));
  TEST_ASSERT_EQUAL(17, audioChunkFromMtu(23));
  TEST_ASSERT_EQUAL(1, audioChunkFromMtu(6));
  TEST_ASSERT_EQUAL(4, audioChunkFromMtu(10));
}

void setUp() {}
void tearDown() {}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_crc32_known_vector);
  RUN_TEST(test_crc32_streaming_matches_one_shot);
  RUN_TEST(test_adpcm_nibble_range);
  RUN_TEST(test_adpcm_sine_round_trip);
  RUN_TEST(test_adpcm_quiet_input_has_no_idle_tone);
  RUN_TEST(test_wav_header_layout);
  RUN_TEST(test_rec_machine_transitions);
  RUN_TEST(test_triple_press_fires_on_third);
  RUN_TEST(test_triple_press_resets_on_long_or_gap);
  RUN_TEST(test_chunk_from_mtu);
  return UNITY_END();
}