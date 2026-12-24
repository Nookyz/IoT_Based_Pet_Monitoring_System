"""PetWatcher ingest: JPEG frames over WebSocket -> FFmpeg (H.264) -> MediaMTX (RTSP).

Camera tokens are verified by the Backend. Protocol: docs/architecture/device-protocol.md.
"""

import asyncio
import http.client
import json
import logging
import os
import re
import urllib.error
import urllib.request

from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

BACKEND_URL = os.environ.get("BACKEND_URL", "").rstrip("/")
INTERNAL_TOKEN = os.environ.get("INTERNAL_TOKEN", "")
RTSP_URL = os.environ.get("RTSP_URL", "rtsp://mediamtx:8554")
PORT = int(os.environ.get("INGEST_PORT", "8765"))
FPS = int(os.environ.get("OUTPUT_FPS", "24"))
IDLE_TIMEOUT = 10  # Seconds without frames before the connection is closed.
AUTH_TIMEOUT = 3  # Seconds to wait for the Backend.
REPORT_INTERVAL = 10  # Seconds between reports of working cameras to the Backend.
PATH_RE = re.compile(r"^/ws/device/([a-z0-9_-]{1,32})$")

log = logging.getLogger("ingest")
active: dict[str, ServerConnection] = {}
seen: set[str] = set()  # Cameras that sent a frame since the last report.


def backend_request(path: str, body: dict) -> urllib.request.Request:
    return urllib.request.Request(
        f"{BACKEND_URL}/api/v1/internal/{path}",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {INTERNAL_TOKEN}",
        },
        method="POST",
    )


def verify_with_backend(camera_id: str, token: str) -> bool:
    """Ask the Backend whether the token belongs to the camera. Fails closed on any error."""
    request = backend_request("device-auth", {"camera_id": camera_id, "token": token})
    try:
        with urllib.request.urlopen(request, timeout=AUTH_TIMEOUT) as response:
            return response.status == 200
    except urllib.error.HTTPError as error:
        if error.code != 401:
            log.warning("backend auth check failed with HTTP %s", error.code)
        return False
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        log.warning("backend auth check unavailable: %s", error)
        return False


def report_seen(camera_ids: list[str]) -> None:
    """Tell the Backend which cameras send video. A lost report is not repeated: the next one replaces it."""
    try:
        request = backend_request("cameras/seen", {"camera_ids": camera_ids})
        with urllib.request.urlopen(request, timeout=AUTH_TIMEOUT):
            pass
    except (OSError, http.client.HTTPException) as error:
        log.warning("camera status report failed: %s", error)


async def report_loop() -> None:
    while True:
        await asyncio.sleep(REPORT_INTERVAL)
        if seen:
            camera_ids = sorted(seen)
            seen.clear()
            await asyncio.to_thread(report_seen, camera_ids)


def bearer_token(header: str) -> str:
    scheme, _, value = header.partition(" ")
    return value if scheme.lower() == "bearer" else ""


def ffmpeg_cmd(camera_id: str) -> list[str]:
    return [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "warning",
        "-use_wallclock_as_timestamps",
        "1",
        "-f",
        "mjpeg",
        "-i",
        "pipe:0",
        "-vf",
        f"fps={FPS},format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-tune",
        "zerolatency",
        "-profile:v",
        "baseline",
        "-g",
        str(FPS),
        "-bf",
        "0",
        "-f",
        "rtsp",
        "-rtsp_transport",
        "tcp",
        f"{RTSP_URL}/{camera_id}",
    ]


async def feed(queue: asyncio.Queue[bytes], proc: asyncio.subprocess.Process) -> None:
    while True:
        proc.stdin.write(await queue.get())
        await proc.stdin.drain()


async def receive(
    ws: ServerConnection, camera_id: str, queue: asyncio.Queue[bytes]
) -> None:
    while True:
        frame = await asyncio.wait_for(ws.recv(), IDLE_TIMEOUT)
        if not isinstance(frame, bytes) or not frame.startswith(b"\xff\xd8"):
            await ws.close(1003, "expected JPEG binary message")
            return
        seen.add(camera_id)
        if queue.full():  # The encoder is too slow: drop the oldest frame.
            queue.get_nowait()
        queue.put_nowait(frame)


async def handle(ws: ServerConnection) -> None:
    match = PATH_RE.match(ws.request.path)
    token = bearer_token(ws.request.headers.get("Authorization", ""))
    if not match or not token:
        await ws.close(1008, "unauthorized")
        return
    camera_id = match.group(1)
    if not await asyncio.to_thread(verify_with_backend, camera_id, token):
        await ws.close(1008, "unauthorized")
        return

    if old := active.get(camera_id):  # Reconnect after a Wi-Fi drop.
        await old.close(1012, "replaced")
    active[camera_id] = ws
    log.info("camera %s connected", camera_id)

    proc = await asyncio.create_subprocess_exec(
        *ffmpeg_cmd(camera_id), stdin=asyncio.subprocess.PIPE
    )
    queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=2)
    tasks = [
        asyncio.create_task(feed(queue, proc)),
        asyncio.create_task(receive(ws, camera_id, queue)),
    ]
    try:
        done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            task.result()
    except ConnectionClosed:
        pass
    except TimeoutError:
        await ws.close(1001, "idle timeout")
    except (BrokenPipeError, ConnectionResetError):
        await ws.close(1011, "encoder failed")
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if proc.returncode is None:
            proc.kill()
        await proc.wait()
        if active.get(camera_id) is ws:
            del active[camera_id]
        log.info("camera %s disconnected", camera_id)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    if not BACKEND_URL.startswith(("http://", "https://")) or not INTERNAL_TOKEN:
        raise SystemExit("BACKEND_URL (http/https) and INTERNAL_TOKEN must be set")
    async with serve(handle, "0.0.0.0", PORT, max_size=1024 * 1024) as server:
        reporter = asyncio.create_task(report_loop())
        try:
            await server.serve_forever()
        finally:
            reporter.cancel()


if __name__ == "__main__":
    asyncio.run(main())
