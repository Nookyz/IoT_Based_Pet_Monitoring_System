from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

CAMERA_ID_PATTERN = r"^[a-z0-9_-]{1,32}$"

CameraId = Annotated[str, StringConstraints(pattern=CAMERA_ID_PATTERN)]


class CameraCreate(BaseModel):
    id: CameraId
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]


class StreamInfo(BaseModel):
    webrtc_url: str
    rtsp_url: str


class CameraRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    created_at: datetime
    stream: StreamInfo


class CameraRegistered(CameraRead):
    # Shown only once, in the response to registration. Only its hash is stored.
    token: str = Field(
        description="Device token. Store it now, it cannot be shown again."
    )


class DeviceAuthRequest(BaseModel):
    camera_id: CameraId
    token: Annotated[str, StringConstraints(min_length=1, max_length=256)]


class DeviceAuthResponse(BaseModel):
    camera_id: str


class InternalCameraRead(BaseModel):
    """What the AI worker needs to know about a camera. No name and no token on purpose."""

    id: str
    rtsp_url: str
