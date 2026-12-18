#include "streaming/reconnect_policy.hpp"

namespace petwatcher {
namespace streaming {

ReconnectPolicy::ReconnectPolicy(std::uint32_t initialDelayMs, std::uint32_t maxDelayMs)
    : initialDelayMs_(initialDelayMs == 0 ? 1 : initialDelayMs), maxDelayMs_(maxDelayMs),
      currentDelayMs_(0) {
  if (maxDelayMs_ < initialDelayMs_) {
    maxDelayMs_ = initialDelayMs_;
  }
  currentDelayMs_ = initialDelayMs_;
}

std::uint32_t ReconnectPolicy::nextDelayMs() {
  const std::uint32_t delay = currentDelayMs_;
  // Compare against half the cap so that doubling can never overflow.
  currentDelayMs_ = (currentDelayMs_ > maxDelayMs_ / 2) ? maxDelayMs_ : currentDelayMs_ * 2;
  return delay;
}

void ReconnectPolicy::reset() { currentDelayMs_ = initialDelayMs_; }

} // namespace streaming
} // namespace petwatcher
