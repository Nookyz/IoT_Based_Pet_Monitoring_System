#include "system/device_state_machine.hpp"

namespace petwatcher
{

    bool DeviceStateMachine::transition_to(DeviceState next) noexcept
    {
        if (!is_valid_transition(state_, next))
        {
            return false;
        }
        state_ = next;
        return true;
    }

    bool DeviceStateMachine::is_valid_transition(DeviceState from, DeviceState to) noexcept
    {
        if (to == DeviceState::ShuttingDown)
        {
            return from != DeviceState::ShuttingDown;
        }

        switch (from)
        {
        case DeviceState::Booting:
            return to == DeviceState::Initializing || to == DeviceState::Error;
        case DeviceState::Initializing:
            return to == DeviceState::Connecting || to == DeviceState::Degraded ||
                   to == DeviceState::Error;
        case DeviceState::Connecting:
            return to == DeviceState::Online || to == DeviceState::Degraded ||
                   to == DeviceState::Error;
        case DeviceState::Online:
            return to == DeviceState::Degraded || to == DeviceState::Error;
        case DeviceState::Degraded:
            return to == DeviceState::Connecting || to == DeviceState::Online ||
                   to == DeviceState::Error;
        case DeviceState::Error:
            return false;
        case DeviceState::ShuttingDown:
            return false;
        }
        return false;
    }

} // namespace petwatcher
