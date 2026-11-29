#!/usr/bin/env bash
# The quickstart as a script: start the vanilla test server, join it with a headless
# client, take one screenshot, stop everything.
#   examples/screenshot.sh [out.png]
# Set MCCAM_ACCEPT_EULA=1 if you accept Mojang's EULA (https://aka.ms/MinecraftEULA).
set -euo pipefail
MCCAM="$(cd "$(dirname "$0")/.." && pwd)/bin/mccam"
OUT=${1:-screenshot.png}

"$MCCAM" setup
"$MCCAM" build
"$MCCAM" server start
trap '"$MCCAM" stop; "$MCCAM" server stop' EXIT
"$MCCAM" server rcon "time set 1000"
"$MCCAM" launch --wait
sleep 5
"$MCCAM" shot "$OUT"
