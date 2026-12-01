import json
import subprocess
from dataclasses import asdict
from pathlib import Path
from typing import Any

from evals.lib.run_health import MAX_ROW_ERROR_RATE, RunHealth
from evals.lib.runner import RunResult

API_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = API_ROOT / "output" / "evals"


def git_revision() -> dict[str, Any]:
    sha = _git("rev-parse", "HEAD")
    status = _git("status", "--porcelain")
    return {"sha": sha, "dirty": bool(status)}


def print_report(run: RunResult, health: RunHealth) -> None:
    print(f"\n{run.suite_name}: {health.row_count} rows, {health.errored_count} errored\n")
    print(f"{'score':<24}{'mean':>8}{'scored':>8}{'n/a':>6}")
    for summary in run.summaries():
        mean = "-" if summary.mean is None else f"{summary.mean:.2f}"
        print(f"{summary.name:<24}{mean:>8}{summary.scored:>8}{summary.not_applicable:>6}")

    misses = [
        (row.case_id, score) for row in run.rows for score in row.scores if score.value is not None and score.value < 1
    ]
    if misses:
        print("\nBelow 1:")
    for case_id, score in misses:
        reasoning = score.metadata.get("reasoning")
        detail = reasoning if isinstance(reasoning, str) else json.dumps(score.metadata)
        print(f"  {case_id} {score.name}={score.value:g}: {detail}")

    errored = [row for row in run.rows if row.errored]
    if errored:
        print("\nErrored:")
    for row in errored:
        print(f"  {row.case_id}: {'; '.join(row.errors)}")

    if not health.is_healthy:
        print(f"\nUnhealthy run: more than {MAX_ROW_ERROR_RATE:.0%} of rows errored, or no rows ran.")


def write_report(run: RunResult, health: RunHealth, output_dir: Path = OUTPUT_DIR) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{run.suite_name}-{run.started_at:%Y%m%dT%H%M%S}.json"
    report = {
        "suite": run.suite_name,
        "started_at": run.started_at.isoformat(),
        "git": git_revision(),
        "health": {**asdict(health), "error_rate": health.error_rate, "is_healthy": health.is_healthy},
        "summaries": [asdict(summary) for summary in run.summaries()],
        "rows": [asdict(row) for row in run.rows],
    }
    path.write_text(json.dumps(report, indent=2, default=str))
    return path


def _git(*args: str) -> str | None:
    result = subprocess.run(["git", *args], capture_output=True, text=True, cwd=API_ROOT, check=False)
    return result.stdout.strip() if result.returncode == 0 else None
