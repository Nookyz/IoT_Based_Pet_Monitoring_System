# AI worker

The AI worker watches the video of every registered camera and creates an event when something moves. If it
recognizes a cat in the picture the event is `cat`, otherwise `motion`. It does not tell one cat from another. The model
is RF-DETR Nano, see `docs/architecture/decisions/0002-cat-detection-model.md`.

## How it works

1. Every `CAMERA_REFRESH_SECONDS` it asks the Backend for the camera list (`GET /api/v1/internal/cameras`) and keeps one
   worker thread per camera. New cameras get a worker, deleted cameras lose theirs. If the Backend is down, the running
   workers keep going.
2. A worker reads the camera's RTSP stream from MediaMTX (over TCP) and analyses `PROCESS_FPS` frames per second. The other
   frames are read and dropped, so no queue builds up.
3. A frame is scaled down, turned gray and blurred, then compared with a background that adapts slowly. When enough
   pixels differ for a few frames in a row, motion is confirmed.
4. While there is motion, the worker looks for a cat every `CAT_CHECK_SECONDS`. All cameras share one model.
5. A cat found within `CAT_WAIT_SECONDS` becomes a `cat` event. Otherwise the first frame of the motion becomes a
   `motion` event. Each has a JPEG snapshot and is sent with `POST /api/v1/internal/events` (see
   `docs/api/backend-v1.md`).
6. After a `motion` event the camera creates no new `motion` event for `EVENT_COOLDOWN_SECONDS`, but a cat that shows up
   later in the same motion is still reported. After a `cat` event it creates no event at all for that time.
7. Events are sent from a separate thread, so a slow Backend never stalls frame reading. A failed send is retried twice
   if the failure may pass (network, 5xx), and dropped otherwise.

## Behaviour worth knowing

- **Motion, not presence.** The background adapts, so an object that stops moving fades into it. With the default
  settings a strongly contrasting object disappears after roughly 15 to 20 seconds of standing still, and the motion ends.
- **A cat that sits still is not reported.** The model is used only while something moves.
- **A failing model does not stop motion events.** The error is logged. A missing model file stops the worker at start.
- **With `EVENT_COOLDOWN_SECONDS=0`** a visible cat creates an event on every look.
- **Memory:** the model takes roughly 400 MB.
- **Whole picture changes** (lights, exposure, a restarted stream) make the worker relearn the background. They never
  create an event.
- **A camera without a stream** (registered but not connected) is retried with a growing delay, 1 s up to 30 s. Only the
  first failure of a series is logged as a warning.
- **The pause between events is kept across reconnects**, and it is lost when the worker restarts.
- The Backend deletes events older than `EVENT_RETENTION_DAYS` (7 by default) with their snapshots.

## Settings

All settings are environment variables of the `ai-worker` container. In Compose they come from `.env`, an empty value
means the default.

| Variable | Default | Meaning |
|---|---|---|
| `BACKEND_URL` | set by Compose | Backend address inside the Docker network |
| `INTERNAL_TOKEN` | from `.env` | internal service token, never logged |
| `AI_WORKER_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL` (the container sees it as `LOG_LEVEL`) |
| `PROCESS_FPS` | `5` | frames analysed per second, above 0 and at most 30 |
| `EVENT_COOLDOWN_SECONDS` | `30` | pause between events of one camera, `0` turns it off |
| `CAMERA_REFRESH_SECONDS` | `60` | how often the camera list is fetched |
| `STREAM_TIMEOUT_SECONDS` | `10` | opening a stream and waiting for a frame give up after this |
| `MOTION_WIDTH` | `320` | frames are scaled to this width before they are compared |
| `MOTION_BLUR_KERNEL` | `5` | odd blur size that hides sensor noise |
| `MOTION_ALPHA` | `0.02` | share of each frame blended into the background, higher forgets faster |
| `MOTION_THRESHOLD` | `25` | brightness difference (1 to 255) for a pixel to count as changed |
| `MOTION_MIN_AREA_PERCENT` | `0.5` | percent of changed pixels at which a frame counts as moving |
| `MOTION_MAX_AREA_PERCENT` | `50` | above this percent the picture is treated as a scene change |
| `MOTION_CONFIRM_FRAMES` | `3` | moving frames in a row that confirm motion |
| `MOTION_RELEASE_FRAMES` | `5` | quiet frames in a row that end motion |
| `CAT_DETECTION` | `on` | `off` reports motion only and does not load the model |
| `CAT_THRESHOLD` | `0.5` | lowest score that counts as a cat, above 0 and below 1 |
| `CAT_CHECK_SECONDS` | `0.5` | pause between two looks for a cat |
| `CAT_WAIT_SECONDS` | `2` | how long a motion event waits for a cat, 0 to 60 |
| `CAT_MODEL_PATH` | `/models/rfdetr_nano.onnx` | model file, set it only to run the worker outside Docker |

An invalid value stops the worker at start with a message that names the variable.

## Running

```powershell
docker compose up -d --build ai-worker
```

```powershell
docker compose logs -f ai-worker
```

To get motion without a real camera, start the simulator with a moving scene: put `SIM_PATTERN=motion` in `.env` and run

```powershell
docker compose --profile sim up -d --build camera-sim
```

In this mode the picture is still and a red box crosses it for 6 seconds out of every 20. The default `testsrc2` picture
moves all the time and is useless for motion detection.

To test cat detection, put a video of a cat into the `sim-media` directory in the repository root (Git ignores it), set
`SIM_VIDEO=<file name>` in `.env` and start the simulator with the same command. The camera should stand still in the
video: when the whole picture moves, it is treated as a scene change.

## Tuning

Every event is logged with the share of the picture that changed. Use it to set the limits:

- False events from noise, lights or curtains: raise `MOTION_MIN_AREA_PERCENT` or `MOTION_THRESHOLD`.
- A small or slow pet is missed: lower `MOTION_MIN_AREA_PERCENT`, or raise `MOTION_WIDTH` so a small object covers more
  pixels.
- Motion ends while the pet is still in the room: lower `MOTION_ALPHA`, the background then forgets more slowly.
- A cat is reported as motion: lower `CAT_THRESHOLD` or raise `CAT_WAIT_SECONDS`. Other things are reported as a cat: raise
  `CAT_THRESHOLD`. The score of every cat is logged.
- Too many events: raise `EVENT_COOLDOWN_SECONDS`.

The values must be tuned on the real camera. The defaults were checked only on the simulator.

## Development

```powershell
cd ai-worker
```

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
pip install -r requirements-dev.txt
```

```powershell
pytest
```

```powershell
ruff check .
```

Code layout: `app/config.py` (settings), `app/preprocess.py` and `app/detector.py` (motion detection, no I/O),
`app/cat_detector.py` (the cat model),
`app/frame_source.py` (OpenCV stream reader), `app/camera_worker.py` (one camera), `app/supervisor.py` (one worker per
camera), `app/sender.py` and `app/backend_client.py` (events to the Backend), `app/main.py` (entry point).
