#pragma once

#include "camera/camera.hpp"

namespace petwatcher::camera {

class MockCamera final : public ICamera {
public:
    bool initialize() override;
    bool capture(Frame& frame) override;
    void shutdown() override;

private:
    bool initialized_{false};
    std::uint64_t sequence_{0};
    std::uint8_t sample_frame_[16]{};
};

}  // namespace petwatcher::camera
