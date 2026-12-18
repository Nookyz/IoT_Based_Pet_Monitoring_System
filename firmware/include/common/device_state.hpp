#pragma once

namespace petwatcher {

enum class DeviceState { Booting, Initializing, Connecting, Online, Degraded, Error, ShuttingDown };

const char* toString(DeviceState state) noexcept;

} // namespace petwatcher
