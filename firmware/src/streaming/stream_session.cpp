#include "streaming/stream_session.hpp"

#include "config/app_config.hpp"

namespace petwatcher {
namespace streaming {

namespace {

// Wrap-safe "target has been reached" check for a 32-bit millisecond clock.
bool timeReached(std::uint32_t nowMs, std::uint32_t targetMs) {
  return static_cast<std::int32_t>(nowMs - targetMs) >= 0;
}

} // namespace

StreamSession::StreamSession(camera::ICamera& camera, IFrameSender& sender)
    : camera_(camera), sender_(sender),
      policy_(config::kReconnectInitialDelayMs, config::kReconnectMaxDelayMs) {}

void StreamSession::step(std::uint32_t nowMs) {
  if (state_ == SessionState::Disconnected) {
    connectStep(nowMs);
  } else {
    captureAndSend(nowMs);
  }
}

void StreamSession::connectStep(std::uint32_t nowMs) {
  if (retryScheduled_ && !timeReached(nowMs, nextAttemptMs_)) {
    return;
  }
  if (sender_.connect(config::kConnectTimeoutMs) == SendStatus::Ok) {
    state_ = SessionState::Connected;
    retryScheduled_ = false;
    policy_.reset();
  } else {
    scheduleRetry(nowMs);
  }
}

void StreamSession::captureAndSend(std::uint32_t nowMs) {
  camera::Frame frame;
  if (camera_.capture(frame, config::kCaptureTimeoutMs) != camera::CameraStatus::Ok) {
    ++captureErrors_;
    return;
  }

  const bool valid = frame.format == camera::PixelFormat::Jpeg && frame.size > 0 &&
                     frame.size <= config::kMaxFrameBytes;
  if (!valid) {
    ++droppedFrames_;
    camera_.release(frame);
    return;
  }

  const SendStatus status = sender_.send(frame, config::kSendTimeoutMs);
  camera_.release(frame);
  if (status == SendStatus::Ok) {
    ++sentFrames_;
    return;
  }

  ++droppedFrames_;
  sender_.disconnect();
  state_ = SessionState::Disconnected;
  scheduleRetry(nowMs);
}

void StreamSession::scheduleRetry(std::uint32_t nowMs) {
  nextAttemptMs_ = nowMs + policy_.nextDelayMs();
  retryScheduled_ = true;
}

} // namespace streaming
} // namespace petwatcher
