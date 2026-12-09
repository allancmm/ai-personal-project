import json

from flask.testing import FlaskClient
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.llm import AnthropicLLM
from app.main import create_app
from tests.fakes import FAKE_TRIAGE, anthropic_replying_with


def test_triage_returns_the_classification_and_lists_it(client: FlaskClient) -> None:
    created = client.post(
        "/api/messages/triage", json={"message": "Can I get an oil change Friday?", "customer_name": "Dana"}
    )

    assert created.status_code == 201
    assert created.json is not None
    assert created.json["intent"] == FAKE_TRIAGE.intent
    assert created.json["suggested_reply"] == FAKE_TRIAGE.suggested_reply

    listed = client.get("/api/messages")

    assert listed.json is not None
    assert [item["id"] for item in listed.json["items"]] == [created.json["id"]]
    assert listed.json["items"][0]["customer_name"] == "Dana"


def test_review_keeps_the_advisor_corrections_next_to_the_model_triage(client: FlaskClient) -> None:
    created = client.post("/api/messages/triage", json={"message": "Third time my brakes squeal. I am done."})
    assert created.json is not None

    reviewed = client.patch(
        f"/api/messages/{created.json['id']}/review",
        json={"intent": "complaint", "is_heat_case": True, "sent_reply": "  So sorry. A manager will call you.  "},
    )

    assert reviewed.status_code == 200
    listed = client.get("/api/messages")
    assert listed.json is not None
    item = listed.json["items"][0]
    assert item["intent"] == FAKE_TRIAGE.intent
    assert item["suggested_reply"] == FAKE_TRIAGE.suggested_reply
    review = item["review"]
    assert review["intent"] == "complaint"
    assert review["sent_reply"] == "So sorry. A manager will call you."
    assert review["intent_corrected"] is True
    assert review["heat_case_corrected"] is True
    assert review["reply_edited"] is True


def test_review_ignores_whitespace_when_deciding_the_reply_was_edited(client: FlaskClient) -> None:
    created = client.post("/api/messages/triage", json={"message": "Can I get an oil change Friday?"})
    assert created.json is not None

    reviewed = client.patch(
        f"/api/messages/{created.json['id']}/review",
        json={"intent": FAKE_TRIAGE.intent, "is_heat_case": False, "sent_reply": f"{FAKE_TRIAGE.suggested_reply}\n"},
    )

    assert reviewed.json is not None
    assert reviewed.json["review"]["intent_corrected"] is False
    assert reviewed.json["review"]["heat_case_corrected"] is False
    assert reviewed.json["review"]["reply_edited"] is False


def test_review_of_a_missing_message_is_not_found(client: FlaskClient) -> None:
    response = client.patch(
        "/api/messages/999999/review", json={"intent": "other", "is_heat_case": False, "sent_reply": "Thanks!"}
    )

    assert response.status_code == 404


def test_review_rejects_a_blank_reply(client: FlaskClient) -> None:
    created = client.post("/api/messages/triage", json={"message": "Is my car ready?"})
    assert created.json is not None

    blank_review = {"intent": "other", "is_heat_case": False, "sent_reply": "  "}
    response = client.patch(f"/api/messages/{created.json['id']}/review", json=blank_review)

    assert response.status_code == 422


def test_triage_rejects_an_empty_message(client: FlaskClient) -> None:
    response = client.post("/api/messages/triage", json={"message": ""})

    assert response.status_code == 422
    assert response.json is not None
    assert response.json["error"] == "invalid_request"


def test_triage_explains_a_missing_api_key(settings: Settings, session_factory: sessionmaker[Session]) -> None:
    app = create_app(settings, session_factory=session_factory, llm=AnthropicLLM(api_key=None))

    response = app.test_client().post("/api/messages/triage", json={"message": "Is my car ready?"})

    assert response.status_code == 503
    assert response.json is not None
    assert "ANTHROPIC_API_KEY" in response.json["message"]


def test_triage_reports_unusable_llm_output_as_an_llm_failure(
    settings: Settings, session_factory: sessionmaker[Session]
) -> None:
    bad_triage = {"intent": "refund", "is_heat_case": False, "suggested_reply": "Sure."}
    client, _ = anthropic_replying_with([{"type": "text", "text": json.dumps(bad_triage)}])
    app = create_app(settings, session_factory=session_factory, llm=AnthropicLLM(None, client=client))

    response = app.test_client().post("/api/messages/triage", json={"message": "Is my car ready?"})

    assert response.status_code == 502
    assert response.json is not None
    assert response.json["error"] == "llm_failed"
