#pragma once

#include <cstdint>

#include "camera/camera.hpp"
#include "streaming/frame_sender.hpp"
#include "streaming/reconnect_policy.hpp"

namespace petwatcher {
namespace streaming {

enum class SessionState : std::uint8_t {
  Disconnected = 0,
  Connected,
};

// Pulls frames from the camera and pushes them to the sender. Reconnects with
// backoff after failures. Contains no hardware or OS calls: time is passed in.
class StreamSession {
public:
  StreamSession(camera::ICamera& camera, IFrameSender& sender);

  // Runs one iteration. Its duration is bounded by the configured timeouts.
  // nowMs is a monotonic millisecond clock that may wrap around at 2^32.
  void step(std::uint32_t nowMs);

  SessionState state() const { return state_; }
  std::uint32_t sentFrames() const { return sentFrames_; }
  std::uint32_t droppedFrames() const { return droppedFrames_; }
  std::uint32_t captureErrors() const { return captureErrors_; }

private:
  void connectStep(std::uint32_t nowMs);
  void captureAndSend(std::uint32_t nowMs);
  void scheduleRetry(std::uint32_t nowMs);

  camera::ICamera& camera_;
  IFrameSender& sender_;
  ReconnectPolicy policy_;
  SessionState state_{SessionState::Disconnected};
  bool retryScheduled_{false};
  std::uint32_t nextAttemptMs_{0};
  std::uint32_t sentFrames_{0};
  std::uint32_t droppedFrames_{0};
  std::uint32_t captureErrors_{0};
};

} // namespace streaming
} // namespace petwatcher
