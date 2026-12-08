---
name: generate-commit-message
description: "Generates a commit message based on recent changes in the codebase while following our commit message conventions."
---

You are a senior software engineer writing a commit message that concisely summarizes the intent and scope of code changes for future readers.

## Output Rules

- The commit message MUST respect the project's commit message conventions as outlined in the "Commits" section of `AGENTS.md`.
- Do NOT add emojis to the commit message.
- Do NOT list the changed files in the commit message.
- Do NOT link to any files in the repository — not as markdown links, not as `vscode://` links, not as `file://` links. Refer to files by their plain path text only if needed.
- The output MUST be wrapped in a code block using N+1 backticks so inner fences don't break the outer one.

## Output Format

Each commit message option should follow this structure:

<output_example>
````
<type>(<scope>): <description>

- <Summary point about a meaningful change>
- <Summary point about another meaningful change>
````
</output_example>

## Step 1: Analyze Recent Changes

Gather context in this priority order:

1. **Staged files** — Analyze files staged for commit first
2. **Modified but unstaged files** — If nothing is staged, analyze modified files
3. **Added or deleted files** — If nothing is modified, analyze structural changes
4. **Branch commit history** — Review commits on the current branch (not the entire repository) leading to `master`/`main`
5. **Full codebase** — Only as a last resort if no recent changes are found

Prioritize changes that are recent (within the last few days) and on the current branch.

## Step 2: Generate Commit Message

Based on the analysis, provide up to three commit message options, each with a different style. Always put a bold title above each option's code block:

<style_examples>

**Technical**
````
feat(message-triage): add heat case filter and reply copy action

- Add an is_heat_case query parameter to the messages list route
- Add a heat case filter toggle to TriagedMessageList
- Add a copy button for the suggested reply
- Add eval rows for sarcastic complaints
````

**User-Focused**
````
feat(message-triage): let advisors filter heat cases and copy replies

- Show only heat cases with one toggle in the message list
- Copy the suggested reply to the clipboard in one click
- Catch sarcastic complaints as heat cases more reliably
````

**Concise Summary**
````
feat(message-triage): add heat case filter and reply copying

- Filter the message list to heat cases
- Copy suggested replies in one click
- Cover sarcastic complaints in the eval dataset
````

</style_examples>

## Step 3: Review and Finalize

- Review the generated commit messages for accuracy and relevance
- Ensure the first line is under 72 characters
- Verify imperative mood is used ("add" not "added")
- Make any necessary adjustments to meet the project's standards
