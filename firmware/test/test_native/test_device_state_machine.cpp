#include <cstddef>
#include <string.h>
#include <unity.h>

#include "common/device_state.hpp"
#include "system/device_state_machine.hpp"

using petwatcher::DeviceState;
using petwatcher::DeviceStateMachine;

namespace {

int asInt(DeviceState state) { return static_cast<int>(state); }

// Moves a fresh machine to the given state along a valid path.
void moveTo(DeviceStateMachine& machine, DeviceState target) {
  switch (target) {
  case DeviceState::Booting:
    break;
  case DeviceState::Initializing:
    machine.transitionTo(DeviceState::Initializing);
    break;
  case DeviceState::Connecting:
    moveTo(machine, DeviceState::Initializing);
    machine.transitionTo(DeviceState::Connecting);
    break;
  case DeviceState::Online:
    moveTo(machine, DeviceState::Connecting);
    machine.transitionTo(DeviceState::Online);
    break;
  case DeviceState::Degraded:
    moveTo(machine, DeviceState::Online);
    machine.transitionTo(DeviceState::Degraded);
    break;
  case DeviceState::Error:
    machine.transitionTo(DeviceState::Error);
    break;
  case DeviceState::ShuttingDown:
    machine.transitionTo(DeviceState::ShuttingDown);
    break;
  }
}

} // namespace

void setUp() {}
void tearDown() {}

void test_initial_state_is_booting() {
  DeviceStateMachine machine;
  TEST_ASSERT_EQUAL_INT(asInt(DeviceState::Booting), asInt(machine.state()));
}

void test_valid_boot_sequence() {
  DeviceStateMachine machine;
  TEST_ASSERT_TRUE(machine.transitionTo(DeviceState::Initializing));
  TEST_ASSERT_TRUE(machine.transitionTo(DeviceState::Connecting));
  TEST_ASSERT_TRUE(machine.transitionTo(DeviceState::Online));
  TEST_ASSERT_EQUAL_INT(asInt(DeviceState::Online), asInt(machine.state()));
}

void test_invalid_transition_is_rejected_without_state_change() {
  DeviceStateMachine machine;
  TEST_ASSERT_FALSE(machine.transitionTo(DeviceState::Online));
  TEST_ASSERT_EQUAL_INT(asInt(DeviceState::Booting), asInt(machine.state()));
}

void test_degraded_device_can_reconnect() {
  DeviceStateMachine machine;
  moveTo(machine, DeviceState::Degraded);
  TEST_ASSERT_TRUE(machine.transitionTo(DeviceState::Connecting));
  TEST_ASSERT_TRUE(machine.transitionTo(DeviceState::Online));
}

void test_error_is_terminal_except_for_shutdown() {
  DeviceStateMachine machine;
  moveTo(machine, DeviceState::Error);
  TEST_ASSERT_FALSE(machine.transitionTo(DeviceState::Initializing));
  TEST_ASSERT_FALSE(machine.transitionTo(DeviceState::Online));
  TEST_ASSERT_TRUE(machine.transitionTo(DeviceState::ShuttingDown));
}

void test_shutdown_is_allowed_from_every_other_state() {
  const DeviceState states[] = {DeviceState::Booting,    DeviceState::Initializing,
                                DeviceState::Connecting, DeviceState::Online,
                                DeviceState::Degraded,   DeviceState::Error};
  for (std::size_t i = 0; i < sizeof(states) / sizeof(states[0]); ++i) {
    DeviceStateMachine machine;
    moveTo(machine, states[i]);
    TEST_ASSERT_EQUAL_INT(asInt(states[i]), asInt(machine.state()));
    TEST_ASSERT_TRUE(machine.transitionTo(DeviceState::ShuttingDown));
    TEST_ASSERT_FALSE(machine.transitionTo(DeviceState::ShuttingDown));
  }
}

void test_to_string_names() {
  TEST_ASSERT_EQUAL_STRING("booting", petwatcher::toString(DeviceState::Booting));
  TEST_ASSERT_EQUAL_STRING("shutting_down", petwatcher::toString(DeviceState::ShuttingDown));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_initial_state_is_booting);
  RUN_TEST(test_valid_boot_sequence);
  RUN_TEST(test_invalid_transition_is_rejected_without_state_change);
  RUN_TEST(test_degraded_device_can_reconnect);
  RUN_TEST(test_error_is_terminal_except_for_shutdown);
  RUN_TEST(test_shutdown_is_allowed_from_every_other_state);
  RUN_TEST(test_to_string_names);
  return UNITY_END();
}
