#!/usr/bin/env bash
# TaskCompleted hook: run the tests related to the files changed on this branch
# (committed since main, uncommitted and untracked). Exit 2 blocks the task from
# being marked completed and shows Claude the failures.
# Kept to bash 3.2 for macOS: no mapfile, and ${a[@]+"${a[@]}"} for arrays that may be empty under set -u.
set -uo pipefail

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel)}"
cd "$root" || exit 1

base=""
for ref in origin/main origin/HEAD $(git for-each-ref --format='%(refname:short)' 'refs/remotes/*/main') main '@{upstream}'; do
  base="$(git merge-base HEAD "$ref" 2>/dev/null)" && break
done
if [[ -z "$base" ]]; then
  echo "Related tests not run: no main branch to compare with, so the branch's changes are unknown (git fetch origin main)." >&2
  exit 1
fi

changed=()
while IFS= read -r f; do changed+=("$f"); done < <(
  {
    git -c core.quotePath=false diff --name-only "$base"
    git -c core.quotePath=false ls-files --others --exclude-standard
  } | sort -u
)

web_files=()
web_full=false
api_targets=()
api_full=false

for f in ${changed[@]+"${changed[@]}"}; do
  case "$f" in
    apps/web/src/test/*) web_full=true ;;
    apps/web/src/*.ts | apps/web/src/*.tsx)
      if [[ -e "$f" ]]; then
        web_files+=("${f#apps/web/}")
      else
        web_full=true
      fi
      ;;
    apps/web/package.json | apps/web/vite.config.ts | apps/web/tsconfig*.json) web_full=true ;;
    package.json | pnpm-lock.yaml | pnpm-workspace.yaml) web_full=true ;;
    apps/api/tests/test_*.py | apps/api/evals/tests/test_*.py)
      if [[ -e "$f" ]]; then api_targets+=("${f#apps/api/}"); fi
      ;;
    apps/api/app/features/*/*)
      [[ -e "$f" ]] || api_full=true
      feature="$(cut -d/ -f5 <<<"$f")"
      for t in apps/api/tests/test_"$feature"*.py apps/api/evals/tests/test_"$feature"*.py; do
        if [[ -e "$t" ]]; then api_targets+=("${t#apps/api/}"); fi
      done
      ;;
    apps/api/evals/*.py) api_targets+=("evals/tests") ;;
    apps/api/*.py | apps/api/pyproject.toml | apps/api/uv.lock | apps/api/alembic.ini) api_full=true ;;
  esac
done

failures=""
notes=""

if $web_full || ((${#web_files[@]})); then
  if [[ ! -d apps/web/node_modules ]]; then
    notes+="Web tests skipped: run pnpm install first. "
  else
    vitest_args=()
    $web_full || vitest_args=(related --passWithNoTests "${web_files[@]}")
    out="$(pnpm -s -F web test ${vitest_args[@]+"${vitest_args[@]}"} 2>&1)" || failures+=$'\n## Web tests\n'"$out"
  fi
fi

if $api_full; then
  api_targets=(tests evals/tests)
fi

if ((${#api_targets[@]})) && [[ ! -f .env && -z "${DATABASE_URL:-}" ]]; then
  notes+="API tests skipped: no .env (copy .env.example to .env). "
  api_targets=()
fi

test_database_url="${TEST_DATABASE_URL:-}"
if [[ -z "$test_database_url" && -f .env ]]; then
  test_database_url="$(sed -nE 's/^[[:space:]]*(export[[:space:]]+)?TEST_DATABASE_URL[[:space:]]*=[[:space:]]*//p' .env |
    tail -n 1 | tr -d '\r')"
  case "$test_database_url" in
    \"*) test_database_url="${test_database_url#\"}" test_database_url="${test_database_url%%\"*}" ;;
    \'*) test_database_url="${test_database_url#\'}" test_database_url="${test_database_url%%\'*}" ;;
    *) test_database_url="$(sed -E 's/[[:space:]]+#.*//; s/[[:space:]]+$//' <<<"$test_database_url")" ;;
  esac
fi
db_address="${test_database_url#*://}"
db_address="${db_address##*@}"
db_address="${db_address%%/*}"
db_host="${db_address%%:*}"
[[ -n "$db_host" ]] || db_host=localhost
db_port=5432
[[ "$db_address" == *:* ]] && db_port="${db_address##*:}"

postgres_running() { (exec 3<>"/dev/tcp/$db_host/$db_port") 2>/dev/null; }

if ((${#api_targets[@]})); then
  targets=()
  needs_db=false
  while IFS= read -r t; do
    targets+=("$t")
    [[ "$t" == tests* ]] && needs_db=true
  done < <(printf '%s\n' "${api_targets[@]}" | sort -u)

  skip_db=false
  if $needs_db && [[ -z "$test_database_url" ]]; then
    notes+="API database tests skipped: TEST_DATABASE_URL is not set (copy .env.example to .env). "
    skip_db=true
  elif $needs_db && ! postgres_running; then
    notes+="API database tests skipped: Postgres is not running on $db_host:$db_port (pnpm db:up). "
    skip_db=true
  fi

  api_run=()
  for t in "${targets[@]}"; do
    if $skip_db && [[ "$t" == tests* ]]; then continue; fi
    api_run+=("$t")
  done

  if ((${#api_run[@]})); then
    out="$(pnpm -s -F api test "${api_run[@]}" 2>&1)" || failures+=$'\n## API tests\n'"$out"
  fi
fi

if [[ -n "$failures" ]]; then
  echo "Related tests fail, so the task is not complete yet. Fix them first:" >&2
  tail -c 8000 <<<"$failures" >&2
  exit 2
fi

if [[ -n "$notes" ]]; then
  printf '{"systemMessage": "%s"}\n' "$(sed 's/[\\"]/\\&/g' <<<"$notes")"
fi
exit 0
