"""PetWatcher ingest: JPEG frames over WebSocket → FFmpeg (H.264) → MediaMTX (RTSP)."""

import asyncio
import hmac
import logging
import os
import re

from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

TOKEN = os.environ.get("DEVICE_TOKEN", "")
RTSP_URL = os.environ.get("RTSP_URL", "rtsp://mediamtx:8554")
PORT = int(os.environ.get("INGEST_PORT", "8765"))
FPS = int(os.environ.get("OUTPUT_FPS", "24"))
IDLE_TIMEOUT = 10  # секунд без кадров
PATH_RE = re.compile(r"^/ws/device/([a-z0-9_-]{1,32})$")

log = logging.getLogger("ingest")
active: dict[str, ServerConnection] = {}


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


async def receive(ws: ServerConnection, queue: asyncio.Queue[bytes]) -> None:
    while True:
        frame = await asyncio.wait_for(ws.recv(), IDLE_TIMEOUT)
        if not isinstance(frame, bytes) or not frame.startswith(b"\xff\xd8"):
            await ws.close(1003, "expected JPEG binary message")
            return
        if queue.full():  # кодировщик не успевает: отбрасываем старый кадр
            queue.get_nowait()
        queue.put_nowait(frame)


async def handle(ws: ServerConnection) -> None:
    match = PATH_RE.match(ws.request.path)
    auth = ws.request.headers.get("Authorization", "")
    if not match or not hmac.compare_digest(auth.encode(), f"Bearer {TOKEN}".encode()):
        await ws.close(1008, "unauthorized")
        return
    camera_id = match.group(1)

    if old := active.get(camera_id):  # переподключение после обрыва Wi-Fi
        await old.close(1012, "replaced")
    active[camera_id] = ws
    log.info("camera %s connected", camera_id)

    proc = await asyncio.create_subprocess_exec(
        *ffmpeg_cmd(camera_id), stdin=asyncio.subprocess.PIPE
    )
    queue: asyncio.Queue[bytes] = asyncio.Queue(maxsize=2)
    tasks = [
        asyncio.create_task(feed(queue, proc)),
        asyncio.create_task(receive(ws, queue)),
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
    if not TOKEN:
        raise SystemExit("DEVICE_TOKEN is not set")
    async with serve(handle, "0.0.0.0", PORT, max_size=1024 * 1024) as server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
