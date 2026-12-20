import base64
import logging
import uuid
from datetime import datetime
from pathlib import Path

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.timeutil import as_utc
from app.models.camera import Camera
from app.models.event import Event

logger = logging.getLogger(__name__)

# Same limit as one JPEG frame in the device protocol.
MAX_SNAPSHOT_BYTES = 1024 * 1024
_JPEG_SIGNATURE = b"\xff\xd8\xff"
# Event ids are a 32-bit integer column.
_MAX_EVENT_ID = 2_147_483_647


class UnknownCameraError(Exception):
    pass


class SnapshotTooLargeError(Exception):
    pass


class InvalidSnapshotError(Exception):
    pass


class InvalidCursorError(Exception):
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
        occurred_at=as_utc(occurred_at),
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


def get_event(db: Session, event_id: int) -> Event | None:
    return db.get(Event, event_id)


def snapshot_file(snapshots_dir: Path, event: Event) -> Path | None:
    """Return the snapshot file of an event, or None if it has none or the file is gone from the disk."""
    if event.snapshot_path is None:
        return None
    root = snapshots_dir.resolve()
    path = (root / event.snapshot_path).resolve()
    # The path comes from our own database, the check is a second line of defence.
    if not path.is_relative_to(root) or not path.is_file():
        logger.warning(
            "Snapshot file of event %s is missing: %s", event.id, event.snapshot_path
        )
        return None
    return path


def encode_cursor(event: Event) -> str:
    """Opaque position of an event in the (occurred_at, id) order."""
    raw = f"{as_utc(event.occurred_at).isoformat()}|{event.id}"
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def decode_cursor(cursor: str) -> tuple[datetime, int]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode(padded.encode()).decode()
        timestamp, _, event_id = raw.partition("|")
        occurred_at = datetime.fromisoformat(timestamp)
        parsed_id = int(event_id)
    except ValueError as exc:
        raise InvalidCursorError(cursor) from exc
    if occurred_at.tzinfo is None or not 0 < parsed_id <= _MAX_EVENT_ID:
        raise InvalidCursorError(cursor)
    return as_utc(occurred_at), parsed_id


def list_events(
    db: Session,
    *,
    camera_id: str | None,
    event_type: str | None,
    since: datetime | None,
    until: datetime | None,
    limit: int,
    cursor: str | None,
) -> tuple[list[Event], str | None]:
    """One page of events, newest first. Returns the events and the cursor of the next page (None on the last)."""
    query = select(Event)
    if camera_id is not None:
        query = query.where(Event.camera_id == camera_id)
    if event_type is not None:
        query = query.where(Event.type == event_type)
    if since is not None:
        query = query.where(Event.occurred_at >= as_utc(since))
    if until is not None:
        query = query.where(Event.occurred_at < as_utc(until))
    if cursor is not None:
        cursor_at, cursor_id = decode_cursor(cursor)
        query = query.where(
            or_(
                Event.occurred_at < cursor_at,
                and_(Event.occurred_at == cursor_at, Event.id < cursor_id),
            )
        )
    # One extra row tells whether there is a next page.
    rows = list(
        db.scalars(
            query.order_by(Event.occurred_at.desc(), Event.id.desc()).limit(limit + 1)
        )
    )
    page = rows[:limit]
    next_cursor = encode_cursor(page[-1]) if len(rows) > limit else None
    return page, next_cursor
