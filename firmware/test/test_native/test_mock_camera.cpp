#include <unity.h>

#include "camera/mock_camera.hpp"

using petwatcher::camera::Frame;
using petwatcher::camera::MockCamera;

void setUp() {}
void tearDown() {}

void test_mock_camera_requires_initialization() {
    MockCamera camera;
    Frame frame{};
    TEST_ASSERT_FALSE(camera.capture(frame));
}

void test_mock_camera_returns_sequential_frames() {
    MockCamera camera;
    Frame first{};
    Frame second{};

    TEST_ASSERT_TRUE(camera.initialize());
    TEST_ASSERT_TRUE(camera.capture(first));
    TEST_ASSERT_TRUE(camera.capture(second));

    TEST_ASSERT_EQUAL_UINT64(1, first.sequence);
    TEST_ASSERT_EQUAL_UINT64(2, second.sequence);
    TEST_ASSERT_EQUAL_UINT16(4, first.width);
    TEST_ASSERT_EQUAL_UINT16(4, first.height);
    TEST_ASSERT_EQUAL_UINT(16, first.size);
    TEST_ASSERT_NOT_NULL(first.data);
    camera.shutdown();
}

int main(int, char**) {
    UNITY_BEGIN();
    RUN_TEST(test_mock_camera_requires_initialization);
    RUN_TEST(test_mock_camera_returns_sequential_frames);
    return UNITY_END();
}
