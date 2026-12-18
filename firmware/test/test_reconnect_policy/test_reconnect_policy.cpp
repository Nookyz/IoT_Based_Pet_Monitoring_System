#include <cstddef>
#include <unity.h>

#include "streaming/reconnect_policy.hpp"

using petwatcher::streaming::ReconnectPolicy;

void setUp() {}
void tearDown() {}

void test_delay_doubles_up_to_cap() {
  ReconnectPolicy policy(1000, 30000);
  const std::uint32_t expected[] = {1000, 2000, 4000, 8000, 16000, 30000, 30000};
  for (std::size_t i = 0; i < sizeof(expected) / sizeof(expected[0]); ++i) {
    TEST_ASSERT_EQUAL_UINT32(expected[i], policy.nextDelayMs());
  }
}

void test_reset_restarts_sequence() {
  ReconnectPolicy policy(1000, 30000);
  policy.nextDelayMs();
  policy.nextDelayMs();
  policy.reset();
  TEST_ASSERT_EQUAL_UINT32(1000, policy.nextDelayMs());
}

void test_initial_above_max_is_clamped() {
  ReconnectPolicy policy(5000, 2000);
  TEST_ASSERT_EQUAL_UINT32(5000, policy.nextDelayMs());
  TEST_ASSERT_EQUAL_UINT32(5000, policy.nextDelayMs());
}

void test_huge_cap_does_not_overflow() {
  ReconnectPolicy policy(1, 0xFFFFFFFFu);
  std::uint32_t previous = 0;
  for (int i = 0; i < 40; ++i) {
    const std::uint32_t delay = policy.nextDelayMs();
    TEST_ASSERT_TRUE(delay >= previous);
    previous = delay;
  }
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_delay_doubles_up_to_cap);
  RUN_TEST(test_reset_restarts_sequence);
  RUN_TEST(test_initial_above_max_is_clamped);
  RUN_TEST(test_huge_cap_does_not_overflow);
  return UNITY_END();
}
