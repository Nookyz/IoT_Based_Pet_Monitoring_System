#include <unity.h>

#include "camera/mock_camera.hpp"
#include "streaming/frame_sender.hpp"
#include "streaming/stream_session.hpp"

using petwatcher::camera::CameraStatus;
using petwatcher::camera::MockCamera;
using petwatcher::streaming::IFrameSender;
using petwatcher::streaming::SendStatus;
using petwatcher::streaming::SessionState;
using petwatcher::streaming::StreamSession;

namespace {

class FakeSender final : public IFrameSender {
public:
  SendStatus connectResult{SendStatus::Ok};
  SendStatus sendResult{SendStatus::Ok};
  int connectCalls{0};
  int sendCalls{0};
  int disconnectCalls{0};

  SendStatus connect(std::uint32_t) override {
    ++connectCalls;
    return connectResult;
  }
  SendStatus send(const petwatcher::camera::Frame&, std::uint32_t) override {
    ++sendCalls;
    return sendResult;
  }
  void disconnect() override { ++disconnectCalls; }
};

MockCamera camera;
FakeSender sender;

} // namespace

void setUp() {
  camera = MockCamera();
  camera.initialize();
  sender = FakeSender();
}

void tearDown() {}

void test_connects_on_first_step() {
  StreamSession session(camera, sender);
  session.step(0);
  TEST_ASSERT_TRUE(session.state() == SessionState::Connected);
  TEST_ASSERT_EQUAL_INT(1, sender.connectCalls);
}

void test_sends_frame_and_releases_it() {
  StreamSession session(camera, sender);
  session.step(0);
  session.step(10);
  TEST_ASSERT_EQUAL_UINT32(1, session.sentFrames());
  TEST_ASSERT_EQUAL_UINT32(0, camera.outstandingFrames());
}

void test_send_failure_disconnects_and_retries_after_one_second() {
  StreamSession session(camera, sender);
  session.step(0);
  sender.sendResult = SendStatus::Error;
  session.step(100);
  TEST_ASSERT_TRUE(session.state() == SessionState::Disconnected);
  TEST_ASSERT_EQUAL_INT(1, sender.disconnectCalls);
  TEST_ASSERT_EQUAL_UINT32(0, camera.outstandingFrames());

  session.step(1099);
  TEST_ASSERT_EQUAL_INT(1, sender.connectCalls);
  session.step(1100);
  TEST_ASSERT_EQUAL_INT(2, sender.connectCalls);
  TEST_ASSERT_TRUE(session.state() == SessionState::Connected);
}

void test_connect_failures_back_off() {
  sender.connectResult = SendStatus::Timeout;
  StreamSession session(camera, sender);
  session.step(0);      // Attempt 1, next in 1000 ms.
  session.step(999);
  TEST_ASSERT_EQUAL_INT(1, sender.connectCalls);
  session.step(1000);   // Attempt 2, next in 2000 ms.
  session.step(2999);
  TEST_ASSERT_EQUAL_INT(2, sender.connectCalls);
  session.step(3000);   // Attempt 3, next in 4000 ms.
  session.step(6999);
  TEST_ASSERT_EQUAL_INT(3, sender.connectCalls);
  session.step(7000);
  TEST_ASSERT_EQUAL_INT(4, sender.connectCalls);
}

void test_successful_connect_resets_backoff() {
  sender.connectResult = SendStatus::Timeout;
  StreamSession session(camera, sender);
  session.step(0);
  session.step(1000);   // Two failures: the next delay would be 4000 ms.
  sender.connectResult = SendStatus::Ok;
  session.step(3000);   // Connects.
  sender.sendResult = SendStatus::Error;
  session.step(3010);   // Send fails: retry must be in 1000 ms, not 4000 ms.
  session.step(4010);
  TEST_ASSERT_TRUE(session.state() == SessionState::Connected);
}

void test_retry_timer_survives_clock_wraparound() {
  sender.connectResult = SendStatus::Timeout;
  StreamSession session(camera, sender);
  session.step(0xFFFFFF00u);  // Retry due at 0xFFFFFF00 + 1000 = 0x2E8 after wrap.
  session.step(0x2E7u);
  TEST_ASSERT_EQUAL_INT(1, sender.connectCalls);
  session.step(0x2E8u);
  TEST_ASSERT_EQUAL_INT(2, sender.connectCalls);
}

void test_capture_timeout_keeps_connection() {
  StreamSession session(camera, sender);
  session.step(0);
  camera.failNextCapture(CameraStatus::Timeout);
  session.step(10);
  TEST_ASSERT_EQUAL_UINT32(1, session.captureErrors());
  TEST_ASSERT_EQUAL_INT(0, sender.sendCalls);
  TEST_ASSERT_TRUE(session.state() == SessionState::Connected);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_connects_on_first_step);
  RUN_TEST(test_sends_frame_and_releases_it);
  RUN_TEST(test_send_failure_disconnects_and_retries_after_one_second);
  RUN_TEST(test_connect_failures_back_off);
  RUN_TEST(test_successful_connect_resets_backoff);
  RUN_TEST(test_retry_timer_survives_clock_wraparound);
  RUN_TEST(test_capture_timeout_keeps_connection);
  return UNITY_END();
}
