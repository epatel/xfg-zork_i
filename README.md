# Saltglass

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
