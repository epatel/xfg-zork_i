# Saltglass

![A lone traveller with a light crosses a stone causeway over a black underground lake.](art/causeway.jpg)

An original text adventure about a dead lighthouse and the drowned works beneath it. One
[xfg](https://github.com/epatel/blood-xfg) model holds the world, the puzzles and every sentence. Templates turn it into
two games that answer alike:

| Output | What it is |
|---|---|
| `out/blood` | A terminal game in Blood. SAVE writes `saltglass.save` in the current folder |
| `out/web/index.html` | One static page. It loads only the paintings in `out/web/rooms/`, which come from `art/rooms/`, and also works without them. It saves itself in localStorage after each turn, and SAVE keeps a second copy for RESTORE |

```sh
sh generate.sh                                                      # writes out/
(cd out/blood && blood build saltglass.main -o ../saltglass) && ./out/saltglass
open out/web/index.html
sh test.sh                                                          # plays test/*.txt in both, and compares them
```

`generate.sh` builds xfg from `../blood-xfg` the first time, and keeps it in `.tools/`. Set `XFG` to use another one.
It replaces all of `out/`, so build the game again after it.

## Change the game

Edit `xfg/model.xfg`, not `out/`.

| In the model | Result |
|---|---|
| `rooms` | Places, their exits, texts that depend on flags, and `x` and `y` in the picture on the web page |
| `items` | Things. Their kind says whether they are scenery, can be carried, or are treasure |
| `rules` | The puzzles: a verb, a thing, perhaps a tool, the flags it needs, and what happens. The first that fits is used |
| `flags` | What can have happened. A rule that names a flag that is not here fails `xfg check` |
| `verbs`, `directions`, `messages` | What the player can type, and what the game itself says |

The engine is written twice, in `xfg/entry/blood/engine` and `xfg/include/web/engine`. Change both; `test.sh` finds
differences. `test/win.txt` is a full solution, so don't read it if you want to play.

## Zork I

`zork/` turns the published source of Zork I into one static page, `zork/out/index.html`. It loads only the paintings beside
it, and keeps the game in localStorage before each command, so you can close the page and go on later. SAVE keeps a second copy for RESTORE.

```sh
git clone https://github.com/historicalsource/zork1 zork1
sh zork/generate.sh
open zork/out/index.html
```

The paintings are in `art/zork/`. `prompts.txt` says what is on each, and `paint.sh` paints them with `tai image`. The model
names the painting of each room, and the page shows none in the dark.

`convert.py` makes an xfg model of the rooms, exits and objects. `zil.py` compiles all the routines to JavaScript.
Templates put the two together, so a text that you change in the model also changes in the game. `zork/out/map.html` shows
the rooms. `zork/test/win.txt` is a route to all 350 points and the end. `compare.js` types the same commands here and in the original story file, with the same luck. All answers are the same, except for the number of the release, a few words that the original prints from stray memory, and READ BOAT in the boat, which stops the original for good.

```sh
node zork/test/play.js zork/out/game.js < zork/test/below.txt    # plays the lines of a file
node zork/test/walk.js zork/out/game.js zork/test/win.txt         # plays the whole game, and checks the answers
node zork/test/walk.js zork/out/game.js zork/test/win.txt -r 300  # also random commands from each position on the way
node zork/test/compare.js zork/out/game.js zork1/COMPILED/zork1.z3 zork/test/win.txt -r 300   # the same commands in the original
node zork/test/fuzz.js zork/out/game.js                          # random commands, to find crashes
```

## Site

Both games are at https://epatel.github.io/xfg-zork_i/. `site/index.html` is the front page.

```sh
sh site/publish.sh           # builds site/out/
sh site/publish.sh --push    # also publishes it, on the branch gh-pages
```

## License

MIT, see [LICENSE](LICENSE). The model in `zork/` is converted from the source of Zork I, which is Copyright (c) 2025
Microsoft and also under the MIT license: see [zork/LICENSE](zork/LICENSE). Keep that file with anything made from it.
The license covers the code and text, and gives no right to the name Zork.
