from pydantic import BaseModel

from app.llm import Model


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
