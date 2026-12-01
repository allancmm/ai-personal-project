from app.features.message_triage.schemas import Triage, TriageRequest
from evals.lib.dataset import EvalCase, load_dataset
from evals.suites.message_triage.scorers import TriageExpected, heat_case_match, intent_match
from evals.suites.message_triage.suite import SUITE

OUTPUT = Triage(intent="complaint", is_heat_case=True, suggested_reply="Sorry about that.")


def make_case(expected: TriageExpected) -> EvalCase[TriageRequest, TriageExpected]:
    return EvalCase(id="row", input=TriageRequest(message="Third visit for this."), expected=expected, metadata={})


def test_intent_match_scores_the_exact_intent() -> None:
    assert intent_match(make_case(TriageExpected(intent="complaint")), OUTPUT).value == 1
    assert intent_match(make_case(TriageExpected(intent="book_service")), OUTPUT).value == 0


def test_heat_case_match_scores_the_flag() -> None:
    assert heat_case_match(make_case(TriageExpected(is_heat_case=True)), OUTPUT).value == 1
    assert heat_case_match(make_case(TriageExpected(is_heat_case=False)), OUTPUT).value == 0


def test_scorers_abstain_when_the_row_does_not_grade_them() -> None:
    case = make_case(TriageExpected())

    assert intent_match(case, OUTPUT).value is None
    assert heat_case_match(case, OUTPUT).value is None


def test_the_shipped_dataset_loads() -> None:
    cases = load_dataset(SUITE.dataset_path, SUITE.input_model, SUITE.expected_model)

    assert len(cases) > 0
