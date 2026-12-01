import argparse
import importlib
import sys
from pathlib import Path
from typing import Any

from app.config import get_settings
from evals.lib.braintrust_logger import log_to_braintrust
from evals.lib.report import print_report, write_report
from evals.lib.run_health import measure_run_health
from evals.lib.runner import run_suite
from evals.lib.suite import Suite

SUITES_DIR = Path(__file__).resolve().parent / "suites"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pnpm eval", description="Run an eval suite from evals/suites.")
    parser.add_argument("suite", help=f"one of: {', '.join(available_suites())}")
    parser.add_argument("--limit", type=int, help="run only the first N rows")
    parser.add_argument("--rows", help="comma-separated row ids to run")
    parser.add_argument("--no-braintrust", action="store_true", help="skip Braintrust even when its key is set")
    args = parser.parse_args(argv)

    suite = load_suite(args.suite)
    case_ids = set(args.rows.split(",")) if args.rows else None
    run = run_suite(suite, limit=args.limit, case_ids=case_ids)
    health = measure_run_health(run.rows)

    print_report(run, health)
    print(f"\nReport: {write_report(run, health)}")
    experiment_url = None if args.no_braintrust else log_to_braintrust(run, get_settings())
    if experiment_url:
        print(f"Braintrust: {experiment_url}")

    return 0 if health.is_healthy else 1


def available_suites() -> list[str]:
    return sorted(path.parent.name.replace("_", "-") for path in SUITES_DIR.glob("*/suite.py"))


def load_suite(name: str) -> Suite[Any, Any, Any]:
    if name not in available_suites():
        raise SystemExit(f"Unknown suite {name!r}. Available: {', '.join(available_suites())}")
    module = importlib.import_module(f"evals.suites.{name.replace('-', '_')}.suite")
    suite = getattr(module, "SUITE", None)
    if not isinstance(suite, Suite):
        raise SystemExit(f"evals/suites/{name.replace('-', '_')}/suite.py must define SUITE = Suite(...)")
    return suite


if __name__ == "__main__":
    sys.exit(main())
