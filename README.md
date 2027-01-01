# Two text adventures made with xfg

![A lone traveller with a light crosses a stone causeway over a black underground lake.](art/causeway.jpg)

This is a demo of [xfg](https://github.com/epatel/blood-xfg), a tool that makes files from a model and templates. Here it
makes two games.

| Game | What it is | Play |
|---|---|---|
| **Saltglass** | A new, short adventure about a dead lighthouse, written for this demo | [In the browser](https://epatel.github.io/xfg-zork_i/saltglass/), or in the terminal |
| **Zork I** | The classic from Infocom, converted from its published source | [In the browser](https://epatel.github.io/xfg-zork_i/zork/) |

You type what you want to do, such as `OPEN MAILBOX` or `NORTH`. The **Hint** button tells you what to try next. It works in
every room, and depends on what you have done so far. The browser remembers your game when you close the page.

## How it works

```mermaid
flowchart LR
  SM["xfg/model.xfg<br>written by hand"] --> SX[xfg + templates] --> SW["out/web<br>web page"]
  SX --> SB["out/blood<br>terminal game"]
  ZS["zork1/<br>original source"] --> ZC["convert.py, zil.py"] --> ZX[xfg + templates] --> ZW["zork/out<br>web page"]
```

The two games share no code. Saltglass is in `xfg/`, and Zork I is in `zork/`. Never edit `out/` or `zork/out/`: they are
made again each time.

## Saltglass

You need [Blood](https://github.com/anomalyco/blood), and a copy of blood-xfg in `../blood-xfg`.

```sh
sh generate.sh             # makes out/
open out/web/index.html    # play in the browser

(cd out/blood && blood build saltglass.main -o ../saltglass)
./out/saltglass            # play in the terminal

sh test.sh                 # plays both versions, and checks that they answer the same
```

To change the game, edit `xfg/model.xfg` and run `sh generate.sh` again. The model has:

- `rooms`: the places, their exits and their hints
- `items`: the things in them
- `rules`: the puzzles. The first rule that fits is used
- `flags`: what can have happened so far
- `verbs`, `directions`, `messages`: the words that the game knows, and its own answers

Only to change how the game itself works, edit the engine. There are two, and they must do the same:
`xfg/entry/blood/engine` for the terminal, and `xfg/include/web/engine` for the browser.

## Zork I

You also need Python 3 and the original source, which is not in this repo.

```sh
git clone https://github.com/historicalsource/zork1 zork1
sh zork/generate.sh          # makes zork/out/
open zork/out/index.html     # play
open zork/out/map.html       # a map of the rooms
```

- `zork/convert.py` turns the rooms and things of the original into an xfg model.
- `zork/zil.py` translates the rules of the original into JavaScript.
- `zork/hints.txt` has the hints, one line each. You can edit it.

The tests need Node:

```sh
# Plays the whole game, to all 350 points
node zork/test/walk.js zork/out/game.js zork/test/win.txt

# Types the same commands here and in the original game, and compares the answers
node zork/test/compare.js zork/out/game.js zork1/COMPILED/zork1.z3 zork/test/win.txt

# Tries the commands that the hints suggest
node zork/test/hints.js zork/out/game.js zork/test/win.txt
```

Add `-r 300` to the first two to also try 300 random commands at each step. The answers are the same as in the original,
except for the release number, a few words that the original prints by mistake, and one command that makes it hang.

Both `win.txt` files are full solutions. Don't read them if you want to play.

## Paintings

They are in `art/rooms/` for Saltglass and `art/zork/` for Zork I, and were made with `tai image`. In `art/zork/`,
`prompts.txt` says what is on each, and `paint.sh` paints them again. The games also work without paintings.

## Website

```sh
sh site/publish.sh           # makes site/out/
sh site/publish.sh --push    # also makes it public
```

## License

MIT, see [LICENSE](LICENSE). Zork I is Copyright (c) 2025 Microsoft, also under the MIT license: see
[zork/LICENSE](zork/LICENSE), and keep that file with anything made from it. The name Zork is not part of the license.
