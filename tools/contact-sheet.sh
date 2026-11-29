#!/usr/bin/env bash
# Contact sheet of every PNG in a directory (sorted by name), with ffmpeg's tile filter.
#   tools/contact-sheet.sh <dir> <out.png> [columns=4] [tile-width=480]
set -euo pipefail
DIR=${1:?usage: contact-sheet.sh <dir> <out.png> [columns] [tile-width]}
OUT=${2:?usage: contact-sheet.sh <dir> <out.png> [columns] [tile-width]}
COLS=${3:-4}; W=${4:-480}
command -v ffmpeg >/dev/null || { echo "contact-sheet: ffmpeg is needed" >&2; exit 1; }
mapfile -t files < <(find "$DIR" -maxdepth 1 -name '*.png' ! -path "$OUT" | sort)
[ ${#files[@]} -gt 0 ] || { echo "contact-sheet: no PNG files in $DIR" >&2; exit 1; }
rows=$(( (${#files[@]} + COLS - 1) / COLS ))
list=$(mktemp)
trap 'rm -f "$list"' EXIT
for f in "${files[@]}"; do printf "file '%s'\n" "$(realpath "$f")" >> "$list"; done
ffmpeg -hide_banner -loglevel error -y -f concat -safe 0 -i "$list" \
  -vf "scale=$W:-2,tile=${COLS}x${rows}:padding=4:color=0x1e1e1e" -frames:v 1 "$OUT"
echo "$OUT (${#files[@]} images)"
