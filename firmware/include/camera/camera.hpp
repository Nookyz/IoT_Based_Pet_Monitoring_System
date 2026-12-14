#pragma once

#include <cstddef>
#include <cstdint>

namespace petwatcher::camera {

struct Frame {
    const std::uint8_t* data{nullptr};
    std::size_t size{0};
    std::uint16_t width{0};
    std::uint16_t height{0};
    std::uint64_t sequence{0};
};

class ICamera {
public:
    virtual ~ICamera() = default;
    virtual bool initialize() = 0;
    virtual bool capture(Frame& frame) = 0;
    virtual void shutdown() = 0;
};

}  // namespace petwatcher::camera
