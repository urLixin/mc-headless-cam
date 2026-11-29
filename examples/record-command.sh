#!/usr/bin/env bash
# Record what a player sees while a server command runs: start recording, run the command
# over RCON, take stills every few seconds, collect the MP4 and a contact sheet.
# Use it for plugin intros, cutscenes, particle effects, title animations...
#   examples/record-command.sh <out-dir> <seconds> <server command...>
#   examples/record-command.sh out 12 "title @a title {\"text\":\"Hello\"}"
# Needs a running client (mccam launch) on the mccam test server (mccam server start).
set -euo pipefail
MCCAM="$(cd "$(dirname "$0")/.." && pwd)/bin/mccam"
OUT=${1:?usage: record-command.sh <out-dir> <seconds> <server command...>}
SEC=${2:?seconds}; shift 2
CMD="$*"; [ -n "$CMD" ] || { echo "give a server command" >&2; exit 2; }
EVERY=${EVERY:-3}
mkdir -p "$OUT"

"$MCCAM" recbg "$SEC" 30
"$MCCAM" server rcon "$CMD"
start=$(date +%s)
for ((s = 1; s < SEC; s += EVERY)); do
  while [ $(( $(date +%s) - start )) -lt "$s" ]; do sleep 0.2; done
  "$MCCAM" shot "$OUT/t$(printf %03d "$s").png" >/dev/null
done
"$MCCAM" recwait "$OUT/recording.mp4"
"$(dirname "$0")/../tools/contact-sheet.sh" "$OUT" "$OUT/sheet.png"
