import json
from typing import Any

from flask import request
from pydantic import BaseModel, ValidationError


class InvalidRequestError(Exception):
    def __init__(self, error: ValidationError) -> None:
        super().__init__(str(error))
        self.details: list[dict[str, Any]] = json.loads(error.json(include_url=False))


def parse_json_body[T: BaseModel](model: type[T]) -> T:
    """Validates the request body, so only client mistakes become a 422, never a server-side model error."""
    try:
        return model.model_validate(request.get_json(silent=True) or {})
    except ValidationError as error:
        raise InvalidRequestError(error) from error
