#!/usr/bin/env python3
"""Compiles the ZIL source in SOURCE_DIR to xfg templates with the program in JavaScript.

Usage: python3 zil.py SOURCE_DIR TEMPLATE_DIR

The program works on one block of memory with the layout that the source expects: objects, property tables, a syntax
table and a dictionary. All numbers are 16 bits with a sign. A saved game is a copy of that memory. The texts of rooms
and objects are not in the output: it refers to them in the xfg model that convert.py makes.
"""
import json
import re
import sys
from pathlib import Path

from convert import DIRECTIONS, slug

FILES = ["gmacros", "gsyntax", "1dungeon", "gglobals", "gclock", "gmain", "gparser", "gverbs", "1actions"]
TOKEN = re.compile(r'\s+|\x0c|(?P<str>"(?:\\.|[^"\\])*")|(?P<open>[<(])|(?P<close>[>)])|(?P<skip>;)|(?P<mark>[%\'](?=[<(,.A-Z]))|'
                   r'(?P<atom>(?:,\s*|\')*(?:\\.|!\\.|[^\s<>();",])+)', re.S)
MODEL_TEXT = {"LDESC": ("text", "later"), "FDESC": (None, "first"), "TEXT": (None, "text")}


class Str(str):
    """A string of the source."""


class Form(list):
    """<...>, as opposed to (...), which is a plain list."""


class Problem(Exception):
    pass


def string(raw):
    s = re.sub(r"\\(.)", r"\1", raw[1:-1], flags=re.S)
    s = re.sub(r"\|[ \t]*\n[ \t]*", "|", s)
    return Str(re.sub(r"[ \t]*\n[ \t]*", " ", s).replace("|", "\n"))


def read(source):
    stack, skips, marks, pending, mark, at = [[]], [], [], 0, False, 0

    def put(x):
        nonlocal pending, mark
        if pending:
            pending -= 1
        elif stack[-1] and stack[-1][-1] == "#DECL":
            stack[-1].pop()  # types, which do not change the program
        else:
            if mark and isinstance(x, Form) and x and x[0] == "COND":
                x = Form(["%"] + x)
            stack[-1].append(x)
        mark = False

    while at < len(source):
        m = TOKEN.match(source, at)
        if not m:
            raise Problem(f"cannot read {source[at:at + 30]!r}")
        at = m.end()
        if m["str"]:
            put(string(m["str"]))
        elif m["atom"]:
            put(re.sub(r"^,\s+", ",", m["atom"]))
        elif m["skip"]:
            pending += 1
        elif m["mark"]:
            mark = m["mark"] == "%"
        elif m["open"]:
            skips.append((pending, mark))
            pending, mark = 0, False
            stack.append(Form() if m["open"] == "<" else [])
        elif m["close"] and len(stack) > 1:
            x = stack.pop()
            pending, mark = skips.pop()
            put(x)
    return stack[0]


def is_atom(x):
    return isinstance(x, str) and not isinstance(x, Str)


def number(x):
    return int(x) if is_atom(x) and re.fullmatch(r"-?\d+", x) else None


def name_of(prefix, atom):
    return prefix + re.sub(r"[^a-z0-9]", "_", atom.lower().replace("?", "_q"))


class Memory:
    def __init__(self):
        self.b = bytearray(64)

    def word(self, at, v):
        self.b[at:at + 2] = (v & 0xFFFF).to_bytes(2, "big")

    def add(self, data):
        at = len(self.b)
        self.b += data
        return at


def cut(text):
    """The part of a word that the dictionary keeps. It has room for six codes: a letter is one, a digit or sign two or four."""
    n = 0
    for i, c in enumerate(text):
        n += 1 if "a" <= c <= "z" else 2 if c in "0123456789.,!?_#'\"/\\-:()" else 4
        if n > 6:
            return text[:i]
    return text


class Compiler:
    def __init__(self, source):
        self.mem = Memory()
        self.strings, self.string_ids = [], {}
        self.routines, self.objects, self.globals, self.constants = {}, {}, {}, {}
        self.words, self.same, self.syntax = {}, [], []
        self.verbs, self.preps, self.adjectives, self.actions = {}, {}, {}, {}
        self.props, self.bits, self.defaults = {}, {}, {}
        self.fixes = []  # (address, what) of words to fill in when all is known
        self.sizes = {}
        for d in DIRECTIONS:
            self.prop(d)
        for name in FILES:
            for form in read((source / f"{name}.zil").read_text(encoding="latin-1")):
                self.top(form)
        for name, n in (("SIZE", 5), ("CAPACITY", 0), ("VALUE", 0), ("TVALUE", 0)):
            self.defaults[name] = n
        self.constants.setdefault("LOW-DIRECTION", str(self.props[DIRECTIONS[-1]]))
        self.layout()

    # ---- What is declared

    def top(self, f):
        if not isinstance(f, Form) or not f:
            return
        if f[0] == "%":
            chosen = self.choose(f)
            return self.top(chosen) if chosen is not None else None
        kind = f[0]
        if kind == "ROUTINE":
            self.routines[f[1]] = f
        elif kind in ("OBJECT", "ROOM"):
            if f[1] in self.objects:
                raise Problem(f"two objects are called {f[1]}")
            self.objects[f[1]] = f
        elif kind == "GLOBAL":
            self.globals[f[1]] = f[2] if len(f) > 2 else "0"
        elif kind in ("CONSTANT", "SETG"):
            self.constants.setdefault(f[1], f[2])
        elif kind == "SYNTAX":
            self.syntax.append(f)
        elif kind == "SYNONYM":
            self.same.append(f[1:])
        elif kind == "BUZZ":
            for w in f[1:]:
                self.word(w)["buzz"] = 1
        elif kind == "COND":
            chosen = self.choose(Form(["%"] + f))
            if chosen is not None:
                self.top(chosen)

    def choose(self, f):
        """A condition that the original compiler decides, such as the number of the game."""
        for clause in f[2:]:
            t = clause[0]
            if self.decide(t):
                return clause[1] if len(clause) > 1 else None
        return None

    def decide(self, t):
        if t in ("T", "ELSE") or t[0] == "GASSIGNED?":
            return True
        if t[0] in ("==?", "N==?") and t[1] == ",ZORK-NUMBER":
            return (t[2] == "1") == (t[0] == "==?")
        if t[0] == "OR":
            return any(self.decide(x) for x in t[1:])
        raise Problem(f"cannot decide {t}")

    def prop(self, name):
        return self.props.setdefault(name, 31 - len(self.props))

    def bit(self, name):
        if name not in self.bits:
            self.bits[name] = 31 - len(self.bits)
            if self.bits[name] < 0:
                raise Problem("more than 32 flags")
        return self.bits[name]

    def word(self, atom):
        text = re.sub(r"!?\\(.)", r"\1", atom).lower()
        text = {"comma": ",", "period": ".", "quote": '"'}.get(text, text) if atom in ("COMMA", "PERIOD", "QUOTE") else text
        return self.words.setdefault(cut(text), {})

    def number_in(self, table, name):
        return table.setdefault(name, 255 - len(table))

    def preposition(self, atom):
        n = self.number_in(self.preps, atom)
        self.word(atom)["prep"] = n
        return n

    def text_id(self, s):
        if s not in self.string_ids:
            self.strings.append(s)
            self.string_ids[s] = len(self.strings)
        return self.string_ids[s]

    # ---- Memory

    def layout(self):
        m = self.mem
        m.word(2, 0)
        m.b[18:24] = b"ZILSRC"
        self.object_ids = {"ROOMS": 1}
        for o in self.objects:
            self.object_ids.setdefault(o, len(self.object_ids) + 1)
        if len(self.object_ids) > 255:
            raise Problem("more than 255 objects")
        self.routine_ids = {r: i + 1 for i, r in enumerate(self.routines)}
        self.global_ids = {g: i for i, g in enumerate(self.globals)}
        for f in self.syntax:
            self.read_syntax(f)
        for o, f in self.objects.items():
            for p in f[2:]:
                if p[0] == "SYNONYM":
                    for w in p[1:]:
                        self.word(w)["noun"] = 1
                elif p[0] == "ADJECTIVE":
                    for w in p[1:]:
                        self.word(w)["adj"] = self.number_in(self.adjectives, w)
                elif p[0] == "PSEUDO":
                    for w in p[1::2]:
                        self.word(w.upper())["noun"] = 1
        for d in DIRECTIONS:
            self.word(d)["dir"] = self.props[d]
        self.find_words()
        for first, *others in self.same:
            parts = {k: v for k, v in self.word(first).items()}
            for w in others:
                for k, v in parts.items():
                    self.word(w).setdefault(k, v)

        self.at_globals = m.add(bytes(2 * len(self.globals)))
        self.at_defaults = m.add(bytes(64))
        self.at_objects = m.add(bytes(9 * (len(self.object_ids) + 1)))
        self.at_names = m.add(bytes(2 * (len(self.object_ids) + 1)))
        for name, n in self.defaults.items():
            m.word(self.at_defaults + 2 * self.prop(name), n)
        self.word_at = {}
        for w, parts in sorted(self.words.items()):
            self.word_at[w] = m.add(self.word_entry(w, parts))
            m.word(self.word_at[w], self.word_at[w])  # in place of its letters: see PSEUDO-OBJECT in put_object
        for f in self.objects.values():
            for p in f[2:]:
                if p[0] == "FLAGS":
                    for b in p[1:]:
                        self.bit(b)
        for o in self.objects:
            self.put_object(o)
        if len(self.props) > 31:
            raise Problem("more than 31 properties")
        self.put_syntax()
        for g, value in self.globals.items():
            self.fill(self.at_globals + 2 * self.global_ids[g], value)
        for at, what in self.fixes:
            m.word(at, self.constant(what))
        if len(m.b) > 0x7FFF:
            raise Problem("the memory is too large")

    def find_words(self):
        """Words that only routines name, as in ,W?ALL."""
        def walk(x):
            if isinstance(x, Form) and x[:1] == ["%"]:
                walk(self.choose(x))
            elif isinstance(x, list):
                for y in x:
                    walk(y)
            elif is_atom(x) and x.startswith(",W?"):
                self.word(x[3:])
            elif is_atom(x) and x.startswith(",PR?"):
                self.preposition(x[4:])
        for f in self.routines.values():
            walk(f)

    def word_entry(self, w, parts):
        flags = {"noun": 128, "verb": 64, "adj": 32, "dir": 16, "prep": 8, "buzz": 4}
        code = {"verb": 1, "adj": 2, "dir": 3, "prep": 0}
        byte, values = sum(flags[p] for p in parts), []
        for p in ("verb", "adj", "dir", "prep"):
            if p in parts:
                values.append((code[p], parts[p]))
        if "noun" in parts and len(values) < 2:
            values.append((0, 1))
        if len(values) > 2:
            raise Problem(f"the word {w} has more than two meanings with a number: {parts}")
        if values:
            byte |= values[0][0]
        return bytes(4) + bytes([byte] + [v for _, v in values] + [0] * (2 - len(values)))

    def table(self, f):
        """The address of the table that a TABLE, LTABLE or ITABLE form makes."""
        m, kind, rest = self.mem, f[0], f[1:]
        if kind == "ITABLE":
            if rest[0] == "NONE":
                return m.add(bytes(2 * int(rest[1])))
            n = int(rest[0])
            if rest[1] == ["LEXV"]:
                return m.add(bytes([n]) + bytes(1 + 4 * n))
            if rest[1] == ["BYTE", "LENGTH"]:
                return m.add(bytes([n]) + bytes(n + 1))
            raise Problem(f"unknown table {f}")
        if rest and type(rest[0]) is list:
            if rest[0] != ["PURE"]:
                raise Problem(f"unknown table {f[:2]}")
            rest = rest[1:]
        cells, byte = [], False
        for x in rest:
            if x == "#BYTE":
                byte = True
            else:
                cells.append((byte, x))
                byte = False
        at = m.add(bytes(sum(1 if b else 2 for b, _ in cells) + (2 if kind == "LTABLE" else 0)))
        to = at
        if kind == "LTABLE":
            m.word(to, len(cells))
            to += 2
        for b, x in cells:
            if b:
                m.b[to] = int(x)
                to += 1
            else:
                self.fill(to, x)
                to += 2
        return at

    def fill(self, at, x):
        if isinstance(x, Form) and x and x[0] in ("TABLE", "LTABLE", "ITABLE"):
            self.mem.word(at, self.table(x))
        else:
            self.fixes.append((at, x))

    def put_object(self, o):
        m, me = self.mem, self.object_ids[o]
        rec, props, bits = self.at_objects + 9 * me, {}, 0
        room = self.objects[o][0] == "ROOM"
        owner = ("rooms." if room else "objects.") + slug(o)
        for p in self.objects[o][2:]:
            key, rest = p[0], p[1:]
            if key == "IN" and rest[0] != "TO" and not isinstance(rest[0], Str):
                parent = self.object_ids[rest[0]]
                m.b[rec + 4] = parent
            elif key in DIRECTIONS:
                props[self.props[key]] = self.exit(rest)
            elif key == "DESC":
                where = Model(f"{owner}.{'title' if room else 'name'}", rest[0])
                m.word(self.at_names + 2 * me, self.text_id(where))
            elif key == "FLAGS":
                for b in rest:
                    bits |= 1 << self.bit(b)
            elif key in ("SYNONYM", "ADJECTIVE", "GLOBAL", "PSEUDO"):
                data = bytearray()
                for i, x in enumerate(rest):
                    if key == "SYNONYM":
                        data += self.word_of(x).to_bytes(2, "big")
                    elif key == "ADJECTIVE":
                        data.append(self.adjectives[x])
                    elif key == "GLOBAL":
                        data.append(self.object_ids[x])
                    else:
                        data += (self.word_of(x.upper()) if i % 2 == 0 else self.routine_ids[x]).to_bytes(2, "big")
                props[self.prop(key)] = data
            elif key in MODEL_TEXT and isinstance(rest[0], Str):
                field = MODEL_TEXT[key][0 if room else 1]
                props[self.prop(key)] = self.text_id(Model(f"{owner}.{field}", rest[0])).to_bytes(2, "big")
            else:
                props[self.prop(key)] = (self.constant(rest[0]) & 0xFFFF).to_bytes(2, "big")
        m.b[rec:rec + 4] = bits.to_bytes(4, "big")
        data = bytearray()
        for n in sorted(props, reverse=True):
            data += bytes([n, len(props[n])]) + props[n]
        if o == "PSEUDO-OBJECT":
            # The parser gives this object the name of what was meant, such as NAILS. It writes the first two numbers of
            # the word in front of the property ACTION, where the original has the name of the object. Here is room for them.
            if list(props) != [self.prop("ACTION")]:
                raise Problem("PSEUDO-OBJECT must have only an ACTION")
            m.add(bytes(4))
        m.word(rec + 7, m.add(data + b"\0"))
        # The newest object of a place is the first in it, as in the original compiler, except for the order of rooms.
        parent = m.b[rec + 4]
        if parent:
            up = self.at_objects + 9 * parent
            m.b[rec + 5], m.b[up + 6] = m.b[up + 6], me

    def exit(self, rest):
        if isinstance(rest[0], Str):
            return self.text_id(rest[0]).to_bytes(2, "big")
        if rest[0] == "PER":
            return self.routine_ids[rest[1]].to_bytes(2, "big") + b"\0"
        room = self.object_ids[rest[1]]
        if len(rest) == 2:
            return bytes([room])
        said = self.text_id(rest[rest.index("ELSE") + 1]) if "ELSE" in rest else 0
        if "OPEN" in rest:
            return bytes([room, self.object_ids[rest[3]]]) + said.to_bytes(2, "big") + b"\0"
        return bytes([room, self.global_ids[rest[3]]]) + said.to_bytes(2, "big")

    def word_of(self, atom):
        text = re.sub(r"!?\\(.)", r"\1", atom).lower()
        if atom in ("COMMA", "PERIOD", "QUOTE"):
            text = {"COMMA": ",", "PERIOD": ".", "QUOTE": '"'}[atom]
        return self.word_at[cut(text)]

    def read_syntax(self, f):
        cut = f.index("=")
        left, right = f[1:cut], f[cut + 1:]
        verb = self.number_in(self.verbs, left[0])
        self.word(left[0])["verb"] = verb
        entry, n, prep = [0] * 8, 0, 0
        loc = {"HELD": 128, "CARRIED": 64, "IN-ROOM": 32, "ON-GROUND": 16, "TAKE": 8, "MANY": 4, "HAVE": 2}
        for x in left[1:]:
            if x == "OBJECT":
                n += 1
                entry[n], prep = prep, 0
            elif is_atom(x):
                prep = self.preposition(x)
            elif x[0] == "FIND":
                entry[2 + n] = self.bit(x[1])
            else:
                entry[4 + n] = sum(loc[w] for w in x)
        if prep:  # a preposition at the end, as in TURN OFF
            entry[n + 1] = prep
        entry[0] = n
        action, pre = right[0], right[1] if len(right) > 1 else None
        if action not in self.actions:
            self.actions[action] = (len(self.actions), pre)
        number_, old = self.actions[action]
        if pre and not old:
            self.actions[action] = (number_, pre)
        elif pre and pre != old:
            raise Problem(f"{action} has two pre-actions")
        entry[7] = number_
        self.entries = getattr(self, "entries", {})
        self.entries.setdefault(verb, []).append(bytes(entry))

    def put_syntax(self):
        m = self.mem
        self.tables = {}
        verbs = m.add(bytes(2 * len(self.verbs)))
        for v, list_ in self.entries.items():
            m.word(verbs + 2 * (255 - v), m.add(bytes([len(list_)]) + b"".join(reversed(list_))))
        self.tables["VERBS"] = verbs
        self.tables["ACTIONS"] = m.add(b"".join(self.routine_ids[a].to_bytes(2, "big") for a in self.actions))
        self.tables["PREACTIONS"] = m.add(b"".join((self.routine_ids[p] if p else 0).to_bytes(2, "big") for _, p in self.actions.values()))
        pairs = [(self.word_of(p), n) for p, n in self.preps.items()]
        self.tables["PREPOSITIONS"] = m.add(len(pairs).to_bytes(2, "big") + b"".join(a.to_bytes(2, "big") + n.to_bytes(2, "big") for a, n in pairs))

    # ---- Values that are known now

    def constant(self, x):
        """The number for an atom, a string or <>. Raises KeyError for a name that is a variable or unknown."""
        if isinstance(x, Str):
            return self.text_id(x)
        if isinstance(x, Form) and not x:
            return 0
        if isinstance(x, Form) and x[0] in ("TABLE", "LTABLE"):
            return self.table(x)
        if not is_atom(x):
            raise KeyError(str(x))
        x = x.lstrip(",'")
        if number(x) is not None:
            return int(x)
        if re.fullmatch(r"\*[0-7]+\*", x):
            return int(x[1:-1], 8)
        if x == "T":
            return 1
        if re.fullmatch(r"!?\\.", x):
            return ord(x[-1])
        for table in (self.object_ids, self.routine_ids, getattr(self, "tables", {})):
            if x in table:
                return table[x]
        if x in self.global_ids and isinstance(self.globals[x], Form) and self.globals[x]:
            at = self.at_globals + 2 * self.global_ids[x]  # the table that the variable starts with
            return int.from_bytes(self.mem.b[at:at + 2], "big")
        if x in self.bits:
            return self.bits[x]
        if x in self.constants:
            return self.constant(self.constants[x])
        head, _, tail = x.partition("?")
        if tail:
            if head == "P" and tail in self.props:
                return self.props[tail]
            if head == "V" and "V-" + tail in self.actions:
                return self.actions["V-" + tail][0]
            if head == "W":
                return self.word_of(tail)
            if head == "ACT":
                return self.verbs[tail]
            if head == "A":
                return self.adjectives[tail]
            if head == "PR":
                return self.preps[tail]
            if head == "PS":
                return {"OBJECT": 128, "VERB": 64, "ADJECTIVE": 32, "DIRECTION": 16, "PREPOSITION": 8, "BUZZ-WORD": 4}[tail]
            if head == "P1":
                return {"OBJECT": 0, "VERB": 1, "ADJECTIVE": 2, "DIRECTION": 3}[tail]
        raise KeyError(x)


class Model(Str):
    """A text that the xfg model holds, at `path`."""

    def __new__(cls, path, text):
        s = super().__new__(cls, text)
        s.path = path
        return s

    def __hash__(self):
        return hash(self.path)

    def __eq__(self, other):
        return isinstance(other, Model) and self.path == other.path


class Routine:
    """Turns one routine into simple statements:

    ("set", variable, expression), ("do", function, arguments), ("call", variable, routine, arguments),
    ("apply", variable, arguments), ("if", condition, block, block), ("loop", block), ("break",), ("continue",),
    ("return", expression), ("read", text, words), ("host", variable, what)
    """

    VALUE = {"+": "add", "*": "mul", "/": "div", "MOD": "rem", "BAND": "band", "BOR": "bor", "REST": "add", "BACK": "sub"}
    LOOK = {"GET": "get", "NTH": "get", "GETB": "getb", "GETP": "getp", "GETPT": "getpt", "PTSIZE": "ptsize", "NEXTP": "nextp",
            "FIRST?": "first", "NEXT?": "next", "LOC": "loc", "VALUE": "glob"}
    ACT = {"PUT": "put", "PUTB": "putb", "PUTP": "putp", "MOVE": "move_to", "REMOVE": "remove", "FSET": "fset", "FCLEAR": "fclear",
           "PRINTN": "printn", "PRINTD": "printd", "PRINTB": "printb", "PRINTC": "printc", "PRINT": "print", "PRINTI": "print",
           "DIRIN": "ignore", "DIROUT": "ignore"}
    TEST = {"IN?": "is_in", "FSET?": "is_set", "BTST": "has_bits"}
    LESS = {"G?": ">", "L?": "<", "G=?": ">=", "L=?": "<="}

    def __init__(self, c, form):
        self.c, self.name, self.temps = c, form[1], 0
        self.vars, self.params = {}, []
        mode, self.block, body = "need", [], form[3:]
        optional = 0
        for p in form[2]:
            if isinstance(p, Str):
                mode = {"OPTIONAL": "opt", "OPT": "opt", "AUX": "aux"}[p]
                continue
            atom, start = (p[0], p[1]) if isinstance(p, list) else (p, None)
            v = self.local(atom)
            if mode != "aux":
                self.params.append(v)
            if start is not None:
                if mode == "opt":
                    self.branch(f"argc < {len(self.params)}", lambda s=start, v=v: self.emit("set", v, self.value(s)))
                else:
                    self.emit("set", v, self.value(start))
            optional += mode == "opt"
        again = self.uses_again(body)
        if again:
            outer, self.block = self.block, []
        self.returns(body)
        if again:
            outer.append(("loop", self.block))
            self.block = outer

    def uses_again(self, body):
        """Whether an AGAIN outside all loops starts the routine again."""
        for x in body:
            if isinstance(x, list) and x and x[0] not in ("REPEAT", "PROG"):
                if x == ["AGAIN"] or self.uses_again(x):
                    return True
        return False

    def local(self, atom):
        return self.vars.setdefault(atom, name_of("l_", atom))

    def temp(self):
        self.temps += 1
        v = f"t{self.temps}"
        self.vars[v] = v
        return v

    def emit(self, *s):
        self.block.append(s)

    def branch(self, test, then, other=None):
        outer = self.block
        self.block = yes = []
        then()
        self.block = no = []
        if other:
            other()
        self.block = outer
        self.emit("if", test, yes, no)

    # Each of these compiles a list of forms: for the return value, for a variable, or only for what they do.

    def returns(self, body):
        self.sequence(body, lambda x: self.finish(x))

    def finish(self, x):
        if isinstance(x, Form) and x and x[0] == "COND":
            return self.cond(x[1:], self.returns, lambda e: self.emit("return", e))
        e = self.value(x)
        if not self.ended():
            self.emit("return", e)

    def ended(self):
        return bool(self.block) and self.block[-1][0] in ("return", "break", "continue", "stop")

    def into(self, v):
        def run(body):
            def last(x):
                e = self.value(x)
                if not self.ended():
                    self.emit("set", v, e)
            self.sequence(body, last)
        return run

    def drop(self, body):
        self.sequence(body, self.effect)

    def sequence(self, body, last):
        body = [x for i, x in enumerate(body) if not (isinstance(x, Str) and i < len(body) - 1)]
        for x in body[:-1]:
            self.effect(x)
            if self.ended():
                return
        if body:
            last(body[-1])

    def effect(self, x):
        if isinstance(x, Form) and x and x[0] == "COND":
            self.cond(x[1:], self.drop, lambda e: None)
        elif isinstance(x, Form) and x and x[0] in ("AND", "OR"):
            self.test(x)
        elif isinstance(x, Form) and x:
            self.value(x)

    def cond(self, clauses, run, alone):
        """`run` compiles the body of a clause, and `alone` gets the value of a clause without a body, or 0."""
        if not clauses:
            return alone("0")
        if isinstance(clauses[0], Str):
            return self.cond(clauses[1:], run, alone)
        if isinstance(clauses[0], Form) and clauses[0][:1] == ["%"]:
            chosen = self.c.choose(clauses[0])
            return self.cond(([] if chosen is None or not isinstance(chosen, list) or isinstance(chosen, Form) else [chosen]) + clauses[1:], run, alone)
        test, *body = clauses[0]
        if test in ("T", "ELSE"):
            return run(body) if body else alone("1")
        if body:
            t = self.test(test)
        else:
            v = self.value(test)
            t = f"{v} != 0"
        if self.ended():
            return None
        rest = lambda: self.cond(clauses[1:], run, alone)
        return self.branch(t, (lambda: run(body)) if body else (lambda: alone(v)), rest)

    # ---- Expressions. Their text has no effects, because all effects are statements before them.

    def values(self, xs):
        """Keeps the order: a value that a later one could change goes to a variable first."""
        out = []
        for x in xs:
            out.append((self.value(x), len(self.block)))
        end, moved = len(self.block), 0
        result = []
        for e, at in out:
            if at < end and not re.fullmatch(r"-?\d+|t\d+", e):
                v = self.temp()
                self.block.insert(at + moved, ("set", v, e))
                moved += 1
                e = v
            result.append(e)
        return result

    def value(self, x):
        if not isinstance(x, Form):
            if is_atom(x) and x.startswith("."):
                return self.vars[x[1:]]
            if is_atom(x) and x.lstrip("',") in self.c.global_ids:
                return f"glob(z, {self.c.global_ids[x.lstrip(',' + chr(39))]})"
            try:
                return str(self.c.constant(x))
            except KeyError as e:
                raise Problem(f"{self.name}: unknown name {e}")
        if not x:
            return "0"
        op, a = x[0], x[1:]
        if op == "%":
            chosen = self.c.choose(x)
            return self.value(chosen) if chosen is not None else "0"
        new = self.macro(op, a)
        if new is not None:
            return self.value(new)
        if op in self.VALUE:
            if op == "BACK" and a[1:] == ["5"]:
                a = [a[0], "6"]  # to the name of PSEUDO-OBJECT: a property starts with two bytes here, and with one in the original
            e = self.values(a if len(a) > 1 or op not in ("REST", "BACK") else a + ["1"])
            out = e[0]
            for y in e[1:]:
                out = f"{self.VALUE[op]}({out}, {y})"
            return out
        if op == "-":
            e = self.values(a)
            return f"sub(0, {e[0]})" if len(e) == 1 else f"sub({e[0]}, {e[1]})"
        if op in self.LOOK:
            if op == "VALUE" and is_atom(a[0]) and a[0] in self.c.global_ids:
                return f"glob(z, {self.c.global_ids[a[0]]})"
            return f"{self.LOOK[op]}(z, {', '.join(self.values(a))})"
        if op in self.ACT:
            self.emit("do", self.ACT[op], self.values(a))
            return "1"
        if op == "CRLF":
            self.emit("do", "crlf", [])
            return "1"
        if op in ("SET", "SETG"):
            e = self.value(a[1])
            atom = a[0].lstrip(",.")
            if op == "SET" or atom in self.vars and atom not in self.c.global_ids:
                v = self.local(atom)
                self.emit("set", v, e)
                return v
            g = self.c.global_ids[atom]
            if not re.fullmatch(r"-?\d+|t\d+|l_\w+", e):
                v = self.temp()
                self.emit("set", v, e)
                e = v
            self.emit("do", "set_glob", [str(g), e])
            return e
        if op == "COND":
            v = self.temp()
            self.cond(a, self.into(v), lambda e: self.emit("set", v, e))
            return v
        if op in ("AND", "OR"):
            v = self.temp()
            self.chain(a, op, v)
            return v
        if op in ("PROG", "REPEAT"):
            return self.loop(op, a)
        if op == "RETURN":
            e = self.value(a[0]) if a else "1"
            if self.loops and not a:  # with a value it leaves the routine, also from a loop, as in the original compiler
                self.emit("set", self.loops[-1], e)
                self.emit("break")
            else:
                self.emit("return", e)
            return "0"
        if op == "AGAIN":
            self.emit("continue")
            return "0"
        if op in ("RTRUE", "RFALSE", "RFATAL"):
            self.emit("return", {"RTRUE": "1", "RFALSE": "0", "RFATAL": "2"}[op])
            return "0"
        if op == "RANDOM":
            e = self.values(a)[0]
            v = self.temp()
            self.emit("random", v, e)
            return v
        if op == "READ":
            self.emit("read", self.values(a))
            return "1"
        if op in ("SAVE", "RESTORE", "VERIFY"):
            v = self.temp()
            self.emit("host", v, op.lower())
            return v
        if op in ("QUIT", "RESTART"):
            self.emit("stop", op.lower())
            return "0"
        if op == "APPLY":
            e = self.values(a)
            v = self.temp()
            self.emit("apply", v, e)
            return v
        if op in self.c.routines:
            e = self.values(a)
            v = self.temp()
            self.emit("call", v, op, e)
            return v
        if op == "NULL-F":
            return "0"
        t = self.test(x)
        return f"bit({t})"

    loops = ()

    def loop(self, op, a):
        for p in a[0]:
            atom, start = (p[0], p[1]) if isinstance(p, list) else (p, None)
            v = self.local(atom)
            self.emit("set", v, self.value(start) if start is not None else "0")
        v = self.temp()
        outer, self.block, loops = self.block, [], self.loops
        self.loops = tuple(loops) + (v,)
        if op == "PROG":
            self.into(v)(a[1:])
            if not self.ended():
                self.emit("break")
        else:
            self.drop(a[1:])
        self.loops, inner = loops, self.block
        self.block = outer
        if op == "PROG" and inner[-1] == ("break",) and not self.jumps(inner[:-1]):
            self.block += inner[:-1]
        else:
            self.emit("loop", inner)
        return v

    def jumps(self, block):
        return any(s[0] in ("break", "continue") or s[0] == "if" and (self.jumps(s[2]) or self.jumps(s[3])) for s in block)

    def chain(self, xs, op, v):
        """AND gives its last value, and OR the first that is not false."""
        self.emit("set", v, self.value(xs[0]))
        if len(xs) > 1 and not self.ended():
            test = f"{v} != 0" if op == "AND" else f"{v} == 0"
            self.branch(test, lambda: self.chain(xs[1:], op, v))

    def macro(self, op, a):
        if op in ("VERB?", "PRSO?", "PRSI?", "ROOM?"):
            what = {"VERB?": ",PRSA", "PRSO?": ",PRSO", "PRSI?": ",PRSI", "ROOM?": ",HERE"}[op]
            return Form(["EQUAL?", what] + [("," + ("V?" if op == "VERB?" else "") + x) if is_atom(x) else x for x in a])
        if op == "TELL":
            return Form(["PROG", []] + self.tell(a))
        if op in ("BSET", "BCLEAR", "BSET?"):
            inner = {"BSET": "FSET", "BCLEAR": "FCLEAR", "BSET?": "FSET?"}[op]
            return Form(["OR" if op == "BSET?" else "PROG"] + ([] if op == "BSET?" else [[]]) + [Form([inner, a[0], "," + b if is_atom(b) else b]) for b in a[1:]])
        if op == "PROB":
            return Form(["ZPROB", a[0]]) if len(a) > 1 else Form(["G?", a[0], Form(["RANDOM", "100"])])
        if op in ("ENABLE", "DISABLE"):
            return Form(["PUT", a[0], "0", "1" if op == "ENABLE" else "0"])
        if op == "FLAMING?":
            return Form(["AND", Form(["FSET?", a[0], ",FLAMEBIT"]), Form(["FSET?", a[0], ",ONBIT"])])
        if op == "OPENABLE?":
            return Form(["OR", Form(["FSET?", a[0], ",DOORBIT"]), Form(["FSET?", a[0], ",CONTBIT"])])
        if op == "ABS":
            return Form(["COND", [Form(["L?", a[0], "0"]), Form(["-", "0", a[0]])], ["T", a[0]]])
        return None

    def tell(self, a):
        out, i = [], 0
        while i < len(a):
            x = a[i]
            i += 1
            if isinstance(x, Str):
                out.append(Form(["PRINTI", x]))
            elif is_atom(x) and x in ("CR", "CRLF"):
                out.append(Form(["CRLF"]))
            elif is_atom(x) and x[0] not in ",.":
                op = {"D": "PRINTD", "DESC": "PRINTD", "O": "PRINTD", "OBJ": "PRINTD", "N": "PRINTN", "NUM": "PRINTN",
                      "C": "PRINTC", "CHR": "PRINTC", "CHAR": "PRINTC"}.get(x)
                out.append(Form([op, a[i]]) if op else Form(["PRINT", Form(["GETP", a[i], "," + x])]))
                i += 1
            else:
                out.append(Form(["PRINT", x]))
        return out

    def test(self, x):
        """A condition."""
        if not isinstance(x, Form) or not x:
            return f"{self.value(x)} != 0"
        op, a = x[0], x[1:]
        if op != "TELL":
            new = self.macro(op, a)
            if new is not None:
                return self.test(new)
        if op == "NOT":
            return f"!({self.test(a[0])})"
        if op in ("AND", "OR"):
            start = len(self.block)
            first = self.test(a[0])
            if len(a) == 1 or self.ended():
                return first
            outer, self.block = self.block, []
            rest = self.test(Form([op] + a[1:]))
            inner, self.block = self.block, outer
            if not inner:
                return f"({first}) {'&&' if op == 'AND' else '||'} ({rest})"
            v = self.temp()
            inner.append(("set", v, f"bit({rest})"))
            short = ("set", v, "0" if op == "AND" else "1")
            self.emit("if", first, inner if op == "AND" else [short], [short] if op == "AND" else inner)
            return f"{v} != 0"
        if op in ("EQUAL?", "==?", "=?", "N==?"):
            e = self.values(a)
            if len(e) > 2 and not re.fullmatch(r"-?\d+|\w+", e[0]):
                v = self.temp()
                self.emit("set", v, e[0])
                e[0] = v
            same = " || ".join(f"{e[0]} == {y}" for y in e[1:])
            return f"!({same})" if op == "N==?" else same if len(e) == 2 else f"({same})"
        if op in ("ZERO?", "0?"):
            return f"{self.value(a[0])} == 0"
        if op == "1?":
            return f"{self.value(a[0])} == 1"
        if op in self.LESS:
            e = self.values(a)
            return f"{e[0]} {self.LESS[op]} {e[1]}"
        if op in ("IGRTR?", "DLESS?"):
            v = self.local(a[0].lstrip("."))
            self.emit("set", v, f"{'add' if op == 'IGRTR?' else 'sub'}({v}, 1)")
            return f"{v} {'>' if op == 'IGRTR?' else '<'} {self.value(a[1])}"
        if op in self.TEST:
            return f"{self.TEST[op]}(z, {', '.join(self.values(a))})"
        known = op in self.VALUE or op in self.LOOK or op in self.ACT or op in self.c.routines
        if known or op in ("%", "-", "SET", "SETG", "COND", "PROG", "REPEAT", "RETURN", "AGAIN", "RTRUE", "RFALSE", "RFATAL", "RANDOM",
                           "READ", "SAVE", "RESTORE", "VERIFY", "QUIT", "RESTART", "APPLY", "CRLF", "TELL", "NULL-F"):
            return f"{self.value(x)} != 0"
        raise Problem(f"{self.name}: unknown operation {op} in {str(x)[:80]}")


def safe(line):
    """Text that xfg writes as it is."""
    return line.replace("$(", "\\$(")


class JavaScript:
    folder = "js"

    def quote(self, s):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'

    def string(self, s):
        return f"$(json:{s.path})," if isinstance(s, Model) else safe(self.quote(s)) + ","

    def routine(self, c, r, name):
        yield f"function* {name_of('r_', name)}(z, argc{''.join(', ' + p for p in r.params)}) {{"
        own = [v for v in r.vars.values() if v not in r.params]
        if own:
            yield "  let " + ", ".join(v + " = 0" for v in own) + ";"
        if name == "MAIN-LOOP-1":
            yield "  turn(z);"
        yield from self.statements(c, r.block, "  ")
        yield "}"

    def pad(self, c, args, n):
        return "".join(", " + a for a in list(args) + ["0"] * (n - len(args)))

    def statements(self, c, block, tab):
        for s in block:
            kind = s[0]
            if kind == "set":
                yield f"{tab}{s[1]} = {s[2]};"
            elif kind == "do":
                yield f"{tab}{s[1]}({', '.join(['z'] + s[2])});"
            elif kind == "call":
                yield f"{tab}{s[1]} = yield* {name_of('r_', s[2])}(z, {len(s[3])}{self.pad(c, s[3], c.arity[s[2]])});"
            elif kind == "apply":
                yield f"{tab}{s[1]} = yield* apply(z, {s[2][0]}, {len(s[2]) - 1}{self.pad(c, s[2][1:], 3)});"
            elif kind == "random":
                yield f"{tab}{s[1]} = random(z, {s[2]});"
            elif kind == "read":
                yield f"{tab}read(z, {', '.join(s[1])}, yield \"read\");"
            elif kind == "host":
                yield f"{tab}{s[1]} = yield \"{s[2]}\";"
            elif kind == "stop":
                yield f"{tab}throw new Stop(\"{s[1]}\");"
            elif kind == "return":
                yield f"{tab}return {s[1]};"
            elif kind in ("break", "continue"):
                yield f"{tab}{kind};"
            elif kind == "loop":
                yield f"{tab}for (;;) {{"
                yield from self.statements(c, s[1], tab + "  ")
                yield f"{tab}}}"
            elif kind == "if":
                if s[2]:
                    yield f"{tab}if ({s[1]}) {{"
                    yield from self.statements(c, s[2], tab + "  ")
                    if s[3]:
                        yield f"{tab}}} else {{"
                        yield from self.statements(c, s[3], tab + "  ")
                    yield f"{tab}}}"
                elif s[3]:
                    yield f"{tab}if (!({s[1]})) {{"
                    yield from self.statements(c, s[3], tab + "  ")
                    yield f"{tab}}}"
            else:
                raise Problem(f"unknown statement {kind}")

    def program(self, c, compiled):
        for name, r in compiled.items():
            yield from self.routine(c, r, name)
        yield "function* apply(z, id, argc, a, b, c) {"
        yield "  switch (id) {"
        for name, r in compiled.items():
            args = "".join(", " + x for x in "abc"[:len(r.params)])
            if len(r.params) <= 3:
                yield f"    case {c.routine_ids[name]}: return yield* {name_of('r_', name)}(z, argc{args});"
        yield "  }"
        yield "  return 0;"
        yield "}"

    def data(self, c):
        yield "const AT = { " + ", ".join(f"{k}: {v}" for k, v in c.places().items()) + " };"
        yield "const MEMORY = \"" + bytes(c.mem.b).hex() + "\";"
        yield "const WORDS = {"
        for w, at in c.word_at.items():
            yield f"  {self.quote(w)}: {at},"
        yield "};"
        rooms = {o: n for o, n in c.object_ids.items() if c.objects.get(o, [""])[0] == "ROOM"}
        yield "const ROOMS = { " + ", ".join(f"{self.quote(o.lower())}: {n}" for o, n in rooms.items()) + " };"
        yield "const KNOWN = " + json.dumps(known(c)) + ";"
        yield "const TEXTS = [\"\","
        for s in c.strings:
            yield "  " + self.string(s)
        yield "];"


def known(c):
    """The numbers of the flags, objects and treasures that the conditions in hints.txt are about."""
    k = {"flags": {}, "things": {"adventurer": c.object_ids["ADVENTURER"]}, "treasures": [],
         "bits": {word: c.bits[bit] for word, bit in
                  (("moved", "TOUCHBIT"), ("open", "OPENBIT"), ("on", "ONBIT"), ("hidden", "INVISIBLE"))}}
    for s in (Path(__file__).parent / "hints.txt").read_text().splitlines():
        m = re.match(r"[\w-]+: \[([^\]]+)\]", s)
        for t in m[1].split() if m else []:
            word, _, things = t.lstrip("!").partition(":")
            if not things and word != "loot":
                if word.upper() not in c.global_ids:
                    raise Problem(f"hints.txt: there is no flag {word}")
                k["flags"][word] = c.global_ids[word.upper()]
            if things and word not in ("has", "moved", "here", "open", "on", "seen", "in"):
                raise Problem(f"hints.txt: unknown condition {t}")
            for x in things.split("/") if things else []:
                if x.upper() not in c.object_ids:
                    raise Problem(f"hints.txt: there is no thing {x}")
                k["things"][x] = c.object_ids[x.upper()]
    for o, f in c.objects.items():
        if any(p[0] == "TVALUE" and int(p[1]) for p in f[2:] if isinstance(p, list)):
            k["treasures"].append(c.object_ids[o])
    return k


def places(c):
    g = c.global_ids
    return {"globals": c.at_globals, "defaults": c.at_defaults, "objects": c.at_objects, "names": c.at_names,
            "pseudo": c.object_ids["PSEUDO-OBJECT"], "here": g["HERE"], "score": g["SCORE"], "moves": g["MOVES"],
            "lit": g["LIT"], "dead": g["DEAD"]}


Compiler.places = places


def main(source, target):
    c = Compiler(source)
    c.arity = {n: sum(1 for _ in params(f)) for n, f in c.routines.items()}
    compiled, problems = {}, []
    for name, f in c.routines.items():
        try:
            compiled[name] = Routine(c, f)
        except (Problem, KeyError, IndexError) as e:
            problems.append(f"{name}: {type(e).__name__} {e}")
    for p in problems:
        print("cannot compile", p)
    if problems:
        raise SystemExit(f"{len(problems)} of {len(c.routines)} routines cannot be compiled")
    for language in (JavaScript(),):
        folder = target / language.folder
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "data").write_text("%answers%\n" + "\n".join(language.data(c)) + "\n")
        (folder / "routines").write_text("%answers%\n" + "\n".join(safe(x) for x in language.program(c, compiled)) + "\n")
    print(f"{len(compiled)} routines, {len(c.strings)} texts, {len(c.words)} words, {len(c.mem.b)} bytes of memory")


def params(form):
    for p in form[2]:
        if p == "AUX":
            return
        if not isinstance(p, Str):
            yield p


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]), Path(sys.argv[2]))
    except Problem as e:
        raise SystemExit(f"zil.py: {e}")
