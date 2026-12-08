from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.message_triage.models import TriagedMessageRecord
from app.features.message_triage.prompt import SYSTEM_PROMPT, build_user_prompt
from app.features.message_triage.schemas import Triage, TriageRequest
from app.llm import LLM, Model

DEFAULT_LIST_LIMIT = 50


def triage_message(llm: LLM, request: TriageRequest) -> Triage:
    """The unit the evals run: no database, no Flask, just the LLM call."""
    return llm.generate(system=SYSTEM_PROMPT, prompt=build_user_prompt(request), output=Triage, model=Model.SONNET)


def save_triage(session: Session, request: TriageRequest, triage: Triage) -> TriagedMessageRecord:
    record = TriagedMessageRecord(
        message=request.message,
        customer_name=request.customer_name,
        intent=triage.intent,
        is_heat_case=triage.is_heat_case,
        suggested_reply=triage.suggested_reply,
    )
    session.add(record)
    session.commit()
    return record


def list_triaged(session: Session, limit: int = DEFAULT_LIST_LIMIT) -> list[TriagedMessageRecord]:
    query = select(TriagedMessageRecord).order_by(TriagedMessageRecord.created_at.desc()).limit(limit)
    return list(session.scalars(query))
