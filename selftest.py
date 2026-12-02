#!/usr/bin/env python3
"""End-to-end checks for score.py: python3 selftest.py [group ...]

Copies score.py (with TIMEOUT = 2) into a temp dir that is a git checkout with a GitHub origin, writes a
fake year 2000/ there from the tables below, runs score.py on it and checks what it prints and writes.
Each group is one function that owns its day folders and scores only those, so any group can run alone.
Answers like `arena-a-6` are tokens whose leak into a committed file is easy to spot.
"""
import json
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import textwrap
import time
import traceback
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix="arena-selftest-"))
Y = TMP / "2000"
REPO = "https://github.com/octocat/selftest-repo"
(TMP / "score.py").write_text((HERE / "score.py").read_text().replace("TIMEOUT = 60", "TIMEOUT = 2"))
subprocess.run(["git", "init", "-q", str(TMP)], check=True)
subprocess.run(["git", "-C", str(TMP), "remote", "add", "origin", "git@github.com:octocat/selftest-repo.git"], check=True)
sys.path.insert(0, str(TMP))
import score as arena  # noqa: E402  (the copy, with TIMEOUT = 2)

CHECKS, SKIPPED = [0], []


class Fail(Exception):
    pass


def check(cond, msg, out=""):
    CHECKS[0] += 1
    if not cond:
        raise Fail(msg + (f"\n--- output ---\n{out}" if out else ""))


def raises(call, text):
    """Whether call() raises score.py's EntryError with `text` in its message."""
    try:
        call()
    except arena.EntryError as e:
        return text in str(e)
    return False


def write(rel, data):
    """Write a file under 2000/: text, or bytes for an image."""
    p = Y / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data) if isinstance(data, bytes) else p.write_text(data)
    return p


def write_entries(table):
    for path, src, _ in table:
        write(path, src)


def write_tests(day, cases):
    """cases: {name: (stdin, answers)}, answers as in tests/NAME.ans."""
    for name, (stdin, answers) in cases.items():
        write(f"{day}/tests/{name}.in", stdin)
        write(f"{day}/tests/{name}.ans", answers)


def verdicts(out, table):
    """Every row's `<path>  <verdict>` line is in score.py's output."""
    for path, _, verdict in table:
        check(f"{path}  {verdict}" in out, f"{path} should print {verdict!r}", out)


def score(*args):
    p = subprocess.run([sys.executable, "score.py", *args], cwd=TMP, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def results():
    return json.loads((Y / "results.json").read_text())


def board():
    return (Y / "RESULTS.md").read_text()


def site():
    return json.loads((TMP / "site" / "boards.json").read_text())


def png(rows, scale=1):
    """An 8-bit RGB PNG from rows of hex colours. Row y uses PNG filter y % 5, so all five filters reach the
    decoder (macOS sips only ever writes 0-2)."""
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
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", len(px[0]) // 3, len(px), 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def pixels(rows):
    return [tuple(bytes.fromhex(c)) for row in rows for c in row.split()]


EMOJI = {rgb: e for e, rgb in reversed(arena.EMOJI_PIET.items())}  # first listed wins: ⚪ and ⚫


def emoji(rows, scale=1):
    return "".join("".join(EMOJI[tuple(bytes.fromhex(c))] * scale for c in row.split()) + "\n"
                   for row in rows for _ in range(scale))


def hex_row(colours):
    return " ".join(bytes(c).hex() for c in colours)


# ---------------------------------------------------------------- one fixture per language

# Every fixture reads a one-digit number and prints it doubled: "4" answers 8, "3" answers 6. score.py's
# languages must all have one, so adding a language there means adding its line to DOUBLE.
BF_DOUBLE = ",>++++++[<-------->-]<[->++<]>>++++++[<++++++++>-]<."
PIET_DOUBLE = ["FFC0C0 0000C0 0000C0 C0C0FF C000C0 C0C0FF",  # in(number), push 2, mul, out(number),
               "000000 000000 000000 000000 C0C0FF C0C0FF"]  # then the light-blue L boxes the pointer in
ASM_DOUBLE = """.global _start
_start:
    sub sp, sp, #16
    mov x0, #0
    mov x1, sp
    mov x2, #1
    mov x8, #63          // read(0, sp, 1)
    svc #0
    ldrb w3, [sp]
    sub w3, w3, #48
    add w3, w3, w3
    add w3, w3, #48
    strb w3, [sp]
    mov x0, #1
    mov x8, #64          // write(1, sp, 1)
    svc #0
    mov x0, #0
    mov x8, #93          // exit(0)
    svc #0
"""
SPL_DOUBLE = """Twice.

Romeo, a doubler.
Juliet, a reader.

Act I: Doubling.

Scene I: Twice.

[Enter Romeo and Juliet]

Romeo:
 Listen to your heart! You are twice yourself! Open your heart!

[Exeunt]
"""
BRAINLOLLER = {cmd: rgb for rgb, cmd in arena.BRAINLOLLER.items()}
CHROMA = {op: rgb for rgb, op in arena.CHROMA.items()}
C_DOUBLE = '#include <stdio.h>\nint main(){int n;scanf("%d",&n);printf("%d\\n",2*n);}\n'
DOUBLE = {
    "py": "print(2 * int(input()))\n",
    "c": C_DOUBLE,
    "cpp": '#include <iostream>\nint main(){int n;std::cin>>n;std::cout<<2*n<<"\\n";}\n',
    "s": ASM_DOUBLE,
    "rs": 'fn main(){let mut s=String::new();std::io::stdin().read_line(&mut s).unwrap();'
          'println!("{}",2*s.trim().parse::<i64>().unwrap());}\n',
    "go": 'package main\nimport "fmt"\nfunc main(){var n int;fmt.Scan(&n);fmt.Println(2*n)}\n',
    "sql": "SELECT 2 * CAST(readfile('/dev/stdin') AS INTEGER);\n",  # right only if stdin reads as a file
    "sh": "read n; echo $((2 * n))\n",
    "pl": "print 2 * <>;\n",
    "vy": "h⌊d",  # input lines arrive as strings: ⌊ makes a number
    "jelly": "ŒVḤ",
    "05ab1e": "·",
    "bf": BF_DOUBLE,
    "png": png(PIET_DOUBLE),
    "piet": emoji(PIET_DOUBLE),
    "b93": "&2*.@",
    "bl.png": png([hex_row(BRAINLOLLER[c] for c in BF_DOUBLE)]),
    "chroma.png": png([hex_row(CHROMA[op] for op in ("input", "dup", "add", "printnum", "end"))]),
    "aheui": "방반따망희",  # read a number, push 2, multiply, print the number, end
    "spl": SPL_DOUBLE,
}
OPTIONAL = {"vy": "vyxal", "jelly": "jelly", "05ab1e": "osabie", "spl": "shakespeare"}  # host installs: missing skips


def record_keys(ext):
    """The fields score.py stores for a passing entry of this language on a day with tests."""
    lang = arena.LANGS[ext]
    keys = {"sha256", "version", "tests"}
    if arena.measured(ext):
        keys |= {"image", "instructions", "memory", "wall", "bytes"} | ({"binary", "flags"} if "build" in lang else set())
    elif not lang.get("free"):
        keys.add("bytes")
    return keys


# ---------------------------------------------------------------- the cases: (path in the year, source, verdict)

NOISY = ("import sys\nnums = [int(s) for s in sys.stdin]\n"
         "print('debug noise\\n@@arena 1 1\\n==1== I refs: 123,456,789', file=sys.stderr)\n"
         "print(f'arena-a-{sum(nums)}')\n")
BASICS = [  # 01 answers arena-a-6 and arena-b-3; 02 has no part b answer yet
    ("01/a/octocat/baseline.py", NOISY, "ok"),
    ("01/a/hubot/baseline.py", "print('arena-a-7')\n", "FAIL: wrong answer"),
    ("01/b/octocat/baseline.py", "import sys\nprint(f'arena-b-{max(int(s) for s in sys.stdin)}')\n", "ok"),
    ("01/a/octocat/hang.py", "import time\ntime.sleep(1000)\n", "FAIL: timed out"),
    ("01/a/octocat/baseline.js", "console.log(1)\n", "warning"),
    ("01/a.octocat.py", "print(1)\n", "warning: not an entry, want <a|b>/<author>/<name>.<ext>"),  # the old flat layout
    ("02/a/octocat/baseline.py", "print('arena-a-5')\n", "ok"),
    ("02/b/octocat/baseline.py", "print('arena-b-5')\n", "pending"),
]
BUILDS = [  # beside the fixtures on day 03
    ("03/a/octocat/tiny.cpp", "// build: -std=c++23 -Os -Wl,-z,max-page-size=4096\n" + DOUBLE["cpp"], "ok"),
    ("03/a/octocat/broken.cpp", "int main( {\n", "FAIL: build failed"),
    ("03/a/octocat/embed.rs", 'fn main(){print!("{}",include_str!("input"));}\n', "FAIL: build failed: error: couldn"),
]
WANT6 = "FAIL: test t3: wrong answer (got '8', want '6')"
GATED = [  # 04 answers 8 for both parts; test t3 ("3") is part a's only, t2 ("2") part b's
    ("04/a/octocat/baseline.c", C_DOUBLE, "ok"),  # in the scoring image
    ("04/a/octocat/baseline.sh", DOUBLE["sh"], "ok"),  # on this machine
    ("04/a/octocat/baseline.bf", BF_DOUBLE, "ok"),  # in score.py's interpreter
    ("04/a/octocat/hardcoded.py", "print(8)\n", WANT6),
    ("04/a/octocat/hardcoded.sh", "echo 8\n", WANT6),
    ("04/a/octocat/hardcoded.bf", "++++++++[>+++++++<-]>.", WANT6),
    ("04/a/octocat/crash.py", "n = int(input())\nassert n != 3, 'boom'\nprint(2 * n)\n",
     "FAIL: test t3: exit code 1: AssertionError: boom"),
    ("04/a/octocat/slow.py", "import time\nn = int(input())\nn == 3 and time.sleep(9)\nprint(2 * n)\n",
     "FAIL: test t3: timed out after 2 s"),
    ("04/b/octocat/baseline.c", C_DOUBLE, "ok"),
    ("04/b/octocat/not3.c", '#include <stdio.h>\nint main(){int n;scanf("%d",&n);printf("%d\\n",n==3?0:2*n);}\n', "ok"),
    ("04/b/octocat/hardcoded.py", "print(8)\n", "FAIL: test t2: wrong answer (got '8', want '4')"),
]
PICKS = [  # 06 answers arena-a-2
    ("06/a/octocat/baseline.py", "print('arena-a-2')\n", "ok"),
    ("06/a/octocat/golf_bytes.py", "print('arena-a-2')", "ok"),
    ("06/a/octocat/small_binary.py", "print('arena-a-2')\n", "warning: a Python entry can't enter binary"),
    ("06/a/octocat/long_bytes.py", "print('arena-a-2')\n" + "#" * 1000, "ok"),
]
RERUNS = [  # 07 answers 8 for both parts; 08 has no part b answer yet
    ("07/a/octocat/baseline.c", C_DOUBLE, "ok"),
    ("07/b/octocat/baseline.c", C_DOUBLE, "ok"),
    ("08/a/octocat/baseline.c", C_DOUBLE, "ok"),
    ("08/b/octocat/baseline.c", C_DOUBLE, "pending"),
]
NAMES = [  # (entry, boards it enters, its name on the site)
    ("a/octocat/golf_bytes.py", {"bytes"}, "golf"),
    ("a/octocat/baseline.py", {"instructions", "memory", "bytes"}, "baseline"),
    ("a/octocat/baseline.cpp", set(arena.BOARDS), "baseline"),
    ("a/octocat/tiny_memory_binary.cpp", {"memory", "binary"}, "tiny"),
    ("a/octocat/baseline.sh", {"bytes"}, "baseline"),
    ("a/octocat/fast_instructions.sh", set(), "fast"),
    ("a/octocat/baseline.png", set(), "baseline"),
]
WHITE_FIRST = ["FFC0C0 FFFFFF FFC0C0 0000C0 0000C0 C0C0FF C000C0 C0C0FF",  # white crossed, no command
               "000000 000000 000000 000000 000000 000000 C0C0FF C0C0FF"]
OUTPUTS = [  # (what, call, the output it gives)
    ("BF cells wrap at 8 bits", lambda: arena.run_bf("-.", b""), b"\xff"),
    ("BF `,` at EOF reads 0", lambda: arena.run_bf(",.", b""), b"\x00"),
    ("BF loops and input", lambda: arena.run_bf(",[.,]", b"echo"), b"echo"),
    ("BF [-] clears the cell", lambda: arena.run_bf("+++[-].", b""), b"\x00"),
    ("BF tape grows to the right", lambda: arena.run_bf(">" * 70000 + "+.", b""), b"\x01"),
    ("Piet program runs", lambda: arena.run_piet(6, 2, pixels(PIET_DOUBLE), b"21\n"), b"42"),
    ("Piet slides through white running no command", lambda: arena.run_piet(8, 2, pixels(WHITE_FIRST), b"21\n"), b"42"),
    ("Piet ignores impossible commands", lambda: arena.run_piet(6, 2, pixels(PIET_DOUBLE), b""), b"2"),
    ("🅿🅸🅴🆃 runs as Piet", lambda: arena.run_piet(*arena.read_emoji_piet(TMP / "prog.piet"), b"21\n", codel=1), b"42"),
    ("🅿🅸🅴🆃 is one codel per emoji, never scaled; U+FE0F ignored",
     lambda: arena.run_piet(*arena.read_emoji_piet(TMP / "big.piet"), b"21\n", codel=1), b"378"),
    ("Befunge reads numbers and adds", lambda: arena.run_befunge("&&+.@", b"20 22\n"), b"42 "),
    ("Befunge string mode", lambda: arena.run_befunge('"olleh",,,,,@', b""), b"hello"),
    ("Befunge p/g reach past the field", lambda: arena.run_befunge("5099*p099*g.@", b""), b"5 "),
    ("Befunge & pushes -1 at EOF", lambda: arena.run_befunge("&.@", b""), b"-1 "),
    ("Befunge turns, wraps and bridges", lambda: arena.run_befunge("v\n>1#2.@", b""), b"1 "),
    ("Aheui reads numbers and adds", lambda: arena.run_aheui("방방다망희", b"20 22\n"), b"42"),
    ("Aheui number input pushes -1 at EOF", lambda: arena.run_aheui("방망희", b""), b"-1"),
    ("ChromaCode reads and prints a number",
     lambda: arena.run_chroma(3, 1, [CHROMA["input"], CHROMA["printnum"], CHROMA["end"]], b"42\n"), b"42"),
    ("Brainloller turns clockwise on cyan",
     lambda: arena.brainloller(2, 2, [BRAINLOLLER["+"], (0, 255, 255), (0, 0, 0), BRAINLOLLER["."]]), "+."),
]
ERRORS = [  # (what, call, text in the EntryError it raises)
    ("BF moving left of cell 0", lambda: arena.run_bf("<", b""), "left of cell 0"),
    ("BF unmatched [", lambda: arena.run_bf("[", b""), "unmatched ["),
    ("BF unmatched ]", lambda: arena.run_bf("]", b""), "unmatched ]"),
    ("an endless BF loop", lambda: arena.run_bf("+[]", b""), "timed out"),
    ("an endless Befunge loop", lambda: arena.run_befunge(">", b""), "timed out"),
    ("a colour outside Piet's", lambda: arena.run_piet(1, 1, [(1, 2, 3)], b""), "not a Piet colour"),
    ("🅿🅸🅴🆃 rows of different lengths", lambda: arena.read_emoji_piet(TMP / "ragged.piet"), "same number of emoji"),
    ("a character that isn't a 🅿🅸🅴🆃 colour", lambda: arena.read_emoji_piet(TMP / "pizza.piet"), "not a 🅿🅸🅴🆃 colour"),
]


# ---------------------------------------------------------------- the groups

def basics():
    """Python end to end: verdicts, numbers, warnings, the board, no answer leaks."""
    write("01/input", "1\n2\n3\n")
    write("01/answers", "arena-a-6\narena-b-3\n")
    write("02/input", "5\n")
    write("02/answers", "arena-a-5\n")
    write_entries(BASICS)
    code, out = score("2000")
    check(code == 1, "a failing entry makes the run exit 1", out)
    verdicts(out, BASICS)
    r = results()
    check(set(r) == {p for p, _, v in BASICS if v == "ok"}, f"records: {sorted(r)}", out)
    for key, rec in r.items():
        check(rec["instructions"] > 0 and rec["memory"] > 0 and rec["bytes"] == (Y / key).stat().st_size, f"{key} numbers", out)
    noisy = r["01/a/octocat/baseline.py"]
    check(noisy["instructions"] != 123456789 and noisy["memory"] != 1024, "entry stderr leaked into the measurements", out)
    check("a/octocat/baseline.py" in board() and "a/hubot/baseline.py" not in board(), "the board shows passing entries only", board())
    check("[octocat](https://github.com/octocat)" in board(), "author credited by GitHub username", board())
    for text in (board(), (Y / "results.json").read_text()):
        check("arena-" not in text, "an answer leaked into a committed file", text)


def reruns():
    """Caching, --force, single-entry mode, one day at a time, edited and deleted entries."""
    write("07/input", "4\n")
    write("07/answers", "8\n8\n")
    write("08/input", "4\n")
    write("08/answers", "8\n")
    write_entries(RERUNS)
    score("2000", "7")
    code, out = score("2000", "8")
    check(code == 0, "pending alone exits 0", out)
    verdicts(score("2000", "7")[1] + out, [(p, s, "cached" if p.startswith("07") else v) for p, s, v in RERUNS])
    code, out = score("2000", "7", "--force")
    check("07/a/octocat/baseline.c  ok" in out, "--force re-measures", out)
    code, out = score("2000/07/a/octocat/baseline.c")
    check("07/a/octocat/baseline.c  ok  instructions" in out and "07/b/" not in out, "single-entry mode", out)
    write("07/a.octocat.c", C_DOUBLE)
    code, out = score("2000/07/a.octocat.c")
    check(code != 0 and "not an entry" in out, "single-entry mode refuses a path outside the layout", out)
    (Y / "07/a.octocat.c").unlink()

    sha = results()["08/a/octocat/baseline.c"]["sha256"]
    write("08/a/octocat/baseline.c", C_DOUBLE + "// edited\n")
    score("2000", "7")
    check(results()["08/a/octocat/baseline.c"]["sha256"] == sha, "scoring day 7 leaves day 8 alone")
    code, out = score("2000", "8")
    check(results()["08/a/octocat/baseline.c"]["sha256"] != sha, "an edited entry is re-measured", out)
    write("07/a/octocat/baseline.c", 'int main(){return puts("0") < 0;}\n')
    code, out = score("2000", "7")
    check("07/a/octocat/baseline.c" not in results() and "2000/07/a/octocat/baseline.c" not in board(),
          "an entry edited into a wrong answer loses its record", out)
    (Y / "07/b/octocat/baseline.c").unlink()
    score("2000", "7")
    check("07/b/octocat/baseline.c" not in results(), "a deleted entry loses its record")


def languages():
    """Every language in score.py solves its fixture and its test; builds, flags and the binary board."""
    missing, extra = set(arena.LANGS) - set(DOUBLE), set(DOUBLE) - set(arena.LANGS)
    check(not missing and not extra, f"DOUBLE needs one fixture per language: missing {sorted(missing)}, extra {sorted(extra)}")
    write("03/input", "4\n")
    write("03/answers", "8\n")
    write_tests("03", {"t3": ("3\n", "6\n")})
    exts = []
    for ext, src in DOUBLE.items():
        if ext in OPTIONAL and not shutil.which(OPTIONAL[ext]):
            SKIPPED.append(f"{arena.LANGS[ext]['name']} ({OPTIONAL[ext]} not installed)")
            continue
        write(f"03/a/octocat/baseline.{ext}", src)
        exts.append(ext)
    write_entries(BUILDS)
    code, out = score("2000", "3")
    check(code == 1, "a failed build makes the run exit 1", out)
    verdicts(out, [(f"03/a/octocat/baseline.{ext}", None, "ok") for ext in exts] + BUILDS)
    r = results()
    for ext in exts:
        key = f"03/a/octocat/baseline.{ext}"
        rec = r[key]
        check(set(rec) == record_keys(ext), f"{key} holds {sorted(rec)}, want {sorted(record_keys(ext))}")
        check(all(rec[m] > 0 for m in ("instructions", "memory", "binary") if m in rec), f"{key} numbers", rec)
        if "bytes" in rec:
            size = len(DOUBLE[ext]) if arena.LANGS[ext].get("codepage") else (Y / key).stat().st_size
            check(rec["bytes"] == size, f"{key} bytes: {rec['bytes']}, want {size}")
    check(r["03/a/octocat/baseline.cpp"]["flags"] == arena.LANGS["cpp"]["flags"], "default C++ flags recorded")
    check(r["03/a/octocat/tiny.cpp"]["flags"] == "-std=c++23 -Os -Wl,-z,max-page-size=4096", "a // build: line replaces the flags")
    check(r["03/a/octocat/baseline.sql"]["version"].startswith("sqlite3 3."), "SQL version recorded")
    check("03/a/octocat/broken.cpp" not in r and "03/a/octocat/embed.rs" not in r, "failed builds get no record")

    day3 = site()["years"]["2000"]["03"]["a"]
    binary, compiled = day3["binary"], [e for e in exts if "build" in arena.LANGS[e]]
    check(len(binary) == len(compiled) + 1 and [row["rank"] for row in binary] == list(range(1, len(binary) + 1))
          and [row["value"] for row in binary] == sorted(row["value"] for row in binary), "the binary board is ranked", binary)
    check([row["in_lang"] for row in binary if row["lang"] == "cpp"] == [1, 2], "ranks within the language", binary)
    check(all(row["flags"] for row in binary), "binary rows carry their flags", binary)
    free = [e for e in exts if arena.LANGS[e].get("free")]
    check(sorted(row["entry"] for row in day3["free"]) == sorted(f"a/octocat/baseline.{e}" for e in free),
          "every esoteric entry is listed as solved", day3["free"])
    check({"entry": "a/octocat/baseline.bf", "name": "baseline", "path": "2000/03/a/octocat/baseline.bf", "lang": "bf",
           "author": "octocat", "author_url": "https://github.com/octocat"} in day3["free"], "an esoteric row", day3["free"])
    ranked, _, solved = board().split("## Day 03")[1].partition("#### Esoteric (solved, not ranked)")
    check("baseline.bf" not in ranked and "a/octocat/baseline.bf" in solved,
          "esoteric entries are listed as solved, never on a board", board())
    check(f"[a/octocat/baseline.cpp]({REPO}/blob/main/2000/03/a/octocat/baseline.cpp)" in board(),
          "entry names link to their source on the origin repo", board())


def tests():
    """tests/ cases gate every kind of entry, `-` skips a part, and changing a test re-checks the part."""
    write("04/input", "4\n")
    write("04/answers", "8\n8\n")
    write_tests("04", {"t3": ("3\n", "6\n-\n"), "t2": ("2\n", "-\n4\n")})
    write("04/tests/lonely.in", "1\n")
    write("04/tests/gen.py", "# writes the cases\n")
    write_entries(GATED)
    code, out = score("2000", "4")
    check(code == 1, "a failed test makes the run exit 1", out)
    verdicts(out, GATED)
    check("04/tests/lonely.in  warning: no lonely.ans" in out, "a test without answers warns", out)
    check("04/tests/gen.py" not in out and "04/tests/t3" not in out, "files in tests/ aren't entries", out)
    passing = [p for p, _, v in GATED if v == "ok"]
    r = results()
    check(sorted(k for k in r if k.startswith("04/")) == sorted(passing), f"records: {sorted(r)}", out)
    digest = {part: r[f"04/{part}/octocat/baseline.c"]["tests"] for part in "ab"}
    check(digest["a"] != digest["b"] and all(r[k]["tests"] == digest[k[3]] for k in passing), "records keep their part's tests digest", r)

    (Y / "04/a/octocat/slow.py").unlink()  # it costs TIMEOUT on every run
    code, out = score("2000", "4")
    verdicts(out, [(p, s, "cached") for p, s, _ in GATED if p in passing])
    write_tests("04", {"t1": ("1\n", "-\n2\n")})
    code, out = score("2000", "4")
    verdicts(out, [(p, s, "cached" if p[3] == "a" else "ok") for p, s, _ in GATED if p in passing])
    r = results()
    check(r["04/a/octocat/baseline.c"]["tests"] == digest["a"] != r["04/b/octocat/baseline.c"]["tests"] != digest["b"],
          "a new part b test changes part b's digest only", r)
    write("04/tests/t3.ans", "7\n-\n")
    code, out = score("2000", "4")
    check("04/a/octocat/baseline.c  FAIL: test t3: wrong answer (got '6', want '7')" in out
          and "04/a/octocat/baseline.c" not in results(), "an entry that fails an edited test loses its record", out)


def interpreters():
    """The esoteric interpreters on their own, and Piet entries at any codel size on RESULTS.md."""
    random.seed(7)
    colours = [bytes(c).hex() for c in arena.PIET] + ["ffffff", "000000"]
    noise = [" ".join(random.choice(colours) for _ in range(40)) for _ in range(40)]
    (TMP / "noise.png").write_bytes(png(noise))
    check(arena.read_png(TMP / "noise.png") == (40, 40, pixels(noise)), "the PNG decoder handles all five filters")
    (TMP / "prog.piet").write_text(emoji(PIET_DOUBLE))
    (TMP / "big.piet").write_text(emoji(PIET_DOUBLE, 3).replace("🔴", "🔴\ufe0f"))
    (TMP / "ragged.piet").write_text("🔴🔴\n🔴\n")
    (TMP / "pizza.piet").write_text("🔴🍕\n")
    for what, call, want in OUTPUTS:
        got = call()
        check(got == want, f"{what}: got {got!r}, want {want!r}")
    for what, call, text in ERRORS:
        check(raises(call, text), f"{what} should raise an EntryError saying {text!r}")

    write("05/input", "21\n")
    write("05/answers", "42\n42\n")
    write("05/a/octocat/baseline.png", png(PIET_DOUBLE))
    write("05/b/octocat/big.png", png(PIET_DOUBLE, scale=3))  # read at codel size 1 it would print 378
    code, out = score("2000", "5")
    check(code == 0 and "05/a/octocat/baseline.png  ok  solved" in out and "05/b/octocat/big.png  ok  solved" in out,
          "Piet entries solve, codel size detected", out)
    check(all(f'<img src="05/{e}" alt="{e}" height="96">' in board() for e in ("a/octocat/baseline.png", "b/octocat/big.png")),
          "every Piet image gets a preview in the esoteric table", board())


def boards():
    """Name words pick the boards and name the entry; authors and the repo link come from git."""
    for entry, picks, label in NAMES:
        check(arena.boards_of(entry) == picks and arena.label_of(entry) == label,
              f"{entry} enters {sorted(arena.boards_of(entry))} as {arena.label_of(entry)!r}, want {sorted(picks)} as {label!r}")
    check(arena.author_cell("octocat") == "[octocat](https://github.com/octocat)"
          and arena.author_link("JonathanGun") == ("JonathanGun", "https://github.com/JonathanGun"),
          "every author folder is a GitHub username, the maintainer's too")
    for remote, url in (("https://github.com/octocat/other.git", "https://github.com/octocat/other"),
                        ("https://gitlab.com/octocat/other.git", ""), ("git@github.com:octocat/selftest-repo.git", REPO)):
        subprocess.run(["git", "-C", str(TMP), "remote", "set-url", "origin", remote], check=True)
        check(arena.origin_url() == url, f"origin {remote} links to {arena.origin_url()!r}, want {url!r}")

    write("06/input", "1\n2\n")
    write("06/answers", "arena-a-2\n")
    write_entries(PICKS)
    code, out = score("2000", "6")
    check(code == 0, "warnings alone exit 0", out)
    verdicts(out, PICKS)
    data = site()
    day6 = data["years"]["2000"]["06"]["a"]
    check([row["name"] for row in day6["bytes"]] == ["golf", "baseline", "long"]
          and [row["entry"] for row in day6["instructions"]] == ["a/octocat/baseline.py"] and "binary" not in day6,
          "entries appear only on the boards they picked", day6)
    check(day6["bytes"][0]["code"] == "print('arena-a-2')" and "code" not in day6["bytes"][2]
          and not any("code" in row for row in day6["instructions"]), "Bytes rows carry their code when under 1000 bytes", day6)
    check("a/octocat/golf_bytes.py" not in board().split("## Day 06")[1].split("#### Source bytes")[0],
          "RESULTS.md follows the same boards", board())
    rows = [row for d in data["years"]["2000"].values() for p in d.values() for b in p.values() for row in b]
    check(data["repo"] == REPO and all(row["author_url"] == f"https://github.com/{row['author']}" and "ai" not in row for row in rows),
          "boards.json links the origin repo and each author's GitHub, with no ai mark", data["repo"])
    check(f"[a/octocat/baseline.py]({REPO}/blob/main/2000/06/a/octocat/baseline.py)" in board(), "RESULTS.md links the source", board())
    readme = TMP / "README.md"  # the galleries: a calendar of the newest year, filled from accepted entries only
    readme.write_text("x\n<!-- gallery:png -->\nold\n<!-- /gallery -->\n<!-- gallery:05ab1e -->\n<!-- /gallery -->\n")
    write("03/a/octocat/golf.05ab1e", "1<2\n")
    recs = {"03/a/octocat/golf.05ab1e": {"bytes": 3}, "03/b/octocat/big.png": {}, "03/a/octocat/old.png": {}}
    (TMP / "2001").mkdir()
    arena.readme_galleries(Y, recs)
    check("old" in readme.read_text(), "an older year leaves README.md alone", readme.read_text())
    (TMP / "2001").rmdir()
    arena.readme_galleries(Y, recs)
    text = readme.read_text()
    check(text.startswith("x\n<!-- gallery:png -->\n<table>") and "old" not in text and text.count("<td") == 50
          and '<img src="2000/03/b/octocat/big.png"' in text and "old.png" not in text
          and "<sub>day 3</sub><br>a <code>1&lt;2</code> <sub>3 B</sub></td>" in text,
          "README.md gets a 25-day calendar per gallery, part b's painting and the escaped 05AB1E code", text)
    readme.unlink()
    (TMP / "cp.vy").write_text("λƛ")
    check(arena.source_bytes(TMP / "cp.vy", "vy") == 2, "a golfing language counts one byte per character")


GROUPS = [basics, reruns, languages, tests, interpreters, boards]


def main(names):
    if unknown := set(names) - {g.__name__ for g in GROUPS}:
        sys.exit(f"no group {' '.join(sorted(unknown))}; the groups: {' '.join(g.__name__ for g in GROUPS)}")
    failed, start = [], time.time()
    for group in GROUPS:
        if names and group.__name__ not in names:
            continue
        print(f"{group.__name__:13}", end="", flush=True)
        t, n = time.time(), CHECKS[0]
        try:
            group()
            print(f"ok    {CHECKS[0] - n:3} checks {time.time() - t:6.1f} s  {group.__doc__}")
        except Exception as e:
            failed.append(group.__name__)
            print(f"FAIL  {CHECKS[0] - n:3} checks {time.time() - t:6.1f} s  {group.__doc__}")
            print(textwrap.indent(str(e) if isinstance(e, Fail) else traceback.format_exc(), "    "))
    for s in SKIPPED:
        print(f"skipped {s}")
    if failed:
        print(f"selftest FAILED in {' '.join(failed)}: {CHECKS[0]} checks, {time.time() - start:.0f} s (temp dir kept: {TMP})")
        return 1
    shutil.rmtree(TMP)
    print(f"selftest ok: {CHECKS[0]} checks, {time.time() - start:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
