#!/usr/bin/env bash
# Two real clients at once: "cam" (player Camera) and "watcher" (player Watcher), each in
# its own container with its own virtual screen. Watcher films Camera from a few blocks off.
#   examples/two-clients.sh <out-dir>
# Needs the mccam test server (mccam server start --accept-eula).
set -euo pipefail
MCCAM="$(cd "$(dirname "$0")/.." && pwd)/bin/mccam"
OUT=${1:?usage: two-clients.sh <out-dir>}
mkdir -p "$OUT"
r() { "$MCCAM" server rcon "$*" >/dev/null; }

"$MCCAM" launch --name cam --user Camera --wait
"$MCCAM" launch --name watcher --user Watcher --wait
r "time set 1000"
r "execute as Camera at @s run tp Watcher ^ ^1 ^-6 facing entity Camera eyes"
sleep 3
"$MCCAM" recbg --name cam 6
"$MCCAM" recbg --name watcher 6
# Camera jumps and turns while both record; hold a mouse button with xdo mousedown/mouseup.
for _ in 1 2 3; do "$MCCAM" xdo --name cam key --delay 300 space; sleep 1; done
"$MCCAM" xdo --name cam mousemove_relative -- 200 0
"$MCCAM" recwait --name cam "$OUT/camera.mp4"
"$MCCAM" recwait --name watcher "$OUT/watcher.mp4"
"$MCCAM" shot --name watcher "$OUT/watcher.png"
"$MCCAM" stop --name watcher
