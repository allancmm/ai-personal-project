import braintrust
from braintrust.logger import Experiment

from app.config import Settings, secret_value
from evals.lib.report import git_revision
from evals.lib.runner import RunResult


def log_to_braintrust(run: RunResult, settings: Settings) -> str | None:
    """Logs the run as a Braintrust experiment when BRAINTRUST_API_KEY is set. Returns the experiment URL."""
    api_key = secret_value(settings.braintrust_api_key)
    if api_key is None:
        return None

    experiment = braintrust.init(
        project=settings.braintrust_project,
        experiment=f"{run.suite_name}-{run.started_at:%Y%m%dT%H%M%S}",
        api_key=api_key,
        metadata={"git": git_revision()},
    )
    if not isinstance(experiment, Experiment):
        raise TypeError("braintrust.init returned a read-only experiment")

    for row in run.rows:
        experiment.log(
            input=row.input,
            output=row.output,
            expected=row.expected,
            error="; ".join(row.errors) or None,
            # Braintrust has no null score: leaving an abstained score out keeps it out of the mean.
            scores={score.name: score.value for score in row.scores if score.value is not None},
            metadata={
                "case_id": row.case_id,
                "duration_ms": row.duration_ms,
                "score_details": {score.name: score.metadata for score in row.scores},
            },
        )
    return experiment.summarize().experiment_url
