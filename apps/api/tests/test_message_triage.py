from flask.testing import FlaskClient
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.llm import AnthropicLLM
from app.main import create_app
from tests.conftest import FAKE_TRIAGE
from tests.test_llm import anthropic_replying_with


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
    client, _ = anthropic_replying_with([{"type": "tool_use", "id": "toolu_1", "name": "respond", "input": bad_triage}])
    app = create_app(settings, session_factory=session_factory, llm=AnthropicLLM(None, client=client))

    response = app.test_client().post("/api/messages/triage", json={"message": "Is my car ready?"})

    assert response.status_code == 502
    assert response.json is not None
    assert response.json["error"] == "llm_failed"
