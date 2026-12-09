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

## 3. Check before publishing

Read every PNG. Recapture if a screenshot shows a spinner, an error you did not intend to show, or not the state you changed. Never publish screenshots with real customer data, secrets or tokens; use made-up input.

Submitting a form for real can call the LLM and write to the dev database. Do it only when the result is what the change is about.

## 4. Publish to the PR

The PR must exist first. Then:

```bash
pnpm evidence:publish <pr-number>
```

This commits the files to the `pr-evidence` branch (an orphan branch, so `main` never carries the images), pins links to that commit, and replaces the `## Screenshots` section of the PR body between `<!-- evidence:start -->` markers. Running it again replaces the section, so rerun after each UI change.

Screenshots render inline for anyone with repo access. GitHub does not play linked videos inline; the recording is a link.
