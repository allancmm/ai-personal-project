from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.features.message_triage.schemas import Intent

REVIEW_ALL_OR_NOTHING = (
    "(reviewed_at IS NULL AND reviewed_intent IS NULL AND reviewed_is_heat_case IS NULL AND sent_reply IS NULL)"
    " OR (reviewed_at IS NOT NULL AND reviewed_intent IS NOT NULL AND reviewed_is_heat_case IS NOT NULL"
    " AND sent_reply IS NOT NULL)"
)


class TriagedMessageRecord(Base):
    __tablename__ = "triaged_messages"
    __table_args__ = (CheckConstraint(REVIEW_ALL_OR_NOTHING, name="ck_triaged_messages_review_complete"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    message: Mapped[str] = mapped_column(Text)
    customer_name: Mapped[str | None] = mapped_column(String(200))
    intent: Mapped[Intent] = mapped_column(String(32))
    is_heat_case: Mapped[bool]
    suggested_reply: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    reviewed_intent: Mapped[Intent | None] = mapped_column(String(32))
    reviewed_is_heat_case: Mapped[bool | None]
    sent_reply: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
