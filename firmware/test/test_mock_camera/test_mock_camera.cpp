#include <unity.h>

#include "camera/mock_camera.hpp"

using petwatcher::camera::CameraStatus;
using petwatcher::camera::Frame;
using petwatcher::camera::MockCamera;
using petwatcher::camera::PixelFormat;

void setUp() {}
void tearDown() {}

void test_capture_before_initialize_fails() {
  MockCamera camera;
  Frame frame;
  TEST_ASSERT_TRUE(camera.capture(frame, 100) == CameraStatus::NotInitialized);
}

void test_capture_returns_jpeg_frame() {
  MockCamera camera;
  TEST_ASSERT_TRUE(camera.initialize() == CameraStatus::Ok);
  Frame frame;
  TEST_ASSERT_TRUE(camera.capture(frame, 100) == CameraStatus::Ok);
  TEST_ASSERT_TRUE(frame.format == PixelFormat::Jpeg);
  TEST_ASSERT_EQUAL_UINT8(0xFF, frame.data[0]);
  TEST_ASSERT_EQUAL_UINT8(0xD8, frame.data[1]);
  TEST_ASSERT_TRUE(frame.sequence == 1);
}

void test_release_returns_frame() {
  MockCamera camera;
  camera.initialize();
  Frame frame;
  camera.capture(frame, 100);
  TEST_ASSERT_EQUAL_UINT32(1, camera.outstandingFrames());
  camera.release(frame);
  TEST_ASSERT_EQUAL_UINT32(0, camera.outstandingFrames());
  TEST_ASSERT_TRUE(frame.data == nullptr);
}

void test_failure_injection_is_one_shot() {
  MockCamera camera;
  camera.initialize();
  Frame frame;
  camera.failNextCapture(CameraStatus::Timeout);
  TEST_ASSERT_TRUE(camera.capture(frame, 100) == CameraStatus::Timeout);
  TEST_ASSERT_TRUE(camera.capture(frame, 100) == CameraStatus::Ok);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_capture_before_initialize_fails);
  RUN_TEST(test_capture_returns_jpeg_frame);
  RUN_TEST(test_release_returns_frame);
  RUN_TEST(test_failure_injection_is_one_shot);
  return UNITY_END();
}
