from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import SettingsDep, require_internal
from app.db.session import get_db
from app.schemas.camera import (
    CAMERA_ID_PATTERN,
    CamerasSeen,
    DeviceAuthRequest,
    DeviceAuthResponse,
    InternalCameraRead,
)
from app.schemas.event import EventRead, EventType
from app.services import camera_service, event_service
from app.services.stream_service import build_stream_info

# For services inside the Docker network only. Do not publish through Nginx.
router = APIRouter(prefix="/internal", tags=["internal"], dependencies=[Depends(require_internal)])


@router.post("/device-auth", response_model=DeviceAuthResponse)
def device_auth(body: DeviceAuthRequest, db: Annotated[Session, Depends(get_db)]) -> DeviceAuthResponse:
    """Check a camera token for the ingest service. The token goes in the body to keep it out of URLs."""
    if not camera_service.verify_device_token(db, body.camera_id, body.token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid camera credentials")
    return DeviceAuthResponse(camera_id=body.camera_id)


@router.get("/cameras", response_model=list[InternalCameraRead])
def list_cameras(db: Annotated[Session, Depends(get_db)], settings: SettingsDep) -> list[InternalCameraRead]:
    """Cameras the AI worker should watch: the id and the in-network RTSP address, nothing else."""
    return [InternalCameraRead(id=camera.id, rtsp_url=build_stream_info(camera.id, settings).rtsp_url) for camera in camera_service.list_cameras(db)]


@router.post("/cameras/seen", status_code=status.HTTP_204_NO_CONTENT)
def cameras_seen(body: CamerasSeen, db: Annotated[Session, Depends(get_db)]) -> None:
    """Ingest reports which cameras are sending video. The camera status is derived from it."""
    camera_service.mark_seen(db, body.camera_ids, datetime.now(UTC))


@router.post("/events", response_model=EventRead, status_code=status.HTTP_201_CREATED)
def create_event(
    camera_id: Annotated[str, Form(pattern=CAMERA_ID_PATTERN)],
    event_type: Annotated[EventType, Form(alias="type")],
    occurred_at: Annotated[datetime, Form()],
    db: Annotated[Session, Depends(get_db)],
    settings: SettingsDep,
    snapshot: Annotated[UploadFile | None, File()] = None,
) -> EventRead:
    """Store an event from the AI worker, with an optional JPEG snapshot of up to 1 MiB."""
    if occurred_at.tzinfo is None:
        raise HTTPException(422, "occurred_at must include a timezone")
    # One byte more than the limit is enough to detect an oversized file.
    data = snapshot.file.read(event_service.MAX_SNAPSHOT_BYTES + 1) if snapshot is not None else None
    try:
        event = event_service.create_event(db, Path(settings.snapshots_dir), camera_id, event_type, occurred_at, data)
    except event_service.UnknownCameraError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera not found") from None
    except event_service.SnapshotTooLargeError:
        raise HTTPException(413, "Snapshot is larger than 1 MiB") from None
    except event_service.InvalidSnapshotError:
        raise HTTPException(422, "Snapshot is not a JPEG") from None
    return EventRead.from_event(event)
