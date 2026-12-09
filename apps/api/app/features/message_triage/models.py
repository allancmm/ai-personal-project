from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class TriagedMessageRecord(Base):
    __tablename__ = "triaged_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    message: Mapped[str] = mapped_column(Text)
    customer_name: Mapped[str | None] = mapped_column(String(200))
    intent: Mapped[str] = mapped_column(String(32))
    is_heat_case: Mapped[bool]
    suggested_reply: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    reviewed_intent: Mapped[str | None] = mapped_column(String(32))
    reviewed_is_heat_case: Mapped[bool | None]
    sent_reply: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
