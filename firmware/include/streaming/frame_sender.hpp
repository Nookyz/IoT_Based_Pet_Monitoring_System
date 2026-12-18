#pragma once

#include <cstdint>

#include "camera/camera.hpp"

namespace petwatcher {
namespace streaming {

enum class SendStatus : std::uint8_t {
  Ok = 0,
  Timeout,
  Error,
};

// Transport for JPEG frames. The real WebSocket client implements this.
class IFrameSender {
public:
  virtual ~IFrameSender() = default;
  virtual SendStatus connect(std::uint32_t timeoutMs) = 0;
  // Sends one complete JPEG frame as one message.
  virtual SendStatus send(const camera::Frame& frame, std::uint32_t timeoutMs) = 0;
  virtual void disconnect() = 0;
};

} // namespace streaming
} // namespace petwatcher
