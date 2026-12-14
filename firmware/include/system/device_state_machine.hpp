#pragma once

#include "common/device_state.hpp"

namespace petwatcher {

class DeviceStateMachine {
public:
    DeviceStateMachine() noexcept = default;

    DeviceState state() const noexcept { return state_; }
    bool transition_to(DeviceState next) noexcept;

private:
    static bool is_valid_transition(DeviceState from, DeviceState to) noexcept;
    DeviceState state_{DeviceState::Booting};
};

}  // namespace petwatcher
