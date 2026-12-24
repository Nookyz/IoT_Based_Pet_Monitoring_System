import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Event as StopSignal

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models.event import Event

logger = logging.getLogger(__name__)

INTERVAL_SECONDS = 3600
# Small transactions, so a large backlog never blocks the table for long.
BATCH_SIZE = 500


def _delete_snapshot(root: Path, relative: str) -> None:
    path = (root / relative).resolve()
    # The path comes from our own database, the check is a second line of defence.
    if not path.is_relative_to(root):
        logger.warning("Snapshot path is outside the snapshots directory: %s", relative)
        return
    try:
        path.unlink(missing_ok=True)
    except OSError as exc:
        logger.warning("Could not delete %s: %s", path, exc)


def delete_events_before(db: Session, snapshots_dir: Path, cutoff: datetime, stop: StopSignal | None = None) -> int:
    """Delete events that occurred before the cutoff, with their snapshots. Returns the number of events."""
    root = snapshots_dir.resolve()
    deleted = 0
    while stop is None or not stop.is_set():
        rows = db.execute(select(Event.id, Event.snapshot_path).where(Event.occurred_at < cutoff).order_by(Event.occurred_at, Event.id).limit(BATCH_SIZE)).all()
        if not rows:
            break
        db.execute(delete(Event).where(Event.id.in_([row.id for row in rows])))
        db.commit()
        # After the commit, so a failure here leaves harmless orphan files and never events without files.
        for row in rows:
            if row.snapshot_path is not None:
                _delete_snapshot(root, row.snapshot_path)
        deleted += len(rows)
    return deleted


def delete_snapshots_before(db: Session, snapshots_dir: Path, cutoff: datetime, stop: StopSignal | None = None) -> int:
    """Delete the snapshots of events that occurred before the cutoff and keep the events. Returns the number of snapshots."""
    root = snapshots_dir.resolve()
    deleted = 0
    query = select(Event.id, Event.snapshot_path).where(Event.occurred_at < cutoff, Event.snapshot_path.is_not(None))
    while stop is None or not stop.is_set():
        rows = db.execute(query.order_by(Event.occurred_at, Event.id).limit(BATCH_SIZE)).all()
        if not rows:
            break
        db.execute(update(Event).where(Event.id.in_([row.id for row in rows])).values(snapshot_path=None))
        db.commit()
        for row in rows:
            _delete_snapshot(root, row.snapshot_path)
        deleted += len(rows)
    return deleted


def run_retention(
    session_factory: Callable[[], Session],
    snapshots_dir: Path,
    event_days: int,
    snapshot_days: int,
    stop: StopSignal,
    interval_seconds: float = INTERVAL_SECONDS,
) -> None:
    """Clean up now and then once per interval until stopped. A period of 0 days turns its part off. A failed run is logged and retried at the next one."""
    while not stop.is_set():
        try:
            with session_factory() as db:
                now = datetime.now(UTC)
                if event_days:
                    deleted = delete_events_before(db, snapshots_dir, now - timedelta(days=event_days), stop)
                    if deleted:
                        logger.info("Deleted %d events older than %d days", deleted, event_days)
                if snapshot_days:
                    deleted = delete_snapshots_before(db, snapshots_dir, now - timedelta(days=snapshot_days), stop)
                    if deleted:
                        logger.info("Deleted %d snapshots older than %d days", deleted, snapshot_days)
        except Exception:
            logger.exception("Event cleanup failed")
        stop.wait(interval_seconds)
