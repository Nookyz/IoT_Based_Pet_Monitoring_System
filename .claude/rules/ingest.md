---
paths:
  - "ingest/**"
  - "infrastructure/mediamtx/**"
  - "docs/architecture/device-protocol.md"
---

# Ingest

Python, websockets, FFmpeg: receives JPEG over WebSocket, encodes H.264, publishes to MediaMTX over RTSP.
Contract: `docs/architecture/device-protocol.md`; a change there also affects the firmware and `tools/camera_sim.py`.

- PEP 8, type hints.
- Fail closed: if Backend device auth is unavailable, reject the camera.
- When the encoder is slow, drop the oldest frames; never let a queue grow.
- There are no automated tests, linter config or CI job here. Check changes with the simulator and say so in the report.
