#pragma once

#include <cstdint>

namespace petwatcher::config {

inline constexpr char kDeviceName[] = "petwatcher-esp32";
inline constexpr char kFirmwareVersion[] = "0.1.0";
inline constexpr std::uint32_t kDefaultTaskStackSize = 4096;
inline constexpr std::uint32_t kDefaultTaskPriority = 5;

}  // namespace petwatcher::config
