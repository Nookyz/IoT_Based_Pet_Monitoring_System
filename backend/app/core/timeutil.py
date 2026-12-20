from datetime import UTC, datetime


def as_utc(value: datetime) -> datetime:
    """Return the value in UTC. A naive value is taken to be UTC already (SQLite drops the timezone)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
