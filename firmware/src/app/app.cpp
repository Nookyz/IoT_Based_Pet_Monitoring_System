#include "app/app.hpp"

#include "camera/mock_camera.hpp"
#include "common/device_state.hpp"
#include "config/app_config.hpp"
#include "system/device_state_machine.hpp"
#include "utils/logger.hpp"

namespace petwatcher {
namespace app {

void run() {
  Logger::log(LogLevel::Info, "App", "PetWatcher firmware starting");

  DeviceStateMachine state;
  state.transition_to(DeviceState::Initializing);

  camera::MockCamera camera;
  if (camera.initialize() != camera::CameraStatus::Ok) {
    Logger::log(LogLevel::Error, "Camera", "Camera initialization failed");
    state.transition_to(DeviceState::Error);
    return;
  }

  camera::Frame frame{};
  if (camera.capture(frame, config::kCaptureTimeoutMs) == camera::CameraStatus::Ok) {
    Logger::log(LogLevel::Info, "Camera", "Mock frame captured");
    camera.release(frame);
  }

  camera.shutdown();
  state.transition_to(DeviceState::ShuttingDown);
  Logger::log(LogLevel::Info, "App", "Initialization smoke test complete");
}

} // namespace app
} // namespace petwatcher
