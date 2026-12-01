from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel

from evals.lib.scoring import Scorer


@dataclass(frozen=True)
class Suite[I: BaseModel, O: BaseModel, E: BaseModel]:
    """An eval is the real feature function (`target`) run over a dataset and graded by named scorers."""

    name: str
    dataset_path: Path
    input_model: type[I]
    expected_model: type[E]
    target: Callable[[I], O]
    scorers: Sequence[Scorer[I, O, E]]
    max_concurrency: int = 4
