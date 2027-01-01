# ipad-client

How to work on this project with the user on the iPad.

## Project
Saltglass, an original text adventure about a dead lighthouse. One xfg model makes two games that answer alike: a
terminal game in Blood and a static web page. For people who play in a browser or a terminal.
Words: Saltglass, xfg, Blood, model, template, room, item, rule, flag, verb.

## See it running
- `sh saltglass/generate.sh` writes `saltglass/out/`. It replaces all of it, also the built terminal game.
- `python3 -m http.server 8741 --bind 127.0.0.1 -d saltglass/out/web`, then `open_web_page` with `http://localhost:8741/`.
  The page uses no other ports and loads nothing else. Reload it after `saltglass/generate.sh`; the server can stay on.
- The page saves itself in localStorage (`saltglass:auto`, `saltglass:save`), so it opens where the player left off.
  Type RESTART for a new game.
- The terminal game is not a web page: `(cd saltglass/out/blood && blood build saltglass.main -o ../saltglass)`, `./saltglass/out/saltglass`.

## Screens
One page, `saltglass/out/web/index.html`, made from `saltglass/xfg/entry/page/index`. Its parts:
- Story: the log of moves and answers, `#log`
- Input: "What now?", `#ask`
- Map: a cut through the island that fills in with the rooms seen, `#map`, drawn by `draw()` in `saltglass/xfg/include/web/page`
- Status: room, points and moves, `#where` and `#tally`
- Buttons: six directions, `#ways`, and Look, Hint, Undo, Save, Restore, Help, `#tools`
- Carrying: `#carry`, hidden at 760px and narrower

## Look
- Colors, fonts and layout: `saltglass/xfg/include/web/style`. Light and dark follow the system.
- Frame for `open_board`: `tablet-wide` or `browser` for two columns, `phone` for the narrow layout (up to 760px).

## Designs
`designs/`. Only `theme.css` so far, with the colors of the page.

## Architecture
- Model, `saltglass/xfg/model.xfg`: world, puzzles and all text. Read by the templates.
- Blood templates, `saltglass/xfg/entry/blood/`: `world` (data), `engine` (rules of play), `main` (terminal and save file), `package`
- Web templates, `saltglass/xfg/entry/page/index` and `saltglass/xfg/include/web/`: `world` (data), `engine` (the same rules in JavaScript),
  `page` (log, map, buttons, localStorage), `style`
- `saltglass/generate.sh`: runs the xfg that `xfg.sh` finds, or builds in `.tools/` the first time
- `saltglass/test.sh` and `saltglass/test/`: play the same moves in both games and compare them

Change the model or the templates, never `saltglass/out/`. A change to the rules of play goes in both engines.

## Checks
`sh saltglass/test.sh`, then `sh saltglass/generate.sh`.

## Not known
- How the page behaves in Safari on an iPad, with the on-screen keyboard open. It was only tried in Chrome on a Mac.
