from datetime import UTC, datetime
from pathlib import Path as FilePath
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app.api.deps import SettingsDep, require_admin
from app.core.timeutil import as_utc
from app.db.session import get_db
from app.models.camera import Camera
from app.schemas.camera import (
    CAMERA_ID_PATTERN,
    CameraCreate,
    CameraRead,
    CameraRegistered,
)
from app.services import camera_service
from app.services.stream_service import build_stream_info

router = APIRouter(prefix="/cameras", tags=["cameras"], dependencies=[Depends(require_admin)])

DbDep = Annotated[Session, Depends(get_db)]
CameraIdPath = Annotated[str, Path(pattern=CAMERA_ID_PATTERN)]


def _to_read(camera: Camera, settings: SettingsDep) -> CameraRead:
    return CameraRead(
        id=camera.id,
        name=camera.name,
        created_at=camera.created_at,
        last_seen_at=as_utc(camera.last_seen_at) if camera.last_seen_at is not None else None,
        online=camera_service.is_online(camera.last_seen_at, datetime.now(UTC)),
        stream=build_stream_info(camera.id, settings),
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=CameraRegistered)
def register_camera(body: CameraCreate, db: DbDep, settings: SettingsDep) -> CameraRegistered:
    try:
        camera, token = camera_service.create_camera(db, body.id, body.name)
    except camera_service.CameraExistsError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Camera id already exists") from None
    return CameraRegistered(**_to_read(camera, settings).model_dump(), token=token)


@router.get("", response_model=list[CameraRead])
def list_cameras(db: DbDep, settings: SettingsDep) -> list[CameraRead]:
    return [_to_read(camera, settings) for camera in camera_service.list_cameras(db)]


@router.get("/{camera_id}", response_model=CameraRead)
def get_camera(camera_id: CameraIdPath, db: DbDep, settings: SettingsDep) -> CameraRead:
    camera = camera_service.get_camera(db, camera_id)
    if camera is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera not found")
    return _to_read(camera, settings)


@router.delete("/{camera_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_camera(camera_id: CameraIdPath, db: DbDep, settings: SettingsDep) -> Response:
    """Delete a camera together with its events and snapshots."""
    if not camera_service.delete_camera(db, camera_id, FilePath(settings.snapshots_dir)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Camera not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
