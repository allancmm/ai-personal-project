from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, StringConstraints

from app.features.message_triage.models import TriagedMessageRecord

Intent = Literal["book_service", "service_status", "pricing_question", "complaint", "sales_inquiry", "other"]


class TriageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    customer_name: str | None = Field(default=None, max_length=200)


class Triage(BaseModel):
    """What the LLM returns. Field descriptions are sent to the model as part of the output schema."""

    intent: Intent = Field(description="The main thing the customer wants from the dealership")
    is_heat_case: bool = Field(
        description="True when the customer is upset, threatening to leave or post a bad review, or escalating"
    )
    suggested_reply: str = Field(description="A short text reply the service advisor can send as is")


class TriageReview(BaseModel):
    """The advisor's final answer: what they confirmed or fixed, and the reply they actually sent."""

    intent: Intent
    is_heat_case: bool
    sent_reply: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class Review(TriageReview):
    reviewed_at: datetime
    intent_corrected: bool
    heat_case_corrected: bool
    reply_edited: bool


class TriagedMessage(Triage):
    id: int
    message: str
    customer_name: str | None
    created_at: datetime
    review: Review | None

    @classmethod
    def from_record(cls, record: TriagedMessageRecord) -> Self:
        return cls.model_validate(
            {
                "id": record.id,
                "message": record.message,
                "customer_name": record.customer_name,
                "created_at": record.created_at,
                "intent": record.intent,
                "is_heat_case": record.is_heat_case,
                "suggested_reply": record.suggested_reply,
                "review": _review_from_record(record),
            }
        )


def _review_from_record(record: TriagedMessageRecord) -> Review | None:
    if record.reviewed_at is None or record.sent_reply is None:
        return None
    return Review.model_validate(
        {
            "intent": record.reviewed_intent,
            "is_heat_case": record.reviewed_is_heat_case,
            "sent_reply": record.sent_reply,
            "reviewed_at": record.reviewed_at,
            "intent_corrected": record.reviewed_intent != record.intent,
            "heat_case_corrected": record.reviewed_is_heat_case != record.is_heat_case,
            "reply_edited": record.sent_reply.strip() != record.suggested_reply.strip(),
        }
    )


class TriagedMessageList(BaseModel):
    items: list[TriagedMessage]
