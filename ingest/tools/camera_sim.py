"""ESP32 simulator: sends a test picture using the device protocol.

SIM_PATTERN selects the picture:
  testsrc2 (default): the ffmpeg test pattern, something moves in every frame all the time.
  motion: a still gray scene with sensor-like noise. A red box crosses it during the last
          SIM_MOTION_DURATION seconds of every SIM_MOTION_PERIOD seconds. Use it to test motion detection.
"""

import asyncio
import os

from websockets.asyncio.client import connect

URL = os.environ.get("INGEST_URL", "ws://ingest:8765/ws/device/sim-01")
TOKEN = os.environ.get("CAMERA_TOKEN", "")
FPS = int(os.environ.get("SIM_FPS", "15"))
SIZE = os.environ.get("SIM_SIZE", "640x480")
PATTERN = os.environ.get("SIM_PATTERN", "testsrc2")
MOTION_PERIOD = float(os.environ.get("SIM_MOTION_PERIOD", "20"))
MOTION_DURATION = float(os.environ.get("SIM_MOTION_DURATION", "6"))


def video_source() -> str:
    """Return the ffmpeg lavfi graph that produces the simulated picture."""
    if PATTERN == "testsrc2":
        return f"testsrc2=size={SIZE}:rate={FPS}"
    if PATTERN != "motion":
        raise SystemExit(f"Unknown SIM_PATTERN {PATTERN!r}: use testsrc2 or motion")
    if not 0 < MOTION_DURATION < MOTION_PERIOD:
        raise SystemExit(
            "SIM_MOTION_DURATION must be positive and shorter than SIM_MOTION_PERIOD"
        )
    start = MOTION_PERIOD - MOTION_DURATION
    # The box is drawn only inside the motion window and crosses the picture left to right.
    progress = f"(mod(t,{MOTION_PERIOD})-{start})/{MOTION_DURATION}"
    return (
        f"color=c=0x404040:size={SIZE}:rate={FPS}[bg];"
        f"color=c=0xe04040:size=96x96:rate={FPS}[box];"
        f"[bg][box]overlay=x='{progress}*(main_w+overlay_w)-overlay_w'"
        f":y='(main_h-overlay_h)/2'"
        f":enable='gte(mod(t,{MOTION_PERIOD}),{start})',"
        "noise=alls=4:allf=t"
    )


def ffmpeg_command() -> list[str]:
    return [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-re",
        "-f",
        "lavfi",
        "-i",
        video_source(),
        "-pix_fmt",
        "yuvj420p",
        "-q:v",
        "6",
        "-f",
        "mjpeg",
        "pipe:1",
    ]


async def main() -> None:
    if not TOKEN:
        raise SystemExit(
            "CAMERA_TOKEN is empty: register the camera and set SIM_CAMERA_TOKEN in .env"
        )
    proc = await asyncio.create_subprocess_exec(
        *ffmpeg_command(), stdout=asyncio.subprocess.PIPE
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
        # Not wait(): it never returns while unread output is left in the pipe, and Docker
        # restarts the simulator only when it exits.
        await proc.communicate()


if __name__ == "__main__":
    asyncio.run(main())
