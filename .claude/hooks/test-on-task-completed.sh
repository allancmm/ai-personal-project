#!/usr/bin/env bash
# TaskCompleted hook: run the tests related to the files changed on this branch
# (committed since main, uncommitted and untracked). Exit 2 blocks the task from
# being marked completed and shows Claude the failures.
set -uo pipefail

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel)}"
cd "$root" || exit 0

base="$(git merge-base HEAD origin/main 2>/dev/null || git rev-parse HEAD)"
mapfile -t changed < <(
  { git diff --name-only "$base"; git ls-files --others --exclude-standard; } | sort -u
)

web_files=()
web_full=false
api_targets=()
api_full=false

for f in "${changed[@]}"; do
  [[ -e "$f" ]] || continue
  case "$f" in
    apps/web/src/*.ts | apps/web/src/*.tsx)
      [[ "$f" == apps/web/src/test/* ]] && web_full=true || web_files+=("${f#apps/web/}")
      ;;
    apps/web/package.json | apps/web/vite.config.ts | apps/web/tsconfig*.json) web_full=true ;;
    apps/api/tests/test_*.py | apps/api/evals/tests/test_*.py) api_targets+=("${f#apps/api/}") ;;
    apps/api/app/features/*/*)
      feature="$(cut -d/ -f5 <<<"$f")"
      for t in apps/api/tests/test_"$feature"*.py apps/api/evals/tests/test_"$feature"*.py; do
        [[ -e "$t" ]] && api_targets+=("${t#apps/api/}")
      done
      ;;
    apps/api/evals/*.py) api_targets+=("evals/tests") ;;
    apps/api/*.py | apps/api/pyproject.toml | apps/api/uv.lock | apps/api/alembic.ini) api_full=true ;;
  esac
done

failures=""
notes=""

if $web_full || ((${#web_files[@]})); then
  vitest="$root/apps/web/node_modules/.bin/vitest"
  if [[ ! -x "$vitest" ]]; then
    notes+="Web tests skipped: run pnpm install first. "
  elif $web_full; then
    out="$(cd apps/web && "$vitest" --run 2>&1)" || failures+=$'\n## Web tests\n'"$out"
  else
    out="$(cd apps/web && "$vitest" related --run --passWithNoTests "${web_files[@]}" 2>&1)" ||
      failures+=$'\n## Web tests\n'"$out"
  fi
fi

if $api_full; then
  api_targets=(tests evals/tests)
fi

if ((${#api_targets[@]})) && [[ ! -f .env && -z "${DATABASE_URL:-}" ]]; then
  notes+="API tests skipped: no .env (copy .env.example to .env). "
  api_targets=()
fi

if ((${#api_targets[@]})); then
  mapfile -t api_targets < <(printf '%s\n' "${api_targets[@]}" | sort -u)
  needs_db=false
  for t in "${api_targets[@]}"; do [[ "$t" == tests* ]] && needs_db=true; done

  db_up() { (exec 3<>/dev/tcp/127.0.0.1/5433) 2>/dev/null; }
  if $needs_db && ! db_up && docker info >/dev/null 2>&1; then
    docker compose up -d --wait postgres >/dev/null 2>&1
  fi
  if $needs_db && ! db_up; then
    notes+="API database tests skipped: Postgres is not running on :5433 (pnpm db:up). "
    mapfile -t api_targets < <(printf '%s\n' "${api_targets[@]}" | grep -v '^tests')
  fi

  if ((${#api_targets[@]})); then
    out="$(cd apps/api && uv run --quiet pytest -q "${api_targets[@]}" 2>&1)" ||
      failures+=$'\n## API tests\n'"$out"
  fi
fi

if [[ -n "$failures" ]]; then
  echo "Related tests fail, so the task is not complete yet. Fix them first:" >&2
  tail -c 8000 <<<"$failures" >&2
  exit 2
fi

if [[ -n "$notes" ]]; then
  jq -n --arg msg "$notes" '{systemMessage: $msg}'
fi
exit 0
