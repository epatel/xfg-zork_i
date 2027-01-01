# ipad-client

How to work on this project with the user on the iPad.

## Project
Two text adventures, as a demo of xfg, which makes files from a model and templates. For people who play in a browser, and
for people who want to see what xfg can do.
- Saltglass: written for this demo. One model makes a web page and a terminal game in Blood, which answer alike.
- Zork I: converted from its published source. Only a web page.
- The site: a front page for both, public at https://epatel.github.io/xfg-adventures/
Words: xfg, model, template, room, item, rule, flag, verb, hint, Blood, ZIL (the language of the source of Zork).

## See it running
- `sh site/publish.sh` builds both games and the front page in `site/out/`. Without `--push` nothing becomes public.
- `python3 -m http.server 8741 --bind 127.0.0.1 -d site/out`, then `open_web_page` with `http://localhost:8741/`,
  `http://localhost:8741/saltglass/` or `http://localhost:8741/zork/`. Nothing else is needed. The folder is replaced by each
  build, so start the server again after one.
- Both games save in localStorage and open where the player left off. New game: type RESTART in Saltglass, the button New game in Zork.
- The link All games goes to the public front page, also from a local copy.
- The terminal game is not a web page: `(cd saltglass/out/blood && blood build saltglass.main -o ../saltglass)`, `./saltglass/out/saltglass`.

## Screens
Front page, `site/index.html`: what xfg is, the two games, how a model becomes a game.

Saltglass, one page from `saltglass/xfg/entry/page/index`:
- Painting `#view`, story `#log`, input `#ask`
- Map: a cut through the island that fills in, `#map`, drawn by `draw()` in `saltglass/xfg/include/web/page`
- Room, points and moves, `#where` and `#tally`; the link All games, `#home`
- Buttons: directions `#ways`, and Look, Hint, Undo, Save, Restore, Help, `#tools`
- Carrying, `#carry`, hidden at 760px and narrower

Zork I, one page from `zork/xfg/entry/page/index`:
- Header: room, score and moves, All games. Then painting `#view` (none in the dark), story `#log`, input `#ask`
- Buttons: directions, Look, Carrying, Hint, Save, Restore, New game, `#keys`, made in `zork/xfg/include/page/page`
- `zork/out/map.html`: all rooms, to check the conversion

## Look
- Saltglass: `saltglass/xfg/include/web/style`. Zork I: `zork/xfg/include/page/style`. Front page: in `site/index.html`.
  Light and dark follow the system.
- Paintings: oil, loose brushstrokes, JPG, in `art/` of each game.
- Frame for `open_board`: `tablet-wide` or `browser` for Saltglass with two columns, `phone` up to 760px.

## Designs
`designs/`. Only `theme.css` so far, with the colors of Saltglass.

## Architecture
- Saltglass: `saltglass/xfg/model.xfg` (world, puzzles, hints, all text) and the templates in `saltglass/xfg/entry/` and
  `include/`. The engine is written twice, in Blood and in JavaScript, and both must change together.
- Zork I: `zork1/` (the source, not in Git) goes through `zork/convert.py` (rooms and things to a model) and `zork/zil.py`
  (routines to JavaScript). Hints are in `zork/hints.txt`, and only the page knows them.
- `xfg.sh` finds or builds xfg for both. `paint.sh` paints from `art/prompts.txt` on the Tiiny.
- `site/publish.sh` puts all together. With `--push` it goes public: ask first.

Never change `out/` or the generated `zork/xfg/model.xfg`.

## Checks
See CLAUDE.md. In short: `sh saltglass/test.sh`, and `walk.js`, `compare.js` and `hints.js` in `zork/test/`.

## Not known
- How the pages behave in Safari on an iPad, with the on-screen keyboard open. They were only tried in Chrome on a Mac.
