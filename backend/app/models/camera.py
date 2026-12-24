from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Camera(Base):
    __tablename__ = "cameras"

    # Also the stream path in MediaMTX, so it follows the device protocol rules.
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    token_hash: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # When ingest last reported a frame from this camera, by the Backend clock. None: never.
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
