#!/usr/bin/env python3
"""End-to-end checks for score.py: python3 selftest.py

Copies score.py into a temp dir, writes a fake year 2000/ next to it, runs it as a
subprocess and checks what it prints and writes. Answers are tokens like `arena-a-6` so
a leak into a committed file is easy to spot.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix="arena-selftest-"))
Y = TMP / "2000"
(TMP / "score.py").write_text((HERE / "score.py").read_text().replace("TIMEOUT = 60", "TIMEOUT = 2"))


def write(rel, text):
    p = Y / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def score(*args):
    p = subprocess.run([sys.executable, "score.py", *args], cwd=TMP, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def results():
    return json.loads((Y / "results.json").read_text())


def board():
    return (Y / "RESULTS.md").read_text()


def table(day, part, title):
    """Rows of one board in RESULTS.md, as lists of cell strings."""
    sec = board().split(f"## Day {day}")[1].split("\n## ")[0]
    sec = sec.split(f"### Part {part}")[1].split("\n### ")[0]
    rows = sec.split(f"**{title}**")[1].split("\n\n**")[0].strip().splitlines()[2:]
    return [[c.strip() for c in r.strip("|").split("|")] for r in rows]


def check(cond, msg, out=""):
    if not cond:
        sys.exit(f"FAIL: {msg}\n--- score.py output ---\n{out}\n(temp dir kept: {TMP})")


# ---------------------------------------------------------------- a: Python end to end
write("01/input", "1\n2\n3\n")
write("01/answers", "arena-a-6\narena-b-3\n")
write("01/a/me/baseline.py", "import sys\nnums = [int(s) for s in sys.stdin]\n"
                    "print('debug noise\\n@@arena 1 1\\n==1== I refs: 123,456,789', file=sys.stderr)\n"
                    "print(f'arena-a-{sum(nums)}')\n")
write("01/a/ai/baseline.py", "print('arena-a-7')\n")
write("01/b/me/baseline.py", "import sys\nprint(f'arena-b-{max(int(s) for s in sys.stdin)}')\n")
write("01/a/me/hang.py", "import time\ntime.sleep(1000)\n")
write("01/a/me/baseline.js", "console.log(1)\n")
write("01/a.me.py", "print(1)\n")  # the old flat layout
write("02/input", "5\n")
write("02/answers", "arena-a-5\n")  # part b not solved yet
write("02/a/me/baseline.py", "print('arena-a-5')\n")
write("02/b/me/baseline.py", "print('arena-b-5')\n")

code, out = score("2000")
check(code == 1, "a failing entry should make the run exit 1", out)
r = results()
check(set(r) == {"01/a/me/baseline.py", "01/b/me/baseline.py", "02/a/me/baseline.py"}, f"records: {sorted(r)}", out)
for key, rec in r.items():
    check(rec["instructions"] > 0 and rec["memory"] > 0, f"{key} numbers", out)
    check(rec["bytes"] == (Y / key).stat().st_size, f"{key} bytes", out)
check(r["01/a/me/baseline.py"]["instructions"] != 123456789 and r["01/a/me/baseline.py"]["memory"] != 1024,
      "entry stderr leaked into the measurements", out)
check("01/a/ai/baseline.py  FAIL: wrong answer" in out, "wrong answer reported", out)
check("01/a/me/hang.py  FAIL: timed out" in out, "hang killed at TIMEOUT", out)
check("01/a/me/baseline.js  warning" in out, "misnamed file warned", out)
check("01/a.me.py  warning: not an entry, want <a|b>/<author>/<name>.<ext>" in out, "a flat file in the day folder warned", out)
check("02/b/me/baseline.py  pending" in out, "missing answer is pending", out)
check("a/me/baseline.py" in board() and "a/ai/baseline.py" not in board(), "board shows passing entries only", board())
check("[joegun](https://github.com/JonathanGun)" in board(), "author credited", board())
for text in (board(), (Y / "results.json").read_text()):
    check("arena-" not in text, "an answer leaked into a committed file", text)
(Y / "01/a/me/hang.py").unlink()  # it costs TIMEOUT on every run

code, out = score("2000")
check("01/a/me/baseline.py  cached" in out, "unchanged entry is cached", out)
code, out = score("2000", "--force")
check("01/a/me/baseline.py  ok" in out, "--force re-measures", out)
code, out = score("2000/01/a/me/baseline.py")
check("01/a/me/baseline.py  ok  instructions" in out and "b/me/baseline.py" not in out, "single-entry mode", out)
code, out = score("2000/01/a.me.py")
check(code != 0 and "not an entry" in out, "single-entry mode refuses a path outside the layout", out)

sha02 = results()["02/a/me/baseline.py"]["sha256"]
write("02/a/me/baseline.py", "print('arena-a-5')  # edited\n")
score("2000", "1")
check(results()["02/a/me/baseline.py"]["sha256"] == sha02, "scoring day 1 left day 2 alone")
code, out = score("2000", "2")
check(code == 0, "pending alone exits 0", out)
check(results()["02/a/me/baseline.py"]["sha256"] != sha02, "edited entry re-measured", out)

write("01/a/me/baseline.py", "print('arena-a-0')\n")
score("2000")
check("01/a/me/baseline.py" not in results() and "a/me/baseline.py" not in board().split("## Day 02")[0],
      "an entry edited into a wrong answer loses its record", board())
(Y / "01/b/me/baseline.py").unlink()
score("2000")
check("01/b/me/baseline.py" not in results(), "a deleted entry loses its record")

# ---------------------------------------------------------------- b: C++, Rust, Go, SQL
CPP = '#include <bits/stdc++.h>\nint main(){long long s=0,x;while(std::cin>>x)s+=x;std::cout<<"arena-a-"<<s<<"\\n";}\n'
RUST_SUM = 'let t:i64=s.split_whitespace().map(|x|x.parse::<i64>().unwrap()).sum();println!("arena-a-{}",t);}\n'
write("03/input", "1\n2\n3\n")
write("03/answers", "arena-a-6\n")
write("03/a/me/baseline.cpp", CPP)
write("03/a/me/tiny.cpp", "// build: -std=c++23 -Os -Wl,-z,max-page-size=4096\n" + CPP)
write("03/a/me/baseline.rs", "use std::io::Read;\nfn main(){let mut s=String::new();"
                    "std::io::stdin().read_to_string(&mut s).unwrap();" + RUST_SUM)
write("03/a/me/baseline.go", 'package main\nimport ("bufio";"fmt";"os")\nfunc main(){s:=0;sc:=bufio.NewScanner(os.Stdin);'
                    'for sc.Scan(){var x int;fmt.Sscan(sc.Text(),&x);s+=x};fmt.Printf("arena-a-%d\\n",s)}\n')
write("03/a/me/baseline.sql", "SELECT 'arena-a-' || length(readfile('/dev/stdin'));\n")  # 6 only if it read stdin
write("03/a/me/broken.cpp", "int main( {\n")
write("03/a/me/embed.rs", 'fn main(){let s=include_str!("input");' + RUST_SUM)  # must not see input

code, out = score("2000", "3")
check(code == 1, "failed builds make the run exit 1", out)
r = results()
good = ["03/a/me/baseline.cpp", "03/a/me/tiny.cpp", "03/a/me/baseline.rs", "03/a/me/baseline.go", "03/a/me/baseline.sql"]
check(all(k in r for k in good), f"records: {sorted(r)}", out)
for k in good[:4]:
    check(r[k]["binary"] > 0, f"{k} binary size", out)
check(r["03/a/me/baseline.cpp"]["flags"] == "-std=c++23 -O2", "default C++ flags recorded", out)
check(r["03/a/me/tiny.cpp"]["flags"] == "-std=c++23 -Os -Wl,-z,max-page-size=4096", "// build: line replaces the flags", out)
check("binary" not in r["03/a/me/baseline.sql"] and r["03/a/me/baseline.sql"]["version"].startswith("sqlite3 3."), "SQL record", out)
check("03/a/me/broken.cpp  FAIL: build failed" in out, "compile error reported", out)
check("03/a/me/embed.rs  FAIL: build failed: error: couldn" in out, "build can't reach input by relative path", out)
check("03/a/me/broken.cpp" not in r and "03/a/me/embed.rs" not in r, "failed builds get no record", out)
check(len(table("03", "a", "Binary size (bytes)")) == 4, "binary board has the 4 compiled entries", board())
cpp_ranks = sorted(row[1] for row in table("03", "a", "Instructions") if row[4] == "C++")
check(cpp_ranks == ["1", "2"], f"in-lang ranks for C++: {cpp_ranks}", board())

# ---------------------------------------------------------------- c: Brainfuck (esoteric)
sys.path.insert(0, str(TMP))
import score as arena  # noqa: E402  (the copy, with TIMEOUT = 2)
check(arena.boards_of("01/a/me/baseline.sh") == {"bytes"} and arena.boards_of("01/a/me/fast_instructions.sh") == set()
      and arena.boards_of("01/a/me/baseline.png") == set(), "Bash enters Bytes only, esoteric entries no board")
check(arena.author_cell("ai") == "[joegun](https://github.com/JonathanGun) (ai)"
      and arena.author_cell("octocat") == "[octocat](https://github.com/octocat)", "ai entries are the owner's, marked")

check(arena.run_bf("-.", b"") == b"\xff", "cells wrap at 8 bits")
check(arena.run_bf(",.", b"") == b"\x00", "`,` at EOF reads 0")
check(arena.run_bf(",[.,]", b"echo") == b"echo", "loops and input")
check(arena.run_bf("+++[-].", b"") == b"\x00", "[-] clears the cell")
check(arena.run_bf(">" * 70000 + "+.", b"") == b"\x01", "tape grows to the right")
for bad in ("<", "[", "]"):
    try:
        arena.run_bf(bad, b"")
        check(False, f"run_bf({bad!r}) should raise")
    except arena.EntryError:
        pass
try:
    arena.run_bf("+[]", b"")
    check(False, "an endless BF loop should time out")
except arena.EntryError as e:
    check("timed out" in str(e), f"BF timeout message: {e}")

write("04/input", "21\n")
write("04/answers", "42\n")
write("04/a/me/baseline.bf", "print 42\n++++++++[>++++++<-]>++++.--.")
code, out = score("2000", "4")
check(code == 0 and "04/a/me/baseline.bf  ok  solved" in out, "BF entry solves", out)
check(set(results()["04/a/me/baseline.bf"]) == {"sha256", "version"}, "esoteric record holds no numbers", out)
day4 = board().split("## Day 04")[1]
check("**Solved, esoteric:** [a/me/baseline.bf](" in day4 and "(Brainfuck, [joegun]" in day4, "Solved line", board())
check(not any(s.startswith("|") and "a/me/baseline.bf" in s for s in board().splitlines()), "BF never on a board", board())

# ---------------------------------------------------------------- d: Piet, 🅿🅸🅴🆃, Befunge, Shakespeare (esoteric)
import random  # noqa: E402
import struct  # noqa: E402
import zlib  # noqa: E402


def png(path, rows, scale=1):
    """8-bit RGB PNG from rows of hex colours. Row y uses PNG filter y % 5, so all five
    filters reach the decoder (macOS sips only ever writes 0-2)."""
    px = [b"".join(bytes.fromhex(c) * scale for c in row.split()) for row in rows for _ in range(scale)]
    prev, raw = bytes(len(px[0])), b""
    for y, line in enumerate(px):
        f, enc = y % 5, bytearray()
        for x in range(len(line)):
            a, b, c = (line[x - 3] if x >= 3 else 0), prev[x], (prev[x - 3] if x >= 3 else 0)
            p = a + b - c
            paeth = a if abs(p - a) <= abs(p - b) and abs(p - a) <= abs(p - c) else b if abs(p - b) <= abs(p - c) else c
            enc.append((line[x] - [0, a, b, (a + b) // 2, paeth][f]) & 255)
        raw += bytes([f]) + enc
        prev = line

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", len(px[0]) // 3, len(px), 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def pixels(rows):
    return [tuple(bytes.fromhex(c)) for row in rows for c in row.split()]


random.seed(7)
colours = [bytes(c).hex() for c in arena.PIET] + ["ffffff", "000000"]
noise = [" ".join(random.choice(colours) for _ in range(40)) for _ in range(40)]
png(TMP / "noise.png", noise)
check(arena.read_png(TMP / "noise.png") == (40, 40, pixels(noise)), "PNG decoder handles all five filters")

# in(number) -> push 2 -> mul -> out(number), then the light-blue L boxes the pointer in.
PROGRAM = ["FFC0C0 0000C0 0000C0 C0C0FF C000C0 C0C0FF",
           "000000 000000 000000 000000 C0C0FF C0C0FF"]
check(arena.run_piet(6, 2, pixels(PROGRAM), b"21\n") == b"42", "Piet program runs")
WHITE_FIRST = ["FFC0C0 FFFFFF FFC0C0 0000C0 0000C0 C0C0FF C000C0 C0C0FF",  # white crossed, no command
               "000000 000000 000000 000000 000000 000000 C0C0FF C0C0FF"]
check(arena.run_piet(8, 2, pixels(WHITE_FIRST), b"21\n") == b"42", "sliding through white runs no command")
# EOF: in(number) is ignored, push 2 leaves [2], mul lacks a second value so it's ignored too
check(arena.run_piet(6, 2, pixels(PROGRAM), b"") == b"2", "impossible commands are ignored")
try:
    arena.run_piet(1, 1, [(1, 2, 3)], b"")
    check(False, "a non-Piet colour should raise")
except arena.EntryError as e:
    check("not a Piet colour" in str(e), f"non-Piet colour message: {e}")

png(Y / "05/a/me/baseline.png", PROGRAM)
png(Y / "05/b/me/big.png", PROGRAM, scale=3)  # read at codel size 1 it would print 378
write("05/input", "21\n")
write("05/answers", "42\n42\n")
code, out = score("2000", "5")
check(code == 0 and "05/a/me/baseline.png  ok  solved" in out and "05/b/me/big.png  ok  solved" in out,
      "Piet entries solve, codel size detected", out)
day5 = board().split("## Day 05")[1]
check('<img src="05/a/me/baseline.png" alt="a/me/baseline.png" width="318" style="image-rendering: pixelated">' in day5,
      "Piet image embedded, scaled crisply", day5)
check('<img src="05/b/me/big.png" alt="b/me/big.png" width="306"' in day5, "big image scaled", day5)

EMOJI = {rgb: e for e, rgb in reversed(arena.EMOJI_PIET.items())}  # first listed wins: ⚪ and ⚫
def emoji(rows, scale=1):
    return "".join("".join(EMOJI[tuple(bytes.fromhex(c))] * scale for c in row.split()) + "\n"
                   for row in rows for _ in range(scale))
(Y / "05/prog.piet").write_text(emoji(PROGRAM))
check(arena.run_piet(*arena.read_emoji_piet(Y / "05/prog.piet"), b"21\n", codel=1) == b"42", "🅿🅸🅴🆃 runs as Piet")
(Y / "05/big.piet").write_text(emoji(PROGRAM, 3).replace("🔴", "🔴\ufe0f"))
check(arena.run_piet(*arena.read_emoji_piet(Y / "05/big.piet"), b"21\n", codel=1) == b"378",
      "🅿🅸🅴🆃 is one codel per emoji, never scaled; U+FE0F ignored")
for bad in ("🔴🔴\n🔴\n", "🔴🍕\n"):
    (Y / "05/bad.piet").write_text(bad)
    try:
        arena.read_emoji_piet(Y / "05/bad.piet")
        check(False, f"{bad!r} should raise")
    except arena.EntryError:
        pass

check(arena.run_befunge("&&+.@", b"20 22\n") == b"42 ", "Befunge reads numbers and adds")
check(arena.run_aheui("방방다망희", b"20 22\n") == b"42", "Aheui reads numbers and adds")
check(arena.run_aheui("방망희", b"") == b"-1", "Aheui number input pushes -1 at EOF")
check(arena.run_chroma(3, 1, [(75, 0, 130), (0, 255, 255), (139, 0, 0)], b"42\n") == b"42", "ChromaCode reads and prints a number")
check(arena.brainloller(2, 2, [(0, 255, 0), (0, 255, 255), (0, 0, 0), (0, 0, 255)]) == "+.", "Brainloller turns clockwise on cyan")
check(arena.run_befunge('"olleh",,,,,@', b"") == b"hello", "Befunge string mode")
check(arena.run_befunge("5099*p099*g.@", b"") == b"5 ", "Befunge p/g reach past the field")
check(arena.run_befunge("&.@", b"") == b"-1 ", "Befunge & pushes -1 at EOF")
check(arena.run_befunge("v\n>1#2.@", b"") == b"1 ", "Befunge turns, wraps and bridges")
try:
    arena.run_befunge(">", b"")
    check(False, "an endless Befunge loop should time out")
except arena.EntryError as e:
    check("timed out" in str(e), f"Befunge timeout message: {e}")

write("07/input", "21\n")
write("07/answers", "42\n")
write("07/a/me/baseline.b93", "&2*.@")
write("07/a/me/baseline.piet", emoji(PROGRAM))
write("07/a/me/baseline.spl", """Twice.

Romeo, a doubler.
Juliet, a reader.

Act I: Doubling.

Scene I: Twice.

[Enter Romeo and Juliet]

Romeo:
 Listen to your heart! You are twice yourself! Open your heart!

[Exeunt]
""")
code, out = score("2000", "7")
check(code == 0 and all(f"07/a/me/baseline.{x}  ok  solved" in out for x in ("b93", "piet", "spl")),
      "Befunge, 🅿🅸🅴🆃 and Shakespeare entries solve", out)
check(set(results()["07/a/me/baseline.spl"]) == {"sha256", "version"}, "Shakespeare runs unmeasured", out)

# ---------------------------------------------------------------- e: GitHub Pages
site = json.loads((TMP / "site" / "boards.json").read_text())
day3 = site["years"]["2000"]["03"]["a"]
binary = day3["binary"]
check([r["rank"] for r in binary] == [1, 2, 3, 4] and [r["in_lang"] for r in binary if r["lang"] == "cpp"] == [1, 2]
      and [r["value"] for r in binary] == sorted(r["value"] for r in binary), "boards.json ranks the binary board", binary)
check("sql" not in [r["lang"] for r in binary] and binary[0]["flags"], "boards.json rows carry their extras", binary)
check(site["years"]["2000"]["04"]["a"]["free"][0] == {"entry": "a/me/baseline.bf", "name": "baseline", "path": "2000/04/a/me/baseline.bf", "lang": "bf",
                                                      "author": "joegun", "author_url": "https://github.com/JonathanGun", "ai": False},
      "boards.json lists the free track with its author", site["years"]["2000"]["04"])
check("a/me/baseline.png" in [r["entry"] for r in site["years"]["2000"]["05"]["a"]["free"]], "Piet entry on the free track")
check("[a/me/baseline.cpp](https://github.com/JonathanGun/advent-of-code-arena/blob/main/2000/03/a/me/baseline.cpp)" in board(),
      "entry names link to their source", board())

# ---------------------------------------------------------------- tags pick boards and name entries
check(arena.boards_of("a/me/golf_bytes.py") == {"bytes"} and arena.label_of("a/me/golf_bytes.py") == "golf",
      "a board word in the tag picks the board; the rest names the entry")
check(arena.boards_of("06/a/me/baseline.py") == {"instructions", "memory", "bytes"} and arena.boards_of("06/a/me/baseline.cpp") == set(arena.BOARDS) and arena.label_of("a/me/baseline.py") == "baseline",
      "no board word: a baseline on every board")
write("06/input", "1\n2\n")
write("06/answers", "arena-a-2\n")
write("06/a/me/baseline.py", "print('arena-a-2')\n")
write("06/a/me/golf_bytes.py", "print('arena-a-2')")
write("06/a/me/small_binary.py", "print('arena-a-2')\n")
write("06/a/me/long_bytes.py", "print('arena-a-2')\n" + "#" * 1000)
code, out = score("2000", "6")
check(code == 0 and "06/a/me/small_binary.py  warning: a Python entry can't enter binary" in out,
      "naming a board the language can't enter warns", out)
day6 = json.loads((TMP / "site" / "boards.json").read_text())["years"]["2000"]["06"]["a"]
check([r["name"] for r in day6["bytes"]] == ["golf", "baseline", "long"] and
      [r["entry"] for r in day6["instructions"]] == ["a/me/baseline.py"] and "binary" not in day6,
      "entries appear only on the boards they picked", day6)
check(day6["bytes"][0]["code"] == "print('arena-a-2')" and "code" not in day6["bytes"][2]
      and not any("code" in r for r in day6["instructions"]), "Bytes rows carry their code when under 1000 bytes", day6)
(Y / "06/a/me/cp.vy").write_text("λƛ")
check(arena.source_bytes(Y / "06/a/me/cp.vy", "vy") == 2, "a golfing language counts one byte per character")
check("a/me/golf_bytes.py" not in board().split("## Day 06")[1].split("**Source bytes**")[0],
      "RESULTS.md follows the same boards", board())

shutil.rmtree(TMP)
print("selftest ok")
