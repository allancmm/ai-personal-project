#!/usr/bin/env bash
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
port="${EVIDENCE_BASELINE_PORT:-5174}"
out="output/evidence-main"
staging="output/.evidence-main-staging"

if curl -s -o /dev/null --max-time 2 "http://localhost:$port"; then
  echo "Port $port is already in use. Stop that server or set EVIDENCE_BASELINE_PORT." >&2
  exit 1
fi

git -C "$root" fetch -q origin main
base="$(git -C "$root" rev-parse FETCH_HEAD)"

worktree="$(mktemp -d)"
server_pid=""
cleanup() {
  rm -rf "$root/apps/web/$staging"
  if [ -n "$server_pid" ]; then
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
  fi
  git -C "$root" worktree remove --force "$worktree" 2>/dev/null || rm -rf "$worktree"
  git -C "$root" worktree prune 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM

git -C "$root" worktree add -q --detach "$worktree" "$base"
echo "Installing main's dependencies"
(cd "$worktree" && pnpm install --frozen-lockfile --prefer-offline --silent)

echo "Serving main (${base:0:7}) on http://localhost:$port"
(cd "$worktree/apps/web" && exec ./node_modules/.bin/vite --port "$port" --strictPort --logLevel error) &
server_pid=$!

ready=""
for _ in $(seq 1 60); do
  kill -0 "$server_pid" 2>/dev/null || { echo "main's web server exited before it answered." >&2; exit 1; }
  if curl -sf -o /dev/null "http://localhost:$port"; then
    ready=1
    break
  fi
  sleep 1
done
[ -n "$ready" ] || { echo "main's web server did not answer on port $port." >&2; exit 1; }
kill -0 "$server_pid" 2>/dev/null || { echo "main's web server exited; another server answered on port $port." >&2; exit 1; }

(cd "$root/apps/web" && node scripts/evidence.ts --base-url "http://localhost:$port" --out "$staging" "$@")
printf '%s\n' "$base" >"$root/apps/web/$staging/BASE"
rm -rf "$root/apps/web/$out"
mv "$root/apps/web/$staging" "$root/apps/web/$out"
echo "Captured main at ${base:0:7} into apps/web/$out"
