#pragma once

#include <cstdint>

namespace petwatcher {
namespace streaming {

// Exponential backoff: initial, 2x, 4x ... capped at the maximum delay.
class ReconnectPolicy {
public:
  ReconnectPolicy(std::uint32_t initialDelayMs, std::uint32_t maxDelayMs);

  // Returns the delay before the next attempt and doubles the following one.
  std::uint32_t nextDelayMs();
  // Call after a successful connection.
  void reset();

private:
  std::uint32_t initialDelayMs_;
  std::uint32_t maxDelayMs_;
  std::uint32_t currentDelayMs_;
};

} // namespace streaming
} // namespace petwatcher
