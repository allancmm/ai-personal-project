from collections.abc import Mapping
from typing import Literal

from pydantic import BaseModel, Field

from app.llm import LLM, Model
from evals.lib.scoring import Score, score

type Verdict = Literal["pass", "partial", "fail"]

VERDICT_SCORES: dict[Verdict, float] = {"pass": 1.0, "partial": 0.5, "fail": 0.0}

JUDGE_SYSTEM_PROMPT = """\
You grade the output of an AI feature against a rubric. Be strict and literal: judge only what the rubric asks, \
using only the material provided. Give "pass" when every point of the rubric holds, "partial" when the main point \
holds but a secondary one does not, and "fail" otherwise."""


class JudgeVerdict(BaseModel):
    reasoning: str = Field(description="One to three sentences citing the rubric, written before the verdict")
    verdict: Literal["pass", "partial", "fail"]


def judge(
    llm: LLM,
    *,
    name: str,
    rubric: str,
    material: Mapping[str, str],
    model: Model = Model.SONNET,
) -> Score:
    """An LLM-as-judge score. `material` maps XML tag names to the text the judge reads (input, output, context)."""
    sections = "".join(f"<{tag}>\n{text}\n</{tag}>\n" for tag, text in material.items())
    prompt = f"<rubric>\n{rubric}\n</rubric>\n{sections}"
    result = llm.generate(system=JUDGE_SYSTEM_PROMPT, prompt=prompt, output=JudgeVerdict, model=model)
    return score(name, VERDICT_SCORES[result.verdict], verdict=result.verdict, reasoning=result.reasoning)
