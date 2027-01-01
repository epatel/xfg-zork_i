#!/bin/sh
# Writes the game from the model and templates in xfg/. Usage: sh generate.sh [OUT], by default out/.
# Set XFG to an xfg that is already built. Without it, one is built once from ../blood-xfg and kept in .tools/.
# With XFG_DB set, that database is used instead of xfg/.
set -e
here=$(cd "$(dirname "$0")" && pwd)
out=${1:-$here/out}
if [ -z "$XFG" ]; then
    XFG=$here/.tools/xfg
    if [ ! -x "$XFG" ]; then
        mkdir -p "$here/.tools"
        (cd "${XFG_SOURCE:-$here/../blood-xfg}" && blood build xfg.main -o "$XFG" > /dev/null)
    fi
fi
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
cp "$here"/art/rooms/*.jpg "$out/web/rooms/"
for kind in svg png; do cp "$here/art/icons/saltglass.$kind" "$out/web/icon.$kind"; done
