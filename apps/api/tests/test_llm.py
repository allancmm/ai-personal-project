import json

import httpx2
import pytest
from anthropic import Anthropic

from app.features.message_triage.schemas import Triage
from app.llm import AnthropicLLM, LLMOutputError, Model


def anthropic_replying_with(content: list[dict[str, object]]) -> tuple[Anthropic, list[dict[str, object]]]:
    """A real SDK client whose HTTP calls return `content` as the assistant message."""
    requests: list[dict[str, object]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(json.loads(request.content))
        message = {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": Model.HAIKU,
            "content": content,
            "stop_reason": "tool_use",
            "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 10},
        }
        return httpx2.Response(200, json=message)

    client = Anthropic(api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
    return client, requests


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
