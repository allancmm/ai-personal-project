import json

import httpx2
from anthropic import Anthropic
from pydantic import BaseModel

from app.features.message_triage.schemas import Triage
from app.llm import Model

FAKE_TRIAGE = Triage(
    intent="book_service",
    is_heat_case=False,
    suggested_reply="Happy to help. What day works best for your oil change?",
)


class FakeLLM:
    """Answers every call with `response`, re-validated as the requested output model."""

    def __init__(self, response: BaseModel) -> None:
        self.response = response

    def generate[T: BaseModel](
        self,
        *,
        system: str,
        prompt: str,
        output: type[T],
        model: Model = Model.SONNET,
        max_tokens: int = 1024,
    ) -> T:
        return output.model_validate(self.response.model_dump())


def anthropic_replying_with(
    content: list[dict[str, object]], stop_reason: str = "end_turn"
) -> tuple[Anthropic, list[dict[str, object]]]:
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
            "stop_reason": stop_reason,
            "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 10},
        }
        return httpx2.Response(200, json=message)

    client = Anthropic(api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
    return client, requests
