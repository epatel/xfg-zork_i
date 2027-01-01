# Two text adventures made with xfg

<img src="saltglass/art/shingle.jpg" width="49%" alt="Saltglass: a path of grey stones to a white lighthouse, its lamp dark."> <img src="zork/art/west-of-house.jpg" width="49%" alt="Zork I: a small white house with a boarded front door, and a mailbox.">

This is a demo of [xfg](https://github.com/epatel/blood-xfg), a tool that makes files from a model and templates. Here it
makes two games.

| Game | What it is | Play |
|---|---|---|
| **Saltglass** | A new, short adventure about a dead lighthouse, written for this demo | [In the browser](https://epatel.github.io/xfg-adventures/saltglass/), or in the terminal |
| **Zork I** | The classic from Infocom, converted from its published source | [In the browser](https://epatel.github.io/xfg-adventures/zork/) |

You type what you want to do, such as `OPEN MAILBOX` or `NORTH`. The **Hint** button tells you what to try next. It works in
every room, and depends on what you have done so far. The browser remembers your game when you close the page.

## How it works

```mermaid
flowchart LR
  SM["saltglass/xfg/model.xfg<br>written by hand"] --> SX[xfg + templates] --> SW["saltglass/out/web<br>web page"]
  SX --> SB["saltglass/out/blood<br>terminal game"]
  ZS["zork1/<br>original source"] --> ZC["convert.py, zil.py"] --> ZX[xfg + templates] --> ZW["zork/out<br>web page"]
```

| Folder | What is in it |
|---|---|
| `saltglass/` | All of Saltglass: model, templates, paintings and tests |
| `zork/` | All of Zork I: converter, templates, hints, paintings and tests |
| `site/` | The front page of the website |
| `docs/` | The pictures of the editor below |

Each game writes its result to its own `out/`. Never edit that: it is made again each time.

You need [Blood](https://github.com/anomalyco/blood) for both games, and a copy of blood-xfg beside this repo, in
`../blood-xfg`. The first time, `xfg.sh` builds xfg from it. Run all commands from the top folder.

## The games in xfg

xfg has an editor for the browser. These are the rock pools of Saltglass in it. A text that you change here changes in both
the web page and the terminal game:

<picture>
  <source srcset="docs/xfg-saltglass-dark.png" media="(prefers-color-scheme: dark)">
  <img src="docs/xfg-saltglass-light.png" width="810" alt="The node pools of Saltglass in the xfg editor, with its title, its text and its place on the map.">
</picture>

And this is the troll's room of Zork I, as `convert.py` put it in the model:

<picture>
  <source srcset="docs/xfg-zork-dark.png" media="(prefers-color-scheme: dark)">
  <img src="docs/xfg-zork-light.png" width="810" alt="The node troll-room of Zork I in the xfg editor, with its title, its text, and that it is dark.">
</picture>

To open a game in the editor yourself (for Zork I, write `zork` for `saltglass`):

```sh
xfg=$(sh xfg.sh)
(cd ../blood-xfg && blood build xfg.web.main -o xfg-web)
export XFG_DB=.tools/saltglass.db
$xfg init && $xfg import saltglass/xfg
../blood-xfg/xfg-web         # then open http://localhost:8391/
```

This is a copy of the model. What you change in it does not change the files in `saltglass/xfg/`.

## Saltglass

```sh
sh saltglass/generate.sh             # makes saltglass/out/
open saltglass/out/web/index.html    # play in the browser

(cd saltglass/out/blood && blood build saltglass.main -o ../saltglass)
./saltglass/out/saltglass            # play in the terminal

sh saltglass/test.sh                 # plays both versions, and checks that they answer the same
```

To change the game, edit `saltglass/xfg/model.xfg` and run `sh saltglass/generate.sh` again. The model has:

- `rooms`: the places, their exits and their hints
- `items`: the things in them
- `rules`: the puzzles. The first rule that fits is used
- `flags`: what can have happened so far
- `verbs`, `directions`, `messages`: the words that the game knows, and its own answers

Only to change how the game itself works, edit the engine. There are two, and they must do the same:
`saltglass/xfg/entry/blood/engine` for the terminal, and `saltglass/xfg/include/web/engine` for the browser.

## Zork I

You need Python 3 and the original source, which is not in this repo.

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

All the paintings are made by AI, on a local Tiiny device, with the command `tai image`.

| Model | What it made |
|---|---|
| `Z-Image-Turbo` | All the paintings, from a text for each room and one text for the style: an oil painting with loose brushstrokes |
| `flux-3-image-klein` | Changes to four of them: the open hatch and the lit lamp in Saltglass, and the boarded door and the small window of the house in Zork I |

They are 1216 x 832 pixels, and were then saved as JPG. They are in `saltglass/art/` and `zork/art/`. In each of these,
`prompts.txt` has the texts. `sh paint.sh saltglass` and `sh paint.sh zork` paint those that are missing. The games also
work without paintings.

## Website

```sh
sh site/publish.sh           # makes site/out/
sh site/publish.sh --push    # also makes it public
```

## License

MIT, see [LICENSE](LICENSE). Zork I is Copyright (c) 2025 Microsoft, also under the MIT license: see
[zork/LICENSE](zork/LICENSE), and keep that file with anything made from it. The name Zork is not part of the license.
