# AGENTS.md — PetWatcher

Instructions for every AI agent working in this repository. Talk to the user in
Russian. Write code, comments, commit messages and documentation in English.

## 1. Project

PetWatcher is a pet monitoring system: an ESP32-S3 camera, video streaming, computer
vision, event history and a web interface. It is one product in one monorepo.

## 2. Current state

Update this section whenever the state changes. Always say what level a claim has:
built, tested on the host, or verified on hardware.

- Video pipeline (simulator -> ingest -> MediaMTX -> browser) works in Docker Compose.
- Backend: camera registry, per-camera tokens, device auth for ingest, events (the AI worker creates them
  through an internal endpoint with an optional JPEG snapshot; admin endpoints list them with keyset
  pagination, read one and download its snapshot), PostgreSQL with Alembic migrations (0002). Deleting a
  camera deletes its events and snapshots. Tests run on the host with SQLite. Migration 0002, event creation,
  snapshot storage, listing of one event, snapshot download and the cleanup on camera deletion were also
  checked by hand in Docker with PostgreSQL; pagination and the time filters are tested on SQLite only.
  `GET /api/v1/internal/cameras` gives the AI worker the camera list (host tests, and checked by hand in Docker,
  including that Nginx blocks it). Camera status, users, WebSocket and automatic deletion of old events do not
  exist yet.
- Frontend: React app, mobile first, runs in Docker (confirmed by the maintainer). Dashboard, Monitoring and
  Settings work; Pets, Notifications and Analytics are marked placeholders (17 tests). It does not show
  events yet.
- Firmware: camera interface with mock, stream session with reconnect backoff, device state machine
  (22 host tests pass, the ESP32-S3 build succeeds). Not written yet: OV5640 driver, WebSocket sender,
  Wi-Fi, NVS, OTA.
- Nothing is verified on hardware: the board is not available yet.
- AI worker (Python, `ai-worker/`): reads the RTSP stream of every camera the Backend lists, detects motion against
  a slowly adapting background and creates a `motion` event with a JPEG snapshot. Tested on the host with pytest and
  run by the maintainer in Docker with the simulator in `motion` mode (events with snapshots reach the Backend).
  Not tried on a real camera, so the default thresholds are untuned. It reports motion, not pets: pet detection does
  not exist yet. Details: `docs/development/ai-worker.md`.

## 3. Architecture

```text
ESP32-S3 --JPEG/WebSocket--> ingest --H.264/RTSP--> MediaMTX --WebRTC--> Frontend
   |                                                   |
   +--registration, commands--> Backend <--events-- AI worker <--RTSP--+
                                   |
                               PostgreSQL ;  Backend --REST--> Frontend
```

Implemented: the video path, Backend (cameras, device auth, events), Frontend and the AI worker (motion only).
Planned: the registration/command channel, pet detection, WebSocket updates to the Frontend.

| Component | Responsibility | Stack |
|---|---|---|
| `firmware/` | hardware, frame capture, sending | C++, ESP-IDF, FreeRTOS, PlatformIO |
| `ingest/` | receive JPEG, encode, publish to MediaMTX | Python, websockets, FFmpeg |
| `backend/` | business logic, devices, events, auth | FastAPI, Pydantic, SQLAlchemy 2, Alembic, PostgreSQL 16 |
| `ai-worker/` | motion and pet detection, event creation | Python, OpenCV |
| `frontend/` | user interface | React 19, TypeScript, Vite |
| `infrastructure/` | deployment | Docker Compose, MediaMTX, Nginx (inside `frontend/`), PostgreSQL |

Rules:

- Video never passes through the Backend.
- Video, device control and events are separate channels.
- Components interact only through documented contracts. Do not invent endpoints or
  message fields. A contract change updates docs, all sides and tests together.
- Contracts live in `docs/architecture/` (device video protocol:
  `docs/architecture/device-protocol.md`) and `docs/api/` (Backend REST API: `docs/api/backend-v1.md`).
- No Redis, GStreamer or new services without a demonstrated need.
- The detection model must be replaceable. Check its license before adding it
  (Ultralytics YOLO is AGPL-3.0 or commercial).

## 4. Repository layout

```text
AGENTS.md  README.md  .env.example  docker-compose.yml  .clang-format  .editorconfig
backend/{app,migrations,tests}
ai-worker/{app,tests}
frontend/{src,tests}
ingest/{app,tools}
infrastructure/mediamtx/
docs/{api,architecture,development}
firmware/include/{app,camera,common,config,streaming,system,utils}
firmware/src/{app,camera,common,streaming,system,utils}, src/main.cpp
firmware/test/{test_native,test_mock_camera,test_reconnect_policy,test_stream_session}
```

`docs/hardware/` does not exist yet. Create directories only when the
functionality is implemented. Inspect the existing tree before adding files; do not
duplicate modules.

## 5. Firmware

Target: ESP32-S3 N16R8 CAM with OV5640 (16 MB flash, 8 MB PSRAM). Verify pins and
camera capabilities against the actual board; never assume them.

24 FPS is a goal, not a guarantee. Measure FPS, frame size and Wi-Fi stability per
resolution before fixing a profile.

### Code style

- ESP-IDF only. No Arduino framework, libraries or APIs.
- Write code in the C++17 subset. Host tests build with `-std=c++17` (`[env:native]` in `firmware/platformio.ini`),
  keep it in sync with this rule. Do not change toolchain flags for the board to enforce it.
  Nested namespace definitions such as `namespace a::b {` are allowed.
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
- Comments are in English only.

### Design and reliability

- `common/`, `system/` and `streaming/` must not include ESP-IDF or hardware headers, so they stay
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

### Test pitfalls

- `[env:native]` needs `test_build_src = yes`, otherwise code from `src/` is not built for tests.
- PlatformIO's Unity has 64-bit checks disabled: compare `uint64_t` with `TEST_ASSERT_TRUE(a == b)`.

## 6. Server side and frontend

- Python: PEP 8, type hints, pytest, Ruff (`line-length = 120`).
- Backend: thin routes, logic in services, database access separate, `/api/v1/`.
- AI worker: keep ingestion, preprocessing, detection, tracking and events in separate
  modules. Benchmark before claiming real-time performance. Pure logic (detector, settings, cooldown) does no I/O
  and takes time as a parameter, so tests need no sleeping. Every setting is an environment variable that is
  validated at start, see `docs/development/ai-worker.md`.
- Frontend: TypeScript strict. All HTTP calls live in `src/services/api.ts`, the API address in
  `src/services/config.ts`. Handle loading, error and empty states. No global state libraries.
  Mobile first. Fonts come from npm, no CDN.

## 7. Security and configuration

- Configuration comes from environment variables; keep `.env.example` current.
- Never commit or log secrets and tokens.
- Validate all external input.
- Three kinds of tokens:
  - camera token: per camera, only its SHA-256 hash is stored, shown once at registration;
  - `ADMIN_TOKEN`: management access, temporary until users exist;
  - `INTERNAL_TOKEN`: service-to-service calls, for example ingest -> `POST /api/v1/internal/device-auth`.
- Ingest fails closed: if device auth is unavailable, the camera is rejected.
- Nginx must keep `/api/v1/internal/` blocked. `POST /api/v1/internal/events` checks the 1 MiB snapshot
  limit after the upload is received, so it must never be reachable from outside the Docker network.
- Event snapshots are stored in the `snapshots` Docker volume (`SNAPSHOTS_DIR`, `/data/snapshots`) and
  served only with the admin token. Nothing deletes old events or snapshots automatically yet.
- The AI worker runs as `nobody`, publishes no ports and gets only `INTERNAL_TOKEN`, never `ADMIN_TOKEN` or the
  database password.
- The current setup is for local development only: no TLS, the admin token is kept in the browser's
  localStorage, MediaMTX has no authentication (its ports are published on 127.0.0.1 only), stream URLs are built
  from `STREAM_PUBLIC_BASE` (`localhost`). Fix this before any access from outside the LAN.

## 8. Working process

1. Read this file, the relevant docs and the existing code first.
2. For a new subsystem, define responsibilities, interfaces and failure cases before
   writing code. Record cross-component decisions in `docs/architecture/decisions/`.
3. Change only what the task needs. Always state file paths from the repository root.
4. Build and run relevant tests. Never claim unexecuted tests pass.
5. Never claim hardware behavior works if it was only simulated or compiled.
6. Report changed files, checks run, limitations and remaining work.

## 9. Commands

Run from the repository root in PowerShell. Setup details: `docs/development/local-setup.md`,
`docs/development/frontend.md` and `docs/development/ai-worker.md`.

```powershell
docker compose up -d --build postgres backend mediamtx ingest frontend
docker compose --profile sim up -d --build camera-sim
docker compose up -d --build ai-worker
pio test -d firmware -e native
pio run -d firmware -e esp32-s3
```

`camera-sim` needs `SIM_CAMERA_TOKEN` in `.env`: register the camera `sim-01` first.
Backend checks (in `backend`): `pytest`, `ruff check .`.
AI worker checks (in `ai-worker`, own virtual environment): `pytest`, `ruff check .`.
For motion events without a camera put `SIM_PATTERN=motion` in `.env` before starting `camera-sim`.
Frontend checks (in `frontend`): `npm test`, `npm run typecheck`, `npm run build`.

- Frontend (Docker): http://localhost:8080, dev server: http://localhost:5173
- Backend API docs: http://localhost:8000/docs
- Test video: http://localhost:8889/sim-01

Pitfalls:

- Docker Compose prefers a variable already set in the shell over the same variable in `.env`. After editing
  `.env`, open a new terminal and recreate the containers (`docker compose up -d --force-recreate <service>`).
- Read a token from `.env` in PowerShell with `.Split('=', 2)[1]`, so a `=` inside the value is kept.
- A shell variable such as `$admin` is empty in a new terminal window. Read it again before calling the API.

## 10. Git commits

- Conventional Commits: `type(scope): subject`; scope is optional for `docs`.
- Types: feat, fix, docs, refactor, test, build, chore, ci, perf.
- Scopes: firmware, ingest, backend, ai-worker, frontend, infra.
- Subject: English, imperative mood, lowercase, no period, up to 72 characters.
- One logical change per commit.
- Body (optional): explain why, not what.
- Never commit secrets, `.env` or generated files (including
  `firmware/.vscode/c_cpp_properties.json` and `launch.json`).
