#include <unity.h>

#include "input_logic.h"

namespace {

constexpr uint32_t kDebounceMs  = 15;
constexpr uint32_t kLongPressMs = 2500;  // pair-reset threshold
constexpr uint32_t kPowerOffMs  = 5000;  // system-off threshold

DebouncedInput makeInput() {
  return DebouncedInput{7, true, false, false, 0, 0, false, false};
}

void assertEvent(ChordEvent actual, ChordEvent expected) {
  TEST_ASSERT_EQUAL_INT(static_cast<int>(expected), static_cast<int>(actual));
}

}  // namespace

void test_debounce_accepts_press_after_stable_window() {
  DebouncedInput in = makeInput();
  debounceUpdate(in, true, 100, kDebounceMs);
  TEST_ASSERT_FALSE(in.stableState);
  debounceUpdate(in, true, 114, kDebounceMs);
  TEST_ASSERT_FALSE(in.stableState);
  debounceUpdate(in, true, 115, kDebounceMs);
  TEST_ASSERT_TRUE(in.stableState);
  TEST_ASSERT_TRUE(in.justPressed);
  TEST_ASSERT_EQUAL_UINT32(115, in.pressedSinceMs);
  debounceUpdate(in, true, 120, kDebounceMs);
  TEST_ASSERT_FALSE(in.justPressed);
}

void test_debounce_ignores_bounce_shorter_than_window() {
  DebouncedInput in = makeInput();
  debounceUpdate(in, true, 100, kDebounceMs);
  debounceUpdate(in, false, 105, kDebounceMs);
  debounceUpdate(in, false, 130, kDebounceMs);
  TEST_ASSERT_FALSE(in.stableState);
  TEST_ASSERT_FALSE(in.justPressed);
}

void test_debounce_reports_release_once() {
  DebouncedInput in = makeInput();
  debounceUpdate(in, true, 0, kDebounceMs);
  debounceUpdate(in, true, 15, kDebounceMs);
  TEST_ASSERT_TRUE(in.stableState);
  debounceUpdate(in, false, 100, kDebounceMs);
  debounceUpdate(in, false, 115, kDebounceMs);
  TEST_ASSERT_FALSE(in.stableState);
  TEST_ASSERT_TRUE(in.justReleased);
  debounceUpdate(in, false, 120, kDebounceMs);
  TEST_ASSERT_FALSE(in.justReleased);
}

void test_chord_not_started_when_only_one_pressed() {
  ChordState s{false, ChordStage::None, 0};
  ChordResult r = chordUpdate(s, false, true, 100, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_FALSE(r.consumed);
  assertEvent(r.event, ChordEvent::None);
  TEST_ASSERT_FALSE(s.active);
}

void test_chord_short_press_toggles_mode_on_release() {
  ChordState s{false, ChordStage::None, 0};
  ChordResult r = chordUpdate(s, true, false, 1000, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_TRUE(r.consumed);
  assertEvent(r.event, ChordEvent::Started);

  r = chordUpdate(s, true, false, 1500, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_TRUE(r.consumed);
  assertEvent(r.event, ChordEvent::None);

  r = chordUpdate(s, false, true, 1800, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_TRUE(r.consumed);
  assertEvent(r.event, ChordEvent::ToggleMode);
  TEST_ASSERT_FALSE(s.active);
}

void test_chord_long_press_arms_pair_at_threshold() {
  ChordState s{false, ChordStage::None, 0};
  chordUpdate(s, true, false, 0, kLongPressMs, kPowerOffMs);
  chordUpdate(s, true, false, 2499, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_FALSE(isPairArmed(s));
  chordUpdate(s, true, false, 2500, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_TRUE(isPairArmed(s));

  ChordResult r = chordUpdate(s, false, true, 3000, kLongPressMs, kPowerOffMs);
  assertEvent(r.event, ChordEvent::PairReset);
  TEST_ASSERT_FALSE(s.active);
  TEST_ASSERT_FALSE(isPairArmed(s));
}

void test_chord_power_arm_at_threshold_fires_power_off() {
  ChordState s{false, ChordStage::None, 0};
  chordUpdate(s, true, false, 0, kLongPressMs, kPowerOffMs);
  chordUpdate(s, true, false, 4999, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_FALSE(isPowerArmed(s));
  TEST_ASSERT_TRUE(isPairArmed(s));  // 2.5s..5s window is still pair-armed
  chordUpdate(s, true, false, 5000, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_TRUE(isPowerArmed(s));

  ChordResult r = chordUpdate(s, false, true, 6000, kLongPressMs, kPowerOffMs);
  assertEvent(r.event, ChordEvent::PowerOff);
  TEST_ASSERT_FALSE(s.active);
  TEST_ASSERT_FALSE(isPowerArmed(s));
}

void test_chord_release_between_thresholds_is_pair_reset() {
  ChordState s{false, ChordStage::None, 0};
  chordUpdate(s, true, false, 0, kLongPressMs, kPowerOffMs);
  chordUpdate(s, true, false, 3000, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_TRUE(isPairArmed(s));
  TEST_ASSERT_FALSE(isPowerArmed(s));

  ChordResult r = chordUpdate(s, false, true, 3100, kLongPressMs, kPowerOffMs);
  assertEvent(r.event, ChordEvent::PairReset);
}

void test_chord_power_stage_does_not_regress_on_partial_release() {
  // One button lifts briefly after PowerArmed, then both let go: still PowerOff.
  ChordState s{false, ChordStage::None, 0};
  chordUpdate(s, true, false, 0, kLongPressMs, kPowerOffMs);
  chordUpdate(s, true, false, 5000, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_TRUE(isPowerArmed(s));

  chordUpdate(s, false, false, 5100, kLongPressMs, kPowerOffMs);  // partial
  TEST_ASSERT_TRUE(isPowerArmed(s));

  ChordResult r = chordUpdate(s, false, true, 5200, kLongPressMs, kPowerOffMs);
  assertEvent(r.event, ChordEvent::PowerOff);
}

void test_chord_partial_release_is_consumed_without_event() {
  ChordState s{false, ChordStage::None, 0};
  chordUpdate(s, true, false, 0, kLongPressMs, kPowerOffMs);
  ChordResult r = chordUpdate(s, false, false, 100, kLongPressMs, kPowerOffMs);
  TEST_ASSERT_TRUE(r.consumed);
  assertEvent(r.event, ChordEvent::None);
  TEST_ASSERT_TRUE(s.active);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_debounce_accepts_press_after_stable_window);
  RUN_TEST(test_debounce_ignores_bounce_shorter_than_window);
  RUN_TEST(test_debounce_reports_release_once);
  RUN_TEST(test_chord_not_started_when_only_one_pressed);
  RUN_TEST(test_chord_short_press_toggles_mode_on_release);
  RUN_TEST(test_chord_long_press_arms_pair_at_threshold);
  RUN_TEST(test_chord_power_arm_at_threshold_fires_power_off);
  RUN_TEST(test_chord_release_between_thresholds_is_pair_reset);
  RUN_TEST(test_chord_power_stage_does_not_regress_on_partial_release);
  RUN_TEST(test_chord_partial_release_is_consumed_without_event);
  return UNITY_END();
}
