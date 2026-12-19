# AGENTS.md — PetWatcher

Instructions for every AI agent working in this repository. Talk to the user in
Russian. Write code, comments, commit messages and documentation in English.

## 1. Project

PetWatcher is a pet monitoring system: an ESP32-S3 camera, video streaming, computer
vision, event history and a web interface. It is one product in one monorepo.

## 2. Current state

Update this section whenever the state changes.

- Video pipeline (simulator -> ingest -> MediaMTX -> browser) works in Docker Compose.
- Backend skeleton: camera registry, per-camera tokens, device auth for ingest,
  PostgreSQL with Alembic migrations (tests pass, 20).
- Firmware: camera interface with mock, stream session with reconnect backoff,
  device state machine (host tests pass, ESP32-S3 build succeeds). Not written yet:
  real OV5640 driver, real WebSocket sender, Wi-Fi, NVS.
- Nothing is verified on hardware: the board is not available yet.
- AI worker and frontend are not implemented. Events API does not exist yet.

## 3. Architecture

```text
ESP32-S3 --JPEG/WebSocket--> ingest --H.264/RTSP--> MediaMTX --WebRTC--> Frontend
   |                                                   |
   +--registration, commands--> Backend <--events-- AI worker <--RTSP--+
                                   |
                               PostgreSQL ;  Backend --REST/WebSocket--> Frontend
```

The registration/command channel, Backend, AI worker and Frontend are planned.

| Component | Responsibility | Stack |
|---|---|---|
| `firmware/` | hardware, frame capture, sending | C++, ESP-IDF, FreeRTOS, PlatformIO |
| `ingest/` | receive JPEG, encode, publish to MediaMTX | Python, websockets, FFmpeg |
| `backend/` | business logic, devices, events, auth | FastAPI, Pydantic, SQLAlchemy, Alembic |
| `ai-worker/` | motion and pet detection, event creation | Python, OpenCV |
| `frontend/` | user interface | React, TypeScript, Vite |
| `infrastructure/` | deployment | Docker Compose, MediaMTX, Nginx, PostgreSQL |

Rules:

- Video never passes through the Backend.
- Video, device control and events are separate channels.
- Components interact only through documented contracts. Do not invent endpoints or
  message fields. A contract change updates docs, all sides and tests together.
- Contracts live in `docs/architecture/`. The device video protocol is
  `docs/architecture/device-protocol.md`.
- No Redis, GStreamer or new services without a demonstrated need.
- The detection model must be replaceable. Check its license before adding it
  (Ultralytics YOLO is AGPL-3.0 or commercial).

## 4. Repository layout

```text
ai-worker/  backend/  frontend/
ingest/{app,tools}
infrastructure/mediamtx/
docs/{architecture,hardware}
firmware/include/{app,camera,common,config,system,utils}
firmware/src/{app,camera,common,system,utils}, src/main.cpp
firmware/test/test_native/
```

Create directories only when the functionality is implemented. Inspect the existing
tree before adding files; do not duplicate modules.

## 5. Firmware

Target: ESP32-S3 N16R8 CAM with OV5640 (16 MB flash, 8 MB PSRAM). Verify pins and
camera capabilities against the actual board; never assume them.

24 FPS is a goal, not a guarantee. Measure FPS, frame size and Wi-Fi stability per
resolution before fixing a profile.

### Code style

- ESP-IDF only. No Arduino framework, libraries or APIs.
- Write code in the C++11 subset. Do not change toolchain flags to enforce it.
- Types in `PascalCase`, functions and variables in `camelCase`, constants `kName`,
  private members end with `_`.
- `#pragma once` in headers. 2-space indent, lines up to 160 characters.
- Headers are `.hpp` in `include/<module>/`, sources are `.cpp` in `src/<module>/`.
- One module per `.hpp`/`.cpp` pair (header-only interfaces and types are fine).
- No magic pin numbers or thresholds: put them in `include/config/app_config.hpp`.
- Use fixed-width types (`uint8_t`, `uint32_t`).
- No dynamic allocation in project code, no exceptions, RTTI or STL containers.
- No `std::string`; use `char` buffers.
- Use `const`/`constexpr` instead of `#define` for constants.

### Design and reliability

- `common/` and `system/` must not include ESP-IDF or hardware headers, so they stay
  testable on the host.
- Keep camera, networking and application logic separate. `main.cpp` only starts up.
- Keep the application loop responsive: no unbounded blocking calls.
- Every wait on hardware has a timeout.
- Check every ESP-IDF error code. Handle allocation, camera and network failures.
- Reconnect with backoff as described in the device protocol.
- Keep camera frames in PSRAM, avoid copies, never put image buffers on task stacks.
- For each FreeRTOS task define stack, priority, queues and ownership. Do not create
  a task per function.
- Wi-Fi credentials and device tokens go to NVS, never into source files.
- Plan the partition table for OTA updates.

## 6. Server side and frontend

- Python: PEP 8, type hints, pytest, Ruff when configured.
- Backend: thin routes, logic in services, database access separate, `/api/v1/`.
- AI worker: keep ingestion, preprocessing, detection, tracking and events in separate
  modules. Benchmark before claiming real-time performance.
- Frontend: API calls in service modules; handle loading, error and empty states.

## 7. Security and configuration

- Configuration comes from environment variables; keep `.env.example` current.
- Never commit or log secrets and tokens.
- Validate all external input.
- The current setup is for local development only: no TLS, one shared device token,
  no MediaMTX authentication. Fix this before any access from outside the LAN.
- `docker-compose.video.yml` is temporary; merge it into `docker-compose.yml`.

## 8. Working process

1. Read this file, the relevant docs and the existing code first.
2. For a new subsystem, define responsibilities, interfaces and failure cases before
   writing code. Record cross-component decisions in `docs/architecture/decisions/`.
3. Change only what the task needs. Always state file paths from the repository root.
4. Build and run relevant tests. Never claim unexecuted tests pass.
5. Never claim hardware behavior works if it was only simulated or compiled.
6. Report changed files, checks run, limitations and remaining work.

## 9. Commands

```powershell
docker compose -f docker-compose.video.yml --profile sim up --build
pio run -d firmware
pio test -d firmware
```

Test video: http://localhost:8889/sim-01

## 10. Git commits

- Conventional Commits: `type(scope): subject`; scope is optional for `docs`.
- Types: feat, fix, docs, refactor, test, build, chore, ci, perf.
- Scopes: firmware, ingest, backend, ai-worker, frontend, infra.
- Subject: English, imperative mood, lowercase, no period, up to 72 characters.
- One logical change per commit.
- Body (optional): explain why, not what.
- Never commit secrets, `.env` or generated files (including
  `firmware/.vscode/c_cpp_properties.json` and `launch.json`).