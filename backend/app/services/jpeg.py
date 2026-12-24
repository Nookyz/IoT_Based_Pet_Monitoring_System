"""Rules for every JPEG that the API accepts."""

# Same limit as one JPEG frame in the device protocol.
MAX_JPEG_BYTES = 1024 * 1024
_SIGNATURE = b"\xff\xd8\xff"


class JpegTooLargeError(Exception):
    pass


class NotJpegError(Exception):
    pass


def check_jpeg(data: bytes) -> None:
    if len(data) > MAX_JPEG_BYTES:
        raise JpegTooLargeError
    if not data.startswith(_SIGNATURE):
        raise NotJpegError
