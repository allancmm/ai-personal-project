import json
from dataclasses import replace
from pathlib import Path

import pytest
from pydantic import BaseModel

from evals.lib.dataset import DatasetError, EvalCase, load_dataset
from evals.lib.run_health import measure_run_health
from evals.lib.runner import run_suite
from evals.lib.scoring import Score, not_applicable, score
from evals.lib.suite import Suite


class Question(BaseModel):
    text: str


class Answer(BaseModel):
    text: str


class Expected(BaseModel):
    text: str | None = None


def exact_match(case: EvalCase[Question, Expected], output: Answer) -> Score:
    if case.expected.text is None:
        return not_applicable("exact_match", "no expected text")
    return score("exact_match", float(output.text == case.expected.text))


def write_dataset(path: Path, rows: list[dict[str, object]]) -> Path:
    path.write_text("\n".join(json.dumps(row) for row in rows))
    return path


def make_suite(dataset_path: Path, failing_ids: frozenset[str] = frozenset()) -> Suite[Question, Answer, Expected]:
    def echo(question: Question) -> Answer:
        if question.text in failing_ids:
            raise RuntimeError("target exploded")
        return Answer(text=question.text)

    return Suite(
        name="echo",
        dataset_path=dataset_path,
        input_model=Question,
        expected_model=Expected,
        target=echo,
        scorers=[exact_match],
    )


def rows(count: int) -> list[dict[str, object]]:
    return [
        {"id": f"row-{index}", "input": {"text": f"row-{index}"}, "expected": {"text": f"row-{index}"}}
        for index in range(count)
    ]


def test_abstained_scores_are_left_out_of_the_mean(tmp_path: Path) -> None:
    dataset = write_dataset(
        tmp_path / "data.jsonl",
        [
            {"id": "hit", "input": {"text": "a"}, "expected": {"text": "a"}},
            {"id": "miss", "input": {"text": "b"}, "expected": {"text": "not b"}},
            {"id": "ungraded", "input": {"text": "c"}},
        ],
    )

    [summary] = run_suite(make_suite(dataset)).summaries()

    assert (summary.mean, summary.scored, summary.not_applicable) == (0.5, 2, 1)


def test_a_run_is_unhealthy_above_ten_percent_errored_rows(tmp_path: Path) -> None:
    dataset = write_dataset(tmp_path / "data.jsonl", rows(10))

    one_error = measure_run_health(run_suite(make_suite(dataset, frozenset({"row-0"}))).rows)
    two_errors = measure_run_health(run_suite(make_suite(dataset, frozenset({"row-0", "row-1"}))).rows)

    assert one_error.is_healthy
    assert not two_errors.is_healthy
    assert two_errors.sample_errors == ["target: RuntimeError: target exploded"]


def test_a_run_with_no_rows_is_unhealthy(tmp_path: Path) -> None:
    dataset = write_dataset(tmp_path / "data.jsonl", [])

    assert not measure_run_health(run_suite(make_suite(dataset)).rows).is_healthy


def test_a_failing_scorer_marks_the_row_errored(tmp_path: Path) -> None:
    dataset = write_dataset(tmp_path / "data.jsonl", rows(1))

    def broken_judge(case: EvalCase[Question, Expected], output: Answer) -> Score:
        raise TimeoutError("judge timed out")

    suite = replace(make_suite(dataset), scorers=[exact_match, broken_judge])
    [row] = run_suite(suite).rows

    assert row.errored
    assert row.errors == ["broken_judge: TimeoutError: judge timed out"]
    assert [result.name for result in row.scores] == ["exact_match"]


def test_limit_and_row_ids_select_rows(tmp_path: Path) -> None:
    dataset = write_dataset(tmp_path / "data.jsonl", rows(5))

    assert [row.case_id for row in run_suite(make_suite(dataset), limit=2).rows] == ["row-0", "row-1"]
    assert [row.case_id for row in run_suite(make_suite(dataset), case_ids={"row-3"}).rows] == ["row-3"]


def test_an_invalid_row_names_its_line(tmp_path: Path) -> None:
    dataset = write_dataset(tmp_path / "data.jsonl", [*rows(1), {"id": "bad", "input": {}}])

    with pytest.raises(DatasetError, match=r"data\.jsonl:2"):
        load_dataset(dataset, Question, Expected)
