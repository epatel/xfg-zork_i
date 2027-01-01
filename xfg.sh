#!/bin/sh
# Prints the path of xfg, for the generate.sh of each game. Set XFG to one that is already built.
# Without it, one is built once from ../blood-xfg (or XFG_SOURCE) and kept in .tools/.
set -e
here=$(cd "$(dirname "$0")" && pwd)
if [ -z "$XFG" ]; then
    XFG=$here/.tools/xfg
    if [ ! -x "$XFG" ]; then
        mkdir -p "$here/.tools"
        (cd "${XFG_SOURCE:-$here/../blood-xfg}" && blood build xfg.main -o "$XFG" > /dev/null)
    fi
fi
echo "$XFG"
