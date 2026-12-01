#!/usr/bin/env python3
"""advent-of-code-arena runner.

    python3 score.py [year] [day] [--force]   score a year (default: this year), or one day
    python3 score.py <entry path>             re-measure one entry, e.g. 2026/01/a.me.py

Python stdlib only. macOS only: the numbers come from `/usr/bin/time -l`.
"""
import datetime
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TIMEOUT = 60  # seconds per entry
BUILD_TIMEOUT = 300  # compile time is never measured, only bounded
# Instruction counts wobble a few percent run to run (startup, page faults), and noise only
# ever adds. ponytail: min of 3 runs; raise RUNS if close ranks flip between re-measures.
RUNS = 3
OWNER = "JonathanGun"  # the GitHub user behind the `me` author
ENTRY = re.compile(r"^([ab])\.([A-Za-z0-9-]+)(?:\.(.+))?\.([^.]+)$")
BUILD_LINE = re.compile(r"^\s*//\s*build:(.*)$")  # first line of a compiled entry
# Highest Homebrew g++-NN, so next December's GCC bump needs no edit here.
GXX = max(glob.glob("/opt/homebrew/bin/g++-[0-9]*"), key=lambda p: int(p.rsplit("-", 1)[1]), default="g++")

LANGS = {
    # A random hash seed alone moves a Python run's instruction count by ~10%.
    "py": {"name": "Python", "run": ["python3", "{src}"], "version": ["python3", "--version"],
           "env": {"PYTHONHASHSEED": "0"}},
    "cpp": {"name": "C++", "build": [GXX, "{flags}", "{src}", "-o", "{bin}"], "flags": "-std=c++23 -O2",
            "run": ["{bin}"], "version": [GXX, "--version"]},
    "rs": {"name": "Rust", "build": ["rustc", "--crate-name", "entry", "{flags}", "{src}", "-o", "{bin}"],
           "flags": "--edition 2024 -C opt-level=3", "run": ["{bin}"], "version": ["rustc", "--version"]},
    "go": {"name": "Go", "build": ["go", "build", "{flags}", "-o", "{bin}", "{src}"],
           "flags": '-trimpath "-ldflags=-s -w"', "run": ["{bin}"], "version": ["go", "version"]},
    "sql": {"name": "SQL", "run": ["sqlite3", "-init", "/dev/null", ":memory:", ".read '{src}'"],
            "version": ["sqlite3", "--version"], "vfmt": lambda s: "sqlite3 " + s.split()[0]},
    # Free track: checked, never measured (the numbers would describe our interpreter).
    "bf": {"name": "Brainfuck", "free": True, "version": "score.py bf 1",
           "interp": lambda path, stdin: run_bf(path.read_text(errors="replace"), stdin)},
}

# (record key, board title, extra columns shown when any row on the board has them)
METRICS = [
    ("instructions", "Instructions", ["wall", "flags", "version"]),
    ("memory", "Peak memory (bytes)", ["version"]),
    ("bytes", "Source bytes", []),
    ("binary", "Binary size (bytes)", ["flags", "version"]),
]


class EntryError(Exception):
    pass


# ---------------------------------------------------------------- free track interpreters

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


def run_entry(src, ext, stdin_path, work):
    """Copy the entry into work/ and run it from there, so `input` isn't reachable by a relative path."""
    if "interp" in LANGS[ext]:  # free track: our own interpreter, nothing measured
        return LANGS[ext]["interp"](src, stdin_path.read_bytes()).decode(errors="replace"), {}
    work.mkdir(parents=True, exist_ok=True)
    copy = work / src.name
    shutil.copyfile(src, copy)
    binary, flags = build(copy, ext, work) if "build" in LANGS[ext] else (None, None)
    cmd = expand(LANGS[ext]["run"], src=copy.name, bin=binary)
    runs = [measure(cmd, stdin_path, work, LANGS[ext].get("env")) for _ in range(RUNS)]
    if len({out for out, _ in runs}) > 1:
        raise EntryError("output differs between runs")
    out = runs[0][0]
    rec = {k: min(r[k] for _, r in runs) for k in ("instructions", "memory", "wall")}
    rec["bytes"] = src.stat().st_size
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
    for src in sorted(day_dir.iterdir()):
        name = src.name
        if not src.is_file() or name in ("input", "answers") or name.startswith(".") or name.endswith(".md"):
            continue
        m = ENTRY.match(name)
        if not m or m[4] not in LANGS:
            print(f"{day}/{name}  warning: not an entry, want <a|b>.<author>[.<tag>].<ext>"
                  f" with ext one of: {' '.join(LANGS)}")
            continue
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
            out, rec = run_entry(src, m[4], stdin_path, year_dir.parent / "build" / year_dir.name / day)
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


# ---------------------------------------------------------------- RESULTS.md

def parse_key(key):
    day, name = key.split("/")
    part, author, tag, ext = ENTRY.match(name).groups()
    return day, part, author, ext


def author_cell(author):
    if author == "ai":
        return "ai"
    user = OWNER if author == "me" else author
    return f"[{user}](https://github.com/{user})"


def cell(col, rec):
    v = rec.get(col, "")
    if col == "wall":
        return f"{v:.2f} s"
    v = str(v).replace("|", "\\|")
    return f"`{v}`" if col == "flags" and v else v


def render_board(metric, title, extras, board):
    board.sort(key=lambda kr: (kr[1][metric], kr[0]))
    cols = [c for c in extras if any(c in rec for _, rec in board)]
    lines = [f"**{title}**", "",
             "| # | in lang | entry | author | lang | " + " | ".join([title.split(" (")[0].lower()] + cols) + " |",
             "|--:|--:|---|---|---|--:|" + "".join("--:|" if c == "wall" else "---|" for c in cols)]
    for key, rec in board:
        day, part, author, ext = parse_key(key)
        v = rec[metric]
        rank = 1 + sum(r[metric] < v for _, r in board)
        in_lang = 1 + sum(r[metric] < v for k, r in board if parse_key(k)[3] == ext)
        row = [str(rank), str(in_lang), key.split("/")[1], author_cell(author), LANGS[ext]["name"], f"{v:,}"]
        lines.append("| " + " | ".join(row + [cell(c, rec) for c in cols]) + " |")
    return lines + [""]


def render(year, results):
    lines = [f"# Advent of Code {year}", "",
             "Generated by `score.py` from `results.json`, so don't edit it by hand. Lower wins on every",
             "board. `#` ranks across all languages, `in lang` within the entry's language. Wall time",
             "is shown but never ranked. Every number comes from the maintainer's machine (macOS on",
             "Apple silicon) through `/usr/bin/time -l`, on the maintainer's puzzle input.", ""]
    groups = {}
    for key, rec in results.items():
        day, part, _, _ = parse_key(key)
        groups.setdefault((day, part), []).append((key, rec))
    if not groups:
        lines += ["No solved entries yet.", ""]
    shown_day = None
    for day, part in sorted(groups):
        if day != shown_day:
            lines += [f"## Day {day}", ""]
            shown_day = day
        lines += [f"### Part {part}", ""]
        for metric, title, extras in METRICS:
            board = [kr for kr in groups[day, part] if metric in kr[1]]
            if board:
                lines += render_board(metric, title, extras, board)
        free = sorted(k for k, _ in groups[day, part] if LANGS[parse_key(k)[3]].get("free"))
        if free:
            lines += render_free(free)
    return "\n".join(lines).rstrip() + "\n"


def render_free(keys):
    """The free track has no board: one Solved line."""
    items = []
    for key in keys:
        _, _, author, ext = parse_key(key)
        items.append(f"{key.split('/')[1]} ({LANGS[ext]['name']}, {author_cell(author)})")
    return ["**Solved, free track:** " + " · ".join(items), ""]


# ---------------------------------------------------------------- main

def main(argv):
    force = "--force" in argv
    args = [a for a in argv if a != "--force"]
    only = None
    if len(args) == 1 and Path(args[0]).is_file():
        only = Path(args[0]).resolve()
        year_dir, days, force = only.parent.parent, [only.parent.name], True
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
    (year_dir / "RESULTS.md").write_text(render(year_dir.name, results))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
