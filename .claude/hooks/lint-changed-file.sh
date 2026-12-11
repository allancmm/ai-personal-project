#!/usr/bin/env bash
# PostToolUse hook: autofix the file Claude just wrote with Biome or Ruff,
# then report anything left over back to Claude (exit 2) so it can fix it.
set -uo pipefail

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel)}"
file="$(jq -r '.tool_input.file_path // .tool_response.filePath // empty')"

[[ -f "$file" && "$file" == "$root"/* ]] || exit 0

lint() {
  case "$file" in
    *.ts | *.tsx | *.js | *.jsx | *.mjs | *.mts | *.cjs | *.json | *.jsonc | *.css)
      local biome="$root/node_modules/.bin/biome"
      [[ -x "$biome" ]] || return 0
      cd "$root" && "$biome" check --write --diagnostic-level=error --max-diagnostics=10 \
        --no-errors-on-unmatched --files-ignore-unknown=true "$file"
      ;;
    *.py)
      [[ "$file" == "$root/apps/api/"* ]] || return 0
      cd "$root/apps/api" || return 0
      uv run --quiet ruff format --quiet "$file"
      uv run --quiet ruff check --fix "$file"
      ;;
  esac
}

output="$(lint 2>&1)" && exit 0

echo "Lint errors remain in $file after autofix:" >&2
echo "$output" >&2
exit 2
