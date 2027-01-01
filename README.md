# Saltglass

![A lone traveller with a light crosses a stone causeway over a black underground lake.](art/causeway.jpg)

An original text adventure about a dead lighthouse and the drowned works beneath it. One
[xfg](https://github.com/epatel/blood-xfg) model holds the world, the puzzles and every sentence. Templates turn it into
two games that answer alike:

| Output | What it is |
|---|---|
| `out/blood` | A terminal game in Blood. SAVE writes `saltglass.save` in the current folder |
| `out/web/index.html` | One static page that loads nothing else. It saves itself in localStorage after each turn, and SAVE keeps a second copy for RESTORE |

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

`zork/` converts the published source of Zork I. `convert.py` makes an xfg model of the rooms, exits and objects, and
`zil.py` compiles all the routines to JavaScript. Templates put the two together. The game answers commands in a test
script. It has no page and no Blood version yet, and nobody has played it to the end.

```sh
git clone https://github.com/historicalsource/zork1 zork1
sh zork/generate.sh                                        # writes the model, zork/out/map.html and zork/out/game.js
node zork/test/play.js zork/out/game.js < moves.txt        # plays the lines of a file
node zork/test/fuzz.js zork/out/game.js                    # random commands, to find crashes
```

## License

MIT, see [LICENSE](LICENSE). The model in `zork/` is converted from the source of Zork I, which is Copyright (c) 2025
Microsoft and also under the MIT license: see [zork/LICENSE](zork/LICENSE). Keep that file with anything made from it.
The license covers the code and text, and gives no right to the name Zork.
