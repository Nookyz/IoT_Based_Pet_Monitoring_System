from collections import Counter
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import as_utc
from app.models.event import Event


def count_events(db: Session, *, camera_id: str | None, days: int, zone: ZoneInfo, now: datetime) -> tuple[dict[date, Counter], list[Counter]]:
    """Count events by type for each of the last `days` calendar days (today included) and for each hour of the day.

    Days and hours are those of the given timezone. The grouping is done here and not in SQL, because daylight saving
    time and the test database need no special cases this way. Only two small columns are read.
    """
    today = now.astimezone(zone).date()
    by_day = {today - timedelta(days=back): Counter() for back in range(days - 1, -1, -1)}
    by_hour = [Counter() for _ in range(24)]

    start = datetime.combine(min(by_day), time.min, zone)
    query = select(Event.type, Event.occurred_at).where(Event.occurred_at >= as_utc(start))
    if camera_id is not None:
        query = query.where(Event.camera_id == camera_id)
    for event_type, occurred_at in db.execute(query):
        local = as_utc(occurred_at).astimezone(zone)
        # An event from the future (a wrong clock) belongs to no day.
        if local.date() in by_day:
            by_day[local.date()][event_type] += 1
            by_hour[local.hour][event_type] += 1
    return by_day, by_hour
