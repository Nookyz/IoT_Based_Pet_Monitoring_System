#pragma once

namespace petwatcher {

enum class DeviceState {
    Booting,
    Initializing,
    Connecting,
    Online,
    Degraded,
    Error,
    ShuttingDown
};

const char* to_string(DeviceState state) noexcept;

}  // namespace petwatcher
