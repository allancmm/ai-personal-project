#!/usr/bin/env bash
# Captures the same screens from main so reviewers can compare before and after.
set -euo pipefail

root="$(git rev-parse --show-toplevel)"
port="${EVIDENCE_BASELINE_PORT:-5174}"
out="output/evidence-main"

git -C "$root" fetch -q origin main
base="$(git -C "$root" rev-parse FETCH_HEAD)"

worktree="$(mktemp -d)"
server_pid=""
finished=""
cleanup() {
  [ -n "$finished" ] || rm -rf "$root/apps/web/$out"
  if [ -n "$server_pid" ]; then
    kill "$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
  fi
  git -C "$root" worktree remove --force "$worktree" 2>/dev/null || rm -rf "$worktree"
  git -C "$root" worktree prune
}
trap cleanup EXIT
trap 'exit 130' INT TERM

git -C "$root" worktree add -q --detach "$worktree" "$base"
echo "Installing main's dependencies"
(cd "$worktree" && pnpm install --frozen-lockfile --prefer-offline --silent)

echo "Serving main (${base:0:7}) on http://localhost:$port"
(cd "$worktree/apps/web" && exec ./node_modules/.bin/vite --port "$port" --strictPort --logLevel error) &
server_pid=$!

for _ in $(seq 1 60); do
  curl -sf -o /dev/null "http://localhost:$port" && break
  kill -0 "$server_pid" 2>/dev/null || { echo "main's web server exited before it answered." >&2; exit 1; }
  sleep 1
done
curl -sf -o /dev/null "http://localhost:$port" || { echo "main's web server did not answer on port $port." >&2; exit 1; }

(cd "$root/apps/web" && node scripts/evidence.ts --base-url "http://localhost:$port" --out "$out" "$@")
printf '%s\n' "$base" >"$root/apps/web/$out/BASE"
finished=1
echo "Captured main at ${base:0:7} into apps/web/$out"
