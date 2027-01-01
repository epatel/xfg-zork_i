# CLAUDE.md

Two text adventures made with xfg. README.md has the commands.

- Each game has its own folder with everything it needs: source, paintings in `art/`, icon, tests. They share only `xfg.sh`, which finds or builds xfg, and `paint.sh`, which paints from `art/prompts.txt`.
- Saltglass: `saltglass/xfg/` is the source, for a web page and a terminal game in Blood. The two must answer alike; run `sh saltglass/test.sh`.
- Zork I: `zork/`, only a static web page with localStorage, no Blood. It is made from the clone in `zork1/`, which is not in Git.
  After a change to `zork/*.py` or its templates, run `sh zork/generate.sh` and `node zork/test/walk.js zork/out/game.js zork/test/win.txt -r 300`. It must end with score 350.
  Then run `node zork/test/compare.js zork/out/game.js zork1/COMPILED/zork1.z3 zork/test/win.txt -r 300`. It must find no difference.
- Hints: every room of both games has one, and the last hint of a room has no condition. Saltglass keeps them in its model, and HINT is a command in both engines. Zork keeps them in `zork/hints.txt`, and only the page knows them, so that the game still answers like the original.
  After a change to them, also run `node zork/test/hints.js zork/out/game.js zork/test/win.txt`.
- Site: `site/`, on GitHub Pages. `sh site/publish.sh --push` makes changes public, so ask first.
- Never edit what is generated: `saltglass/out/`, `zork/out/`, `site/out/`, `zork/xfg/model.xfg`, and `data` and `routines` in `zork/xfg/include/js/`.
- Keep `zork/LICENSE` with everything made from the Zork source.
- Convert pictures from `tai image` to JPG before you add them.

## Cards

@CARDS.md
