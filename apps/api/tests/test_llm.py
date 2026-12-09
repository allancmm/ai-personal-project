import json

import pytest
from anthropic import transform_schema

from app.features.message_triage.schemas import Triage
from app.llm import AnthropicLLM, LLMOutputError, Model
from tests.fakes import anthropic_replying_with


def test_generate_returns_the_structured_output_as_the_output_model() -> None:
    triage = {"intent": "complaint", "is_heat_case": True, "suggested_reply": "So sorry, Dana."}
    client, requests = anthropic_replying_with([{"type": "text", "text": json.dumps(triage)}])

    result = AnthropicLLM(None, client=client).generate(system="s", prompt="p", output=Triage, model=Model.HAIKU)

    assert result == Triage.model_validate(triage)
    assert requests[0]["model"] == Model.HAIKU
    assert requests[0]["output_config"] == {"format": {"type": "json_schema", "schema": transform_schema(Triage)}}


@pytest.mark.parametrize("stop_reason", ["max_tokens", "refusal", "model_context_window_exceeded"])
def test_generate_fails_loudly_when_the_model_stops_early(stop_reason: str) -> None:
    triage = {"intent": "complaint", "is_heat_case": True, "suggested_reply": "So sorry, Dana."}
    client, _ = anthropic_replying_with([{"type": "text", "text": json.dumps(triage)}], stop_reason=stop_reason)

    with pytest.raises(LLMOutputError, match="stopped before finishing Triage"):
        AnthropicLLM(None, client=client).generate(system="s", prompt="p", output=Triage)


def test_generate_fails_loudly_without_any_output() -> None:
    client, _ = anthropic_replying_with([])

    with pytest.raises(LLMOutputError, match="no Triage"):
        AnthropicLLM(None, client=client).generate(system="s", prompt="p", output=Triage)


def test_generate_fails_loudly_without_json_output() -> None:
    client, _ = anthropic_replying_with([{"type": "text", "text": "I would rather chat."}])

    with pytest.raises(LLMOutputError):
        AnthropicLLM(None, client=client).generate(system="s", prompt="p", output=Triage)


def test_generate_fails_loudly_when_the_output_does_not_match_the_output_model() -> None:
    bad_triage = {"intent": "refund", "is_heat_case": False, "suggested_reply": "Sure."}
    client, _ = anthropic_replying_with([{"type": "text", "text": json.dumps(bad_triage)}])

    with pytest.raises(LLMOutputError):
        AnthropicLLM(None, client=client).generate(system="s", prompt="p", output=Triage)
