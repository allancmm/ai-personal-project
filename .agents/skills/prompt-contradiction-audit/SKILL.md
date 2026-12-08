---
name: prompt-contradiction-audit
description: Audits an edit to text an LLM reads (a system prompt, a user prompt builder, a Pydantic output field description or Literal, an eval rubric or the judge prompt) for contradictions with everything else that text meets, verifies each one, reports it with a fix, and applies only the fixes the person picks. Use when a diff touches prompt.py, an LLM output model in schemas.py, scorers.py rubrics, dataset.jsonl rubrics or evals/lib/judge.py, before committing or when reviewing such a change.
---

# Prompt contradiction audit

A prompt edit can contradict text or code it never mentions: the output schema sent in the same call, the code that stores the result, the UI that renders it, or the rubric that grades it. This audit finds the contradictions an edit creates or widens, checks each against the code, and leaves the decision on each to the person.

Scope is contradictions only: two pieces of text, or text and code, that tell the model or the system opposite things. Other bugs found on the way get one line in the report and no fix.

## Step 1. What changed

Diff against the base the person names, or else `main`: `git diff <base> -- apps/api`. Text an LLM reads lives in:

- `apps/api/app/features/<feature>/prompt.py`: `SYSTEM_PROMPT` and the user prompt builder.
- `apps/api/app/features/<feature>/schemas.py`: the LLM output model. `AnthropicLLM.generate` in `apps/api/app/llm.py` sends `output.model_json_schema()` as the tool schema, so every `Field(description=...)`, `Literal` value and docstring on that model reaches the model.
- `apps/api/evals/suites/<suite>/scorers.py` (rubrics), `dataset.jsonl` (per-row rubrics and expected values) and `apps/api/evals/lib/judge.py` (`JUDGE_SYSTEM_PROMPT`).

If none of these changed, say so in one line and stop.

For each edited unit, read it whole at base (`git show <base>:<path>`) and at head. List its claims, keyed by subject (a field, an enum value, a length limit, a tone, an audience, what counts as a category). Include removed claims: a removal can leave a rubric or code enforcing something the model is no longer told.

## Step 2. Where the other side can sit

Check each claim against every entry on the same subject:

| Place | What to compare |
|---|---|
| Same call | System prompt, user prompt builder, output model descriptions, enum values, docstrings |
| Input | The request model: length limits, optional fields, and what a missing value becomes in the prompt builder |
| Code acting on the output | `service.py`, `models.py` (column types and lengths), `routes.py` |
| Eval | Scorers, the base rubric, per-row `reply_rubric`, dataset `expected` values, the judge prompt |
| UI | The Zod schema and label maps in `apps/web/src/features/<feature>/api.ts`, and the components that render each field |
| Settings | The `Model` and `max_tokens` on the call |

Also search each claim's key terms (field names, enum values, numbers) across `apps/api` and `apps/web/src`, and read every hit that sets, compares, defaults or renders the value.

## Step 3. Verify each candidate

A candidate is a pair that pulls in opposite directions. Before reporting it, name a concrete run where both sides are active. Rule it out when:

- the two sides never meet in one run;
- the quote was misread or dropped a qualifier;
- the difference and its effect are deliberate;
- code already makes the outcome consistent;
- no reader acts on the output that would differ.

Label each survivor **new** (absent at base), **widened** (present at base, and an edited line is one side of it), **pre-existing** or **resolved**.

## Step 4. Report

For each new or widened contradiction:

- **When**: the run that triggers it.
- **What it does**: the effect, and who sees it (the customer, the service advisor, the eval score).
- **Side A** and **Side B**: exact quotes with `path:line`.
- **Fix**: the exact before and after text, on the side with the smaller reach. When code already decides the outcome, change the text to match the code. A fix that touches code names the test it needs.

List pre-existing, resolved and ruled-out candidates on one line each.

## Step 5. Decide and apply

Ask the person about each contradiction with the AskQuestion tool: apply the fix, apply an alternative, keep as is, or defer. Collect every decision before changing anything, then apply only the chosen fixes and run `pnpm check`.

End with the eval command for the touched suite (`pnpm eval <suite>`, or `--limit 3` for a quick run). Evals call the API and cost money, so running them is the person's call.
