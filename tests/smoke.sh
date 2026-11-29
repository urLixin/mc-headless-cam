#!/usr/bin/env bash
# End-to-end test: a real client joins a real vanilla server, and every capture and input
# command is checked from the outside. Needs Docker and network; the first run downloads
# about 350 MB (client, server, image). Opt-in, because it is slow and it runs a server:
#
#   MCCAM_SMOKE=1 MCCAM_ACCEPT_EULA=1 tests/smoke.sh [version]
#
# MCCAM_ACCEPT_EULA=1 means you accept Mojang's EULA (https://aka.ms/MinecraftEULA) for the
# local test server this script starts. Host tools used for the checks: ffmpeg, ffprobe.
set -uo pipefail
[ "${MCCAM_SMOKE:-0}" = 1 ] || { echo "smoke: skipped (set MCCAM_SMOKE=1 to run it)"; exit 0; }
[ "${MCCAM_ACCEPT_EULA:-0}" = 1 ] || { echo "smoke: the test server needs Mojang's EULA accepted: set MCCAM_ACCEPT_EULA=1 if you accept it" >&2; exit 2; }
for t in ffmpeg ffprobe; do command -v $t >/dev/null || { echo "smoke: $t is needed on the host for the checks" >&2; exit 2; }; done

VERSION=${1:-${MCCAM_VERSION:-1.21.11}}
MCCAM="$(cd "$(dirname "$0")/.." && pwd)/bin/mccam"
OUT=$(mktemp -d)
export MCCAM_VERSION=$VERSION MCCAM_SERVER_NAME=smoke
PASS=0; FAIL=0
ok() { echo "  PASS  $*"; PASS=$((PASS + 1)); }
bad() { echo "  FAIL  $*"; FAIL=$((FAIL + 1)); }
check() { local what=$1; shift; if "$@"; then ok "$what"; else bad "$what"; fi; }
cleanup() {
  "$MCCAM" stop --name smoke1 >/dev/null 2>&1
  "$MCCAM" stop --name smoke2 >/dev/null 2>&1
  "$MCCAM" server stop >/dev/null 2>&1
  echo; echo "smoke $VERSION: $PASS passed, $FAIL failed (files in $OUT)"
}
trap cleanup EXIT

# Brightness spread of an image: "YMIN YAVG YMAX" from ffmpeg signalstats.
luma() {
  ffmpeg -hide_banner -loglevel error -i "$1" -vf signalstats,metadata=print:file=- -f null - 2>/dev/null \
    | awk -F= '/YMIN/{mn=$2} /YAVG/{av=$2} /YMAX/{mx=$2} END{print int(mn), int(av), int(mx)}'
}
not_blank() {
  local mn av mx; read -r mn av mx < <(luma "$1")
  echo "        luma min/avg/max: $mn/$av/$mx"
  [ $((mx - mn)) -ge 60 ] && [ "$av" -ge 20 ] && [ "$av" -le 235 ]
}
size_is() { [ "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0:s=x "$1")" = "$2" ]; }
duration_between() {
  local d; d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$1")
  echo "        duration: ${d}s"
  awk -v d="$d" -v lo="$2" -v hi="$3" 'BEGIN{exit !(d >= lo && d <= hi)}'
}

echo "smoke: Minecraft $VERSION"
check "setup downloads and verifies the client" "$MCCAM" setup
check "build makes the image" "$MCCAM" build
check "test server starts" "$MCCAM" server start
# Later checks read logs that an earlier run may have left behind: stop here, not pass on them.
[ "$FAIL" = 0 ] || exit 1
check "client launches and joins" "$MCCAM" launch --name smoke1 --size 854x480 --wait
sleep 8   # let the first chunks render
"$MCCAM" shot --name smoke1 "$OUT/shot.png" >/dev/null
check "screenshot is 854x480" size_is "$OUT/shot.png" 854x480
check "screenshot is not blank" not_blank "$OUT/shot.png"
"$MCCAM" rec --name smoke1 5 "$OUT/rec.mp4" >/dev/null
check "5 s recording is a valid MP4 of about 5 s" duration_between "$OUT/rec.mp4" 4 6.5
msg="mccam smoke $RANDOM$RANDOM"
"$MCCAM" cmd --name smoke1 "$msg"
check "chat typed in the client reaches the server" "$MCCAM" server wait "<Camera> $msg" 20
"$MCCAM" recbg --name smoke1 3 >/dev/null
"$MCCAM" key --name smoke1 F3
check "background recording can be collected" "$MCCAM" recwait --name smoke1 "$OUT/bg.mp4"
"$MCCAM" key --name smoke1 F3
check "a second client joins at the same time" "$MCCAM" launch --name smoke2 --user Watcher --wait
check "the server sees both players" "$MCCAM" server wait "Watcher joined the game" 20
sleep 8
"$MCCAM" shot --name smoke2 "$OUT/watcher.png" >/dev/null
check "second client screenshot is not blank" not_blank "$OUT/watcher.png"
"$MCCAM" stop --name smoke1 >/dev/null; "$MCCAM" stop --name smoke2 >/dev/null
check "stop removes the client containers" bash -c "! docker ps -a --format '{{.Names}}' | grep -qxE 'mccam-smoke[12]'"
check "test server stops cleanly" "$MCCAM" server stop
[ "$FAIL" = 0 ]
