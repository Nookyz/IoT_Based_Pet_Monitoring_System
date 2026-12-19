from app.core.config import Settings
from app.schemas.camera import StreamInfo


def build_stream_info(camera_id: str, settings: Settings) -> StreamInfo:
    return StreamInfo(
        webrtc_url=f"{settings.stream_public_base.rstrip('/')}/{camera_id}",
        rtsp_url=f"{settings.rtsp_internal_base.rstrip('/')}/{camera_id}",
    )
