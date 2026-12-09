import sys
from collections.abc import Iterator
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


def candidate_rows(session: Session) -> Iterator[CandidateRow]:
    query = select(TriagedMessageRecord).where(TriagedMessageRecord.reviewed_at.is_not(None))
    for record in session.scalars(query.order_by(TriagedMessageRecord.id)):
        triaged = TriagedMessage.from_record(record)
        review = triaged.review
        if review is None or not (review.intent_corrected or review.heat_case_corrected or review.reply_edited):
            continue
        yield CandidateRow(
            id=f"review-{triaged.id}",
            input=TriageRequest(message=triaged.message, customer_name=triaged.customer_name),
            expected=TriageExpected(
                intent=review.intent if review.intent_corrected else None,
                is_heat_case=review.is_heat_case if review.heat_case_corrected else None,
            ),
            metadata=CandidateMetadata(model_reply=triaged.suggested_reply, sent_reply=review.sent_reply),
        )


def export_corrections(session: Session, path: Path = CANDIDATES_PATH) -> int:
    """Writes reviewed messages the advisor corrected as candidate rows; a person promotes them to dataset.jsonl."""
    rows = list(candidate_rows(session))
    path.write_text("".join(f"{row.model_dump_json(exclude_none=True)}\n" for row in rows))
    return len(rows)


def main() -> int:
    with create_session_factory(get_settings().database_url)() as session:
        count = export_corrections(session)
    print(f"Wrote {count} candidate rows to {CANDIDATES_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
