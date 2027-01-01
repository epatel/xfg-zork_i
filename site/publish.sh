#!/bin/sh
# Builds the site with both games in site/out/. With --push, also puts it on the branch gh-pages, which GitHub serves.
set -e
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
out=$here/out
sh "$root/saltglass/generate.sh"
sh "$root/zork/generate.sh"
rm -rf "$out"
mkdir -p "$out/saltglass" "$out/zork"
cp "$here/index.html" "$out/"
for look in light dark; do cp "$root/docs/xfg-saltglass-$look.png" "$out/xfg-$look.png"; done
for kind in svg png; do cp "$here/icon.$kind" "$out/icon.$kind"; done
cp -R "$root/saltglass/out/web/index.html" "$root/saltglass/out/web/rooms" "$root"/saltglass/out/web/icon.* "$out/saltglass/"
cp "$root/zork/out/index.html" "$root/zork/out/map.html" "$root/zork/out/LICENSE" "$root"/zork/out/icon.* "$out/zork/"
cp -R "$root/zork/out/rooms" "$out/zork/"
touch "$out/.nojekyll"
[ "$1" = --push ] || exit 0

# The commit is made with an index of its own, so the branch and files you work on do not change.
cd "$root"
git fetch -q origin gh-pages 2> /dev/null && parent=$(git rev-parse FETCH_HEAD) || parent=
index=$(mktemp -d)
trap 'rm -rf "$index"' EXIT
GIT_INDEX_FILE=$index/index git --work-tree="$out" add -A -f .
tree=$(GIT_INDEX_FILE=$index/index git write-tree)
commit=$(git commit-tree "$tree" ${parent:+-p "$parent"} -m "Publish the site from $(git rev-parse --short HEAD)")
git push origin "$commit:refs/heads/gh-pages"
