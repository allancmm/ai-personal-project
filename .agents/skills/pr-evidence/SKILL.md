---
name: pr-evidence
description: Capture screenshots and a screen recording of the web UI a change touched, and embed them in its pull request as evidence. Use when opening or updating a PR that changes anything under apps/web, or when asked for screenshots, a recording or visual evidence of a UI change.
---

# PR evidence

Show reviewers the UI your change touched, captured from the running app.

## 1. Make sure the app is running

On a fresh clone, install the browser once with `pnpm -F web exec playwright install chromium`.

`pnpm dev` serves the web app on http://localhost:5173. If nothing answers there, start it in the background and wait until it does. Point at another host with `--base-url` or `EVIDENCE_BASE_URL`.

## 2. Capture

Pick the routes and states your diff changed, not the whole app.

Static pages, one full-page screenshot each:

```bash
pnpm evidence / /settings
```

Interactions (filling a form, opening a dialog, an empty or error state) go in a flow file. Write it under `apps/web/output/` (gitignored); paths are relative to `apps/web`:

```ts
import type { EvidenceFlowContext } from '../scripts/evidence.ts'

export const run = async ({ page, capture }: EvidenceFlowContext) => {
  await page.goto('/', { waitUntil: 'networkidle' })
  await page.getByLabel('Message').fill('My brakes are squeaking again.')
  await capture('form filled')
  await page.getByRole('button', { name: 'Triage message' }).click()
  await page.getByText('Recent messages').waitFor()
  await capture('triaged')
}
```

```bash
pnpm evidence --flow output/flow.ts
```

Add `--mobile` when the change affects layout, to capture a 390px viewport too. Each viewport also records a `.webm` video of the whole session.

Output lands in `apps/web/output/evidence/`, cleared on every run.

## 3. Capture main to compare

Run the same capture against `main`, with the same paths, `--flow` and `--mobile`, so the file names pair up:

```bash
pnpm evidence:baseline / /settings
pnpm evidence:baseline --flow output/flow.ts
```

It checks out the tip of `origin/main` in a temporary worktree, installs its dependencies, serves its web app on port 5174 (`EVIDENCE_BASELINE_PORT` to change) against the API already running from `pnpm dev`, and writes to `apps/web/output/evidence-main/`. The worktree and server are removed when it finishes. A failed run keeps the previous capture.

`pnpm evidence` clears `apps/web/output/evidence-main/`, so capture `main` after it, and again after every `pnpm evidence` rerun.

A flow that drives UI this change adds will fail on `main`. Write a second flow under `apps/web/output/` that reaches the closest existing state and calls `capture()` the same number of times, in the same order, with the same names: file names carry a running number (`desktop-03-result.png`), so one skipped call misaligns every later pair. Skip this step when the change adds a brand-new screen with nothing to compare.

## 4. Check before publishing

Read every PNG, the `main` ones too. Recapture if a screenshot shows a spinner, an error you did not intend to show, or not the state you changed. Never publish screenshots with real customer data, secrets or tokens; use made-up input.

Submitting a form for real can call the LLM and write to the dev database. Do it only when the result is what the change is about.

## 5. Publish to the PR

The PR must exist first. Then:

```bash
pnpm evidence:publish <pr-number>
```

This commits the files to the `pr-evidence` branch (an orphan branch, so `main` never carries the images), pins links to that commit, and replaces the `## Evidence` section of the PR body between `<!-- evidence:start -->` markers. Running it again replaces the section, so rerun after each UI change.

When `apps/web/output/evidence-main/` has files, they are pushed alongside and each screenshot shows as a `main | this PR` table; screenshots only one side has are marked "not captured on main" or "main only, not captured in this PR".

Screenshots render inline for anyone with repo access. GitHub does not play linked videos inline; the recording is a link.
