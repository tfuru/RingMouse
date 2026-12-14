#include <unity.h>

#include "power_logic.h"

namespace {
constexpr uint32_t kIdleMs = 120000;
}

void test_idle_reset_stops_countdown() {
  IdleTracker t{0};
  idleReset(t, 1000);
  TEST_ASSERT_FALSE(idleExpired(t, 1000 + kIdleMs - 1, kIdleMs));
  TEST_ASSERT_TRUE(idleExpired(t, 1000 + kIdleMs, kIdleMs));

  idleReset(t, 1000 + kIdleMs - 1);  // activity just before expiry
  TEST_ASSERT_FALSE(idleExpired(t, 1000 + kIdleMs - 1, kIdleMs));
  TEST_ASSERT_FALSE(idleExpired(t, 1000 + 2 * kIdleMs - 2, kIdleMs));
  TEST_ASSERT_TRUE(idleExpired(t, 1000 + 2 * kIdleMs - 1, kIdleMs));
}

void test_idle_expiry_is_inclusive_at_threshold() {
  IdleTracker t{500};
  TEST_ASSERT_FALSE(idleExpired(t, 500 + kIdleMs - 1, kIdleMs));
  TEST_ASSERT_TRUE(idleExpired(t, 500 + kIdleMs, kIdleMs));
}

void test_idle_expiry_is_millis_wrap_safe() {
  // lastActivity near the top of the 32-bit ms range; `now` wraps past 2^32.
  IdleTracker t{0xFFFFFFFFu - 100000u};
  uint32_t wrapped = 0xFFFFFFFFu - 100000u + 119999u;  // still < idleMs
  TEST_ASSERT_FALSE(idleExpired(t, wrapped, kIdleMs));
  wrapped += 1;  // exactly idleMs after last activity, across the wrap
  TEST_ASSERT_TRUE(idleExpired(t, wrapped, kIdleMs));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_idle_reset_stops_countdown);
  RUN_TEST(test_idle_expiry_is_inclusive_at_threshold);
  RUN_TEST(test_idle_expiry_is_millis_wrap_safe);
  return UNITY_END();
}
