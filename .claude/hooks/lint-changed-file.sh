#!/usr/bin/env bash
# PostToolUse hook: autofix the file Claude just wrote with Biome or Ruff,
# then report anything left over back to Claude (exit 2) so it can fix it.
set -uo pipefail

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel)}"
file="$(jq -r '.tool_input.file_path // .tool_response.filePath // empty')"

[[ -z "$file" || ! -f "$file" ]] && exit 0
[[ "$file" != "$root"/* ]] && exit 0

case "$file" in
  *.ts | *.tsx | *.js | *.jsx | *.mjs | *.mts | *.cjs | *.json | *.jsonc | *.css)
    biome="$root/node_modules/.bin/biome"
    [[ -x "$biome" ]] || exit 0
    output="$(cd "$root" && "$biome" check --write --diagnostic-level=error --max-diagnostics=10 \
      --no-errors-on-unmatched --files-ignore-unknown=true "$file" 2>&1)"
    ;;
  *.py)
    [[ "$file" == "$root/apps/api/"* ]] || exit 0
    (cd "$root/apps/api" && uv run --quiet ruff format --quiet "$file")
    output="$(cd "$root/apps/api" && uv run --quiet ruff check --fix "$file" 2>&1)"
    ;;
  *) exit 0 ;;
esac

status=$?
if [[ $status -ne 0 ]]; then
  echo "Lint errors remain in $file after autofix:" >&2
  echo "$output" >&2
  exit 2
fi
exit 0
