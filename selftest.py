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


def check(cond, msg, out=""):
    if not cond:
        sys.exit(f"FAIL: {msg}\n--- score.py output ---\n{out}\n(temp dir kept: {TMP})")


# ---------------------------------------------------------------- a: Python end to end
write("01/input", "1\n2\n3\n")
write("01/answers", "arena-a-6\narena-b-3\n")
write("01/a.me.py", "import sys\nnums = [int(s) for s in sys.stdin]\n"
                    "print('debug noise 123456789 instructions retired', file=sys.stderr)\n"
                    "print(f'arena-a-{sum(nums)}')\n")
write("01/a.ai.py", "print('arena-a-7')\n")
write("01/b.me.py", "import sys\nprint(f'arena-b-{max(int(s) for s in sys.stdin)}')\n")
write("01/a.me.hang.py", "import time\ntime.sleep(1000)\n")
write("01/a.me.js", "console.log(1)\n")
write("02/input", "5\n")
write("02/answers", "arena-a-5\n")  # part b not solved yet
write("02/a.me.py", "print('arena-a-5')\n")
write("02/b.me.py", "print('arena-b-5')\n")

code, out = score("2000")
check(code == 1, "a failing entry should make the run exit 1", out)
r = results()
check(set(r) == {"01/a.me.py", "01/b.me.py", "02/a.me.py"}, f"records: {sorted(r)}", out)
for key, rec in r.items():
    check(rec["instructions"] > 0 and rec["memory"] > 0, f"{key} numbers", out)
    check(rec["bytes"] == (Y / key).stat().st_size, f"{key} bytes", out)
check(r["01/a.me.py"]["instructions"] != 123456789, "entry stderr leaked into the time report", out)
check("01/a.ai.py  FAIL: wrong answer" in out, "wrong answer reported", out)
check("01/a.me.hang.py  FAIL: timed out" in out, "hang killed at TIMEOUT", out)
check("01/a.me.js  warning" in out, "misnamed file warned", out)
check("02/b.me.py  pending" in out, "missing answer is pending", out)
check("a.me.py" in board() and "a.ai.py" not in board(), "board shows passing entries only", board())
check("[JonathanGun](https://github.com/JonathanGun)" in board(), "author credited", board())
for text in (board(), (Y / "results.json").read_text()):
    check("arena-" not in text, "an answer leaked into a committed file", text)
(Y / "01/a.me.hang.py").unlink()  # it costs TIMEOUT on every run

code, out = score("2000")
check("01/a.me.py  cached" in out, "unchanged entry is cached", out)
code, out = score("2000", "--force")
check("01/a.me.py  ok" in out, "--force re-measures", out)
code, out = score("2000/01/a.me.py")
check("01/a.me.py  ok  instructions" in out and "b.me.py" not in out, "single-entry mode", out)

sha02 = results()["02/a.me.py"]["sha256"]
write("02/a.me.py", "print('arena-a-5')  # edited\n")
score("2000", "1")
check(results()["02/a.me.py"]["sha256"] == sha02, "scoring day 1 left day 2 alone")
code, out = score("2000", "2")
check(code == 0, "pending alone exits 0", out)
check(results()["02/a.me.py"]["sha256"] != sha02, "edited entry re-measured", out)

write("01/a.me.py", "print('arena-a-0')\n")
score("2000")
check("01/a.me.py" not in results() and "a.me.py" not in board().split("## Day 02")[0],
      "an entry edited into a wrong answer loses its record", board())
(Y / "01/b.me.py").unlink()
score("2000")
check("01/b.me.py" not in results(), "a deleted entry loses its record")

shutil.rmtree(TMP)
print("selftest ok")
