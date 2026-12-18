#include "system/device_state_machine.hpp"

namespace petwatcher {

bool DeviceStateMachine::transitionTo(DeviceState next) noexcept {
  if (!isValidTransition(state_, next)) {
    return false;
  }
  state_ = next;
  return true;
}

bool DeviceStateMachine::isValidTransition(DeviceState from, DeviceState to) noexcept {
  if (to == DeviceState::ShuttingDown) {
    return from != DeviceState::ShuttingDown;
  }

  switch (from) {
  case DeviceState::Booting:
    return to == DeviceState::Initializing || to == DeviceState::Error;
  case DeviceState::Initializing:
    return to == DeviceState::Connecting || to == DeviceState::Degraded || to == DeviceState::Error;
  case DeviceState::Connecting:
    return to == DeviceState::Online || to == DeviceState::Degraded || to == DeviceState::Error;
  case DeviceState::Online:
    return to == DeviceState::Degraded || to == DeviceState::Error;
  case DeviceState::Degraded:
    return to == DeviceState::Connecting || to == DeviceState::Online || to == DeviceState::Error;
  case DeviceState::Error:
    return false;
  case DeviceState::ShuttingDown:
    return false;
  }
  return false;
}

} // namespace petwatcher
