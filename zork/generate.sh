#!/bin/sh
# Converts the ZIL source in zork1/ to zork/xfg/model.xfg, and writes zork/out/: index.html is the game, and map.html shows the conversion. Needs the clone:
#   git clone https://github.com/historicalsource/zork1 zork1
set -e
here=$(cd "$(dirname "$0")" && pwd)
python3 "$here/convert.py" "$here/../zork1" "$here/xfg/model.xfg"
python3 "$here/zil.py" "$here/../zork1" "$here/xfg/include"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
XFG=${XFG:-$here/../.tools/xfg}
export XFG_DB="$work/model.db"
"$XFG" init
"$XFG" import "$here/xfg"
"$XFG" check
"$XFG" gen "$here/out"
cp "$here/LICENSE" "$here/out/LICENSE"
# The paintings, one JPG for each room or for several that look alike.
mkdir -p "$here/out/rooms"
cp "$here"/../art/zork/*.jpg "$here/out/rooms/"
for kind in svg png; do cp "$here/../art/icons/zork.$kind" "$here/out/icon.$kind"; done
