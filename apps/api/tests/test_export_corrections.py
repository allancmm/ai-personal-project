from pathlib import Path

from flask.testing import FlaskClient
from sqlalchemy.orm import Session, sessionmaker

from app.features.message_triage.schemas import TriageRequest
from evals.export_corrections import export_corrections
from evals.lib.dataset import load_dataset
from evals.suites.message_triage.scorers import TriageExpected
from tests.fakes import FAKE_TRIAGE


def test_export_turns_a_corrected_intent_into_a_loadable_candidate_row(
    client: FlaskClient, session_factory: sessionmaker[Session], tmp_path: Path
) -> None:
    created = client.post("/api/messages/triage", json={"message": "Third time my brakes squeal. I am done."})
    assert created.json is not None
    client.patch(
        f"/api/messages/{created.json['id']}/review",
        json={"intent": "complaint", "is_heat_case": FAKE_TRIAGE.is_heat_case, "sent_reply": "So sorry."},
    )
    path = tmp_path / "candidates.jsonl"

    with session_factory() as session:
        export_corrections(session, path)

    cases = load_dataset(path, TriageRequest, TriageExpected)
    assert [case.id for case in cases] == [f"review-{created.json['id']}"]
    assert cases[0].expected.intent == "complaint"
    assert cases[0].expected.is_heat_case is None
