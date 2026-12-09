#!/usr/bin/env bash
# Commits UI evidence to the pr-evidence branch (outside main's history) and embeds it in the PR body.
set -euo pipefail

pr="${1:?usage: pnpm evidence:publish <pr-number> [evidence-dir]}"
src="${2:-apps/web/output/evidence}"
branch="pr-evidence"
start_marker="<!-- evidence:start -->"
end_marker="<!-- evidence:end -->"

shopt -s nullglob
files=("$src"/*.png "$src"/*.webm)
if [ ${#files[@]} -eq 0 ]; then
  echo "No .png or .webm files in $src. Run pnpm evidence first." >&2
  exit 1
fi

repo="$(gh repo view --json nameWithOwner -q .nameWithOwner)"
dest="pr-$pr/$(date +%Y%m%d-%H%M%S)"

index_dir="$(mktemp -d)"
trap 'rm -rf "$index_dir"' EXIT
export GIT_INDEX_FILE="$index_dir/index"

parent=()
if git fetch -q origin "$branch" 2>/dev/null; then
  parent=(-p "$(git rev-parse FETCH_HEAD)")
  git read-tree FETCH_HEAD
else
  git read-tree --empty
fi

for file in "${files[@]}"; do
  blob="$(git hash-object -w "$file")"
  git update-index --add --cacheinfo 100644 "$blob" "$dest/$(basename "$file")"
done

tree="$(git write-tree)"
commit="$(git commit-tree "$tree" ${parent[@]+"${parent[@]}"} -m "chore: add UI evidence for PR $pr")"
git push -q origin "$commit:refs/heads/$branch"
unset GIT_INDEX_FILE

section="$start_marker
## Evidence
"
for file in "${files[@]}"; do
  name="$(basename "$file")"
  url="https://github.com/$repo/blob/$commit/$dest/$name?raw=true"
  case "$name" in
    *.png) section+="
**${name%.png}**

![$name]($url)
" ;;
    *.webm) section+="
▶️ [Recording: ${name%.webm}]($url)
" ;;
  esac
done
section+="
$end_marker"

body="$(gh pr view "$pr" --json body -q .body | perl -0pe "s/\\n*\\Q$start_marker\\E.*\\Q$end_marker\\E//s")"
printf '%s\n\n%s\n' "$body" "$section" | gh pr edit "$pr" --body-file -
echo "Added ${#files[@]} files to PR $pr from $commit"
