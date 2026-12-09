import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import create_session_factory
from app.features.message_triage.models import TriagedMessageRecord
from app.features.message_triage.schemas import TriagedMessage, TriageRequest
from evals.suites.message_triage.scorers import TriageExpected

CANDIDATES_PATH = Path(__file__).resolve().parent / "suites" / "message_triage" / "candidates.jsonl"


class CandidateMetadata(BaseModel):
    model_reply: str
    sent_reply: str
    source: Literal["advisor_review"] = "advisor_review"


class CandidateRow(BaseModel):
    id: str
    input: TriageRequest
    expected: TriageExpected
    metadata: CandidateMetadata


def build_candidates(session: Session) -> list[CandidateRow]:
    records = session.scalars(
        select(TriagedMessageRecord)
        .where(TriagedMessageRecord.reviewed_at.is_not(None))
        .order_by(TriagedMessageRecord.id)
    )
    candidates: list[CandidateRow] = []
    for record in records:
        candidate = _candidate(TriagedMessage.from_record(record))
        if candidate is not None:
            candidates.append(candidate)
    return candidates


def _candidate(triaged: TriagedMessage) -> CandidateRow | None:
    review = triaged.review
    if review is None:
        return None
    if not (review.intent_corrected or review.heat_case_corrected or review.reply_edited):
        return None
    return CandidateRow(
        id=f"review-{triaged.id}",
        input=TriageRequest(message=triaged.message, customer_name=triaged.customer_name),
        expected=TriageExpected(
            intent=review.intent if review.intent_corrected else None,
            is_heat_case=review.is_heat_case if review.heat_case_corrected else None,
        ),
        metadata=CandidateMetadata(model_reply=triaged.suggested_reply, sent_reply=review.sent_reply),
    )


def export_corrections(session: Session, path: Path = CANDIDATES_PATH) -> int:
    rows = build_candidates(session)
    path.write_text("".join(f"{row.model_dump_json(exclude_none=True)}\n" for row in rows))
    return len(rows)


def main() -> int:
    with create_session_factory(get_settings().database_url)() as session:
        count = export_corrections(session)
    print(f"Wrote {count} candidate rows to {CANDIDATES_PATH}. Review them before moving any into dataset.jsonl.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
