import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.camera import Camera
from app.models.event import Event

# Same limit as one JPEG frame in the device protocol.
MAX_SNAPSHOT_BYTES = 1024 * 1024
_JPEG_SIGNATURE = b"\xff\xd8\xff"


class UnknownCameraError(Exception):
    pass


class SnapshotTooLargeError(Exception):
    pass


class InvalidSnapshotError(Exception):
    pass


def _store_snapshot(snapshots_dir: Path, camera_id: str, data: bytes) -> str:
    """Write a snapshot to disk and return its path relative to snapshots_dir."""
    relative = f"{camera_id}/{uuid.uuid4().hex}.jpg"
    path = snapshots_dir / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        path.write_bytes(data)
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return relative


def create_event(
    db: Session,
    snapshots_dir: Path,
    camera_id: str,
    event_type: str,
    occurred_at: datetime,
    snapshot: bytes | None,
) -> Event:
    """Store an event and its optional snapshot. On any failure nothing is kept."""
    if db.get(Camera, camera_id) is None:
        raise UnknownCameraError(camera_id)
    if snapshot is not None:
        if len(snapshot) > MAX_SNAPSHOT_BYTES:
            raise SnapshotTooLargeError
        if not snapshot.startswith(_JPEG_SIGNATURE):
            raise InvalidSnapshotError

    snapshot_path = (
        _store_snapshot(snapshots_dir, camera_id, snapshot)
        if snapshot is not None
        else None
    )
    event = Event(
        camera_id=camera_id,
        type=event_type,
        occurred_at=occurred_at.astimezone(UTC),
        snapshot_path=snapshot_path,
    )
    db.add(event)
    try:
        db.commit()
    except Exception:
        db.rollback()
        if snapshot_path is not None:
            (snapshots_dir / snapshot_path).unlink(missing_ok=True)
        raise
    db.refresh(event)
    return event
