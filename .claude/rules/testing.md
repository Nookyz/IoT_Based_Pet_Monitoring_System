---
paths:
  - "**/tests/**"
  - "firmware/test/**"
  - "firmware/platformio.ini"
---

# Testing

- Python: pytest. No network, no sleeping, pass time in as a parameter. Frontend: Vitest with Testing Library.
- Firmware: Unity, one directory per suite in `firmware/test/`.
- `[env:native]` needs `test_build_src = yes`, otherwise code from `src/` is not built for tests.
- PlatformIO's Unity has 64-bit checks disabled: compare `uint64_t` with `TEST_ASSERT_TRUE(a == b)`.
