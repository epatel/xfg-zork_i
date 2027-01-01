#!/bin/sh
# Writes the game from the model and templates in xfg/. Usage: sh saltglass/generate.sh [OUT], by default saltglass/out/.
# With XFG_DB set, that database is used instead of xfg/.
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=${1:-$here/out}
XFG=$(sh "$here/../xfg.sh")
if [ -z "$XFG_DB" ]; then
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    export XFG_DB="$work/model.db"
    "$XFG" init
    "$XFG" import "$here/xfg"
fi
"$XFG" check
"$XFG" gen "$out"
# The paintings of the rooms, one JPG for each, with the name of the room in the model.
mkdir -p "$out/web/rooms"
cp "$here"/art/*.jpg "$out/web/rooms/"
for kind in svg png; do cp "$here/icon.$kind" "$out/web/icon.$kind"; done
