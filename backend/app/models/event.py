from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        # Keyset pagination: newest first, for all cameras or for one camera.
        Index("ix_events_occurred_at_id", "occurred_at", "id"),
        Index("ix_events_camera_id_occurred_at_id", "camera_id", "occurred_at", "id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    camera_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("cameras.id", ondelete="CASCADE")
    )
    type: Mapped[str] = mapped_column(String(32))
    # When the AI worker saw the event. created_at is when the Backend stored it.
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Path relative to the snapshots directory, None if the event has no snapshot.
    snapshot_path: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
