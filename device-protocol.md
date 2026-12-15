# Video Device Protocol, v0 (Draft — Pending Hardware Testing)

- The device initiates the connection: `ws://<server>:8765/ws/device/<camera_id>`
- `camera_id`: `[a-z0-9_-]`, 1–32 characters
- Header: `Authorization: Bearer <device_token>`
- One binary message = one complete JPEG frame (starting with `FF D8`), maximum size: 1 MiB
- Resolution must remain unchanged during a connection; reconnect to change it
- If no frames are received for 10 seconds, the server closes the connection
- A new connection using the same `camera_id` replaces the existing one
- Reconnection: delay of 1, 2, 4 ... up to 30 seconds

| Close Code | Reason |
|---|---|
| 1001 | No frames received |
| 1003 | Not a JPEG |
| 1008 | Invalid path or token |
| 1011 | Encoder failure |
| 1012 | Replaced by a new connection |

**v0 Limitations:** No TLS (local network only), one shared token.

Registration and commands will use a separate channel through the Backend.