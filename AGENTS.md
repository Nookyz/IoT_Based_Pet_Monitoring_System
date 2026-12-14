# AGENTS.md — PetWatcher

## 1. Project Overview

**PetWatcher** is an intelligent pet monitoring system designed to monitor pets using an ESP32-S3 camera device, a backend server, and computer vision / AI technologies.

The system is designed to provide real-time or near-real-time video monitoring, pet detection, activity recognition, event tracking, and remote access through a web interface.

The project is developed as a **single monorepository** containing all major components:

- Embedded firmware (ESP32-S3).
- Backend API and application services.
- AI processing and computer vision.
- Frontend web application.
- Infrastructure and deployment configuration.
- Documentation and shared contracts.

### Core principles

1. Keep the entire project inside one repository.
2. Maintain clear separation between system components.
3. Prefer modular, maintainable, and testable code.
4. Avoid unnecessary dependencies and architectural complexity.
5. Optimize embedded software for memory, CPU usage, stability, and power consumption.
6. Keep communication protocols and API contracts explicit.
7. Do not introduce architectural changes without understanding their impact on other components.
8. Prioritize reliability and predictable behavior over premature optimization.

---

## 2. Repository Structure

The repository should follow this structure:

```text
petwatcher/
│
├── AGENTS.md
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── docker-compose.yml
│
├── firmware/
│       ├── platformio.ini
│       ├── sdkconfig.defaults
│       ├── partitions.csv
│       │
│       ├── include/
│       │
│       ├── src/
│       │   ├── main.cpp
│       │   ├── app/
│       │   ├── camera/
│       │   ├── network/
│       │   ├── streaming/
│       │   ├── system/
│       │   └── utils/
│       │
│       ├── components/
│       ├── test/
│       └── README.md
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── core/
│   │   ├── services/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── database/
│   │   └── utils/
│   │
│   ├── tests/
│   ├── migrations/
│   ├── requirements.txt
│   ├── pyproject.toml
│   └── README.md
│
├── ai-worker/
│   ├── app/
│   │   ├── main.py
│   │   ├── detection/
│   │   ├── tracking/
│   │   ├── recognition/
│   │   ├── inference/
│   │   ├── pipelines/
│   │   └── utils/
│   │
│   ├── models/
│   ├── tests/
│   ├── requirements.txt
│   └── README.md
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── features/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── types/
│   │   └── utils/
│   │
│   ├── public/
│   ├── tests/
│   ├── package.json
│   └── README.md
│
├── infrastructure/
│   ├── docker/
│   ├── nginx/
│   ├── monitoring/
│   ├── scripts/
│   └── README.md
│
├── shared/
│   ├── contracts/
│   ├── schemas/
│   └── protocols/
│
├── docs/
│   ├── architecture/
│   ├── hardware/
│   ├── api/
│   ├── protocols/
│   └── development/
│
└── scripts/
```

Do not create unnecessary directories or files just to match this structure. Introduce them when the corresponding functionality is implemented.

---

## 3. Hardware Platform

### Main development board

The initial hardware platform is:

**ESP32-S3 N16R8 CAM OV5640**

Expected hardware configuration:

- MCU: ESP32-S3.
- Flash: 16 MB.
- PSRAM: 8 MB.
- Camera sensor: OV5640.
- Wireless connectivity: Wi-Fi.
- RTOS: FreeRTOS.

The exact camera capabilities, available memory, and stable operating parameters must be verified against the actual board and camera configuration.

### Camera requirements

The camera subsystem should be designed with the following priorities:

1. Image quality.
2. Stable frame acquisition.
3. Efficient memory usage.
4. Minimal frame latency.
5. Reliable operation over extended periods.

Target frame rate: **24 FPS**, subject to hardware and network limitations.

Do not assume that 24 FPS is achievable at every resolution.

Resolution and frame rate must be configurable and validated experimentally.

Do not hardcode camera settings across the application. Keep camera configuration centralized.

### Camera architecture

The camera subsystem must be independent of networking and application logic.

Responsibilities:

- Camera initialization.
- Sensor configuration.
- Frame acquisition.
- Frame buffer management.
- Error handling.
- Camera resource cleanup.

Do not mix camera driver code with HTTP, Wi-Fi, or streaming logic.

---

## 4. Firmware Development

### Technology stack

| Component | Technology |
|---|---|
| Language | C++ |
| Framework | ESP-IDF |
| Build system | PlatformIO |
| IDE | Visual Studio Code |
| RTOS | FreeRTOS |
| Target | ESP32-S3 |

**Arduino framework must not be used.**

All firmware development must use the native ESP-IDF framework through PlatformIO.

### Firmware rules

1. Use modern C++ where supported by the ESP-IDF toolchain.
2. Prefer clear ownership of resources.
3. Avoid unnecessary dynamic memory allocation.
4. Avoid large stack allocations.
5. Monitor heap and PSRAM consumption.
6. Handle all ESP-IDF error codes.
7. Never ignore errors from hardware initialization.
8. Keep hardware-specific code isolated.
9. Use configurable logging levels.
10. Avoid blocking operations in time-sensitive tasks.

### FreeRTOS

FreeRTOS is part of the firmware architecture.

Use independent tasks for logically separate operations when necessary.

Potential task responsibilities:

- Camera acquisition.
- Frame processing or preparation.
- Network communication.
- Streaming.
- System monitoring.

Do not create a separate task for every function.

When introducing a FreeRTOS task, explicitly consider:

- Stack size.
- Task priority.
- CPU core affinity, if relevant.
- Synchronization.
- Queue sizes.
- Memory ownership.
- Task lifecycle.
- Error recovery.

Use FreeRTOS queues, mutexes, semaphores, and task notifications where appropriate.

Avoid shared mutable state without synchronization.

### Firmware build

The firmware must be buildable using PlatformIO.

Typical commands:

```bash
pio run -d firmware/esp32-s3
pio run -d firmware/esp32-s3 -t upload
pio device monitor -d firmware/esp32-s3
```

Do not introduce Arduino-specific libraries or APIs.

---

## 5. Backend Development

### Technology stack

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy (when relational database access is required).
- Alembic (when database migrations are required).
- Uvicorn.

The backend is responsible for application-level functionality and communication between system components.

### Backend responsibilities

- REST API.
- WebSocket communication when needed.
- Device registration and management.
- Device status and telemetry.
- Camera stream coordination.
- AI event management.
- User and application settings.
- Database access.
- Authentication and authorization.
- Communication with AI services.

### Architecture rules

1. Keep API routes thin.
2. Put business logic in services.
3. Keep database operations separate from API handlers.
4. Use Pydantic schemas for input and output validation.
5. Use dependency injection where appropriate.
6. Avoid circular imports.
7. Use asynchronous operations when they provide a real benefit.
8. Do not put all application logic in `main.py`.
9. Use structured logging.
10. Handle exceptions explicitly.

### API versioning

Use versioned API routes:

```text
/api/v1/
```

API contracts must be documented and consistent with the frontend and firmware communication protocols.

---

## 6. AI Watcher — Computer Vision

The `ai-worker` component is responsible for image processing, computer vision, and AI-based pet monitoring.

### Technology stack

- Python.
- OpenCV.
- YOLO.
- PyTorch or an appropriate inference runtime.
- NumPy.

Additional technologies may be introduced when justified.

### Responsibilities

- Frame ingestion.
- Image preprocessing.
- Pet detection.
- Object tracking.
- Detection postprocessing.
- Activity recognition.
- Event generation.
- Inference performance monitoring.

### OpenCV and YOLO

OpenCV is used for image processing and frame manipulation.

YOLO is used for object detection.

These technologies should be integrated into a modular inference pipeline.

Do not couple the detection implementation directly to the camera transport layer.

The detection model must be replaceable without rewriting the entire application.

### GStreamer

GStreamer is not a mandatory dependency by default.

Use OpenCV for initial frame processing and inference integration.

Introduce GStreamer only when there is a demonstrated requirement for:

- More advanced streaming pipelines.
- Hardware-accelerated video processing.
- Complex media transport.
- Efficient video decoding or encoding.
- Advanced buffering and synchronization.

Do not introduce GStreamer solely because the project handles video.

### AI architecture

Keep the following responsibilities logically separated:

- Frame ingestion.
- Preprocessing.
- Detection.
- Tracking.
- Recognition.
- Event generation.

Do not place the entire AI pipeline inside one large Python module.

### Performance

Measure:

- FPS.
- Inference latency.
- Processing latency.
- CPU usage.
- Memory usage.
- Frame queue latency.

Do not assume that a model performs in real time without benchmarking it on the intended hardware.

---

## 7. Frontend Development

The frontend provides the user interface for monitoring and controlling PetWatcher.

Its responsibilities include:

- Dashboard.
- Live camera view.
- Device status.
- Pet detection events.
- Activity history.
- Notifications.
- Application settings.
- Device configuration.

### Frontend rules

1. Keep UI components reusable.
2. Separate UI from business logic.
3. Keep API communication inside service modules.
4. Use explicit TypeScript types if TypeScript is adopted.
5. Handle loading, error, and empty states.
6. Avoid unnecessary global state.
7. Keep frontend API contracts synchronized with the backend.
8. Do not hardcode backend URLs throughout components.

The frontend technology must be selected and documented before introducing framework-specific architecture.

---

## 8. Communication Architecture

The system consists of multiple independent components.

Their communication protocols must be explicitly documented.

Expected logical communication:

```text
                 ESP32-S3 CAM
                       |
                       |
                  Wi-Fi Network
                       |
                       v
                 Backend Server
                       |
              +--------+--------+
              |                 |
              v                 v
           Database         AI Watcher
                                |
                                v
                         Detection Events
                                |
                                v
                         Backend Server
                                |
                                v
                            Frontend
```

This is a logical architecture, not a requirement that every video frame must pass through the backend.

### Communication rules

- Prefer explicit and documented protocols.
- Avoid unnecessary data serialization.
- Consider bandwidth and latency.
- Handle connection interruptions.
- Implement reconnection logic where appropriate.
- Validate incoming data.
- Use timestamps for events and frame metadata.
- Avoid unnecessary frame copying.

The exact video transport protocol must be selected based on measured bandwidth, latency, and ESP32-S3 capabilities.

Potential options include HTTP-based frame transfer, MJPEG, and other suitable streaming approaches.

Do not introduce a protocol without documenting its advantages and limitations.

---

## 9. Shared Contracts

The `shared/` directory contains communication contracts used by multiple components.

Examples:

- Device messages.
- Camera metadata.
- Telemetry.
- Detection events.
- API schemas.
- Protocol definitions.

Any change to a shared contract must be evaluated against all affected components.

Do not independently redefine the same message structure in firmware, backend, AI watcher, and frontend.

When a contract changes:

1. Update the shared definition.
2. Update all affected implementations.
3. Update documentation.
4. Update relevant tests.

---

## 10. Infrastructure and Deployment

The `infrastructure/` directory contains deployment and operational configuration.

Potential technologies:

- Docker.
- Docker Compose.
- Nginx.
- PostgreSQL.
- Redis, if required.
- Monitoring and logging tools.

### Infrastructure rules

1. Services must have clearly defined responsibilities.
2. Use environment variables for configuration.
3. Never commit secrets.
4. Provide `.env.example`.
5. Use persistent volumes for persistent data.
6. Define health checks where appropriate.
7. Document service dependencies.
8. Avoid introducing infrastructure services without a real requirement.

The system should support local development through a reproducible environment.

---

## 11. Code Quality and Style

### General rules

- Write readable, maintainable code.
- Use descriptive names.
- Prefer small, focused modules.
- Avoid duplicated logic.
- Avoid unnecessary abstractions.
- Document non-obvious decisions.
- Remove unused code and dependencies.
- Do not introduce placeholder implementations without explicitly marking them.

### Python

- Follow PEP 8.
- Use type hints.
- Use Ruff for linting and formatting when configured.
- Use pytest for tests.
- Prefer explicit exceptions.
- Avoid unnecessary global state.

### C++

- Follow modern C++ practices supported by ESP-IDF.
- Use consistent naming conventions.
- Prefer RAII where appropriate.
- Minimize unnecessary copies.
- Be explicit about resource ownership.
- Avoid exceptions unless explicitly enabled and justified in the firmware configuration.

### Frontend

- Follow the conventions of the selected framework.
- Use consistent component naming.
- Keep types and interfaces explicit.
- Avoid mixing networking logic with presentation logic.

---

## 12. Testing

Every component must have an appropriate testing strategy.

### Firmware

Test:

- Camera initialization.
- Frame acquisition.
- Memory management.
- Network connectivity.
- Error handling.
- Long-running stability.

Hardware-dependent functionality should be tested on the actual target board whenever possible.

### Backend

Use pytest.

Test:

- API endpoints.
- Business logic.
- Validation.
- Database operations.
- Error handling.
- Authentication and authorization.

### AI Watcher

Test:

- Image preprocessing.
- Model loading.
- Detection output.
- Tracking logic.
- Event generation.
- Invalid input handling.

Use representative test images and video samples.

### Frontend

Test:

- UI components.
- API integration.
- Error states.
- Main user workflows.

### General rule

Do not claim that tests pass unless they have actually been executed.

Do not silently skip failing tests.

---

## 13. Security

Security must be considered throughout development.

Rules:

1. Never hardcode credentials.
2. Never commit API keys or passwords.
3. Validate all external input.
4. Protect API endpoints.
5. Use authentication and authorization where required.
6. Avoid exposing internal services publicly without justification.
7. Use secure communication for remote connections.
8. Do not log credentials, tokens, or sensitive user data.
9. Restrict access to video streams.
10. Treat firmware and device communication as potentially untrusted.

---

## 14. Configuration and Secrets

Configuration must be separated from application code.

Use environment variables for backend, AI, frontend, and infrastructure configuration where appropriate.

Example:

```env
APP_ENV=development
API_HOST=0.0.0.0
API_PORT=8000

DATABASE_URL=

AI_MODEL_PATH=
AI_CONFIDENCE_THRESHOLD=

LOG_LEVEL=INFO
```

Never place real credentials in `.env.example`.

For firmware, use appropriate configuration mechanisms and never commit production Wi-Fi credentials.

---

## 15. Documentation

Keep documentation synchronized with implementation.

Important documents:

- `README.md` — project overview and setup.
- `docs/architecture/` — architecture decisions and diagrams.
- `docs/hardware/` — hardware configuration and limitations.
- `docs/api/` — API documentation.
- `docs/protocols/` — communication protocols.
- `docs/development/` — development instructions.

Document architectural decisions when they affect multiple components.

Prefer recording important decisions in Architecture Decision Records (ADRs).

Example:

```text
docs/architecture/decisions/
├── 0001-monorepo-architecture.md
├── 0002-firmware-framework.md
├── 0003-video-transport.md
└── 0004-ai-inference-pipeline.md
```

Do not document features as implemented if they are only planned.

---

## 16. AI Agent Working Rules

These instructions apply to every AI coding agent working in this repository.

### Before making changes

1. Read this `AGENTS.md`.
2. Inspect the existing repository structure.
3. Read the relevant component documentation.
4. Understand existing implementation before modifying it.
5. Identify dependencies and affected components.
6. Check whether the requested functionality already exists.

Do not assume that the repository is empty.

### During implementation

1. Work within the relevant component.
2. Preserve existing architecture unless a change is necessary.
3. Avoid unrelated modifications.
4. Do not rewrite working code without justification.
5. Do not introduce new dependencies without a reason.
6. Do not invent API endpoints or communication contracts.
7. Do not duplicate shared models and schemas.
8. Keep code consistent with the existing conventions.
9. Consider memory and performance constraints on ESP32-S3.
10. Consider backward compatibility when changing interfaces.

### Before finishing a task

1. Review all modified files.
2. Build the affected component when possible.
3. Run relevant tests.
4. Check formatting and linting when configured.
5. Check for unused imports and dependencies.
6. Verify that shared contracts remain consistent.
7. Update documentation if necessary.
8. Report any untested functionality or hardware limitations.

### Reporting

At the end of each task, provide:

- What was implemented.
- Which files were modified.
- Important architectural decisions.
- Tests and builds executed.
- Known limitations.
- Any remaining work.

Never claim that functionality works on physical hardware if it has only been tested in simulation or by compilation.

---

## 17. Development Priorities

Development should follow these general priorities:

### Phase 1 — Foundation

- Establish monorepository structure.
- Configure PlatformIO and ESP-IDF.
- Establish backend structure with FastAPI.
- Establish AI Watcher structure.
- Establish frontend structure.
- Define shared contracts.
- Configure local development environment.

### Phase 2 — Camera and Firmware

- Initialize ESP32-S3.
- Configure OV5640.
- Validate camera resolutions.
- Measure achievable FPS.
- Implement stable frame acquisition.
- Implement Wi-Fi connectivity.
- Implement basic device communication.

### Phase 3 — Backend and Streaming

- Implement device management.
- Implement camera data ingestion.
- Select and implement video transport.
- Implement connection monitoring.
- Implement API endpoints.

### Phase 4 — AI Watcher

- Integrate OpenCV.
- Integrate YOLO.
- Implement pet detection.
- Implement tracking.
- Implement event generation.
- Benchmark inference performance.

### Phase 5 — Frontend

- Implement dashboard.
- Implement camera view.
- Implement device status.
- Implement event history.
- Implement settings.

### Phase 6 — Integration and Deployment

- Integrate all components.
- Configure Docker Compose.
- Implement logging and monitoring.
- Test long-running operation.
- Optimize performance.
- Prepare deployment documentation.

These phases are development priorities, not permission to implement all features at once.

---

## 18. Final Architectural Principles

The following principles must be respected throughout the project:

1. **Firmware is responsible for hardware interaction.**
2. **Backend is responsible for application logic and system coordination.**
3. **AI Watcher is responsible for computer vision and AI inference.**
4. **Frontend is responsible for user interaction and visualization.**
5. **Infrastructure is responsible for deployment and operations.**
6. **Shared contracts define communication between components.**

Do not merge unrelated responsibilities into a single component.

Do not introduce technologies simply because they are popular.

Every architectural decision must have a technical justification.

**The main objective is to build PetWatcher as a modular, reliable, maintainable, and extensible system — not as a collection of disconnected prototypes.**

## 19. Engineering Standards & Architectural Discipline

These rules are mandatory for every AI agent working on PetWatcher.

### 19.1 Senior Engineer Mindset

AI agents must approach development with the mindset and responsibility of a Senior Software Engineer / System Architect.

Do not implement features blindly or focus only on making the immediate task work.

Before implementing any functionality:

1. Understand the overall PetWatcher architecture.
2. Analyze how the requested change affects other components.
3. Identify dependencies and potential architectural risks.
4. Consider scalability, maintainability, reliability, and performance.
5. Evaluate whether the proposed solution fits the long-term project architecture.
6. Consider future functionality without introducing unnecessary complexity.
7. Prefer solutions that minimize future architectural refactoring.

Think about the system as a whole, not just the file or component currently being modified.

### 19.2 Architecture Before Implementation

**Architecture must be considered before writing implementation code.**

Before introducing a new subsystem, module, service, protocol, or significant feature:

- Define its responsibilities.
- Define its boundaries.
- Define its dependencies.
- Define its public interfaces.
- Define how it communicates with other components.
- Define ownership of data and resources.
- Consider error handling and failure scenarios.
- Consider testing and observability.
- Consider future extensions.

Do not introduce tightly coupled components when independent modules are more appropriate.

Avoid:
- Monolithic modules.
- Circular dependencies.
- Duplicate business logic.
- Unnecessary abstractions.
- Hidden dependencies.
- Tight coupling between hardware, application, and transport layers.
- Temporary architectural shortcuts that are likely to require major refactoring.

Do not overengineer hypothetical future requirements. Build a solid architecture for known requirements while keeping reasonable extension points.

When an architectural decision has consequences for multiple components, document it in `docs/architecture/` and consider creating an Architecture Decision Record (ADR).

If a task reveals a fundamental architectural problem, explain the problem and propose a solution before making disruptive changes.

### 19.3 Comments and Documentation Language

**All source code comments must be written exclusively in English.**

This applies to:
- Inline comments.
- Single-line comments.
- Multiline comments.
- Function and class documentation.
- Doxygen documentation.
- TODO and FIXME comments.
- Explanatory comments in configuration files.

Examples:

Correct:

```cpp
// Initialize the camera interface.
```

Incorrect:

```cpp
// Инициализация интерфейса камеры.
```

Code identifiers, variable names, function names, class names, and file names must also use English.

Technical documentation, architectural documents, and README files should be written in English unless explicitly requested otherwise.

Communication with the user may remain in the user's preferred language.

### 19.4 Code Quality

Every implementation must prioritize:

1. Correctness.
2. Reliability.
3. Maintainability.
4. Readability.
5. Performance.
6. Resource efficiency.

Prefer explicit and predictable behavior over clever or unnecessarily complicated implementations.

Do not:
- Add code without understanding its purpose.
- Ignore compiler warnings without justification.
- Suppress errors to make a build pass.
- Use unexplained magic numbers.
- Duplicate existing functionality.
- Introduce dependencies without evaluating their impact.
- Leave dead code or unnecessary placeholders.

Before introducing a dependency, evaluate whether existing project functionality can solve the problem.

### 19.5 Change Impact Analysis

Before modifying existing code, evaluate the impact on:

- Other modules within the same component.
- Other PetWatcher components.
- Shared communication contracts.
- Hardware compatibility.
- Memory and CPU consumption.
- Existing tests.
- Configuration and deployment.

A change to a shared interface or communication protocol must be reflected in all affected components.

Avoid breaking existing functionality unless the requested change explicitly requires it.

---

## 20. Embedded Software Engineering Standards

The `firmware/` component must follow professional embedded software engineering practices.

**Firmware must be written in an embedded-oriented C++ style, not in a conventional desktop or application-oriented C++ style.**

The target platform is ESP32-S3 using native ESP-IDF and FreeRTOS through PlatformIO.

### 20.1 Embedded C++ Principles

Prioritize:

- Deterministic behavior.
- Predictable resource consumption.
- Explicit resource ownership.
- Minimal runtime overhead.
- Safe memory management.
- Hardware abstraction.
- Real-time considerations.
- Fault tolerance.
- Long-term operational stability.

Use modern C++ features where they are supported by the ESP-IDF toolchain and appropriate for embedded systems.

Do not blindly apply desktop C++ design patterns to firmware.

### 20.2 Memory Management

Memory is a critical resource.

Rules:

1. Avoid unnecessary dynamic memory allocation.
2. Avoid frequent heap allocations in time-sensitive execution paths.
3. Avoid memory fragmentation.
4. Prefer static allocation where practical.
5. Use fixed-size buffers when appropriate.
6. Monitor heap and PSRAM usage.
7. Be explicit about buffer ownership and lifetime.
8. Avoid unnecessary copies of camera frames.
9. Never allocate large image buffers on task stacks.
10. Check allocation failures and handle them safely.

Use PSRAM deliberately for large buffers and camera frame storage when supported and appropriate.

Do not assume that all memory regions have identical performance or DMA capabilities.

### 20.3 FreeRTOS Engineering

FreeRTOS must be treated as a core part of the firmware architecture.

When creating tasks, queues, mutexes, semaphores, or other RTOS resources:

- Define their responsibilities.
- Define task priorities.
- Define stack sizes.
- Define synchronization requirements.
- Define queue capacities.
- Consider task starvation.
- Consider deadlocks.
- Consider race conditions.
- Consider task lifecycle and cleanup.

Prefer task notifications for simple task-to-task signaling when appropriate.

Use queues for transferring ownership of data between tasks when appropriate.

Avoid unnecessary task creation and excessive context switching.

Never use blocking operations inside time-critical tasks without justification.

### 20.4 Hardware Abstraction

Keep hardware-specific functionality isolated from application logic.

Examples include:

- Camera drivers.
- GPIO.
- I2C.
- SPI.
- Wi-Fi.
- Flash.
- PSRAM.

Application logic must not depend directly on low-level register operations or hardware-specific implementation details.

Use ESP-IDF APIs and drivers whenever appropriate.

Do not introduce unnecessary hardware abstraction layers that only add complexity.

### 20.5 Error Handling and Reliability

Firmware must be designed to handle hardware and runtime failures.

Rules:

- Check ESP-IDF return codes.
- Validate pointers and buffer sizes.
- Handle allocation failures.
- Handle camera initialization failures.
- Handle network interruptions.
- Handle queue overflow.
- Handle task creation failures.
- Avoid undefined behavior.
- Avoid silent error suppression.

Use ESP-IDF logging facilities with appropriate log levels.

Errors must provide enough context for debugging without producing excessive logs in production.

### 20.6 Embedded Performance

Always consider:

- CPU utilization.
- Heap consumption.
- PSRAM consumption.
- Stack high-water marks.
- Interrupt latency.
- Task scheduling.
- Frame processing time.
- Data transfer latency.
- Power consumption where relevant.

Optimize based on measurements, not assumptions.

Do not sacrifice reliability for a small performance improvement without a clear justification.

### 20.7 Firmware Architecture

Keep the following concerns logically separated:

- Application logic.
- Hardware drivers and interfaces.
- Camera acquisition.
- Network communication.
- Video streaming.
- System management.
- Diagnostics and utilities.

Modules must have clear interfaces and responsibilities.

Avoid placing unrelated functionality in `main.cpp`.

`main.cpp` should primarily initialize the application and coordinate startup.

### 20.8 Platform and Framework Restrictions

- Use C++.
- Use native ESP-IDF.
- Use FreeRTOS.
- Use PlatformIO as the build system.
- Do not use Arduino Framework.
- Do not introduce Arduino-specific APIs or libraries.
- Do not assume hardware pin assignments without verifying the actual board.

All firmware decisions must account for ESP32-S3 hardware limitations.

### 20.9 Firmware Validation

Before considering firmware functionality complete:

1. Compile the firmware.
2. Check compiler warnings.
3. Verify memory usage.
4. Verify relevant error paths.
5. Test hardware-dependent functionality on the actual board when available.
6. Measure performance when relevant.
7. Verify long-running stability for critical functionality.

Never claim hardware functionality has been verified based on compilation alone.