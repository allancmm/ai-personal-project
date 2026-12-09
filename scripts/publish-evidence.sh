#!/usr/bin/env bash
# Evidence lives on an orphan branch so screenshots never enter main's history and bloat every clone.
set -euo pipefail

pr="${1:?usage: pnpm evidence:publish <pr-number> [evidence-dir] [main-evidence-dir]}"
src="${2:-apps/web/output/evidence}"
baseline="${3:-apps/web/output/evidence-main}"
branch="pr-evidence"
start_marker="<!-- evidence:start -->"
end_marker="<!-- evidence:end -->"

shopt -s nullglob
files=("$src"/*.png "$src"/*.webm)
if [ ${#files[@]} -eq 0 ]; then
  echo "No .png or .webm files in $src. Run pnpm evidence first." >&2
  exit 1
fi
baseline_files=("$baseline"/*.png "$baseline"/*.webm)
base_sha=""
if [ ${#baseline_files[@]} -gt 0 ]; then
  base_sha="$(cat "$baseline/BASE" 2>/dev/null || true)"
  echo "Including main screenshots from $baseline (main @ ${base_sha:-unknown})"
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
for file in ${baseline_files[@]+"${baseline_files[@]}"}; do
  blob="$(git hash-object -w "$file")"
  git update-index --add --cacheinfo 100644 "$blob" "$dest/main/$(basename "$file")"
done

tree="$(git write-tree)"
commit="$(git commit-tree "$tree" ${parent[@]+"${parent[@]}"} -m "chore: add UI evidence for PR $pr")"
git push -q origin "$commit:refs/heads/$branch"
unset GIT_INDEX_FILE

url_for() { printf 'https://github.com/%s/blob/%s/%s?raw=true' "$repo" "$commit" "$1"; }

section="$start_marker
## Evidence
"
if [ ${#baseline_files[@]} -gt 0 ]; then
  section+="
Compared with \`main\`${base_sha:+ @ ${base_sha:0:7}}.
"
fi
for file in "${files[@]}"; do
  name="$(basename "$file")"
  url="$(url_for "$dest/$name")"
  main_url=""
  [ -f "$baseline/$name" ] && main_url="$(url_for "$dest/main/$name")"
  case "$name" in
    *.png)
      if [ -n "$main_url" ]; then
        section+="
**${name%.png}**

| main | this PR |
| --- | --- |
| ![main $name]($main_url) | ![$name]($url) |
"
      elif [ ${#baseline_files[@]} -gt 0 ]; then
        section+="
**${name%.png}** (not captured on main)

![$name]($url)
"
      else
        section+="
**${name%.png}**

![$name]($url)
"
      fi ;;
    *.webm)
      if [ -n "$main_url" ]; then
        section+="
▶️ Recording: ${name%.webm} ([main]($main_url) · [this PR]($url))
"
      else
        section+="
▶️ [Recording: ${name%.webm}]($url)
"
      fi ;;
  esac
done
for file in ${baseline_files[@]+"${baseline_files[@]}"}; do
  name="$(basename "$file")"
  [ -f "$src/$name" ] && continue
  url="$(url_for "$dest/main/$name")"
  case "$name" in
    *.png) section+="
**${name%.png}** (main only, not captured in this PR)

![main $name]($url)
" ;;
    *.webm) section+="
▶️ [Recording on main: ${name%.webm}]($url)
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
echo "Added ${#files[@]} files and ${#baseline_files[@]} main files to PR $pr from $commit"
