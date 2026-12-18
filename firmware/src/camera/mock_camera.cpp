#include "camera/mock_camera.hpp"

namespace petwatcher {
namespace camera {

CameraStatus MockCamera::initialize() {
  initialized_ = true;
  sequence_ = 0;
  outstanding_ = 0;
  nextFailure_ = CameraStatus::Ok;
  for (std::size_t i = 0; i < sizeof(sampleFrame_); ++i) {
    sampleFrame_[i] = static_cast<std::uint8_t>(i);
  }
  // JPEG start and end markers, so protocol checks accept the mock frame.
  sampleFrame_[0] = 0xFF;
  sampleFrame_[1] = 0xD8;
  sampleFrame_[sizeof(sampleFrame_) - 2] = 0xFF;
  sampleFrame_[sizeof(sampleFrame_) - 1] = 0xD9;
  return CameraStatus::Ok;
}

CameraStatus MockCamera::capture(Frame& frame, std::uint32_t) {
  if (!initialized_) {
    return CameraStatus::NotInitialized;
  }
  if (nextFailure_ != CameraStatus::Ok) {
    const CameraStatus status = nextFailure_;
    nextFailure_ = CameraStatus::Ok;
    return status;
  }

  ++sequence_;
  ++outstanding_;
  frame.data = sampleFrame_;
  frame.size = sizeof(sampleFrame_);
  frame.width = 4;
  frame.height = 4;
  frame.format = PixelFormat::Jpeg;
  frame.sequence = sequence_;
  frame.handle = nullptr;
  return CameraStatus::Ok;
}

void MockCamera::release(Frame& frame) {
  if (frame.data != nullptr && outstanding_ > 0) {
    --outstanding_;
  }
  frame = Frame();
}

void MockCamera::shutdown() { initialized_ = false; }

void MockCamera::failNextCapture(CameraStatus status) { nextFailure_ = status; }

} // namespace camera
} // namespace petwatcher
