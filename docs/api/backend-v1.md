# Backend API v1

Base path: `/api/v1`. Interactive reference while the server runs: `http://localhost:8000/docs`.

## Roles and tokens

| Role | Header | Used by | Notes |
|---|---|---|---|
| admin | `Authorization: Bearer <ADMIN_TOKEN>` | a human or the frontend | temporary until user accounts exist |
| internal | `Authorization: Bearer <INTERNAL_TOKEN>` | ingest, later the AI worker | never given to devices or the browser |
| camera | token returned at registration | the ESP32, checked by ingest | only a SHA-256 hash is stored |

Errors use `{"detail": "..."}`. Missing or wrong tokens give `401`.

## Endpoints

| Method | Path | Auth | Result |
|---|---|---|---|
| GET | `/health` | none | `{"status": "ok"}` |
| POST | `/cameras` | admin | `201`, camera with `token` (shown once). `409` if the id exists, `422` if invalid |
| GET | `/cameras` | admin | list of cameras |
| GET | `/cameras/{id}` | admin | one camera, `404` if missing |
| DELETE | `/cameras/{id}` | admin | `204`, the camera token stops working |
| POST | `/internal/device-auth` | internal | `200 {"camera_id": ...}` or `401` |

Camera body: `{"id": "<[a-z0-9_-]{1,32}>", "name": "<1..100 chars>"}`.

Camera response:

```json
{
  "id": "sim-01",
  "name": "Simulator",
  "created_at": "2026-12-18T20:09:51Z",
  "stream": {
    "webrtc_url": "http://localhost:8889/sim-01",
    "rtsp_url": "rtsp://mediamtx:8554/sim-01"
  }
}
```

`rtsp_url` is only reachable inside the Docker network and is meant for the AI worker.

## Not implemented yet

Events, camera status and telemetry, WebSocket updates, user accounts, token rotation.
