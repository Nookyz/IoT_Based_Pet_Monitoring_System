#pragma once

#include "camera/camera.hpp"

namespace petwatcher {
namespace camera {

class MockCamera final : public ICamera {
public:
  CameraStatus initialize() override;
  CameraStatus capture(Frame& frame, std::uint32_t timeoutMs) override;
  void release(Frame& frame) override;
  void shutdown() override;

  // Test hook: the next capture() returns this status instead of a frame.
  void failNextCapture(CameraStatus status);
  // Number of captured frames that were not released yet.
  std::uint32_t outstandingFrames() const { return outstanding_; }

private:
  bool initialized_{false};
  std::uint64_t sequence_{0};
  std::uint32_t outstanding_{0};
  CameraStatus nextFailure_{CameraStatus::Ok};
  std::uint8_t sampleFrame_[16]{};
};

} // namespace camera
} // namespace petwatcher
