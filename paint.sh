#!/bin/sh
# Paints the rooms of a game with tai, one after another, from the lines "room: what to see" in GAME/art/prompts.txt.
# Usage: sh paint.sh saltglass|zork [-s SEED] [ROOM...]   Without rooms: those that have no painting yet.
here=$(cd "$(dirname "$0")" && pwd)/${1:?saltglass or zork}/art
[ -f "$here/prompts.txt" ] || { echo "no $here/prompts.txt" >&2; exit 1; }
shift
seed=109
[ "$1" = -s ] && { seed=$2; shift 2; }
style=$(sed -n 's/^STYLE: //p' "$here/prompts.txt")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
grep -v '^#\|^STYLE\|^$' "$here/prompts.txt" | while IFS= read -r line; do
    room=${line%%: *}
    if [ $# -gt 0 ]; then case " $* " in *" $room "*) ;; *) continue ;; esac
    elif [ -f "$here/$room.jpg" ]; then continue; fi
    rm -f "$work/p.png"
    for try in 1 2 3; do   # it is sometimes busy
        tai image -m Z-Image-Turbo --size 1216x832 --seed "$seed" -o "$work/p.png" "${line#*: } $style" < /dev/null > "$work/log" 2>&1 && break
        sleep 15
    done
    if [ -f "$work/p.png" ] && sips -s format jpeg -s formatOptions 75 "$work/p.png" --out "$here/$room.jpg" > /dev/null; then echo "$room ok"
    else echo "$room FAILED: $(tail -1 "$work/log")"; fi
done
