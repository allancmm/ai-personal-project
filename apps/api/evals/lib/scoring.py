from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from evals.lib.dataset import EvalCase


@dataclass(frozen=True)
class Score:
    name: str
    # None means not applicable: the row is left out of this score's mean instead of counting as 0.
    value: float | None
    metadata: dict[str, Any] = field(default_factory=dict)


type Scorer[I: BaseModel, O: BaseModel, E: BaseModel] = Callable[[EvalCase[I, E], O], Score]


def score(name: str, value: float, **metadata: Any) -> Score:
    return Score(name=name, value=value, metadata=metadata)


def not_applicable(name: str, reasoning: str, **metadata: Any) -> Score:
    """Use when the row gives this scorer nothing to check. Never score 1 for "nothing to check"."""
    return Score(name=name, value=None, metadata={**metadata, "reasoning": reasoning, "not_applicable": True})
