#!/usr/bin/env bash
# PostToolUse hook: exit 2 shows Claude the lint errors left in the file it just edited.
# F401 is never autofixed: Claude often adds an import one edit before the code that uses it.
set -uo pipefail

command -v jq >/dev/null || { echo "Lint hook needs jq: install it to lint edited files." >&2; exit 1; }

root="$(realpath "${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel)}")"
file="$(jq -r '.tool_input.file_path // .tool_response.filePath // empty')"

[[ -f "$file" ]] || exit 0
file="$(realpath "$file")"
[[ "$file" == "$root"/* ]] || exit 0
cd "$root" || exit 1

lint() {
  case "$file" in
    *.ts | *.tsx | *.js | *.jsx | *.mjs | *.mts | *.cjs | *.json | *.jsonc | *.css)
      local options=(--no-errors-on-unmatched --files-ignore-unknown=true)
      pnpm -s exec biome format --write "${options[@]}" "$file"
      pnpm -s exec biome lint --write --diagnostic-level=error --max-diagnostics=10 "${options[@]}" "$file"
      ;;
    *.py)
      [[ "$file" == "$root/apps/api/"* ]] || return 0
      pnpm -s -F api exec uv run --quiet ruff format --quiet "$file"
      pnpm -s -F api exec uv run --quiet ruff check --fix --unfixable F401 "$file"
      ;;
  esac
}

output="$(lint 2>&1)" && exit 0

echo "Lint errors remain in $file after autofix:" >&2
echo "$output" >&2
exit 2
