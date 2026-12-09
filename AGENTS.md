# AGENTS.md

Starter for an AI personal project: a Flask API (`apps/api`), a React app (`apps/web`), Postgres in Docker, the Anthropic SDK, and an eval harness (`apps/api/evals`).

## General

- Keep changes surgical and simple; avoid unrelated cleanup, broad refactors, or speculative abstractions.
- Never commit `.env`. API settings are read from the environment through `apps/api/app/config.py`. Web client settings (none yet) go through `import.meta.env`; the dev proxy target is `API_URL`, read from the shell in `apps/web/vite.config.ts`.
- Node 24 (`.nvmrc`), Python 3.12 (`.python-version`), pnpm for every command. Python commands run through `uv`, wrapped by `apps/api/package.json`.

## Commands

```bash
pnpm dev                      # Postgres, migrations, API on :8080, web on :5173
pnpm stop                     # stop the API, web and Postgres started by pnpm dev
pnpm check                    # lint, typecheck and tests for both apps
pnpm lint:fix                 # Biome and Ruff autofix
pnpm eval message-triage      # run an eval suite (add --limit 3 for a quick run)
pnpm -F api evals:export-corrections  # advisor corrections to message_triage/candidates.jsonl for review
pnpm -F api db:revision "add x"  # new Alembic migration from model changes
pnpm evidence / --flow output/flow.ts  # screenshots and video of the running web app
pnpm evidence:publish 12      # embed them in PR #12's body
```

## Code standards

- Prefer simplicity, early exits, and precise types (no `any` in TypeScript, no untyped `dict` in Python where a Pydantic model fits).
- TypeScript: interfaces over types unless unions are needed, arrow functions, named exports, no type assertions (`as`), no chained ternaries.
- Python: type hints everywhere, Pydantic models at every boundary (HTTP, LLM output, dataset rows).
- Name a model through the `Model` enum in `app/llm.py`, never a raw model id string.
- Don't mask errors: add a `try`/`except` or `try`/`catch` only when the handler does something meaningful (retry, a deliberate fallback, cleanup, or turning it into a clear error for the caller). Otherwise let it raise.
- Use sentence case for UI text. Handle empty, loading and error states.
- Avoid comments; add one only when the why is hidden from the code.

## Layout

- `apps/api/app/features/<feature>/`: `schemas.py` (Pydantic), `models.py` (SQLAlchemy), `prompt.py`, `service.py` (logic, takes its LLM as an argument), `routes.py` (Flask blueprint).
- `apps/web/src/features/<feature>/`: components, `api.ts` (Zod schemas and TanStack Query hooks).
- `apps/api/evals/suites/<suite>/`: `suite.py`, `scorers.py`, `dataset.jsonl`.

## Testing

- Add a test only when it guards behavior users depend on and fails on a real regression. Assert through the public surface (HTTP routes, rendered UI), never the mocks.
- API tests use the `ai_personal_project_test` database and a fake LLM passed into the service, so they never call the network.

## Evals

- A suite is a target (the real feature function), a dataset, and named scorers. Name scores with `EVAL_KEY_*` constants.
- A scorer returns `not_applicable(...)` when the row gives it nothing to check. Never return 1 for "nothing to check"; return 0 only when it checked and found it wrong.
- Targets must not swallow errors silently: the runner records them per row, and the run fails when more than 10% of rows error or no row ran.

## Commits

Format: `<type>[(scope)]: <description>` (`feat`, `fix`, `docs`, `refactor`, `chore`, `test`), imperative mood, first line under 72 characters.

## Pull requests

- Write the body from `.github/pull_request_template.md`, keeping its headings and the `<!-- evidence:start -->`/`<!-- evidence:end -->` markers.
- Why: the problem or goal, not a restatement of the diff. What changed: a few bullets.
- Validation and Proof: only commands you actually ran and their real output; say what you did not run and why. Never invent results.
- When a PR changes UI in `apps/web`, fill Evidence with the `pr-evidence` skill (`.agents/skills/pr-evidence`); otherwise write "No UI changes."
