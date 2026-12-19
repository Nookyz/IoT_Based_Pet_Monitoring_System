"""ESP32 simulator: sends a test pattern using the device protocol."""

import asyncio
import os

from websockets.asyncio.client import connect

URL = os.environ.get("INGEST_URL", "ws://ingest:8765/ws/device/sim-01")
TOKEN = os.environ.get("CAMERA_TOKEN", "")
FPS = int(os.environ.get("SIM_FPS", "15"))
SIZE = os.environ.get("SIM_SIZE", "640x480")


async def main() -> None:
    if not TOKEN:
        raise SystemExit(
            "CAMERA_TOKEN is empty: register the camera and set SIM_CAMERA_TOKEN in .env"
        )
    proc = await asyncio.create_subprocess_exec(
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-re",
        "-f",
        "lavfi",
        "-i",
        f"testsrc2=size={SIZE}:rate={FPS}",
        "-pix_fmt",
        "yuvj420p",
        "-q:v",
        "6",
        "-f",
        "mjpeg",
        "pipe:1",
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        async with connect(
            URL, additional_headers={"Authorization": f"Bearer {TOKEN}"}
        ) as ws:
            print("connected", URL, flush=True)
            buf = b""
            while chunk := await proc.stdout.read(65536):
                buf += chunk
                while (end := buf.find(b"\xff\xd9")) != -1:
                    await ws.send(buf[: end + 2])
                    buf = buf[end + 2 :]
    finally:
        if proc.returncode is None:
            proc.kill()
        await proc.wait()


if __name__ == "__main__":
    asyncio.run(main())
