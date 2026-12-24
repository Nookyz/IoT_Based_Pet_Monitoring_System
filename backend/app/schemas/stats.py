import datetime as dt

from pydantic import BaseModel


class EventCounts(BaseModel):
    motion: int = 0
    cat: int = 0


class DayCounts(EventCounts):
    date: dt.date


class EventStats(BaseModel):
    # Oldest day first, today is the last. Days without events are included.
    days: list[DayCounts]
    # 24 items, one per hour of the day.
    hours: list[EventCounts]
    # How long events are kept, None means forever. Days before that are empty because their events were deleted.
    retention_days: int | None
