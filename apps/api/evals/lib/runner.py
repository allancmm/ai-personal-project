import statistics
import time
from collections.abc import Collection
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel

from evals.lib.dataset import EvalCase, load_dataset
from evals.lib.scoring import Score
from evals.lib.suite import Suite


@dataclass(frozen=True)
class RowResult:
    case_id: str
    input: dict[str, Any]
    expected: dict[str, Any]
    output: dict[str, Any] | None
    scores: list[Score]
    errors: list[str]
    duration_ms: int

    @property
    def errored(self) -> bool:
        return len(self.errors) > 0


@dataclass(frozen=True)
class ScoreSummary:
    name: str
    mean: float | None
    scored: int
    not_applicable: int


@dataclass(frozen=True)
class RunResult:
    suite_name: str
    started_at: datetime
    rows: list[RowResult]

    def summaries(self) -> list[ScoreSummary]:
        names = list(dict.fromkeys(score.name for row in self.rows for score in row.scores))
        return [self._summarize(name) for name in names]

    def _summarize(self, name: str) -> ScoreSummary:
        values = [score.value for row in self.rows for score in row.scores if score.name == name]
        scored = [value for value in values if value is not None]
        return ScoreSummary(
            name=name,
            mean=statistics.fmean(scored) if scored else None,
            scored=len(scored),
            not_applicable=len(values) - len(scored),
        )


def run_suite[I: BaseModel, O: BaseModel, E: BaseModel](
    suite: Suite[I, O, E], *, limit: int | None = None, case_ids: Collection[str] | None = None
) -> RunResult:
    started_at = datetime.now(UTC)
    cases = load_dataset(suite.dataset_path, suite.input_model, suite.expected_model)
    if case_ids:
        cases = [case for case in cases if case.id in case_ids]
    cases = cases[:limit]

    with ThreadPoolExecutor(max_workers=suite.max_concurrency) as pool:
        rows = list(pool.map(lambda case: _run_case(suite, case), cases))
    return RunResult(suite_name=suite.name, started_at=started_at, rows=rows)


def _run_case[I: BaseModel, O: BaseModel, E: BaseModel](suite: Suite[I, O, E], case: EvalCase[I, E]) -> RowResult:
    started = time.perf_counter()
    scores: list[Score] = []
    errors: list[str] = []
    output: O | None = None

    try:
        output = suite.target(case.input)
    except Exception as error:
        errors.append(f"target: {_describe(error)}")

    if output is not None:
        for scorer in suite.scorers:
            try:
                scores.append(scorer(case, output))
            except Exception as error:
                errors.append(f"{getattr(scorer, '__name__', 'scorer')}: {_describe(error)}")

    return RowResult(
        case_id=case.id,
        input=case.input.model_dump(mode="json"),
        expected=case.expected.model_dump(mode="json", exclude_none=True),
        output=output.model_dump(mode="json") if output is not None else None,
        scores=scores,
        errors=errors,
        duration_ms=round((time.perf_counter() - started) * 1000),
    )


def _describe(error: Exception) -> str:
    return f"{type(error).__name__}: {error}"
