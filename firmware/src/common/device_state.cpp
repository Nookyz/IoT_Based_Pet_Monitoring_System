#include "common/device_state.hpp"

namespace petwatcher
{

    const char *to_string(DeviceState state) noexcept
    {
        switch (state)
        {
        case DeviceState::Booting:
            return "booting";
        case DeviceState::Initializing:
            return "initializing";
        case DeviceState::Connecting:
            return "connecting";
        case DeviceState::Online:
            return "online";
        case DeviceState::Degraded:
            return "degraded";
        case DeviceState::Error:
            return "error";
        case DeviceState::ShuttingDown:
            return "shutting_down";
        }
        return "unknown";
    }

} // namespace petwatcher
