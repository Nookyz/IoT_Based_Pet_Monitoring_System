#pragma once

#include <cstdint>

namespace petwatcher {
namespace config {

constexpr char kDeviceName[] = "petwatcher-esp32";
constexpr char kFirmwareVersion[] = "0.1.0";
constexpr std::uint32_t kDefaultTaskStackSize = 4096;
constexpr std::uint32_t kDefaultTaskPriority = 5;

// Frame transport, see docs/architecture/device-protocol.md.
constexpr std::uint32_t kReconnectInitialDelayMs = 1000;
constexpr std::uint32_t kReconnectMaxDelayMs = 30000;
constexpr std::uint32_t kConnectTimeoutMs = 5000;
constexpr std::uint32_t kCaptureTimeoutMs = 1000;
constexpr std::uint32_t kSendTimeoutMs = 2000;
constexpr std::uint32_t kMaxFrameBytes = 1024 * 1024;

} // namespace config
} // namespace petwatcher
