#include <unity.h>

#include "common/device_state.hpp"
#include "system/device_state_machine.hpp"

using petwatcher::DeviceState;
using petwatcher::DeviceStateMachine;

void setUp() {}
void tearDown() {}

void test_initial_state_is_booting() {
    DeviceStateMachine machine;
    TEST_ASSERT_EQUAL_INT(static_cast<int>(DeviceState::Booting),
                          static_cast<int>(machine.state()));
}

void test_valid_boot_sequence() {
    DeviceStateMachine machine;
    TEST_ASSERT_TRUE(machine.transition_to(DeviceState::Initializing));
    TEST_ASSERT_TRUE(machine.transition_to(DeviceState::Connecting));
    TEST_ASSERT_TRUE(machine.transition_to(DeviceState::Online));
    TEST_ASSERT_EQUAL_INT(static_cast<int>(DeviceState::Online),
                          static_cast<int>(machine.state()));
}

void test_invalid_transition_is_rejected_without_state_change() {
    DeviceStateMachine machine;
    TEST_ASSERT_FALSE(machine.transition_to(DeviceState::Online));
    TEST_ASSERT_EQUAL_INT(static_cast<int>(DeviceState::Booting),
                          static_cast<int>(machine.state()));
}

int main(int, char**) {
    UNITY_BEGIN();
    RUN_TEST(test_initial_state_is_booting);
    RUN_TEST(test_valid_boot_sequence);
    RUN_TEST(test_invalid_transition_is_rejected_without_state_change);
    return UNITY_END();
}
