import pytest

from app.features.message_triage.schemas import Triage
from app.llm import AnthropicLLM, LLMOutputError, Model
from tests.fakes import anthropic_replying_with


def test_generate_returns_the_tool_call_as_the_output_model() -> None:
    triage = {"intent": "complaint", "is_heat_case": True, "suggested_reply": "So sorry, Dana."}
    client, requests = anthropic_replying_with(
        [{"type": "tool_use", "id": "toolu_1", "name": "respond", "input": triage}]
    )

    result = AnthropicLLM(None, client=client).generate(system="s", prompt="p", output=Triage, model=Model.HAIKU)

    assert result == Triage.model_validate(triage)
    assert requests[0]["model"] == Model.HAIKU
    assert requests[0]["tool_choice"] == {"type": "tool", "name": "respond"}


def test_generate_fails_loudly_without_a_tool_call() -> None:
    client, _ = anthropic_replying_with([{"type": "text", "text": "I would rather chat."}])

    with pytest.raises(LLMOutputError):
        AnthropicLLM(None, client=client).generate(system="s", prompt="p", output=Triage)


def test_generate_fails_loudly_when_the_tool_call_does_not_match_the_output_model() -> None:
    bad_triage = {"intent": "refund", "is_heat_case": False, "suggested_reply": "Sure."}
    client, _ = anthropic_replying_with([{"type": "tool_use", "id": "toolu_1", "name": "respond", "input": bad_triage}])

    with pytest.raises(LLMOutputError):
        AnthropicLLM(None, client=client).generate(system="s", prompt="p", output=Triage)
