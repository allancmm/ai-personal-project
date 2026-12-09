from enum import StrEnum
from typing import Protocol

from anthropic import Anthropic, transform_schema
from anthropic.types import TextBlock
from flask import current_app
from pydantic import BaseModel, SecretStr, ValidationError

from app.config import secret_value

LLM_KEY = "llm"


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
    """Returns validated Pydantic objects through structured outputs, constrained to the output model's schema."""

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
            output_config={"format": {"type": "json_schema", "schema": transform_schema(output)}},
        )
        if response.stop_reason != "end_turn":
            raise LLMOutputError(
                f"{model} stopped before finishing {output.__name__} (stop reason: {response.stop_reason})"
            )
        text = "".join(block.text for block in response.content if isinstance(block, TextBlock))
        if not text:
            raise LLMOutputError(f"{model} returned no {output.__name__} (stop reason: {response.stop_reason})")
        try:
            return output.model_validate_json(text)
        except ValidationError as error:
            raise LLMOutputError(f"{model} returned output that does not match {output.__name__}") from error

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
