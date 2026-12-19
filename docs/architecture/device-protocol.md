# Device video protocol, v0 (draft until tested on hardware)

- The device opens the connection: `ws://<server>:8765/ws/device/<camera_id>`.
- `camera_id`: `[a-z0-9_-]`, 1 to 32 characters. It is the same id the camera was registered with in the Backend.
- Header: `Authorization: Bearer <camera_token>`. The token is returned once when the camera is registered
  (`POST /api/v1/cameras`). Ingest verifies it through the Backend; the device never talks to the Backend for video.
- One binary message is one complete JPEG (starts with FF D8), at most 1 MiB.
- The resolution must not change within a connection. Reconnect to change it.
- No frames for 10 s: the server closes the connection.
- A new connection with the same `camera_id` replaces the old one.
- Reconnect delays: 1, 2, 4 ... up to 30 s (`firmware/include/config/app_config.hpp`).

| Close code | Reason |
|---|---|
| 1001 | no frames received |
| 1003 | message is not a JPEG |
| 1008 | bad path, missing or invalid token, or the Backend is unavailable |
| 1011 | encoder failure |
| 1012 | replaced by a new connection |

The WebSocket handshake is accepted before the token is checked, so a rejected device sees an
immediate close with code 1008, not an HTTP error.

Limitations of v0: no TLS (local network only), no token rotation, the device cannot distinguish
"wrong token" from "Backend unavailable".
Registration of the device itself and commands go through a separate channel via the Backend (not written yet).
