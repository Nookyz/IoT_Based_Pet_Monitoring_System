---
paths:
  - "ai-worker/**"
---

# AI worker

Python, OpenCV. Behavior, settings, tuning and code layout: `docs/development/ai-worker.md`.

- PEP 8, type hints, lines up to 160 characters (Ruff and Black).
- Keep ingestion, preprocessing, detection, tracking and events in separate modules.
- Pure logic (detector, settings, cooldown) does no I/O and takes time as a parameter, so tests need no sleeping.
- Every setting is an environment variable validated at start. A new one also goes to `docker-compose.yml`,
  `.env.example` and the doc.
- The container runs as `nobody`, publishes no ports and gets only `INTERNAL_TOKEN`, never `ADMIN_TOKEN` or the database
  password.
- It reports `motion` and `cat`, never which cat. The model is chosen in
  `docs/architecture/decisions/0002-cat-detection-model.md`. Motion events must work without it. Default thresholds are untuned: never tried on a real camera.
- The detection model must be replaceable. Check its license first (Ultralytics YOLO is AGPL-3.0 or commercial).
- Benchmark before claiming real-time performance.
