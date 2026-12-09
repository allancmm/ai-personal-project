from pydantic import BaseModel, ConfigDict, Field

from app.features.message_triage.schemas import Intent, Triage, TriageRequest
from app.llm import LLM
from evals.lib.dataset import EvalCase
from evals.lib.judge import judge
from evals.lib.scoring import Score, Scorer, not_applicable, score

EVAL_KEY_INTENT_MATCH = "intent_match"
EVAL_KEY_HEAT_CASE_MATCH = "heat_case_match"
EVAL_KEY_REPLY_QUALITY = "reply_quality"

REPLY_RUBRIC = """\
The reply is sent by a dealership service advisor to the customer by text. It passes when it:
- responds to what the customer actually asked or felt, not a generic acknowledgement;
- is at most two sentences and warm in tone;
- does not invent facts: no specific price, appointment time, part availability, or diagnosis;
- replies in the customer's language."""


class TriageExpected(BaseModel):
    """Leave a field out when the row should not grade it (for example a message whose intent is ambiguous)."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent | None = None
    is_heat_case: bool | None = None
    reply_rubric: str | None = Field(default=None, description="Extra points a good reply to this message must meet")


type TriageCase = EvalCase[TriageRequest, TriageExpected]


def intent_match(case: TriageCase, output: Triage) -> Score:
    expected = case.expected.intent
    if expected is None:
        return not_applicable(EVAL_KEY_INTENT_MATCH, "the row has no expected intent")
    return score(EVAL_KEY_INTENT_MATCH, float(output.intent == expected), expected=expected, actual=output.intent)


def heat_case_match(case: TriageCase, output: Triage) -> Score:
    expected = case.expected.is_heat_case
    if expected is None:
        return not_applicable(EVAL_KEY_HEAT_CASE_MATCH, "the row has no expected heat case flag")
    return score(
        EVAL_KEY_HEAT_CASE_MATCH, float(output.is_heat_case == expected), expected=expected, actual=output.is_heat_case
    )


def make_reply_quality(llm: LLM) -> Scorer[TriageRequest, Triage, TriageExpected]:
    def reply_quality(case: TriageCase, output: Triage) -> Score:
        rubric = REPLY_RUBRIC
        if case.expected.reply_rubric:
            rubric = f"{rubric}\nFor this message it must also: {case.expected.reply_rubric}"
        material = {"customer_message": case.input.message, "reply": output.suggested_reply}
        if case.input.customer_name:
            material = {"customer_name": case.input.customer_name, **material}
        return judge(llm, name=EVAL_KEY_REPLY_QUALITY, rubric=rubric, material=material)

    return reply_quality
