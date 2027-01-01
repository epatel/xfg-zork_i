#!/bin/sh
# Generates and builds both games, plays test/*.txt in each, and compares every answer and saved game.
set -e
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh "$here/generate.sh" "$work/out"
(cd "$work/out/blood" && blood build saltglass.main -o "$work/game" > /dev/null)
for moves in "$here"/test/*.txt; do
    name=$(basename "$moves" .txt)
    mkdir "$work/$name"
    (cd "$work/$name" && "$work/game" < "$moves" > blood.out)
    node "$here/test/play.js" "$work/out/web/index.html" "$work/$name/web.save" < "$moves" > "$work/$name/web.out"
    diff "$work/$name/blood.out" "$work/$name/web.out"
    if [ -f "$work/$name/web.save" ]; then diff "$work/$name/saltglass.save" "$work/$name/web.save"; fi
    echo "same: $name"
done
node "$here/test/hints.js" "$work/out/web/index.html" < "$here/test/win.txt"
grep -q 'The light is lit' "$work/win/blood.out" || { echo "test/win.txt does not win" >&2; exit 1; }
grep -q 'You have 115 of 115 points' "$work/win/blood.out" || { echo "test/win.txt does not get all points" >&2; exit 1; }
echo "won, with all points"
