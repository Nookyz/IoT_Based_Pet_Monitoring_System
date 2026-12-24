# Backend API v1

Base path: `/api/v1`. Interactive reference while the server runs: `http://localhost:8000/docs`.

## Roles and tokens

| Role | Header | Used by | Notes |
|---|---|---|---|
| admin | `Authorization: Bearer <ADMIN_TOKEN>` | a human or the frontend | temporary until user accounts exist |
| internal | `Authorization: Bearer <INTERNAL_TOKEN>` | ingest, the AI worker | never given to devices or the browser |
| camera | token returned at registration | the ESP32, checked by ingest | only a SHA-256 hash is stored |

Errors use `{"detail": "..."}`. Missing or wrong tokens give `401`.

Timestamps are UTC, ISO 8601 with a `Z` suffix (`2026-12-19T10:15:30Z`). A timestamp without a timezone is rejected with `422`.

## Endpoints

| Method | Path | Auth | Result |
|---|---|---|---|
| GET | `/health` | none | `{"status": "ok"}` |
| POST | `/cameras` | admin | `201`, camera with `token` (shown once). `409` if the id exists, `422` if invalid |
| GET | `/cameras` | admin | list of cameras |
| GET | `/cameras/{id}` | admin | one camera, `404` if missing |
| DELETE | `/cameras/{id}` | admin | `204`, the camera token stops working, its events and snapshots are deleted |
| POST | `/internal/device-auth` | internal | `200 {"camera_id": ...}` or `401` |
| GET | `/internal/cameras` | internal | cameras for the AI worker, see below |
| POST | `/internal/cameras/seen` | internal | `204`, see [Camera status](#camera-status) |
| POST | `/internal/events` | internal | `201`, the created event. See [Events](#events) |
| GET | `/events` | admin | page of events, newest first |
| GET | `/events/stats` | admin | counts per day and per hour, see [Statistics](#statistics) |
| GET | `/events/{id}` | admin | one event, `404` if missing |
| GET | `/events/{id}/snapshot` | admin | `image/jpeg`, `404` if the event or its snapshot is missing |
| GET | `/pets` | admin | list of pets, oldest first. See [Pets](#pets) |
| POST | `/pets` | admin | `201`, the new pet |
| PATCH | `/pets/{id}` | admin | the renamed pet |
| DELETE | `/pets/{id}` | admin | `204`, its photo is deleted too |
| PUT | `/pets/{id}/photo` | admin | the pet. `413` if the photo is too large, `422` if it is not a JPEG |
| GET | `/pets/{id}/photo` | admin | `image/jpeg`, `404` if there is no photo |

Camera body: `{"id": "<[a-z0-9_-]{1,32}>", "name": "<1..100 chars>"}`.

Camera response:

```json
{
  "id": "sim-01",
  "name": "Simulator",
  "created_at": "2026-12-18T20:09:51Z",
  "last_seen_at": "2026-12-24T10:00:00Z",
  "online": true,
  "stream": {
    "webrtc_url": "http://localhost:8889/sim-01",
    "rtsp_url": "rtsp://mediamtx:8554/sim-01"
  }
}
```

`rtsp_url` is only reachable inside the Docker network and is meant for the AI worker.

`GET /internal/cameras` is how the AI worker learns which streams to read. It returns a plain list, oldest camera
first, with nothing but the id and the in-network RTSP address:

```json
[{"id": "sim-01", "rtsp_url": "rtsp://mediamtx:8554/sim-01"}]
```

### Camera status

- `last_seen_at`: when ingest last reported video from the camera, by the Backend clock. `null` if it never sent any.
- `online`: `last_seen_at` is at most 30 seconds old. It is computed for every response.

Every 10 seconds ingest calls `POST /internal/cameras/seen` with the cameras that sent at least one valid frame since the
previous report, at most 1000 ids. It sends nothing if there were none. Ids that are not registered are ignored.

```json
{"camera_ids": ["sim-01"]}
```

A camera that stops is shown as offline after up to about 40 seconds. Reasons:
`docs/architecture/decisions/0001-camera-status.md`.

## Events

An event records that something was detected on a camera. A new type is a contract change: this
document, the Backend, the AI worker and the tests change together.

| Type | Meaning |
|---|---|
| `motion` | something moved, and no cat was recognized |
| `cat` | a cat was recognized while something moved. The snapshot is the frame it was recognized in |

Event response:

```json
{
  "id": 42,
  "camera_id": "sim-01",
  "type": "motion",
  "occurred_at": "2026-12-19T10:15:30Z",
  "created_at": "2026-12-19T10:15:31Z",
  "snapshot_url": "/api/v1/events/42/snapshot"
}
```

- `id` is an integer assigned by the Backend.
- `occurred_at` is when the AI worker saw the event, `created_at` is when the Backend stored it.
- `snapshot_url` is a path on the same host, or `null` if the event has no snapshot.

### Create an event (AI worker)

`POST /internal/events`, `multipart/form-data`:

| Field | Required | Notes |
|---|---|---|
| `camera_id` | yes | id of a registered camera |
| `type` | yes | `motion` or `cat` |
| `occurred_at` | yes | timestamp with timezone |
| `snapshot` | no | one JPEG file, up to 1 MiB |

Results:

| Status | When |
|---|---|
| `201` | the event is stored, body is the event response |
| `401` | missing or wrong internal token |
| `404` | `camera_id` is not registered |
| `413` | the snapshot is larger than 1 MiB |
| `422` | a field is missing or invalid, `type` is unknown, or the snapshot is not a JPEG (it must start with `FF D8 FF`) |

The Backend does not deduplicate: creating the same event twice stores two events. The AI worker is responsible for
not sending duplicates. If storing the snapshot or the database row fails, nothing is kept and the response is `500`.

### List events

`GET /events`, query parameters, all optional:

| Parameter | Notes |
|---|---|
| `camera_id` | only events of this camera. An unknown id gives an empty list, not `404` |
| `type` | only events of this type |
| `since` | `occurred_at >= since` |
| `until` | `occurred_at < until` |
| `limit` | 1..100, default 50 |
| `cursor` | opaque value from the previous page |

Order: `occurred_at` descending, then `id` descending. Response:

```json
{
  "items": [],
  "next_cursor": null
}
```

`next_cursor` is `null` on the last page. An invalid `since`, `until`, `limit`, `type` or `cursor` gives `422`.

In a query string `+` means a space, so a timezone offset such as `+02:00` has to be sent as `%2B02:00`.

### Retention

Cleanup runs when the Backend starts and then once an hour, by `occurred_at`:

- older than `EVENT_RETENTION_DAYS` (default 90, `0` keeps them forever): the event and its snapshot are deleted, the
  event answers `404`;
- older than `SNAPSHOT_RETENTION_DAYS` (default 7, `0` keeps them as long as the event): only the snapshot is deleted and
  `snapshot_url` becomes `null`.

### Statistics

`GET /events/stats`, query parameters, all optional:

| Parameter | Notes |
|---|---|
| `days` | 1..365, default 7. Calendar days, today is the last one |
| `tz` | IANA timezone name, default `UTC`. An unknown name gives `422` |
| `camera_id` | only events of this camera. An unknown id gives zeros, not `404` |

```json
{
  "days": [{"date": "2026-12-25", "motion": 3, "cat": 5}],
  "hours": [{"motion": 0, "cat": 1}],
  "retention_days": 90
}
```

- `days`: oldest first, days without events included. `hours`: 24 items, the hours of the day summed over the period.
- `retention_days`: `EVENT_RETENTION_DAYS`, `null` if events are kept forever. Older days are empty because their events
  were deleted.

### Snapshots in the browser

`GET /events/{id}/snapshot` requires the `Authorization` header, and an `<img src>` tag cannot send it. The frontend has
to fetch the snapshot with the header, turn the response into a blob and show it through an object URL.

The snapshot response has `Cache-Control: private, max-age=86400`: a snapshot never changes.

## Pets

```json
{
  "id": 1,
  "name": "Yuzik",
  "created_at": "2026-12-25T10:00:00Z",
  "photo_updated_at": "2026-12-25T10:01:00Z"
}
```

- `POST` and `PATCH` take `{"name": "<1..50 chars>"}`. Names do not have to be unique.
- `photo_updated_at` is `null` if there is no photo. It changes with every new photo.
- `PUT /pets/{id}/photo` is `multipart/form-data` with one JPEG of up to 1 MiB in the field `photo`.
- An unknown id gives `404`.

Events are not linked to pets: the AI worker recognizes a cat, not which cat. The frontend shows the name of the pet
instead of "Cat" when exactly one pet exists.

## Not implemented yet

Camera telemetry, WebSocket updates, user accounts, token rotation.
