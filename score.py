#!/usr/bin/env python3
"""advent-of-code-arena runner.

    python3 score.py [year] [day] [--force]   score a year (default: this year), or one day
    python3 score.py <entry path>             re-measure one entry, e.g. 2026/01/a/me/baseline.py

Python stdlib only. macOS only: the numbers come from `/usr/bin/time -l`.
"""
import datetime
import glob
import hashlib
import json
import math
import os
import random
import re
import shlex
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TIMEOUT = 60  # seconds per entry
BUILD_TIMEOUT = 300  # compile time is never measured, only bounded
# Instruction counts wobble a few percent run to run (startup, page faults), and noise only
# ever adds. ponytail: min of 3 runs; raise RUNS if close ranks flip between re-measures.
RUNS = 3
OWNER = "JonathanGun"  # the GitHub user behind the `me` and `ai` authors
OWNER_NAME = "joegun"  # how the boards name him
REPO_URL = f"https://github.com/{OWNER}/advent-of-code-arena"  # entry names link to their source here
ENTRY = re.compile(r"^([ab])/([A-Za-z0-9-]+)/([^/.]+)\.([^/]+)$")  # inside a day folder: <part>/<author>/<name>.<ext>, ext may be chroma.png
BUILD_LINE = re.compile(r"^\s*//\s*build:(.*)$")  # first line of a compiled entry
# Highest Homebrew g++-NN, so next December's GCC bump needs no edit here.
GXX = max(glob.glob("/opt/homebrew/bin/g++-[0-9]*"), key=lambda p: int(p.rsplit("-", 1)[1]), default="g++")

# The golfing languages' one-byte code pages: Source bytes counts their characters.
VYXAL_CP = (
    'λƛ¬∧⟑∨⟇÷×«\n»°•ß†€½∆ø↔¢⌐æʀʁɾɽÞƈ∞¨ !"#$%&\'()*+,-./0123456789:;<=>?'
    '@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~↑'
    '↓∴∵›‹∷¤ð→←βτȧḃċḋėḟġḣḭŀṁṅȯṗṙṡṫẇẋẏż√⟨⟩‛₀₁₂₃₄₅₆₇₈¶⁋§ε¡∑¦≈µȦḂĊḊĖḞĠḢİ'
    'ĿṀṄȮṖṘṠṪẆẊẎŻ₌₍⁰¹²∇⌈⌊¯±₴…□↳↲⋏⋎꘍ꜝ℅≤≥≠⁼ƒɖ∪∩⊍£¥⇧⇩ǍǎǏǐǑǒǓǔ⁽‡≬⁺↵⅛¼¾Π„‟')
JELLY_CP = (
    '¡¢£¤¥¦©¬®µ½¿€ÆÇÐÑ×ØŒÞßæçðıȷñ÷øœþ !"#$%&\'()*+,-./0123456789:;<=>?'
    '@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~¶'
    '°¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ƁƇƊƑƓƘⱮƝƤƬƲȤɓƈɗƒɠɦƙɱɲƥʠɼʂƭʋȥẠḄḌẸḤỊḲḶṂṆỌṚṢṬỤṾẈỴẒȦḂ'
    'ĊḊĖḞĠḢİĿṀṄȮṖṘṠṪẆẊẎŻạḅḍẹḥịḳḷṃṇọṛṣṭ§Äẉỵẓȧḃċḋėḟġḣŀṁṅȯṗṙṡṫẇẋẏż«»‘’“”')
OSABIE_CP = (
    'ǝʒαβγδεζηθ\nвимнтΓΔΘιΣΩ≠∊∍∞₁₂₃₄₅₆ !"#$%&\'()*+,-./0123456789:;<=>?'
    '@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~Ƶ'
    '€Λ‚ƒ„…†‡ˆ‰Š‹ŒĆŽƶĀ‘’“”•–—˜™š›œćžŸā¡¢£¤¥¦§¨©ª«¬λ®¯°±²³´µ¶·¸¹º»¼½¾¿'
    'ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖ×ØÙÚÛÜÝÞßàáâãäåæçèéêëìíîïðñòóôõö÷øùúûüýþÿ')

LANGS = {
    # A random hash seed alone moves a Python run's instruction count by ~10%.
    "py": {"name": "Python", "run": ["python3", "{src}"], "version": ["python3", "--version"],
           "env": {"PYTHONHASHSEED": "0"}},
    "cpp": {"name": "C++", "build": [GXX, "{flags}", "{src}", "-o", "{bin}"], "flags": "-std=c++23 -O2",
            "run": ["{bin}"], "version": [GXX, "--version"]},
    "c": {"name": "C", "build": ["/usr/bin/cc", "{flags}", "{src}", "-o", "{bin}"], "flags": "-O2",
          "run": ["{bin}"], "version": ["/usr/bin/cc", "--version"]},
    "s": {"name": "Assembly", "build": ["/usr/bin/cc", "{flags}", "{src}", "-o", "{bin}"], "flags": "-nostdlib -lSystem",
          "run": ["{bin}"], "version": ["/usr/bin/cc", "--version"]},  # arm64, via clang's assembler
    "rs": {"name": "Rust", "build": ["rustc", "--crate-name", "entry", "{flags}", "{src}", "-o", "{bin}"],
           "flags": "--edition 2024 -C opt-level=3", "run": ["{bin}"], "version": ["rustc", "--version"]},
    "go": {"name": "Go", "build": ["go", "build", "{flags}", "-o", "{bin}", "{src}"],
           "flags": '-trimpath "-ldflags=-s -w"', "run": ["{bin}"], "version": ["go", "version"]},
    "sql": {"name": "SQL", "run": ["sqlite3", "-init", "/dev/null", ":memory:", ".read '{src}'"],
            "version": ["sqlite3", "--version"], "vfmt": lambda s: "sqlite3 " + s.split()[0]},
    # Bash scripts may call the macOS command-line tools (sort, uniq, dc, ...). Bytes only: time -l
    # doesn't count the instructions of a pipeline's other processes.
    "sh": {"name": "Bash", "boards": ["bytes"], "run": ["/bin/bash", "{src}"], "version": ["/bin/bash", "--version"],
           "vfmt": lambda s: "bash " + s.split()[3].split("(")[0]},
    "pl": {"name": "Perl", "run": ["/usr/bin/perl", "{src}"], "version": ["/usr/bin/perl", "-e", "print $^V"],
           "vfmt": lambda s: "perl " + s.lstrip("v")},
    # Golfing languages, Bytes only. Files are UTF-8, and Source bytes counts one byte per character:
    # the size in the language's own code page, as golf sites score them.
    # Installed with `uv tool install vyxal`, `uv tool install git+https://github.com/DennisMitchell/jellylanguage.git`
    # and 05AB1E built from source into ~/.local/share/05AB1E (see the README).
    "vy": {"name": "Vyxal", "boards": ["bytes"], "codepage": VYXAL_CP, "run": ["vyxal", "{src}", "□a"],  # □a: stdin lines as one list
           "version": ["sh", "-c", "uv tool list | grep '^vyxal '"], "vfmt": lambda s: s.replace(" v", " ")},
    # Jelly reads its input from an argument and runs eval() on it, so stdin is handed over as a string literal.
    "jelly": {"name": "Jelly", "boards": ["bytes"], "codepage": JELLY_CP,
              "run": ["python3", "-c", "import os,sys;os.execvp('jelly',['jelly','fu',sys.argv[1],repr(sys.stdin.read())])", "{src}"],
              "version": ["sh", "-c", "uv tool list | grep '^jellylanguage '"], "vfmt": lambda s: "jelly " + s.split()[1].lstrip("v")},
    "05ab1e": {"name": "05AB1E", "boards": ["bytes"], "codepage": OSABIE_CP, "run": ["osabie", "{src}"],
               "version": ["sh", "-c", "git -C ~/.local/share/05AB1E rev-parse --short HEAD"], "vfmt": lambda s: "05ab1e " + s},
    # Esoteric: checked, never measured (the numbers would describe the interpreter).
    "bf": {"name": "Brainfuck", "free": True, "version": "score.py bf 1",
           "interp": lambda path, stdin: run_bf(path.read_text(errors="replace"), stdin)},
    "png": {"name": "Piet", "free": True, "version": "score.py piet 1",
            "interp": lambda path, stdin: run_piet(*read_png(path), stdin)},
    "piet": {"name": "🅿🅸🅴🆃", "free": True, "version": "score.py piet 1",
             "interp": lambda path, stdin: run_piet(*read_emoji_piet(path), stdin, codel=1)},
    "b93": {"name": "Befunge", "free": True, "version": "score.py befunge 1",
            "interp": lambda path, stdin: run_befunge(path.read_text(errors="replace"), stdin)},
    # Image languages besides Piet take a double extension so the file still opens as a PNG.
    "bl.png": {"name": "Brainloller", "free": True, "version": "score.py brainloller 1",
               "interp": lambda path, stdin: run_bf(brainloller(*read_png(path)), stdin)},
    "chroma.png": {"name": "ChromaCode", "free": True, "version": "score.py chromacode 1",
                   "interp": lambda path, stdin: run_chroma(*read_png(path), stdin)},
    "aheui": {"name": "Aheui", "free": True, "version": "score.py aheui 1",
              "interp": lambda path, stdin: run_aheui(path.read_text(encoding="utf-8", errors="replace"), stdin)},
    # Shakespeare runs on shakespearelang (`uv tool install shakespearelang`), once, unmeasured.
    "spl": {"name": "Shakespeare", "free": True, "run": ["shakespeare", "run", "{src}"],
            "version": ["sh", "-c", "uv tool list | grep '^shakespearelang '"], "vfmt": lambda s: s.replace(" v", " ")},
}

# (record key, board title, extra columns shown when any row on the board has them)
METRICS = [
    ("instructions", "Instructions", ["wall", "flags", "version"]),
    ("memory", "Peak memory (bytes)", ["version"]),
    ("bytes", "Source bytes", []),
    ("binary", "Binary size (bytes)", ["flags", "version"]),
]
BOARDS = [m for m, _, _ in METRICS]
# The All-rounder: every entry with these three numbers, scored by the geometric mean of value / the best value
# among them. Binary is left out so interpreted languages can enter. Lower wins, 1.0 = best on all three.
ALLROUND = ("instructions", "memory", "bytes")
CODE_SHOWN = 1000  # the website shows the source of Bytes entries shorter than this  # also the name words that pick boards: a/me/golf_bytes.py


def entry_parts(key):
    """`01/a/ai/golf_bytes.py` (or without the day) -> ("a", "ai", "golf_bytes", "py")"""
    return ENTRY.match("/".join(key.split("/")[-3:])).groups()


def tag_words(key):
    """`a/ai/tiny_instructions_binary.cpp` -> ["tiny", "instructions", "binary"]"""
    return [w for w in re.split(r"[._]", entry_parts(key)[2]) if w]


def lang_boards(ext):
    """The boards a language can enter."""
    lang = LANGS[ext]
    return [] if lang.get("free") else [b for b in lang.get("boards", BOARDS) if b != "binary" or "build" in lang]


def allround(rows):
    """[(key, rec with "all")] for the entries that can be scored on all three ALLROUND metrics."""
    board = [(k, r) for k, r in rows if all(m in r and m in lang_boards(parse_key(k)[3]) for m in ALLROUND)]
    best = {m: min(r[m] for _, r in board) for m in ALLROUND} if board else {}
    return [(k, {**r, "all": round(math.prod(r[m] / best[m] for m in ALLROUND) ** (1 / 3), 3)}) for k, r in board]


def boards_of(name):
    """The boards an entry enters: those its name lists, or every board if it lists none (a baseline)."""
    return ({w for w in tag_words(name) if w in BOARDS} or set(BOARDS)) & set(lang_boards(entry_parts(name)[3]))


def label_of(name):
    """The entry's name on the site: its file name without the board words."""
    return " ".join(w for w in tag_words(name) if w not in BOARDS) or "baseline"


class EntryError(Exception):
    pass


# ---------------------------------------------------------------- esoteric interpreters

def run_bf(code, stdin):
    """Brainfuck: 8-bit wrapping cells, tape unbounded to the right, `,` at EOF reads 0.

    ponytail: a plain Python loop with run-length folding, ~17M commands/s, so TIMEOUT
    allows ~1 billion. If real entries time out, translate to C and compile instead.
    """
    ops, args, stack = [], [], []
    for c in code:
        if c in "+-<>":
            op, d = ("+" if c in "+-" else ">"), (1 if c in "+>" else -1)
            if ops and ops[-1] == op:
                args[-1] += d
            else:
                ops.append(op)
                args.append(d)
        elif c == "[":
            stack.append(len(ops))
            ops.append("[")
            args.append(0)
        elif c == "]":
            if not stack:
                raise EntryError("unmatched ]")
            j = stack.pop()
            if len(ops) - j == 2 and ops[j + 1] == "+" and args[j + 1] in (1, -1):
                ops[j:], args[j:] = ["0"], [0]  # [-] or [+]: clear the cell
            else:
                args[j] = len(ops)
                ops.append("]")
                args.append(j)
        elif c in ".,":
            ops.append(c)
            args.append(0)
    if stack:
        raise EntryError("unmatched [")
    tape, p, pc, n, pos, out = bytearray(1 << 16), 0, 0, len(ops), 0, bytearray()
    deadline, ticks = time.monotonic() + TIMEOUT, 0
    while pc < n:
        op = ops[pc]
        if op == "+":
            tape[p] = (tape[p] + args[pc]) & 255
        elif op == ">":
            p += args[pc]
            if p < 0:
                raise EntryError("moved left of cell 0")
            while p >= len(tape):
                tape.extend(bytes(len(tape)))
        elif op == "[":
            if not tape[p]:
                pc = args[pc]
        elif op == "]":
            if tape[p]:
                pc = args[pc]
            ticks += 1
            if not ticks & 0xFFFFF and time.monotonic() > deadline:
                raise EntryError(f"timed out after {TIMEOUT} s")
        elif op == "0":
            tape[p] = 0
        elif op == ".":
            out.append(tape[p])
        else:  # ","
            tape[p] = stdin[pos] if pos < len(stdin) else 0
            pos += 1
        pc += 1
    return bytes(out)


def run_befunge(code, stdin):
    """Befunge-93, with two liberties: cells and the stack hold any integer, and p/g reach any
    coordinate (the 80x25 field, or the program's size if larger, is only where the IP wraps).
    Popping an empty stack gives 0, `/` and `%` floor (by zero they give 0), `&` and `~` push -1
    at EOF, `&` skips whitespace before the number, and `.` prints the number and a space."""
    lines = code.split("\n")
    W, H = max(80, *map(len, lines)), max(25, len(lines))
    grid = {(x, y): ord(c) for y, line in enumerate(lines) for x, c in enumerate(line) if c != " "}
    text, pos, out, st = stdin.decode(errors="replace"), 0, [], []
    x = y = dy = 0
    dx, string, ticks, deadline = 1, False, 0, time.monotonic() + TIMEOUT
    pop = lambda: st.pop() if st else 0
    while True:
        c = grid.get((x, y), 32)
        ch = chr(c) if 0 <= c < 0x110000 else ""
        if string:
            if ch == '"':
                string = False
            else:
                st.append(c)
        elif ch.isdigit() and ch.isascii():
            st.append(c - 48)
        elif ch and ch in "+-*/%`":
            a, b = pop(), pop()
            st.append(b + a if ch == "+" else b - a if ch == "-" else b * a if ch == "*" else int(b > a) if ch == "`"
                      else 0 if not a else b // a if ch == "/" else b % a)
        elif ch == "!":
            st.append(int(not pop()))
        elif ch and ch in "><^v?":
            dx, dy = {">": (1, 0), "<": (-1, 0), "^": (0, -1), "v": (0, 1)}.get(ch) or random.choice(DIRS)
        elif ch == "_":
            dx, dy = (-1, 0) if pop() else (1, 0)
        elif ch == "|":
            dx, dy = (0, -1) if pop() else (0, 1)
        elif ch == '"':
            string = True
        elif ch == ":":
            st += [pop()] * 2
        elif ch == "\\":
            a, b = pop(), pop()
            st += [a, b]
        elif ch == "$":
            pop()
        elif ch == ".":
            out.append(f"{pop()} ")
        elif ch == ",":
            out.append(chr(pop() % 0x110000))
        elif ch == "#":
            x, y = (x + dx) % W, (y + dy) % H
        elif ch == "p":
            py, px, v = pop(), pop(), pop()
            grid[px, py] = v
        elif ch == "g":
            py, px = pop(), pop()
            st.append(grid.get((px, py), 32 if 0 <= px < W and 0 <= py < H else 0))
        elif ch == "&":
            m = NUMBER.match(text, pos)
            st.append(int(m[1]) if m else -1)
            pos = m.end() if m else pos
        elif ch == "~":
            st.append(ord(text[pos]) if pos < len(text) else -1)
            pos += pos < len(text)
        elif ch == "@":
            return "".join(out).encode()
        x, y = (x + dx) % W, (y + dy) % H
        ticks += 1
        if not ticks & 0xFFFFF and time.monotonic() > deadline:
            raise EntryError(f"timed out after {TIMEOUT} s")


DIRS = ((1, 0), (-1, 0), (0, -1), (0, 1))


def read_png(path):
    """Decode an 8-bit RGB or RGBA PNG. Returns (width, height, row-major RGB tuples)."""
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise EntryError("not a PNG file")
    pos, idat, ihdr = 8, [], None
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
    if not ihdr or ihdr[2] != 8 or ihdr[3] not in (2, 6) or ihdr[6]:
        raise EntryError("unsupported PNG: re-save it as 8-bit RGB(A), not interlaced")
    w, h, bpp = ihdr[0], ihdr[1], 3 if ihdr[3] == 2 else 4
    raw, stride = zlib.decompress(b"".join(idat)), w * bpp
    prev, px, i = bytearray(stride), [], 0
    for _ in range(h):
        f, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):  # undo the per-row filter
            a = line[x - bpp] if x >= bpp else 0
            b, c = prev[x], (prev[x - bpp] if x >= bpp else 0)
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        px += [tuple(line[x:x + 3]) for x in range(0, stride, bpp)]
        prev = line
    return w, h, px


PIET = {}  # RGB -> (hue 0-5, lightness 0 light / 1 normal / 2 dark)
for _light, _row in enumerate(["FFC0C0 FFFFC0 C0FFC0 C0FFFF C0C0FF FFC0FF",
                               "FF0000 FFFF00 00FF00 00FFFF 0000FF FF00FF",
                               "C00000 C0C000 00C000 00C0C0 0000C0 C000C0"]):
    for _hue, _hex in enumerate(_row.split()):
        PIET[tuple(bytes.fromhex(_hex))] = (_hue, _light)
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
DX, DY = (1, 0, -1, 0), (0, 1, 0, -1)  # direction pointer: right, down, left, up
NUMBER = re.compile(r"\s*([+-]?\d+)")

# 🅿🅸🅴🆃 (esolangs.org/wiki/🅿🅸🅴🆃): Piet as emoji, one per codel. Hearts are light, circles
# normal, squares dark; the six hues run red, orange, yellow, green, blue, purple.
EMOJI_PIET = {e: rgb for row, light in (("❤🧡💛💚💙💜", 0), ("🔴🟠🟡🟢🔵🟣", 1), ("🟥🟧🟨🟩🟦🟪", 2))
              for e, rgb in zip(row, [c for c, (_, l) in PIET.items() if l == light])}
EMOJI_PIET.update({e: WHITE for e in "⚪🤍⬜"} | {e: BLACK for e in "⚫🖤⬛"})


def read_emoji_piet(path):
    """A 🅿🅸🅴🆃 file as (width, height, pixels), one pixel per emoji."""
    rows = [line.replace("\ufe0f", "").rstrip() for line in path.read_text().splitlines()]
    rows = [r for r in rows if r]
    if not rows or len({len(r) for r in rows}) > 1:
        raise EntryError("rows must all have the same number of emoji (pad with ⚫ or ⚪)")
    for y, row in enumerate(rows):
        for x, e in enumerate(row):
            if e not in EMOJI_PIET:
                raise EntryError(f"{e!r} at row {y + 1}, column {x + 1} is not a 🅿🅸🅴🆃 colour")
    return len(rows[0]), len(rows), [EMOJI_PIET[e] for r in rows for e in r]


def codel_size(w, h, px):
    """The gcd of every same-colour run along rows and columns."""
    g = 0
    for lines in ([px[y * w:(y + 1) * w] for y in range(h)], [px[x::w] for x in range(w)]):
        for line in lines:
            run = 1
            for a, b in zip(line, line[1:]):
                if a == b:
                    run += 1
                else:
                    g, run = math.gcd(g, run), 1
            g = math.gcd(g, run)
            if g == 1:
                return 1
    return g


def run_piet(w, h, px, stdin, codel=None):
    """Piet with any codel size. Colours outside the 20 Piet colours are an error. Commands
    that can't be performed are ignored: too few values, division by zero, in() at EOF.
    div floors and mod takes the divisor's sign. White is crossed as in the 2008 spec."""
    g = codel or codel_size(w, h, px)
    W, H = w // g, h // g
    grid = [px[y * g * w + x * g] for y in range(H) for x in range(W)]
    for i, c in enumerate(grid):
        if c not in PIET and c not in (WHITE, BLACK):
            raise EntryError(f"pixel ({i % W * g}, {i // W * g}) is #{bytes(c).hex()}, not a Piet colour")
    label, blocks = [-1] * (W * H), []  # block: (size, colour, exit codel per [dp][cc])
    for start in range(W * H):
        if label[start] >= 0 or grid[start] in (WHITE, BLACK):
            continue
        label[start], todo, cells = len(blocks), [start], []
        while todo:
            i = todo.pop()
            cells.append((i % W, i // W))
            for nx, ny in ((i % W + 1, i // W), (i % W - 1, i // W), (i % W, i // W + 1), (i % W, i // W - 1)):
                j = ny * W + nx
                if 0 <= nx < W and 0 <= ny < H and label[j] < 0 and grid[j] == grid[start]:
                    label[j] = len(blocks)
                    todo.append(j)
        exits = []
        for dp in range(4):
            far = max(DX[dp] * x + DY[dp] * y for x, y in cells)
            edge = [(x, y) for x, y in cells if DX[dp] * x + DY[dp] * y == far]
            # the codel chooser picks the edge codel furthest to the CC side of the DP
            exits.append([max(edge, key=lambda c, d=(dp + side) % 4: DX[d] * c[0] + DY[d] * c[1])
                          for side in (3, 1)])
        blocks.append((len(cells), grid[start], exits))

    def colour(x, y):
        return grid[y * W + x] if 0 <= x < W and 0 <= y < H else BLACK

    x = y = dp = cc = pos = ticks = 0
    stack, out, text = [], [], stdin.decode(errors="replace")
    deadline = time.monotonic() + TIMEOUT
    if colour(0, 0) == BLACK:
        return b""
    while True:
        ticks += 1
        if not ticks & 0xFFFF and time.monotonic() > deadline:
            raise EntryError(f"timed out after {TIMEOUT} s")
        if colour(x, y) == WHITE:  # slide; on a restriction toggle CC and turn DP
            seen = set()
            while colour(x, y) == WHITE:
                if (x, y, dp) in seen:
                    return "".join(out).encode()
                seen.add((x, y, dp))
                if colour(x + DX[dp], y + DY[dp]) == BLACK:
                    cc, dp = cc ^ 1, (dp + 1) % 4
                else:
                    x, y = x + DX[dp], y + DY[dp]
            continue  # white to colour runs no command
        size, here, exits = blocks[label[y * W + x]]
        for attempt in range(8):
            nx, ny = exits[dp][cc][0] + DX[dp], exits[dp][cc][1] + DY[dp]
            there = colour(nx, ny)
            if there != BLACK:
                break
            if attempt % 2:
                dp = (dp + 1) % 4
            else:
                cc ^= 1
        else:
            return "".join(out).encode()  # boxed in: the program ends
        x, y = nx, ny
        if there == WHITE:
            continue
        op = ((PIET[there][0] - PIET[here][0]) % 6, (PIET[there][1] - PIET[here][1]) % 3)
        n = len(stack)
        if op == (0, 1):
            stack.append(size)
        elif op == (0, 2) and n:
            stack.pop()
        elif op in ((1, 0), (1, 1), (1, 2), (2, 0), (2, 1), (3, 0)) and n >= 2:
            a, b = stack[-2], stack[-1]
            if op in ((2, 0), (2, 1)) and b == 0:
                continue
            stack[-2:] = [{(1, 0): lambda: a + b, (1, 1): lambda: a - b, (1, 2): lambda: a * b,
                           (2, 0): lambda: a // b, (2, 1): lambda: a % b,
                           (3, 0): lambda: int(a > b)}[op]()]
        elif op == (2, 2) and n:
            stack[-1] = int(not stack[-1])
        elif op == (3, 1) and n:
            dp = (dp + stack.pop()) % 4
        elif op == (3, 2) and n:
            cc ^= abs(stack.pop()) % 2
        elif op == (4, 0) and n:
            stack.append(stack[-1])
        elif op == (4, 1) and n >= 2 and 0 <= stack[-2] <= n - 2:
            rolls, depth = stack.pop(), stack.pop()
            if depth and rolls % depth:
                r = rolls % depth
                stack[-depth:] = stack[-r:] + stack[-depth:-r]
        elif op == (4, 2):
            m = NUMBER.match(text, pos)
            if m:
                stack.append(int(m[1]))
                pos = m.end()
        elif op == (5, 0) and pos < len(text):
            stack.append(ord(text[pos]))
            pos += 1
        elif op == (5, 1) and n:
            out.append(str(stack.pop()))
        elif op == (5, 2) and n and 0 <= stack[-1] <= 0x10FFFF:
            out.append(chr(stack.pop()))


def expand(argv, **subs):
    out = []
    for arg in argv:
        if arg == "{flags}":
            out += shlex.split(subs["flags"])  # never through a shell
            continue
        for k, v in subs.items():
            arg = arg.replace("{" + k + "}", str(v))
        out.append(arg)
    return out


_versions = {}


def version(ext):
    if isinstance(LANGS[ext]["version"], str):
        return LANGS[ext]["version"]
    if ext not in _versions:
        p = subprocess.run(LANGS[ext]["version"], capture_output=True, text=True, env=tool_env())
        line = (p.stdout or p.stderr).splitlines()[0].strip()
        _versions[ext] = LANGS[ext].get("vfmt", str)(line)
    return _versions[ext]


def tool_env():
    # A stale GOROOT (e.g. from gvm) makes `go` call another version's compiler. A go
    # binary knows its own root, so drop the variable.
    return {k: v for k, v in os.environ.items() if k != "GOROOT"}


def build(src, ext, work):
    """Compile the copy at work/src.name. Returns (binary path, flags used)."""
    lang = LANGS[ext]
    m = BUILD_LINE.match(src.read_text().split("\n", 1)[0])
    flags = m[1].strip() if m else lang["flags"]
    binary = work / (src.name + ".bin")
    binary.unlink(missing_ok=True)
    try:
        p = subprocess.run(expand(lang["build"], flags=flags, src=src.name, bin=binary.name), cwd=work,
                           capture_output=True, text=True, timeout=BUILD_TIMEOUT, env=tool_env())
    except subprocess.TimeoutExpired:
        raise EntryError(f"build timed out after {BUILD_TIMEOUT} s")
    if p.returncode or not binary.exists():
        lines = [s for s in (p.stderr + p.stdout).splitlines() if s.strip()]
        raise EntryError("build failed" + (f": {lines[0][:120]}" if lines else ""))
    subprocess.run(["strip", binary], check=True, capture_output=True)
    return binary, flags


def measure(cmd, stdin_path, cwd, env=None):
    """Run cmd under /usr/bin/time -l with the input on stdin. Returns stdout and the numbers."""
    with tempfile.TemporaryDirectory() as tmp, open(stdin_path, "rb") as fin:
        report = Path(tmp) / "time"
        # The report goes to its own file so an entry's stderr can't corrupt it.
        p = subprocess.Popen(["/usr/bin/time", "-l", "-o", report, *cmd], stdin=fin,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd,
                             env={**os.environ, **(env or {})}, start_new_session=True)
        try:
            out, err = p.communicate(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)  # kill time *and* the entry under it
            p.communicate()
            raise EntryError(f"timed out after {TIMEOUT} s")
        if p.returncode:
            tail = err.decode(errors="replace").strip().splitlines()[-1:]
            raise EntryError(f"exit code {p.returncode}" + (f": {tail[0]}" if tail else ""))
        text = report.read_text()
    return out.decode(errors="replace"), {
        "instructions": int(re.search(r"(\d+)\s+instructions retired", text)[1]),
        "memory": int(re.search(r"(\d+)\s+maximum resident set size", text)[1]),
        "wall": float(re.search(r"([\d.]+) real", text)[1]),
    }


def source_bytes(src, ext):
    cp = LANGS[ext].get("codepage")
    if not cp:
        return src.stat().st_size
    text = src.read_text(encoding="utf-8")
    if bad := "".join(sorted(set(text) - set(cp))):
        raise EntryError(f"{bad!r} not in the {LANGS[ext]['name']} code page")
    return len(text)


def run_entry(src, ext, stdin_path, work):
    """Copy the entry into work/ and run it from there, so `input` isn't reachable by a relative path."""
    if "interp" in LANGS[ext]:  # esoteric: our own interpreter, nothing measured
        return LANGS[ext]["interp"](src, stdin_path.read_bytes()).decode(errors="replace"), {}
    work.mkdir(parents=True, exist_ok=True)
    copy = work / src.name
    shutil.copyfile(src, copy)
    binary, flags = build(copy, ext, work) if "build" in LANGS[ext] else (None, None)
    cmd = expand(LANGS[ext]["run"], src=copy.name, bin=binary)
    if LANGS[ext].get("free"):  # esoteric on an outside interpreter: run once, nothing measured
        return measure(cmd, stdin_path, work, LANGS[ext].get("env"))[0], {}
    runs = [measure(cmd, stdin_path, work, LANGS[ext].get("env")) for _ in range(RUNS)]
    if len({out for out, _ in runs}) > 1:
        raise EntryError("output differs between runs")
    out = runs[0][0]
    rec = {k: min(r[k] for _, r in runs) for k in ("instructions", "memory", "wall")}
    rec["bytes"] = source_bytes(src, ext)
    if binary:
        rec["binary"] = binary.stat().st_size
        rec["flags"] = flags
    return out, rec


def summary(rec):
    parts = [f"{k} {rec[k]:,}" for k, _, _ in METRICS if k in rec]
    if "wall" in rec:
        parts.append(f"wall {rec['wall']:.2f} s")
    return " · ".join(parts) or "solved"


def score_day(year_dir, day, results, force=False, only=None):
    """Score one day folder in place in `results`. Returns False if any entry failed."""
    day_dir = year_dir / day
    answers_path, stdin_path = day_dir / "answers", day_dir / "input"
    answers = [s.strip() for s in answers_path.read_text().splitlines()] if answers_path.exists() else []
    ok, seen = True, set()
    for src in sorted(p for p in day_dir.rglob("*") if p.is_file()):
        rel = src.relative_to(day_dir)
        name = rel.as_posix()
        if name in ("input", "answers") or any(s.startswith(".") for s in rel.parts) or name.endswith(".md"):
            continue
        m = ENTRY.match(name)
        if not m or m[4] not in LANGS:
            print(f"{day}/{name}  warning: not an entry, want <a|b>/<author>/<name>.<ext>"
                  f" with ext one of: {' '.join(LANGS)}")
            continue
        lang = LANGS[m[4]]
        can = set(lang_boards(m[4]))
        cant = {w for w in tag_words(name) if w in BOARDS} - can
        if cant:
            print(f"{day}/{name}  warning: a {lang['name']} entry can't enter {' '.join(sorted(cant))}")
        key = f"{day}/{name}"
        seen.add(key)
        if only and src.resolve() != only:
            continue
        sha = hashlib.sha256(src.read_bytes()).hexdigest()
        old = results.get(key)
        if old and old["sha256"] == sha and not force:
            print(f"{key}  cached")
            continue
        results.pop(key, None)  # a changed entry keeps no record unless it passes again
        part = "ab".index(m[1])
        want = answers[part] if part < len(answers) else ""
        if not want or not stdin_path.exists():
            print(f"{key}  pending (no {'input' if want else 'answer for part ' + m[1]} yet)")
            continue
        try:
            out, rec = run_entry(src, m[4], stdin_path, year_dir.parent / "build" / year_dir.name / day / m[1] / m[2])
            got = out.strip()
            if got != want:
                raise EntryError(f"wrong answer (got {got[:60]!r}, want {want!r})")
        except EntryError as e:
            print(f"{key}  FAIL: {e}")
            ok = False
            continue
        results[key] = {"sha256": sha, "version": version(m[4]), **rec}
        print(f"{key}  ok  {summary(rec)}")
    if not only:
        for key in [k for k in results if k.startswith(day + "/") and k not in seen]:
            del results[key]
    return ok


BRAINLOLLER = {(255, 0, 0): ">", (128, 0, 0): "<", (0, 255, 0): "+", (0, 128, 0): "-",
               (0, 0, 255): ".", (0, 0, 128): ",", (255, 255, 0): "[", (128, 128, 0): "]"}


def brainloller(w, h, px):
    """Brainloller: Brainfuck drawn as pixels. The path from the top-left pixel (heading east) is fixed,
    since only cyan (turn clockwise) and dark cyan (counterclockwise) steer it, so it reads as one
    Brainfuck program, which run_bf then runs. Other colours are no-ops; leaving the image ends it."""
    x = y = dy = 0
    dx, out, seen = 1, [], set()
    while 0 <= x < w and 0 <= y < h:
        if (x, y, dx, dy) in seen:
            raise EntryError("the path loops forever")
        seen.add((x, y, dx, dy))
        c = px[y * w + x]
        if c == (0, 255, 255):
            dx, dy = -dy, dx
        elif c == (0, 128, 128):
            dx, dy = dy, -dx
        else:
            out.append(BRAINLOLLER.get(c, ""))
        x, y = x + dx, y + dy
    return "".join(out)


CHROMA = {(0, 0, 136): "load", (0, 136, 0): "store", (173, 216, 230): ">", (84, 84, 235): "<", (173, 0, 0): "pop",
          (255, 145, 0): "dup", (255, 208, 0): "swap", (128, 0, 128): "inc", (255, 192, 203): "dec", (255, 0, 0): "add",
          (0, 0, 170): "sub", (255, 0, 255): "mul", (160, 160, 160): "div", (92, 92, 92): "mod", (0, 0, 255): "left",
          (0, 0, 80): "right", (0, 255, 0): "up", (0, 80, 0): "down", (196, 196, 196): "mirror", (64, 224, 208): "random",
          (255, 255, 255): "skip", (28, 27, 27): "condskip", (0, 255, 255): "printnum", (0, 128, 128): "printchr",
          (75, 0, 130): "input", (139, 0, 0): "end", (0, 170, 0): "rev"}


def run_chroma(w, h, px, stdin):
    """ChromaCode: a stack, a memory tape and one pixel per instruction, from the top-left heading right.
    Follows the reference interpreter (github.com/QuantumV2/ChromaCode): sub, div and mod compute
    top OP second, condskip skips the next pixel when the top is nonzero and keeps it, other colours
    are no-ops, and the pointer leaving the image is an error (only End stops a program). Where the
    reference crashes we pick: input at EOF pushes -1, mirror reverses the direction, popping an
    empty stack is an error."""
    grid = [CHROMA.get(c) for c in px]
    lines = stdin.decode(errors="replace").splitlines()[::-1]
    st, mem, ptr, out = [], {}, 0, []
    x = y = dy = 0
    dx, ticks, deadline = 1, 0, time.monotonic() + TIMEOUT

    def pop():
        if not st:
            raise EntryError(f"popped an empty stack at pixel ({x}, {y})")
        return st.pop()
    while True:
        if not (0 <= x < w and 0 <= y < h):
            raise EntryError("the pointer left the image (a ChromaCode program stops only at End)")
        op, step = grid[y * w + x], 1
        if op is None:
            pass
        elif op == ">":
            ptr += 1
        elif op == "<":
            ptr = max(0, ptr - 1)
        elif op == "load":
            st.append(mem.get(ptr, 0))
        elif op == "store":
            mem[ptr] = pop()
        elif op == "dup":
            v = pop()
            st += [v, v]
        elif op == "swap":
            a, b = pop(), pop()
            st += [a, b]
        elif op == "inc":
            st.append(pop() + 1)
        elif op == "dec":
            st.append(pop() - 1)
        elif op in ("add", "sub", "mul", "div", "mod"):
            a, b = pop(), pop()  # a is the top
            if op in ("div", "mod") and b == 0:
                raise EntryError(f"{op} by zero at pixel ({x}, {y})")
            st.append(a + b if op == "add" else a - b if op == "sub" else a * b if op == "mul" else a // b if op == "div" else a % b)
        elif op == "pop":
            pop()
        elif op == "rev":
            st.reverse()
        elif op == "condskip":
            step = 2 if st and st[-1] else 1
        elif op == "skip":
            step = 2
        elif op == "printnum":
            out.append(str(pop()))
        elif op == "printchr":
            out.append(chr(pop()))
        elif op == "input":
            if not lines:
                st.append(-1)
            else:
                line = lines.pop()
                try:
                    st.append(int(line))
                except ValueError:
                    st += [ord(c) for c in reversed(line)]
        elif op == "end":
            return "".join(out).encode()
        elif op == "mirror":
            dx, dy = -dx, -dy
        elif op == "random":
            dx, dy = random.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        else:
            dx, dy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}[op]
        x, y = x + dx * step, y + dy * step
        ticks += 1
        if not ticks & 0xFFFFF and time.monotonic() > deadline:
            raise EntryError(f"timed out after {TIMEOUT} s")


# Aheui (아희): a Hangul syllable's first consonant is the command, its vowel moves the cursor, its last consonant
# is the argument. Strokes pushed by ㅂ for each final (index 21 ㅇ and 27 ㅎ read input instead).
AHEUI_STROKES = (0, 2, 4, 4, 2, 5, 5, 3, 5, 7, 9, 9, 7, 9, 9, 8, 4, 4, 6, 2, 4, -1, 3, 4, 3, 4, 4, -1)
AHEUI_MOVE = {0: (0, 1), 2: (0, 2), 4: (0, -1), 6: (0, -2), 8: (-1, 0), 12: (-2, 0), 13: (1, 0), 17: (2, 0)}


def run_aheui(code, stdin):
    """Aheui, after the spec at aheui.readthedocs.io. The cursor starts top-left heading down. The vowel
    sets the momentum, then a command short of values (or ㅊ popping 0) reverses it. ㅌ ㄴ ㄹ compute
    second OP top (ㄴ and ㄹ floor, by zero is an error), ㅈ pushes 1 when second >= top. Storage ㅇ is a
    queue; ㅎ (the extension protocol) isn't supported. Picked where the spec is silent: the code space
    is a rectangle as wide as the longest line and the cursor wraps around it, number input skips
    whitespace, input at EOF pushes -1, and numbers print with nothing after them."""
    from collections import deque
    lines = code.replace("\r", "").split("\n")
    h, w = len(lines), max(map(len, lines))
    grid = [[None] * w for _ in range(h)]
    for y, line in enumerate(lines):
        for x, ch in enumerate(line):
            o = ord(ch) - 0xAC00
            if 0 <= o < 11172:
                grid[y][x] = (o // 588, o // 28 % 21, o % 28)
    stores = [[] for _ in range(28)]
    stores[21] = deque()
    text, pos, out = stdin.decode(errors="replace"), 0, []
    x = y = dx = cur = 0
    dy, ticks, deadline = 1, 0, time.monotonic() + TIMEOUT
    while True:
        cell = grid[y][x]
        if cell:
            cmd, vowel, final = cell
            if vowel in AHEUI_MOVE:
                dy, dx = AHEUI_MOVE[vowel]
            elif vowel == 18:
                dy = -dy
            elif vowel == 20:
                dx = -dx
            elif vowel == 19:
                dy, dx = -dy, -dx
            st, back = stores[cur], False
            q = cur == 21
            if cur == 27 and cmd in (2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 17):
                raise EntryError("storage ㅎ (the extension protocol) isn't supported")
            if cmd == 18:  # ㅎ
                return "".join(out).encode()
            elif cmd in (2, 3, 4, 5, 12, 16):  # ㄴ ㄷ ㄸ ㄹ ㅈ ㅌ
                if len(st) < 2:
                    back = True
                else:
                    a = st.popleft() if q else st.pop()
                    b = st.popleft() if q else st.pop()
                    if cmd in (2, 5) and a == 0:
                        raise EntryError("Aheui division by zero")
                    st.append(b // a if cmd == 2 else b + a if cmd == 3 else b * a if cmd == 4 else b % a if cmd == 5
                              else int(b >= a) if cmd == 12 else b - a)
            elif cmd == 6:  # ㅁ
                if not st:
                    back = True
                else:
                    v = st.popleft() if q else st.pop()
                    if final == 21:
                        out.append(str(v))
                    elif final == 27:
                        out.append(chr(v))
            elif cmd == 7:  # ㅂ
                if final == 21:
                    m = NUMBER.match(text, pos)
                    v, pos = (int(m[1]), m.end()) if m else (-1, len(text))
                elif final == 27:
                    v, pos = (ord(text[pos]), pos + 1) if pos < len(text) else (-1, pos)
                else:
                    v = AHEUI_STROKES[final]
                st.append(v)
            elif cmd == 8:  # ㅃ
                if not st:
                    back = True
                elif q:
                    st.appendleft(st[0])
                else:
                    st.append(st[-1])
            elif cmd == 17:  # ㅍ
                if len(st) < 2:
                    back = True
                elif q:
                    st[0], st[1] = st[1], st[0]
                else:
                    st[-1], st[-2] = st[-2], st[-1]
            elif cmd == 9:  # ㅅ
                cur = final
            elif cmd == 10:  # ㅆ
                if not st:
                    back = True
                else:
                    if final == 27:
                        raise EntryError("storage ㅎ (the extension protocol) isn't supported")
                    stores[final].append(st.popleft() if q else st.pop())
            elif cmd == 14:  # ㅊ
                if not st:
                    back = True
                else:
                    back = (st.popleft() if q else st.pop()) == 0
            if back:
                dy, dx = -dy, -dx
        y, x = (y + dy) % h, (x + dx) % w
        ticks += 1
        if not ticks & 0xFFFFF and time.monotonic() > deadline:
            raise EntryError(f"timed out after {TIMEOUT} s")


# ---------------------------------------------------------------- RESULTS.md

def parse_key(key):
    part, author, _, ext = entry_parts(key)
    return key.split("/")[0], part, author, ext


def entry_cell(year, key):
    return f"[{key.split('/', 1)[1]}]({REPO_URL}/blob/main/{year}/{key})"


def author_link(author):
    """(display name, GitHub URL). `me` and `ai` are both the owner; ai entries get a mark beside the name."""
    if author in ("me", "ai"):
        return OWNER_NAME, f"https://github.com/{OWNER}"
    return author, f"https://github.com/{author}"


def author_cell(author):
    name, url = author_link(author)
    return f"[{name}]({url})" + (" (ai)" if author == "ai" else "")


def ranked(metric, board):
    """Rows best first as (key, rec, rank, rank within the language). Ties share a rank."""
    board = sorted(board, key=lambda kr: (kr[1][metric], kr[0]))
    rows = []
    for key, rec in board:
        ext, v = parse_key(key)[3], rec[metric]
        rank = 1 + sum(r[metric] < v for _, r in board)
        in_lang = 1 + sum(r[metric] < v for k, r in board if parse_key(k)[3] == ext)
        rows.append((key, rec, rank, in_lang))
    return rows


def cell(col, rec):
    v = rec.get(col, "")
    if col == "wall":
        return f"{v:.2f} s"
    v = str(v).replace("|", "\\|")
    return f"`{v}`" if col == "flags" and v else v


def render_board(year, metric, title, extras, board):
    cols = [c for c in extras if any(c in rec for _, rec in board)]
    lines = [f"**{title}**", "",
             "| # | in lang | entry | author | lang | " + " | ".join([title.split(" (")[0].lower()] + cols) + " |",
             "|--:|--:|---|---|---|--:|" + "".join("--:|" if c == "wall" else "---|" for c in cols)]
    for key, rec, rank, in_lang in ranked(metric, board):
        _, _, author, ext = parse_key(key)
        row = [str(rank), str(in_lang), entry_cell(year, key), author_cell(author), LANGS[ext]["name"], f"{rec[metric]:,}"]
        lines.append("| " + " | ".join(row + [cell(c, rec) for c in cols]) + " |")
    return lines + [""]


def group(results):
    """{(day, part): [(key, rec), ...]}"""
    groups = {}
    for key, rec in results.items():
        day, part, _, _ = parse_key(key)
        groups.setdefault((day, part), []).append((key, rec))
    return groups


def render(year_dir, results):
    lines = [f"# Advent of Code {year_dir.name}", "",
             "Generated by `score.py` from `results.json`, so don't edit it by hand. Lower wins on every",
             "board. `#` ranks across all languages, `in lang` within the entry's language. Wall time",
             "is shown but never ranked. Every number comes from the maintainer's machine (macOS on",
             "Apple silicon) through `/usr/bin/time -l`, on the maintainer's puzzle input.", ""]
    groups = group(results)
    if not groups:
        lines += ["No solved entries yet.", ""]
    shown_day = None
    for day, part in sorted(groups):
        if day != shown_day:
            lines += [f"## Day {day}", ""]
            shown_day = day
        lines += [f"### Part {part}", ""]
        for metric, title, extras in METRICS:
            board = [kr for kr in groups[day, part] if metric in kr[1] and metric in boards_of(kr[0])]
            if board:
                lines += render_board(year_dir.name, metric, title, extras, board)
        if board := allround(groups[day, part]):
            lines += render_board(year_dir.name, "all", "All-rounder (geometric mean of instructions, memory and bytes over the best)", [], board)
        free = sorted(k for k, _ in groups[day, part] if LANGS[parse_key(k)[3]].get("free"))
        if free:
            lines += render_free(year_dir, free)
    return "\n".join(lines).rstrip() + "\n"


def render_free(year_dir, keys):
    """Esoteric entries have no board: one Solved line, then every Piet image, scaled up crisply."""
    items, images = [], []
    for key in keys:
        _, _, author, ext = parse_key(key)
        items.append(f"{entry_cell(year_dir.name, key)} ({LANGS[ext]['name']}, {author_cell(author)})")
        if ext.endswith("png") and (year_dir / key).exists():
            w = struct.unpack(">I", (year_dir / key).read_bytes()[16:20])[0]
            images.append(f'<img src="{key}" alt="{key.split("/", 1)[1]}" width="{w * max(1, 320 // w)}"'
                          ' style="image-rendering: pixelated">')
    return ["**Solved, esoteric:** " + " · ".join(items), ""] + ([" ".join(images), ""] if images else [])


def source_text(path):
    return path.read_bytes().decode("utf-8", "replace")


def site_data(root):
    """boards.json for the website (index.html): every year's boards, already ranked."""
    years = {}
    for d in sorted(d for d in root.iterdir() if re.fullmatch(r"\d{4}", d.name) and (d / "results.json").exists()):
        year = years[d.name] = {}
        for (day, part), rows in sorted(group(json.loads((d / "results.json").read_text())).items()):
            def entry(key):
                _, _, author, ext = parse_key(key)
                name, url = author_link(author)
                return {"entry": key.split("/", 1)[1], "name": label_of(key), "path": f"{d.name}/{key}", "lang": ext,
                        "author": name, "author_url": url, "ai": author == "ai"}
            boards = {}
            for metric, _, extras in METRICS:
                board = [kr for kr in rows if metric in kr[1] and metric in boards_of(kr[0])]
                if board:
                    boards[metric] = [{**entry(key), "rank": rank, "in_lang": in_lang, "value": rec[metric],
                                       **{c: rec[c] for c in extras if c in rec},
                                       **({"code": source_text(d / key)} if metric == "bytes" and rec[metric] < CODE_SHOWN else {})}
                                      for key, rec, rank, in_lang in ranked(metric, board)]
            if board := allround(rows):
                boards["all"] = [{**entry(key), "rank": rank, "in_lang": in_lang, "value": rec["all"], **{m: rec[m] for m in ALLROUND}}
                                 for key, rec, rank, in_lang in ranked("all", board)]
            free = sorted(k for k, _ in rows if LANGS[parse_key(k)[3]].get("free"))
            if free:
                boards["free"] = [entry(k) for k in free]
            year.setdefault(day, {})[part] = boards
    return {"repo": REPO_URL,
            "metrics": [{"key": m, "title": t.split(" (")[0]} for m, t, _ in METRICS],
            "langs": {ext: {"name": lang["name"], "free": bool(lang.get("free")), "boards": lang_boards(ext)}
                      for ext, lang in LANGS.items()},
            "years": years}


# ---------------------------------------------------------------- main

def main(argv):
    force = "--force" in argv
    args = [a for a in argv if a != "--force"]
    only = None
    if len(args) == 1 and Path(args[0]).is_file():
        only = Path(args[0]).resolve()
        if len(only.parts) < 5 or not ENTRY.match("/".join(only.parts[-3:])):
            sys.exit(f"{args[0]}: not an entry, want <year>/<DD>/<a|b>/<author>/<name>.<ext>")
        year_dir, days, force = only.parents[3], [only.parents[2].name], True
    else:
        year_dir = ROOT / (args[0] if args else str(datetime.date.today().year))
        days = [f"{int(args[1]):02d}"] if len(args) > 1 else None
    if not year_dir.is_dir():
        sys.exit(f"no {year_dir.name}/ folder")
    all_days = sorted(d.name for d in year_dir.iterdir() if d.is_dir() and re.fullmatch(r"\d\d", d.name))
    for day in days or []:
        if day not in all_days:
            sys.exit(f"no {year_dir.name}/{day}/ folder")
    results_path = year_dir / "results.json"
    results = json.loads(results_path.read_text()) if results_path.exists() else {}
    if days is None:  # a full run also forgets day folders that are gone
        days = all_days
        results = {k: v for k, v in results.items() if k.split("/")[0] in all_days}
    ok = all([score_day(year_dir, day, results, force, only) for day in days])
    results_path.write_text(json.dumps(results, indent=1, sort_keys=True) + "\n")
    (year_dir / "RESULTS.md").write_text(render(year_dir, results))
    (year_dir.parent / "boards.json").write_text(json.dumps(site_data(year_dir.parent), indent=1) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
