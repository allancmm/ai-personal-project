from dataclasses import dataclass

from evals.lib.runner import RowResult

# Above this share of errored rows, the means describe the harness (a bad key, an outage), not the feature.
MAX_ROW_ERROR_RATE = 0.1
SAMPLE_ERROR_COUNT = 3


@dataclass(frozen=True)
class RunHealth:
    row_count: int
    errored_count: int
    sample_errors: list[str]

    @property
    def error_rate(self) -> float:
        return self.errored_count / self.row_count if self.row_count else 0.0

    @property
    def is_healthy(self) -> bool:
        return self.row_count > 0 and self.error_rate <= MAX_ROW_ERROR_RATE


def measure_run_health(rows: list[RowResult]) -> RunHealth:
    errors = [error for row in rows for error in row.errors]
    return RunHealth(
        row_count=len(rows),
        errored_count=sum(row.errored for row in rows),
        sample_errors=list(dict.fromkeys(errors))[:SAMPLE_ERROR_COUNT],
    )
