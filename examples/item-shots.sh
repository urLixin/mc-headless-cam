#!/usr/bin/env bash
# Stills of one item as the real client draws it: held in first person, third person from
# the front, in the inventory, as an item display turned through four angles, and at night.
# Handy when you tune an item model in a resource pack.
#   examples/item-shots.sh <out-dir> [item]           e.g. minecraft:trident
#   examples/item-shots.sh out 'minecraft:paper[minecraft:item_model="mypack:wand"]'
# Needs a running client (mccam launch) on the mccam test server (mccam server start).
# To test your own pack: put it in ~/.cache/mc-headless-cam/games/cam/resourcepacks/ and
# launch with --packs "vanilla,file/<pack name>", or serve it as the server's pack.
#
# Traps this works around: F1 hides the held item too (the first-person shot keeps the HUD);
# an item display shows the model's back when it faces the camera, so it is turned 180.
set -euo pipefail
MCCAM="$(cd "$(dirname "$0")/.." && pwd)/bin/mccam"
OUT=${1:?usage: item-shots.sh <out-dir> [item]}
ITEM=${2:-minecraft:diamond_sword}
P=${MCCAM_USER:-Camera}
mkdir -p "$OUT"
r() { "$MCCAM" server rcon "$*" >/dev/null; }
shot() { sleep "${2:-1.5}"; "$MCCAM" shot "$OUT/$1.png" >/dev/null && echo "  $OUT/$1.png"; }
turn() { r "execute as @e[type=item_display,tag=mccam_shot] at @s run tp @s ~ ~ ~ ~$1 ~"; }
display() {   # an item display 1.6 blocks in front of the eyes, front side to the camera
  r "execute as $P at @s anchored eyes run summon item_display ^ ^ ^1.6 {Tags:[\"mccam_shot\"]}"
  r "item replace entity @e[type=item_display,tag=mccam_shot,limit=1] contents with $ITEM"
  r "execute as @e[type=item_display,tag=mccam_shot] at @s run tp @s ~ ~ ~ facing entity $P eyes"
  turn 180
}

r "gamerule send_command_feedback false"
r "weather clear"
r "time set 6000"
r "gamemode creative $P"
r "tp $P ~ ~ ~ 0 0"
r "item replace entity $P weapon.mainhand with $ITEM"
shot 01-first-person 3
"$MCCAM" key F1; "$MCCAM" key F5; "$MCCAM" key F5
shot 02-third-person-front 2
"$MCCAM" key F5; "$MCCAM" key F1
"$MCCAM" key e
shot 03-inventory 2
"$MCCAM" key Escape
"$MCCAM" key F1
r "item replace entity $P weapon.mainhand with minecraft:air"
display
shot 04-display-front 2
turn 40;  shot 05-display-40
turn 80;  shot 06-display-120
turn 120; shot 07-display-240
r "time set 18000"
turn 120; shot 08-night 3
r "kill @e[type=item_display,tag=mccam_shot]"
r "time set 6000"
"$MCCAM" key F1
"$(dirname "$0")/../tools/contact-sheet.sh" "$OUT" "$OUT/sheet.png"
