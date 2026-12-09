#!/usr/bin/env bash
# Evidence lives on an orphan branch so screenshots never enter main's history and bloat every clone.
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
body="$(gh pr view "$pr" --json body -q .body)"
dest="pr-$pr/$(date +%Y%m%d-%H%M%S)"

index_dir="$(mktemp -d)"
trap 'rm -rf "$index_dir"' EXIT
export GIT_INDEX_FILE="$index_dir/index"

parent=()
remote_status=0
git ls-remote --exit-code -q origin "refs/heads/$branch" >/dev/null || remote_status=$?
if [ "$remote_status" -eq 0 ]; then
  git fetch -q origin "$branch"
  parent=(-p "$(git rev-parse FETCH_HEAD)")
  git read-tree FETCH_HEAD
elif [ "$remote_status" -eq 2 ]; then
  git read-tree --empty
else
  echo "Could not reach origin to look up the $branch branch." >&2
  exit "$remote_status"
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
## Screenshots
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

body="$(START="$start_marker" END="$end_marker" SECTION="$section" perl -0777 -pe '
  my ($start, $end, $section) = @ENV{qw(START END SECTION)};
  my $seen = 0;
  my $replaced = s/^\Q$start\E[ \t]*\r?$(?:(?!^\Q$start\E).)*?^\Q$end\E[ \t]*\r?$/$seen++ ? "" : $section/gmse;
  s/\s+\z//;
  $_ = length ? "$_\n\n$section" : $section unless $replaced;
' <<<"$body")"
printf '%s\n' "$body" | gh pr edit "$pr" --body-file -
echo "Added ${#files[@]} files to PR $pr from $commit"
