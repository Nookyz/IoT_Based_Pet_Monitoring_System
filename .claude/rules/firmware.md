---
paths:
  - "firmware/**"
---

# Firmware

Target: ESP32-S3 N16R8 CAM with OV5640 (16 MB flash, 8 MB PSRAM). Verify pins and camera capabilities on the actual
board, never assume them. 24 FPS is a goal: measure FPS, frame size and Wi-Fi stability per resolution before fixing a
profile.

Not written yet: OV5640 driver, WebSocket sender, Wi-Fi, NVS, OTA.

## Code style

- ESP-IDF only, nothing from Arduino.
- C++17 subset. Host tests enforce it with `-std=c++17` in `[env:native]`; do not change board toolchain flags for this.
- Types `PascalCase`, functions and variables `camelCase`, constants `kName`, private members end with `_`.
- `#pragma once`, 2-space indent, lines up to 160 characters (`.clang-format`).
- One module per pair: `include/<module>/x.hpp` and `src/<module>/x.cpp`. Header-only interfaces and types are fine.
- Pins and thresholds go to `include/config/app_config.hpp`. `const`/`constexpr`, not `#define`.
- Fixed-width integer types. `char` buffers, no `std::string`.
- No dynamic allocation in project code, no exceptions, RTTI or STL containers.

## Design and reliability

- `common/`, `system/` and `streaming/` must not include ESP-IDF or hardware headers: they are tested on the host.
- Keep camera, networking and application logic separate. `main.cpp` only starts up.
- No unbounded blocking in the application loop. Every wait on hardware has a timeout.
- Check every ESP-IDF error code. Handle allocation, camera and network failures.
- Reconnect with backoff as in `docs/architecture/device-protocol.md`.
- Camera frames stay in PSRAM: avoid copies, never put image buffers on task stacks.
- Define stack, priority, queues and ownership for each FreeRTOS task. No task per function.
- Wi-Fi credentials and device tokens go to NVS, never into source.
- Plan the partition table for OTA.
