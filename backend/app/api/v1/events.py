from datetime import datetime
from pathlib import Path as FilePath
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import SettingsDep, require_admin
from app.db.session import get_db
from app.schemas.event import EventPage, EventRead, EventType
from app.services import event_service

router = APIRouter(
    prefix="/events", tags=["events"], dependencies=[Depends(require_admin)]
)

DbDep = Annotated[Session, Depends(get_db)]
# Event ids are a 32-bit integer column, a larger number would fail in the database.
EventIdPath = Annotated[int, Path(ge=1, le=2_147_483_647)]


def _require_aware(value: datetime | None, name: str) -> None:
    if value is not None and value.tzinfo is None:
        raise HTTPException(422, f"{name} must include a timezone")


@router.get("", response_model=EventPage)
def list_events(
    db: DbDep,
    camera_id: Annotated[str | None, Query(max_length=32)] = None,
    event_type: Annotated[EventType | None, Query(alias="type")] = None,
    since: datetime | None = None,
    until: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> EventPage:
    """Events, newest first. `since` is inclusive, `until` is exclusive."""
    _require_aware(since, "since")
    _require_aware(until, "until")
    try:
        events, next_cursor = event_service.list_events(
            db,
            camera_id=camera_id,
            event_type=event_type,
            since=since,
            until=until,
            limit=limit,
            cursor=cursor,
        )
    except event_service.InvalidCursorError:
        raise HTTPException(422, "Invalid cursor") from None
    return EventPage(
        items=[EventRead.from_event(event) for event in events], next_cursor=next_cursor
    )


@router.get("/{event_id}", response_model=EventRead)
def get_event(event_id: EventIdPath, db: DbDep) -> EventRead:
    event = event_service.get_event(db, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return EventRead.from_event(event)


@router.get("/{event_id}/snapshot")
def get_snapshot(
    event_id: EventIdPath, db: DbDep, settings: SettingsDep
) -> FileResponse:
    event = event_service.get_event(db, event_id)
    path = (
        event_service.snapshot_file(FilePath(settings.snapshots_dir), event)
        if event is not None
        else None
    )
    if path is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Snapshot not found")
    # A snapshot never changes, but it needs the admin token, so only the browser may cache it.
    return FileResponse(
        path,
        media_type="image/jpeg",
        headers={"Cache-Control": "private, max-age=86400"},
    )
