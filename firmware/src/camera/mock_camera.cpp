#include "camera/mock_camera.hpp"

namespace petwatcher::camera {

bool MockCamera::initialize() {
    initialized_ = true;
    sequence_ = 0;
    for (std::size_t i = 0; i < sizeof(sample_frame_); ++i) {
        sample_frame_[i] = static_cast<std::uint8_t>(i);
    }
    return true;
}

bool MockCamera::capture(Frame& frame) {
    if (!initialized_) {
        return false;
    }

    ++sequence_;
    frame.data = sample_frame_;
    frame.size = sizeof(sample_frame_);
    frame.width = 4;
    frame.height = 4;
    frame.sequence = sequence_;
    return true;
}

void MockCamera::shutdown() {
    initialized_ = false;
}

}  // namespace petwatcher::camera
