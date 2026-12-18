#pragma once

#include "common/device_state.hpp"

namespace petwatcher {

class DeviceStateMachine {
public:
  DeviceStateMachine() noexcept = default;

  DeviceState state() const noexcept { return state_; }
  // Returns false and keeps the current state if the transition is not allowed.
  bool transitionTo(DeviceState next) noexcept;

private:
  static bool isValidTransition(DeviceState from, DeviceState to) noexcept;
  DeviceState state_{DeviceState::Booting};
};

} // namespace petwatcher
