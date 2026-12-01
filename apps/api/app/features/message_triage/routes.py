from typing import Any

from flask import Blueprint, request

from app.db import get_session
from app.features.message_triage.schemas import TriagedMessage, TriagedMessageList, TriageRequest
from app.features.message_triage.service import list_triaged, save_triage, triage_message
from app.llm import get_llm

message_triage = Blueprint("message_triage", __name__, url_prefix="/api/messages")


@message_triage.post("/triage")
def create_triage() -> tuple[dict[str, Any], int]:
    body = TriageRequest.model_validate(request.get_json(silent=True) or {})
    triage = triage_message(get_llm(), body)
    record = save_triage(get_session(), body, triage)
    return TriagedMessage.model_validate(record).model_dump(mode="json"), 201


@message_triage.get("")
def list_messages() -> dict[str, Any]:
    records = list_triaged(get_session())
    items = [TriagedMessage.model_validate(record) for record in records]
    return TriagedMessageList(items=items).model_dump(mode="json")
