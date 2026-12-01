from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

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


class TriagedMessage(Triage):
    model_config = ConfigDict(from_attributes=True)

    id: int
    message: str
    customer_name: str | None
    created_at: datetime


class TriagedMessageList(BaseModel):
    items: list[TriagedMessage]
