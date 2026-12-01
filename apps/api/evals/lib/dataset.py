from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class DatasetError(ValueError):
    pass


@dataclass(frozen=True)
class EvalCase[I: BaseModel, E: BaseModel]:
    id: str
    input: I
    expected: E
    metadata: dict[str, Any]


class _RawCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    input: dict[str, Any]
    expected: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


def load_dataset[I: BaseModel, E: BaseModel](
    path: Path, input_model: type[I], expected_model: type[E]
) -> list[EvalCase[I, E]]:
    """Reads one JSON object per line: `{"id", "input", "expected", "metadata"}`, each validated on load."""
    cases: list[EvalCase[I, E]] = []
    seen_ids: set[str] = set()
    for line_number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = _RawCase.model_validate_json(line)
            case = EvalCase(
                id=raw.id,
                input=input_model.model_validate(raw.input),
                expected=expected_model.model_validate(raw.expected),
                metadata=raw.metadata,
            )
        except ValidationError as error:
            raise DatasetError(f"{path.name}:{line_number}: {error}") from error
        if case.id in seen_ids:
            raise DatasetError(f"{path.name}:{line_number}: duplicate id {case.id!r}")
        seen_ids.add(case.id)
        cases.append(case)
    return cases
