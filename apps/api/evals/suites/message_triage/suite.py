from pathlib import Path

from app.config import get_settings
from app.features.message_triage.schemas import Triage, TriageRequest
from app.features.message_triage.service import triage_message
from app.llm import AnthropicLLM
from evals.lib.suite import Suite
from evals.suites.message_triage.scorers import TriageExpected, heat_case_match, intent_match, make_reply_quality

llm = AnthropicLLM(get_settings().anthropic_api_key)


def target(request: TriageRequest) -> Triage:
    return triage_message(llm, request)


SUITE = Suite(
    name="message-triage",
    dataset_path=Path(__file__).with_name("dataset.jsonl"),
    input_model=TriageRequest,
    expected_model=TriageExpected,
    target=target,
    scorers=[intent_match, heat_case_match, make_reply_quality(llm)],
)
