from enum import StrEnum
from typing import Protocol

from anthropic import Anthropic
from anthropic.types import ToolUseBlock
from flask import current_app
from pydantic import BaseModel, SecretStr, ValidationError

from app.config import secret_value

LLM_KEY = "llm"
RESPOND_TOOL = "respond"


class Model(StrEnum):
    """Name a model through this enum, never a raw id, so a release upgrade is a one-line change."""

    OPUS = "claude-opus-5-5"
    SONNET = "claude-sonnet-5-5"
    HAIKU = "claude-haiku-5-5"


class MissingApiKeyError(RuntimeError):
    pass


class LLMOutputError(RuntimeError):
    pass


class LLM(Protocol):
    def generate[T: BaseModel](
        self,
        *,
        system: str,
        prompt: str,
        output: type[T],
        model: Model = Model.SONNET,
        max_tokens: int = 1024,
    ) -> T: ...


class AnthropicLLM:
    """Returns validated Pydantic objects by forcing a single tool call whose schema is the output model."""

    def __init__(self, api_key: SecretStr | None, client: Anthropic | None = None) -> None:
        self._api_key = api_key
        self._client = client

    def generate[T: BaseModel](
        self,
        *,
        system: str,
        prompt: str,
        output: type[T],
        model: Model = Model.SONNET,
        max_tokens: int = 1024,
    ) -> T:
        response = self._get_client().messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
            tools=[
                {
                    "name": RESPOND_TOOL,
                    "description": "Return the answer in the required shape.",
                    "input_schema": output.model_json_schema(),
                }
            ],
            tool_choice={"type": "tool", "name": RESPOND_TOOL},
        )
        tool_call = next((block for block in response.content if isinstance(block, ToolUseBlock)), None)
        if tool_call is None:
            raise LLMOutputError(f"{model} returned no {RESPOND_TOOL} call (stop reason: {response.stop_reason})")
        try:
            return output.model_validate(tool_call.input)
        except ValidationError as error:
            raise LLMOutputError(
                f"{model} returned a {RESPOND_TOOL} call that does not match {output.__name__}"
            ) from error

    def _get_client(self) -> Anthropic:
        if self._client is not None:
            return self._client
        api_key = secret_value(self._api_key)
        if api_key is None:
            raise MissingApiKeyError("ANTHROPIC_API_KEY is not set. Add it to .env at the repo root.")
        self._client = Anthropic(api_key=api_key, max_retries=3)
        return self._client


def get_llm() -> LLM:
    return current_app.extensions[LLM_KEY]
