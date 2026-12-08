# AI personal project

Flask API, React app, Postgres and the Anthropic SDK, with an eval harness. The repo ships one working example feature, dealership message triage, to copy from.

## Setup

Requires Node 24, pnpm 11, Python 3.12, [uv](https://docs.astral.sh/uv/) and Docker.

```bash
cp .env.example .env          # then set ANTHROPIC_API_KEY
pnpm install
pnpm -F api run setup         # uv sync
pnpm dev                      # Postgres, migrations, API on :8080, web on :5173
```

Open http://localhost:5173. The web app proxies `/api` to Flask. Set `API_URL` in the shell to proxy somewhere other than `http://localhost:8080`.

## Commands

| Command | What it does |
| --- | --- |
| `pnpm dev` | Starts Postgres, applies migrations, runs the API and the web app |
| `pnpm check` | Lint, typecheck and tests for both apps |
| `pnpm lint:fix` | Biome and Ruff autofix |
| `pnpm eval message-triage` | Runs the example eval (`--limit 3`, `--rows id1,id2`, `--no-braintrust`) |
| `pnpm -F api db:revision "add x"` | Creates an Alembic migration from model changes |
| `pnpm db:reset` | Recreates the database volume |

## Layout

```
apps/api/app/                         Flask app factory, settings, database, LLM client
apps/api/app/features/message_triage/ schemas, model, prompt, service, routes
apps/api/migrations/                  Alembic
apps/api/tests/                       pytest against the ai_personal_project_test database, LLM faked
apps/api/evals/                       eval runner, scorers, LLM judge, suites
apps/web/src/features/message-triage/ page, components, API hooks
```

## Adding a feature

1. Copy `apps/api/app/features/message_triage/`, register its blueprint in `app/main.py` and its model in `app/models.py`.
2. Run `pnpm -F api db:revision "..."` and `pnpm -F api db:migrate`.
3. Keep the LLM logic in a `service.py` function that takes an `LLM`, so tests pass a `FakeLLM` and evals call it directly.
4. Copy `apps/web/src/features/message-triage/` for the UI.

## Evals

A suite is the real feature function run over a dataset and graded by named scorers.

1. Copy `apps/api/evals/suites/message_triage/` to `evals/suites/<your_feature>/`.
2. In `suite.py`, change `target`, the input and expected models, and the scorer list.
3. Write rows in `dataset.jsonl`: `{"id", "input", "expected", "metadata"}`. Leave an expected field out when the row should not grade it.
4. Run `pnpm eval <your-feature>`.

Scorers:

- Deterministic scorers return `score(name, value)`.
- `judge(...)` in `evals/lib/judge.py` is an LLM judge that grades against a rubric and returns `pass` (1), `partial` (0.5) or `fail` (0), with its reasoning. It uses Sonnet, the same model as the feature.
- A scorer returns `not_applicable(name, reason)` when the row gives it nothing to check, so the row is left out of the mean.

The run prints a mean per score, the rows that scored below 1 with the judge's reasoning, and any errored rows. It writes the full report to `apps/api/output/evals/`. It exits 1 when more than 10% of rows errored or no row ran. When `BRAINTRUST_API_KEY` is set, the run is also logged as a Braintrust experiment in `BRAINTRUST_PROJECT`.

## Deploying to Cloud Run

`apps/api/Dockerfile` runs gunicorn on `$PORT`.

```bash
gcloud run deploy ai-personal-project-api --source apps/api --region us-central1 \
  --set-env-vars DATABASE_URL=postgresql+psycopg://USER:PASS@/DB?host=/cloudsql/PROJECT:REGION:INSTANCE \
  --set-secrets ANTHROPIC_API_KEY=anthropic-api-key:latest \
  --add-cloudsql-instances PROJECT:REGION:INSTANCE
```
