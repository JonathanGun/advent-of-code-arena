#!/usr/bin/env python3
"""advent-of-code-arena runner.

    python3 score.py [year] [day] [--force]   score a year (default: this year), or one day
    python3 score.py <entry path>             re-measure one entry, e.g. 2026/01/a/JonathanGun/baseline.py
    python3 score.py [year] --render          rewrite RESULTS.md, site/boards.json and README's galleries from results.json, no runs

Python stdlib only. Needs Docker (OrbStack or Docker Desktop): every measured entry builds and runs
in one pinned arm64 Linux image (DOCKERFILE below), built on first use. Instructions are Valgrind
Cachegrind's count on a simulated CPU, the same on every run and every machine; memory is the peak
resident set of a native run in the same container. Bytes-only and esoteric entries run on this
machine, unmeasured. An entry counts only if it also passes every case in its day's tests/ folder.
"""
import atexit
import datetime
import hashlib
import html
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
TIMEOUT = 60  # seconds per native run
CG_TIMEOUT = 20 * TIMEOUT  # Cachegrind runs 20-60x slower than native
BUILD_TIMEOUT = 300  # compile time is never measured, only bounded
# Cachegrind's count repeats exactly for most entries. Threads (Go's runtime) and unseeded hashing
# (Rust's HashMap) still move it a little, and peak memory moves by a page or two, so each is the
# minimum of RUNS runs.
RUNS = 3


def origin_url():
    """The GitHub page of this checkout's `origin`, where entry names link to their source. Empty off GitHub."""
    try:
        url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"], capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""
    m = re.search(r"github\.com[:/](.+?)(?:\.git)?/?$", url)
    return f"https://github.com/{m[1]}" if m else ""


REPO_URL = origin_url()
SITE_URL = (lambda o, r: f"https://{o.lower()}.github.io/{r}/")(*REPO_URL.split("/")[-2:]) if REPO_URL else ""
ENTRY = re.compile(r"^([ab])/([A-Za-z0-9-]+)/([^/.]+)\.([^/]+)$")  # inside a day folder: <part>/<author>/<name>.<ext>, ext may be chroma.png
BUILD_LINE = re.compile(r"^\s*//\s*build:(.*)$")  # first line of a compiled entry
PLATFORM = "linux/arm64"  # passed every time: a DOCKER_DEFAULT_PLATFORM in the shell must not pick amd64
# The scoring machine. Its tag is a hash of this text, and every record keeps the tag it was measured
# with, so editing anything here re-measures every entry instead of mixing two machines on one board.
DOCKERFILE = r"""FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS base
# apt reads the Debian snapshot this base image was built from, so a rebuild installs the same versions.
RUN sed -i -e '/^URIs: http:\/\/deb\.debian\.org/d' -e 's|^# http://snapshot|URIs: http://snapshot|' /etc/apt/sources.list.d/debian.sources \
 && echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/snapshot

FROM base AS valgrind
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev make bzip2
ADD --checksum=sha256:9f7a18d128f05d3a80fea53e6953f34aad7200a425ceaee46099a8a798a7dd9c https://sourceware.org/pub/valgrind/valgrind-3.28.0.tar.bz2 /tmp/
# Go on arm64 stores into a new stack frame before it moves SP (runtime.getproccount's frame is 8 KB),
# and Valgrind grows the main stack only for faults at or above SP. Grow it for faults up to 64 KB below.
RUN cd /tmp && tar xjf valgrind-3.28.0.tar.bz2 && cd valgrind-3.28.0 \
 && sed -i '/^static Bool extend_stack_if_appropriate/,/^}/{s/&& fault >= fault_mask(esp - VG_STACK_REDZONE_SZB)) {/\&\& fault + 65536 >= fault_mask(esp - VG_STACK_REDZONE_SZB)) {/;s/Addr base = VG_PGROUNDDN(esp - VG_STACK_REDZONE_SZB);/Addr base = VG_PGROUNDDN(fault < esp - VG_STACK_REDZONE_SZB ? fault : esp - VG_STACK_REDZONE_SZB);/;}' coregrind/m_signals.c \
 && grep -q 'fault + 65536' coregrind/m_signals.c && ./configure --prefix=/opt/valgrind && make -j8 && make install

FROM base
RUN apt-get update && apt-get install -y --no-install-recommends gcc g++ libc6-dev binutils rustc golang-go python3 sqlite3 perl \
 && rm -rf /var/lib/apt/lists/*
COPY --from=valgrind /opt/valgrind /opt/valgrind
COPY <<'EOF' /usr/local/src/peak.c
// Runs argv[1..] and prints "@@arena <peak RSS in KiB> <wall ns>" on stderr after it exits. The peak is
// the child's VmHWM read at its exit through ptrace, so it covers only the program's own address
// space after exec: Linux carries ru_maxrss across exec, so wait4 would report this launcher's.
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ptrace.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static long hwm(pid_t pid) {
    char path[64], line[256];
    long kb = -1;
    snprintf(path, sizeof path, "/proc/%d/status", pid);
    FILE *f = fopen(path, "r");
    while (f && fgets(line, sizeof line, f))
        if (!strncmp(line, "VmHWM:", 6)) kb = atol(line + 6);
    if (f) fclose(f);
    return kb;
}

int main(int argc, char **argv) {
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    pid_t pid = fork();
    if (!pid) {
        ptrace(PTRACE_TRACEME, 0, 0, 0);
        execvp(argv[1], argv + 1);
        _exit(127);
    }
    int st;
    long kb = -1;
    waitpid(pid, &st, 0);  // stopped at the exec
    ptrace(PTRACE_SETOPTIONS, pid, 0, PTRACE_O_TRACEEXIT | PTRACE_O_EXITKILL);
    for (; WIFSTOPPED(st); waitpid(pid, &st, 0)) {
        if (st >> 8 == (SIGTRAP | PTRACE_EVENT_EXIT << 8)) kb = hwm(pid);
        ptrace(PTRACE_CONT, pid, 0, WSTOPSIG(st) == SIGTRAP ? 0 : WSTOPSIG(st));
    }
    clock_gettime(CLOCK_MONOTONIC, &t1);
    fprintf(stderr, "\n@@arena %ld %lld\n", kb, (t1.tv_sec - t0.tv_sec) * 1000000000LL + t1.tv_nsec - t0.tv_nsec);
    return WIFEXITED(st) ? WEXITSTATUS(st) : 128 + WTERMSIG(st);
}
EOF
RUN gcc -O2 -o /usr/local/bin/peak /usr/local/src/peak.c && ln -s /opt/valgrind/bin/valgrind /usr/local/bin/valgrind
"""
IMAGE = "aoc-arena:" + hashlib.sha256(DOCKERFILE.encode()).hexdigest()[:12]
# The whole environment of a measured run, so counts don't depend on the shell that started score.py.
BOX_ENV = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp", "LANG": "C.UTF-8"}
BUILD_ENV = {"GOCACHE": "/tmp/go-cache", "GOTOOLCHAIN": "local"}  # go build needs a cache and must not download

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
    # Measured languages build and run in the container. A random hash seed alone moves a Python
    # run's instruction count by ~10%, and Perl's by ~0.4%.
    "py": {"name": "Python", "run": ["python3", "{src}"], "version": ["python3", "--version"],
           "env": {"PYTHONHASHSEED": "0"}},
    "cpp": {"name": "C++", "build": ["g++", "{flags}", "{src}", "-o", "{bin}"], "flags": "-std=c++23 -O2",
            "run": ["{bin}"], "version": ["g++", "--version"]},
    "c": {"name": "C", "build": ["gcc", "{flags}", "{src}", "-o", "{bin}"], "flags": "-O2",
          "run": ["{bin}"], "version": ["gcc", "--version"]},
    # arm64 Linux assembly through GNU as: by default a static binary with no libc, entered at _start.
    "s": {"name": "Assembly", "build": ["gcc", "{flags}", "{src}", "-o", "{bin}"], "flags": "-static -nostdlib",
          "run": ["{bin}"], "version": ["as", "--version"], "vfmt": lambda s: "GNU as " + s.split()[-1]},
    "rs": {"name": "Rust", "build": ["rustc", "--crate-name", "entry", "{flags}", "{src}", "-o", "{bin}"],
           "flags": "--edition 2024 -C opt-level=3", "run": ["{bin}"], "version": ["rustc", "--version"]},
    "go": {"name": "Go", "build": ["go", "build", "{flags}", "-o", "{bin}", "{src}"],
           "flags": '-trimpath "-ldflags=-s -w"', "run": ["{bin}"], "version": ["go", "version"]},
    "sql": {"name": "SQL", "run": ["sqlite3", "-init", "/dev/null", ":memory:", ".read '{src}'"],
            "version": ["sqlite3", "--version"], "vfmt": lambda s: "sqlite3 " + s.split()[0]},
    # Bash scripts run on this Mac and may call its command-line tools (sort, uniq, dc, ...). Bytes
    # only: a pipeline's work is spread over other processes.
    "sh": {"name": "Bash", "boards": ["bytes"], "run": ["/bin/bash", "{src}"], "version": ["/bin/bash", "--version"],
           "vfmt": lambda s: "bash " + s.split()[3].split("(")[0]},
    "pl": {"name": "Perl", "run": ["perl", "{src}"], "version": ["perl", "-e", "print $^V"],
           "vfmt": lambda s: "perl " + s.lstrip("v"), "env": {"PERL_HASH_SEED": "0", "PERL_PERTURB_KEYS": "0"}},
    # Golfing languages, Bytes only, run on this Mac. Files are UTF-8, and Source bytes counts one byte per character:
    # the size in the language's own code page, as golf sites score them.
    # Installed with `uv tool install vyxal`, `uv tool install git+https://github.com/DennisMitchell/jellylanguage.git`
    # and 05AB1E built from source into ~/.local/share/05AB1E (see the README).
    "vy": {"name": "Vyxal", "boards": ["bytes"], "codepage": VYXAL_CP, "run": ["vyxal", "{src}", "□aṠ"],  # □a: stdin lines as one list; Ṡ: keep them strings, never eval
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
CODE_SHOWN = 1000  # the website shows the source of Bytes entries shorter than this  # also the name words that pick boards: a/JonathanGun/golf_bytes.py


def entry_parts(key):
    """`01/a/octocat/golf_bytes.py` (or without the day) -> ("a", "octocat", "golf_bytes", "py")"""
    return ENTRY.match("/".join(key.split("/")[-3:])).groups()


def tag_words(key):
    """`a/octocat/tiny_instructions_binary.cpp` -> ["tiny", "instructions", "binary"]"""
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


def measured(ext):
    """Whether the language is measured, and so builds and runs in the container."""
    return "instructions" in lang_boards(ext)


_box = None


def box():
    """This run's container: the pinned image, started on first use with build/ mounted at /w and no
    network, removed when score.py exits. The input never enters it except as an entry's stdin."""
    global _box
    if _box:
        return _box
    if not shutil.which("docker"):
        sys.exit("score.py needs Docker (OrbStack or Docker Desktop) to build and measure entries")
    if subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True).returncode:
        print(f"building {IMAGE}, the scoring image (once, about 5 minutes)")
        subprocess.run(["docker", "build", "--platform", PLATFORM, "-t", IMAGE, "-"], input=DOCKERFILE.encode(), check=True)
    (ROOT / "build").mkdir(exist_ok=True)
    _box = subprocess.run(["docker", "run", "-d", "--rm", "--platform", PLATFORM, "--network", "none",
                           "-v", f"{ROOT / 'build'}:/w", IMAGE, "sleep", "infinity"],
                          capture_output=True, text=True, check=True).stdout.strip()
    atexit.register(subprocess.run, ["docker", "rm", "-f", _box], capture_output=True)
    return _box


def in_box(cmd, work, stdin_path=None, env=None, timeout=TIMEOUT):
    """Run cmd in the container, in work's place under /w, with only BOX_ENV and env set."""
    cwd = "/w/" + work.relative_to(ROOT / "build").as_posix()
    envs = [f"{k}={v}" for k, v in {**BOX_ENV, **(env or {})}.items()]
    if stdin_path:  # stdin as a regular file, as on the Mac (SQLite's readfile needs to seek), but with no path
        cmd = ["sh", "-c", 'f=$(mktemp) && cat >"$f" && exec <"$f" && rm "$f" && exec "$@"', "sh", *cmd]
    with open(stdin_path or os.devnull, "rb") as fin:
        try:
            p = subprocess.run(["docker", "exec", "-i", "-w", cwd, box(), "env", "-i", *envs,
                                "timeout", "-s", "KILL", str(timeout), *cmd],
                               stdin=fin, capture_output=True, timeout=timeout + 60)
        except subprocess.TimeoutExpired:
            p = None
    if not p or p.returncode == 137:  # SIGKILL: the timeout, or out of memory
        raise EntryError(f"timed out after {timeout} s")
    return p


_versions = {}


def version(ext):
    if isinstance(LANGS[ext]["version"], str):
        return LANGS[ext]["version"]
    if ext not in _versions:
        cmd = LANGS[ext]["version"]
        p = in_box(cmd, ROOT / "build") if measured(ext) else subprocess.run(cmd, capture_output=True)
        line = (p.stdout or p.stderr).decode(errors="replace").splitlines()[0].strip()
        _versions[ext] = LANGS[ext].get("vfmt", str)(line)
    return _versions[ext]


def build(src, ext, work):
    """Compile the copy at work/src.name in the container. Returns (binary path, flags used)."""
    lang = LANGS[ext]
    m = BUILD_LINE.match(src.read_text().split("\n", 1)[0])
    flags = m[1].strip() if m else lang["flags"]
    binary = work / (src.name + ".bin")
    binary.unlink(missing_ok=True)
    try:
        p = in_box(expand(lang["build"], flags=flags, src=src.name, bin=binary.name), work, env=BUILD_ENV,
                   timeout=BUILD_TIMEOUT)
    except EntryError:
        raise EntryError(f"build timed out after {BUILD_TIMEOUT} s")
    if p.returncode or not binary.exists():
        lines = [s for s in (p.stderr + p.stdout).decode(errors="replace").splitlines() if s.strip()]
        raise EntryError("build failed" + (f": {lines[0][:120]}" if lines else ""))
    in_box(["strip", binary.name], work)
    return binary, flags


def failed(code, err):
    tail = err.decode(errors="replace").strip().splitlines()[-1:]
    return EntryError(f"exit code {code}" + (f": {tail[0]}" if tail else ""))


def run_native(cmd, stdin_path, work, env):
    """One native run under the container's `peak` launcher: stdout, peak memory in bytes, wall time."""
    p = in_box(["peak", *cmd], work, stdin_path, env)
    err, _, report = p.stderr.rpartition(b"\n@@arena ")  # peak writes after the entry has exited
    if p.returncode:
        raise failed(p.returncode, err)
    kb, ns = map(int, report.split())
    return p.stdout.decode(errors="replace"), {"memory": kb * 1024, "wall": ns / 1e9}


def run_cachegrind(cmd, stdin_path, work, env):
    """One run on Cachegrind's simulated CPU: stdout and the instructions executed, from the first
    instruction after exec (loader and runtime startup included) to exit, kernel work excluded."""
    # Valgrind's report goes to stderr on fd 3; the entry's own stderr is dropped.
    p = in_box(["sh", "-c", 'exec valgrind --tool=cachegrind --cache-sim=no --cachegrind-out-file=/dev/null'
                ' --log-fd=3 "$@" 3>&2 2>/dev/null', "sh", *cmd], work, stdin_path, env, CG_TIMEOUT)
    m = re.search(rb"I refs:\s+([\d,]+)", p.stderr)
    if p.returncode or not m:  # a crashed run still prints a count: never trust one
        raise failed(p.returncode, p.stderr)
    return p.stdout.decode(errors="replace"), {"instructions": int(m[1].replace(b",", b""))}


def run_host(cmd, stdin_path, cwd, env=None):
    """Run an unmeasured entry on this machine. Returns its stdout."""
    with open(stdin_path, "rb") as fin:
        p = subprocess.Popen(cmd, stdin=fin, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd,
                             env={**os.environ, **(env or {})}, start_new_session=True)
        try:
            out, err = p.communicate(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.communicate()
            raise EntryError(f"timed out after {TIMEOUT} s")
    if p.returncode:
        raise failed(p.returncode, err)
    return out.decode(errors="replace")


def run_tests_in_box(cmd, tests, work, env):
    """Run cmd on every test input in one `docker exec`, unmeasured, each with its own TIMEOUT. Returns a
    function from a test's input path to its stdout, raising as a single run would, for check_tests."""
    if not tests:
        return None
    # A new folder name every time: the container can still see a folder deleted and made again under the same name.
    t = Path(tempfile.mkdtemp(prefix="tests-", dir=work))
    try:
        for _, inp, _ in tests:
            shutil.copyfile(inp, t / inp.name)
        in_box(["sh", "-c", f'for f in {t.name}/*.in; do timeout -s KILL {TIMEOUT} "$@" <"$f" >"${{f%.in}}.out"'
                ' 2>"${f%.in}.err"; echo $? >"${f%.in}.rc"; done', "sh", *cmd],
               work, env=env, timeout=(TIMEOUT + 1) * len(tests))
        runs = {}
        for _, inp, _ in tests:
            base = t / inp.name
            rc = base.with_suffix(".rc")  # written last, after .out and .err
            runs[inp] = (int(rc.read_text()), base.with_suffix(".out").read_bytes(),
                         base.with_suffix(".err").read_bytes()) if rc.exists() else None
    finally:
        shutil.rmtree(t, ignore_errors=True)

    def result(inp):
        if not runs[inp]:
            raise EntryError("the test didn't run")
        code, out, err = runs[inp]
        if code == 137:  # SIGKILL: the timeout, or out of memory
            raise EntryError(f"timed out after {TIMEOUT} s")
        if code:
            raise failed(code, err)
        return out.decode(errors="replace")
    return result


def source_bytes(src, ext):
    cp = LANGS[ext].get("codepage")
    if not cp:
        return src.stat().st_size
    text = src.read_text(encoding="utf-8")
    if bad := "".join(sorted(set(text) - set(cp))):
        raise EntryError(f"{bad!r} not in the {LANGS[ext]['name']} code page")
    return len(text)


def expect(out, want):
    got = out.strip()
    if got != want:
        raise EntryError(f"wrong answer (got {got[:60]!r}, want {want!r})")


def check_tests(tests, run):
    """Fail on the first test whose output isn't its answer. run(input path) returns the entry's stdout."""
    for name, inp, want in tests:
        try:
            expect(run(inp), want)
        except EntryError as e:
            raise EntryError(f"test {name}: {e}") from None


def run_entry(src, ext, stdin_path, work, tests=()):
    """Copy the entry into work/ and run it from there, so `input` isn't reachable by a relative path. It must
    pass every test first, each run once and unmeasured: [(name, input path, answer)] from load_tests."""
    lang = LANGS[ext]
    if "interp" in lang:  # esoteric: our own interpreter, nothing measured
        run = lambda path: lang["interp"](src, path.read_bytes()).decode(errors="replace")
        check_tests(tests, run)
        return run(stdin_path), {}
    work.mkdir(parents=True, exist_ok=True)
    copy = work / src.name
    shutil.copyfile(src, copy)
    if not measured(ext):  # Bytes-only or esoteric: once, on this machine
        run = lambda path: run_host(expand(lang["run"], src=copy.name), path, work, lang.get("env"))
        check_tests(tests, run)
        return run(stdin_path), ({} if lang.get("free") else {"bytes": source_bytes(src, ext)})
    binary, flags = build(copy, ext, work) if "build" in lang else (None, None)
    cmd = expand(lang["run"], src=copy.name, bin=binary and "./" + binary.name)
    check_tests(tests, run_tests_in_box(cmd, tests, work, lang.get("env")))
    runs = [f(cmd, stdin_path, work, lang.get("env")) for f in (run_native, run_cachegrind) for _ in range(RUNS)]
    if len({out for out, _ in runs}) > 1:
        raise EntryError("output differs between runs")
    out = runs[0][0]
    rec = {k: min(r[k] for _, r in runs if k in r) for k in ("instructions", "memory", "wall")}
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


def load_tests(day_dir):
    """The day's tests/: NAME.in is the stdin, NAME.ans holds part a's answer on line 1 and part b's on line 2,
    `-` for none. Returns the cases of each part, ([(name, input path, answer)], [...])."""
    parts = ([], [])
    for inp in sorted((day_dir / "tests").glob("*.in")):
        ans = inp.with_suffix(".ans")
        if not ans.exists():
            print(f"{day_dir.name}/tests/{inp.name}  warning: no {ans.name}, so it tests nothing")
            continue
        for cases, want in zip(parts, ans.read_text().splitlines()):
            if want.strip() not in ("", "-"):
                cases.append((inp.stem, inp, want.strip()))
    return parts


def tests_digest(tests):
    """A hash of one part's tests, kept in its records so that changing the tests re-checks the entries."""
    data = [[name, hashlib.sha256(inp.read_bytes()).hexdigest(), want] for name, inp, want in tests]
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()[:16] if data else None


def score_day(year_dir, day, results, force=False, only=None):
    """Score one day folder in place in `results`. Returns False if any entry failed."""
    day_dir = year_dir / day
    answers_path, stdin_path = day_dir / "answers", day_dir / "input"
    answers = [s.strip() for s in answers_path.read_text().splitlines()] if answers_path.exists() else []
    tests = load_tests(day_dir)
    digests = [tests_digest(t) for t in tests]
    ok, seen = True, set()
    for src in sorted(p for p in day_dir.rglob("*") if p.is_file()):
        rel = src.relative_to(day_dir)
        name = rel.as_posix()
        if (name in ("input", "answers") or rel.parts[0] == "tests" or any(s.startswith(".") for s in rel.parts)
                or name.endswith(".md")):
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
        part = "ab".index(m[1])
        old = results.get(key)
        if (old and old["sha256"] == sha and old.get("image") == (IMAGE if measured(m[4]) else None)
                and old.get("tests") == digests[part] and not force):
            print(f"{key}  cached")
            continue
        results.pop(key, None)  # a changed entry keeps no record unless it passes again
        want = answers[part] if part < len(answers) else ""
        if not want or not stdin_path.exists():
            print(f"{key}  pending (no {'input' if want else 'answer for part ' + m[1]} yet)")
            continue
        try:
            work = year_dir.parent / "build" / year_dir.name / day / m[1] / m[2]
            out, rec = run_entry(src, m[4], stdin_path, work, tests[part])
            expect(out, want)
        except EntryError as e:
            print(f"{key}  FAIL: {e}")
            ok = False
            continue
        results[key] = {"sha256": sha, "version": version(m[4]), **({"image": IMAGE} if measured(m[4]) else {}),
                        **({"tests": digests[part]} if digests[part] else {}), **rec}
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
    """(display name, GitHub URL). Every author folder, the maintainer's too, is a GitHub username."""
    return author, f"https://github.com/{author}"


def author_cell(author):
    name, url = author_link(author)
    return f"[{name}]({url})"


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
    lines = [f"#### {title}", "",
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
    lines = [f"# Advent of Code {year_dir.name}", ""] + ([f"Live boards: {SITE_URL}", ""] if SITE_URL else []) + [
             "Generated by `score.py` from `results.json`, so don't edit it by hand. Lower wins on every",
             "board. `#` ranks across all languages, `in lang` within the entry's language. Wall time",
             "is shown but never ranked. Instructions are Valgrind Cachegrind's count and memory is the",
             f"peak resident set of a native run, both in the `{IMAGE}` arm64 Linux image that `score.py`",
             "defines, on the maintainer's puzzle input.", ""]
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
    """Esoteric entries have no board: a table of the solved ones, with a preview of every image entry."""
    lines = ["#### Esoteric (solved, not ranked)", "", "| entry | author | lang | preview |", "|---|---|---|---|"]
    for key in keys:
        _, _, author, ext = parse_key(key)
        img = f'<img src="{key}" alt="{key.split("/", 1)[1]}" height="96">' if ext.endswith("png") else ""
        lines.append(f"| {entry_cell(year_dir.name, key)} | {author_cell(author)} | {LANGS[ext]['name']} | {img} |")
    return lines + [""]


GALLERIES = ("png", "05ab1e")  # README.md shows these as a calendar of the newest year, between <!-- gallery:EXT --> and <!-- /gallery -->


def readme_galleries(year_dir, results):
    """README.md: a 4-wide calendar per gallery language, a Piet image or the 05AB1E code of each day."""
    readme, year = year_dir.parent / "README.md", year_dir.name
    if not readme.exists() or year != max(d.name for d in year_dir.parent.iterdir() if re.fullmatch(r"\d{4}", d.name)):
        return
    groups, days = group(results), [f"{d:02d}" for d in range(1, (12 if int(year) >= 2025 else 25) + 1)]
    site = lambda ext, inner: f'<a href="{SITE_URL}#{year}/lang/{ext}">{inner}</a>' if SITE_URL else inner

    def best(day, part, ext):  # the part's shortest accepted entry in the language
        return min(((rec.get("bytes", 0), key) for key, rec in groups.get((day, part), []) if parse_key(key)[3] == ext), default=None)

    def cell(day, ext):
        if ext == "png":  # one painting a day: part b's, or part a's until b is painted
            pick = best(day, "b", ext) or best(day, "a", ext)
            img = site(ext, f'<img src="{year}/{pick[1]}" alt="Day {int(day)} in Piet" width="180">') + "<br>" if pick else ""
            return f'<td align="center" valign="top">{img}<sub>day {int(day)}</sub></td>'
        code = "".join(f"<br>{part} <code>{html.escape(source_text(year_dir / key).rstrip(chr(10)))}</code> <sub>{n} B</sub>"
                       for part in "ab" if (pick := best(day, part, ext)) for n, key in [pick])
        return f'<td valign="top"><sub>day {int(day)}</sub>{code}</td>'

    text = old = readme.read_text()
    for ext in GALLERIES:
        table = "\n".join(["<table>"] + ["<tr>" + "".join(cell(d, ext) for d in days[i:i + 4]) + "</tr>" for i in range(0, len(days), 4)] + ["</table>"])
        text = re.sub(rf"(<!-- gallery:{ext} -->\n).*?(<!-- /gallery -->)", lambda m: m[1] + table + "\n" + m[2], text, flags=re.S)
    if text != old:
        readme.write_text(text)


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
                explain = f"docs/explain/{d.name}/{key}.svg"  # whole file name: baseline.bf and baseline.png share a stem
                return {"entry": key.split("/", 1)[1], "name": label_of(key), "path": f"{d.name}/{key}", "lang": ext,
                        "author": name, "author_url": url, **({"explain": explain} if (root / explain).exists() else {})}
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
    force, render_only = "--force" in argv, "--render" in argv
    args = [a for a in argv if a not in ("--force", "--render")]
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
    results = {k: v for k, v in results.items() if (year_dir / k).is_file()}  # forget entries that are gone
    ok = render_only or all([score_day(year_dir, day, results, force, only) for day in days or all_days])
    results_path.write_text(json.dumps(results, indent=1, sort_keys=True) + "\n")
    (year_dir / "RESULTS.md").write_text(render(year_dir, results))
    readme_galleries(year_dir, results)
    site = year_dir.parent / "site" / "boards.json"
    site.parent.mkdir(exist_ok=True)
    site.write_text(json.dumps(site_data(year_dir.parent), indent=1) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
