#!/usr/bin/env bash
# Re-skins the generated profile summary cards to match the README palette.
# Usage: theme-cards.sh <source-theme-dir> <output-dir>
set -euo pipefail

src="${1:?source theme directory}"
out="${2:?output directory}"

cards=(
  0-profile-details
  1-repos-per-language
  2-most-commit-language
  3-stats
  4-productive-time
)

mkdir -p "$out"

for card in "${cards[@]}"; do
  in_file="$src/$card.svg"
  [ -s "$in_file" ] || { echo "::error::missing or empty card: $in_file"; exit 1; }

  # github_dark colour -> README palette
  sed -E \
    -e 's/#0d1117/#060a12/Ig' \
    -e 's/#2e343b/#16233a/Ig' \
    -e 's/#0366d6/#6ee7ff/Ig' \
    -e 's/#77909c/#8fa3bd/Ig' \
    -e 's/#8b949e/#3d8ba6/Ig' \
    -e 's/#40c463/#6ee7ff/Ig' \
    "$in_file" > "$out/$card.svg"

  grep -qi '#6ee7ff' "$out/$card.svg" \
    || echo "::warning::$card.svg was not re-skinned; the upstream theme colours may have changed"
done

ls -l "$out"
