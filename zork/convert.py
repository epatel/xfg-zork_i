#!/usr/bin/env python3
"""Reads the rooms and objects of Zork I from its ZIL source, and writes them as an xfg model.

Usage: python3 convert.py SOURCE_DIR MODEL_FILE

The model keeps the name of each routine (`action`, `per`) that the source calls. The routines are not converted yet.
"""
import collections
import json
import re
import sys
from pathlib import Path

DIRECTIONS = "NORTH EAST WEST SOUTH NE NW SE SW UP DOWN IN OUT LAND".split()
TOKEN = re.compile(r'\s+|(?P<str>"(?:\\.|[^"\\])*")|(?P<open>[<(\[])|(?P<close>[>)\]])|(?P<skip>;)|(?P<atom>(?:\\.|[^\s<>()\[\]";])+)', re.S)


class Text(str):
    """A string of the source, as opposed to an atom."""


def text_of(raw):
    # In ZIL a line break in a string is a space, and | is the line break to print.
    s = re.sub(r"\\(.)", r"\1", raw[1:-1], flags=re.S)
    s = re.sub(r"\s*\n\s*", " ", s)
    return Text(re.sub(r"\| ?", "\n", s).strip())


def parse(source, name):
    stack, skips, at = [[]], [[]], 0
    pending = 0  # how many `;` wait for the next form to drop it

    def put(form):
        nonlocal pending
        if pending:
            pending -= 1
        else:
            stack[-1].append(form)

    while at < len(source):
        m = TOKEN.match(source, at)
        if not m:
            raise SystemExit(f"{name}: cannot read {source[at:at + 20]!r} at {at}")
        at = m.end()
        if m["str"]:
            put(text_of(m["str"]))
        elif m["atom"]:
            put(m["atom"])
        elif m["skip"]:
            pending += 1
        elif m["open"]:
            skips.append(pending)
            pending = 0
            stack.append([])
        elif m["close"]:
            if len(stack) == 1:
                continue  # the source has a few closing brackets too many
            form = stack.pop()
            pending = skips.pop()
            put(form)
    if len(stack) != 1:
        raise SystemExit(f"{name}: {len(stack) - 1} brackets are not closed")
    return stack[0]


def slug(atom):
    return re.sub(r"[^a-z0-9_-]", "", atom.lower())


def quote(value):
    if isinstance(value, (bool, int)):
        return json.dumps(value)
    if isinstance(value, list):
        return "[" + ", ".join(quote(v) for v in value) + "]"
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"').replace("$(", "\\$(") + '"'


def line(name, value):
    return f"{name} {{ value = {quote(value)} }}"


def read_exit(form, rooms, objects, flags):
    """The lines of one exit, or None if the form is not an exit."""
    rest = form[1:]
    if len(rest) == 1 and isinstance(rest[0], Text):
        return [line("blocked", rest[0])]
    if rest and rest[0] == "PER":
        return [line("per", slug(rest[1]))]
    if len(rest) < 2 or rest[0] != "TO":
        return None
    if rest[1] not in rooms:
        raise SystemExit(f"exit to {rest[1]}, which is not a room")
    out, rest = [line("to", "rooms." + slug(rest[1]))], rest[2:]
    if rest and rest[0] == "IF":
        name, rest = rest[1], rest[2:]
        if rest[:2] == ["IS", "OPEN"]:
            if name not in objects:
                raise SystemExit(f"exit through {name}, which is not an object")
            out.append(line("door", "objects." + slug(name)))
            rest = rest[2:]
        else:
            flags.add(name)
            out.append(line("needs", "flags." + slug(name)))
        if rest and rest[0] == "ELSE":
            out.append(line("blocked", rest[1]))
            rest = rest[2:]
    if rest:
        raise SystemExit(f"cannot read the end of an exit: {rest}")
    return out


def properties(form):
    return [p for p in form[2:] if isinstance(p, list) and p]


def read_hints(path):
    """The lines of hints.txt: for each room, its conditions and texts in order."""
    hints = {}
    for n, s in enumerate(path.read_text().splitlines(), 1):
        if not s.strip() or s.startswith("#"):
            continue
        m = re.fullmatch(r"([\w-]+): (?:\[([^\]]+)\] )?(.+)", s)
        if not m:
            raise SystemExit(f"{path.name}:{n}: cannot read this line")
        hints.setdefault(m[1], []).append(((m[2] or "").split(), m[3]))
    return hints


def hint_lines(hints, tab):
    out = [f"{tab}hints {{"]
    for n, (when, text) in enumerate(hints, 1):
        out.append(f"{tab}  h{n} {{ " + (line("when", when) + " " if when else "") + line("text", text) + " }")
    return out + [tab + "}"]


def painting(room):
    """The painting of a room. The maze, its dead ends, the coal mine and the two mirror rooms have one each."""
    return re.sub(r"^(maze|mine|mirror-room|dead-end)-[0-9]+$", r"\1", room) if room != "dead-end-5" else room


def main(source, target):
    forms = []
    for name in ("1dungeon.zil", "gglobals.zil"):
        forms += parse((source / name).read_text(encoding="latin-1"), name)
    rooms = collections.OrderedDict((f[1], f) for f in forms if f and f[0] == "ROOM")
    objects = collections.OrderedDict((f[1], f) for f in forms if f and f[0] == "OBJECT" and f[1] != "ROOMS")  # ROOMS only holds the rooms
    flags, count = set(), collections.Counter()
    out = []

    def where(atom):
        if atom in rooms:
            return "rooms." + slug(atom)
        if atom in objects:
            return "objects." + slug(atom)
        raise SystemExit(f"nothing is called {atom}")

    hints = read_hints(Path(__file__).parent / "hints.txt")
    count["hints"] = sum(len(h) for h in hints.values())
    out.append("rooms {")
    for atom, form in rooms.items():
        body, exits = [], []
        for p in properties(form):
            key = p[0]
            if key in DIRECTIONS and not (key == "IN" and p[1:] == ["ROOMS"]):
                found = read_exit(p, rooms, objects, flags)
                if found is None:
                    raise SystemExit(f"{atom}: cannot read the exit {p}")
                exits.append(f"      {slug(key)} {{ {' '.join(found)} }}")
                count["exits"] += 1
                count["exits that a routine decides"] += found[0].startswith("per ")
            elif key == "DESC":
                body.append(line("title", p[1]))
            elif key == "LDESC":
                body.append(line("text", p[1]))
                count["rooms with a text"] += 1
            elif key == "FLAGS":
                body.append(line("dark", "ONBIT" not in p))
                body.append(line("bits", [slug(x) for x in p[1:]]))
            elif key == "GLOBAL":
                body.append(line("shared", [where(x) for x in p[1:]]))
            elif key == "ACTION":
                body.append(line("action", slug(p[1])))
            elif key == "VALUE":
                body.append(line("points", int(p[1])))
            elif key == "PSEUDO":
                body.append("pseudo { " + " ".join(line(slug(w), slug(r)) for w, r in zip(p[1::2], p[2::2])) + " }")
            elif key != "IN":
                raise SystemExit(f"{atom}: unknown property {key}")
        body.append(line("painting", painting(slug(atom))))
        out.append(f"  {slug(atom)} {{\n    isa = \"kinds.room\"")
        out += ["    " + b for b in body]
        out += ["    exits {"] + exits + ["    }"] if exits else []
        mine = hints.pop(slug(atom), None)
        if not mine or mine[-1][0]:
            raise SystemExit(f"hints.txt: {slug(atom)} needs a last hint without conditions")
        out += hint_lines(mine, "    ")
        out.append("  }")
    out.append("}\n")

    if set(hints) != {"dark", "dead"}:
        raise SystemExit(f"hints.txt: these are not rooms: {sorted(set(hints) - {'dark', 'dead'})}")
    out.append("# Hints for everywhere: without light, and as a spirit after death.\nanywhere {")
    for name, h in hints.items():
        out += [f"  {name} {{", '    isa = "kinds.hinted"'] + hint_lines(h, "    ") + ["  }"]
    out.append("}\n")

    out.append("objects {")
    for atom, form in objects.items():
        body, bits, value = [], [], 0
        for p in properties(form):
            key = p[0]
            if key == "IN":
                body.append(line("at", where(p[1])))
            elif key == "DESC":
                body.append(line("name", p[1]))
            elif key == "SYNONYM":
                body.append(line("nouns", [slug(x) for x in p[1:]]))
            elif key == "ADJECTIVE":
                body.append(line("adjectives", [slug(x) for x in p[1:]]))
            elif key == "FLAGS":
                bits = p[1:]
                body.append(line("bits", [slug(x) for x in bits]))
            elif key in ("FDESC", "LDESC", "TEXT"):
                body.append(line({"FDESC": "first", "LDESC": "later", "TEXT": "text"}[key], p[1]))
            elif key == "ACTION":
                body.append(line("action", slug(p[1])))
            elif key == "DESCFCN":
                body.append(line("described_by", slug(p[1])))
            elif key in ("SIZE", "CAPACITY", "STRENGTH", "VALUE", "TVALUE"):
                name = {"VALUE": "points", "TVALUE": "case_points"}.get(key, key.lower())
                body.append(line(name, int(p[1])))
                value += int(p[1]) if key == "TVALUE" else 0
            else:
                count["properties left out: " + key] += 1
        kind = ("treasure" if value else "creature" if "ACTORBIT" in bits else "thing" if "TAKEBIT" in bits
                else "door" if "DOORBIT" in bits else "scenery")
        count["objects that are " + kind] += 1
        out.append(f"  {slug(atom)} {{\n    isa = \"kinds.{kind}\"")
        out += ["    " + b for b in body] + ["  }"]
    out.append("}\n")
    out += ["flags {"] + [f"  {slug(f)} {{ isa = \"kinds.flag\" }}" for f in sorted(flags)] + ["}"]

    kinds = (Path(__file__).parent / "kinds.xfg").read_text()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(kinds + "\n" + "\n".join(out) + "\n")
    print(f"{len(rooms)} rooms, {len(objects)} objects, {len(flags)} flags for exits")
    for name, n in sorted(count.items()):
        print(f"{n:5} {name}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
