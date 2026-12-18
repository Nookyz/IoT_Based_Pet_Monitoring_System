#pragma once

#include <cstddef>
#include <cstdint>

namespace petwatcher {
namespace camera {

enum class PixelFormat : std::uint8_t {
  Unknown = 0,
  Jpeg,
};

enum class CameraStatus : std::uint8_t {
  Ok = 0,
  NotInitialized,
  Timeout,
  HardwareError,
};

// A frame is owned by the camera. Every frame returned by capture() must be
// handed back with release() once it is no longer needed.
struct Frame {
  const std::uint8_t* data{nullptr};
  std::size_t size{0};
  std::uint16_t width{0};
  std::uint16_t height{0};
  PixelFormat format{PixelFormat::Unknown};
  std::uint64_t sequence{0};
  void* handle{nullptr}; // Opaque driver handle, do not touch outside the camera.
};

class ICamera {
public:
  virtual ~ICamera() = default;
  virtual CameraStatus initialize() = 0;
  // Waits at most timeoutMs for a frame.
  virtual CameraStatus capture(Frame& frame, std::uint32_t timeoutMs) = 0;
  virtual void release(Frame& frame) = 0;
  virtual void shutdown() = 0;
};

} // namespace camera
} // namespace petwatcher
