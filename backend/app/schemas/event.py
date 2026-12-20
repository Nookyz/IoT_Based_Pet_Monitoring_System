from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator

from app.core.timeutil import as_utc
from app.models.event import Event

# A new type is a contract change: update docs/api/backend-v1.md, the AI worker and the tests together.
EventType = Literal["motion"]


class EventRead(BaseModel):
    id: int
    camera_id: str
    type: str
    occurred_at: datetime
    created_at: datetime
    snapshot_url: str | None

    @field_validator("occurred_at", "created_at")
    @classmethod
    def _to_utc(cls, value: datetime) -> datetime:
        # The API always answers in UTC, whatever the database returned.
        return as_utc(value)

    @classmethod
    def from_event(cls, event: Event) -> "EventRead":
        return cls(
            id=event.id,
            camera_id=event.camera_id,
            type=event.type,
            occurred_at=event.occurred_at,
            created_at=event.created_at,
            snapshot_url=(
                f"/api/v1/events/{event.id}/snapshot" if event.snapshot_path else None
            ),
        )


class EventPage(BaseModel):
    items: list[EventRead]
    # None on the last page.
    next_cursor: str | None
