# advent-of-code-arena: design

Repo name: `advent-of-code-arena` (the maintainer's pick).
GitHub description: "Advent of Code, but I'm bored because AI can just solve it in fraction of seconds. So I invented more metrics to achieve" (the maintainer's wording, updated 2026-12-01).

## Intent

The maintainer solves Advent of Code every year. Beyond solving it themselves, they want each
puzzle to become several competitions, every one scored by a single number that is
pushed down (or up): their own solution, an AI's solution, the fastest per language and
overall, the shortest per language and overall. Absurd entries (Brainfuck, Piet) form a
second, esoteric track: they only have to solve the puzzle, with no number to push. The repo must work unchanged next year: a new
December means a new year folder and nothing else.

## Goals

- Every entry is tagged with author (a GitHub username: `JonathanGun` for the maintainer and the AI, or the
  contributor's), language, day and part.
- An entry only counts if its output matches the accepted answer. Added 2026-12-02 at the maintainer's
  request, because golf and speed entries leaned on facts of their one input: it must also pass the
  day's test cases in `tests/`, the puzzle page's examples (gitignored) and generated inputs
  (committed, with their `gen.py`).
- Two tracks (changed 2026-12-01 at the maintainer's request):
  - **Scored track:** Python, C, C++, Rust, Go, Assembly, SQL. Boards per day and part, per metric: one
    global (all languages) and one per language. All authors share the same
    boards, with an author column.
  - **Esoteric** (first called the free track): Brainfuck, Brainloller, ChromaCode, Piet, 🅿🅸🅴🆃, Befunge, Aheui, Shakespeare. No metric and no board: a correct entry is listed
    as solved. For Piet the aim is a beautiful image (symmetry and so on), judged by eye,
    so `RESULTS.md` embeds the image. For Brainfuck the aim is just to solve it.
- Metrics in v1 (scored track only):

| Metric | How it is measured | Better | Applies to |
|---|---|---|---|
| Instructions | Valgrind Cachegrind's `I refs` (instructions executed on a simulated arm64 CPU) | lower | every scored-track entry |
| Peak memory | `VmHWM` of a native run, read at exit by the image's `peak` launcher | lower | same as above |
| Wall time | the same native run, timed by `peak` | in RESULTS.md only: not on the site, not ranked (too noisy) | same as above |
| Source bytes | exact file size, no trimming | lower | text entries |
| Binary size | size of the binary from the entry's build, after a final `strip` | lower | compiled languages (C, C++, Rust, Go, Assembly) |

Instruction counts turned out less steady than assumed (measured 2026-12-01). An empty
program varies by a few million instructions run to run, the first run after a build is
higher, and Python's random hash seed alone moved a 6.6-billion-instruction run by 11%
(0.6% with the seed fixed). So `score.py` fixes `PYTHONHASHSEED=0`, runs each entry
3 times and keeps the lowest instructions, memory and wall time, since noise only adds.

Changed 2026-12-02 at the maintainer's request, after the research in
[measurement-research.md](measurement-research.md): macOS's counter includes kernel
instructions, grows with run time and with the size of the environment, and charged every
native program ~12M instructions of dyld startup. No hypervisor on Apple silicon exposes the
CPU's counters, so Docker can't run `perf` either. Measured entries now build and run in one
pinned `linux/arm64` image defined in `score.py` (base image by digest, apt from the Debian
snapshot that image came from, Valgrind 3.28.0 by checksum):

- Instructions are Cachegrind's count on a simulated CPU: the same on every run and every
  machine for single-threaded code, with the loader counted and the kernel not. An empty C
  program is ~93K, an empty Python ~34M.
- Valgrind carries a two-line patch: Go on arm64 writes a new stack frame before it moves the
  stack pointer (`runtime.getproccount`'s frame is 8 KB), and stock Valgrind grows the stack
  only for faults at or above it, so every Go program crashed. A crashed run still prints a
  count, so `score.py` trusts a count only with exit code 0 and the right answer.
- Memory can't be simulated, so it stays a native run. Linux carries `ru_maxrss` across
  `exec`, so `wait4` would report the launcher's own peak; `peak` reads the child's `VmHWM`
  through ptrace as it exits instead. A static no-libc program reads 8 KiB.
- Every run gets the same environment (`PATH`, `HOME`, `LANG` and the language's seeds), no
  network, and stdin as an unlinked regular file.
- Each record stores the image tag (a hash of the Dockerfile text), so changing the image
  re-measures everything instead of mixing two machines on one board.
- The x86_64 entries that skipped dyld under Rosetta were removed: their trick doesn't exist
  on Linux, and x86 instruction counts would need their own image and board.

Esoteric entries are not measured: instructions and memory would measure the
interpreter, not the entry. AI attempts was dropped as a metric on 2026-12-01.

## Non-goals

- A hosted leaderboard or an automated submission pipeline. Others may submit entries by
  pull request (added 2026-12-01): the maintainer reviews the code, scores it on their own
  machine and input, and commits the results. Each entry is credited by GitHub username
  in the author column.
- Fetching inputs automatically. Paste them in by hand.
- Migrating past years from Competitive-Programming-Archive.
- A web framework or build step for the site. Changed 2026-12-01 at the maintainer's request:
  the rendered markdown read as unstructured, so the site is one static `index.html`
  (minimal, greyscale; season dropdown defaulting to the latest year, day and part pickers,
  one tab per board showing its best value, an esoteric tab, a language filter) that renders a `boards.json` written by `score.py`. Ranking stays in
  `score.py`; the page only displays. `RESULTS.md` stays for reading on GitHub.
- A server, ever (decided 2026-12-01, the maintainer's core decision). The site stays static on
  GitHub Pages. Its submit form only builds the file name and opens GitHub's own editor
  (`/new/main?filename=...&value=...`), which forks the repo and opens a pull request. Nothing
  in the browser is trusted: the answer is checked when the maintainer runs `score.py` on
  their input after reading the code. A GitHub Action could do that check later, but only
  when they trigger it by hand after review (the input stays a secret, and PR code must not
  run next to secrets unread). Profiles (`#@name`) and achievements are computed in the
  page from `boards.json`.

## Anti-goals (failure even if it technically works)

- The tooling costs more of December than the puzzles do. One runner file, stdlib only.
- A wrong answer shows up on a board.
- An input or answer file gets committed. AoC asks players not to share inputs.
- Ranking by wall-clock time, which changes run to run.

## Constraints

- A Mac on Apple silicon running OrbStack. Measured entries run in the `linux/arm64` scoring
  image; Bash, the golfing languages and Shakespeare run on the Mac, unmeasured.
- Day count per year is not fixed (2025 had 12). The runner reads whatever day folders exist.

## Approaches considered

1. **One Python runner script plus a generated `RESULTS.md` per year.** Fits the maintainer's existing
   Python habit, no infrastructure, and next year needs nothing new. **Picked** (my call:
   they asked to wrap up and handed over the how).
2. **Make targets in the style of the CP archive Makefile.** Fine for building, awkward
   for parsing `time` output and writing tables. Rejected.
3. **Hosted leaderboard with submissions.** Only needed if others compete. Rejected for
   solo.

## Decided design

**Repo layout**

```
advent-of-code-arena/
  README.md        what the arena is, the boards and the quick start
  docs/entries.md  rules for each language, how an entry is measured
  score.py         the runner, stdlib only
  index.html       the website: static, renders site/boards.json
  site/boards.json generated: every year's ranked boards
  2026/
    RESULTS.md     generated, committed
    01/
      input        gitignored
      answers      gitignored: line 1 = part a, line 2 = part b
      a/
        JonathanGun/baseline.py     part a, my solution
        JonathanGun/golf_bytes.py   part a, my golf variant, on the Bytes board only
        JonathanGun/opus.py         part a, AI solution
        JonathanGun/baseline.bf
        JonathanGun/baseline.png    Piet
      b/
        JonathanGun/baseline.rs
```

- Entry path: `<part>/<author>/<name>.<ext>` inside the day folder (first a flat
  `<part>.<author>[.<tag>].<ext>`, see below). Language comes from the extension.
  The tag allows several entries per author and language (a fast one and a golf one).
  Changed 2026-12-01 at the maintainer's request: entries pick their boards, so a golf entry
  doesn't clutter Instructions. Tag words are split on `_`; words that name a board
  (`instructions`, `memory`, `bytes`, `binary`) pick it, and an entry naming none is a
  baseline on every board. The remaining words are the entry's name on the site. Every
  metric is still measured and stored; the pick only decides where it is listed.
  Changed again 2026-12-01 at the maintainer's request, because one flat folder per day got long:
  the path is now `<part>/<author>/<name>.<ext>` inside the day folder. The old tag became
  the file name (`baseline` when it has no other words), and a contributor's PR touches only
  their own author folders.
- Contract: every entry reads the puzzle input on stdin and prints only the answer
  on stdout. Part a and part b are separate entries.
- The language table (extension → compiler, default flags, run command) is a dict inside
  `score.py`. A compiled entry may replace the default flags with its own first line,
  e.g. `// build: -std=c++23 -Os`. Changed 2026-12-01: flags are part of the challenge,
  because with fixed flags binary size mostly measures the language runtime. The line
  counts toward source bytes, and the flags used are shown on the boards. The compiler
  stays fixed per language. Compile time is never measured.
- `answers` holds what the AoC site accepted. The maintainer fills it in after submitting.
- Runner usage: `score.py [year] [day]`. With no arguments it runs the current year,
  every day. For each entry it builds, runs, checks the answer and measures.
  `score.py <entry path>` measures just that entry, always fresh, and prints all its
  numbers, for iterating on one entry.
- Stored results (my call, settled after the builder review): raw measurements live in
  a committed `<year>/results.json`, one record per entry, keyed by entry path and
  holding a hash of the entry file plus the tool version used. A run measures only
  entries whose file hash changed or that have no record yet, unless `--force` is given.
  Running one day leaves the other days' records alone. `RESULTS.md` is always fully
  regenerated from `results.json`. This keeps reruns fast (Brainfuck through a Python
  interpreter is slow) and keeps `RESULTS.md` from changing because of run-to-run noise.
- Tool versions are stored per record, not in one header, because a compiler upgrade
  mid-December would make a single header wrong. `RESULTS.md` shows each entry's version.
- Brainfuck semantics: 8-bit wrapping cells, tape unbounded to the right, EOF reads 0.
  The interpreter lives in `score.py`.
- Piet: any codel size. The interpreter works it out from the image.
- SQL is the wrong-tool language (added 2026-12-01): plain-text `.sql` run by the
  `sqlite3` CLI, so nothing to install. The entry reads the input
  with `readfile('/dev/stdin')`. Integers are 64-bit, and recursive CTEs make it a full
  language. It runs natively, so it is measured like Python and sits on the scored
  boards. Picked over jq, whose math is in doubles and can silently round answers past
  2^53, and over a spreadsheet, whose text format (`.fods`) needs LibreOffice installed.
- AI entries: no note file and no attempt count (dropped 2026-12-01). The model can go in
  the name, e.g. `a/JonathanGun/opus_bytes.py`. The maintainer runs the AI only after their own solve, so
  it can't spoil theirs. This rule goes in the README and is not enforced.
- Authors on the site (changed 2026-12-01 at the maintainer's request): `me` and `ai` both show as
  joegun and link to github.com/JonathanGun; AI entries keep a small `ai` mark. File names
  keep `me` and `ai`, and `joegun` is reserved for contributors.
- One author folder (changed 2026-12-02 at the maintainer's request): `me` and `ai` merged into
  `JonathanGun`. Every author folder is a GitHub username, so `score.py` hardcodes no owner (the repo
  link comes from the git remote) and the site has no `ai` mark. The AI-after-my-solve rule still holds.
- Bash and Perl (added 2026-12-01 for the Bytes board). Bash enters Bytes only, because
  a pipeline's work happens in other processes (measured on macOS: 51M counted for a
  pipeline whose Python stage alone retires 1.7B). It still runs on the Mac's `/bin/bash`
  with the Mac's command-line tools. Perl runs in the scoring image.
- Esoteric (renamed from "free track" 2026-12-01 at the maintainer's request; the code keeps the
  `free` key). Added the same day, also at their request: Befunge-93 (interpreted in
  `score.py`, unbounded cells, `p`/`g` anywhere), 🅿🅸🅴🆃 (Piet in emoji, so a program can be
  pasted as text; read into the Piet interpreter at codel size 1, since detecting the codel
  size could misread a program whose runs all happen to be even), and Shakespeare (on
  shakespearelang, run once and not measured, like the others). Whitespace was declined (not
  interesting) and Lean too (a 1 GB toolchain). Piet++ has no interpreter and an unfinished
  spec, so it waits.
- Board rows (changed 2026-12-01 at the maintainer's request): rows start collapsed and a click
  expands them; the entry name no longer opens GitHub, an explicit "source ↗" link in the
  expanded row does.
- All-rounder board (added 2026-12-01, the maintainer picked the formula from a table of 13): the
  geometric mean of instructions, memory and source bytes, each divided by the best among the
  eligible entries of that part. Scale-free, and a 10% cut in any metric counts the same, so it
  keeps rewarding improvement. Binary is left out so interpreted languages enter. It lists every
  entry with all three numbers, whatever boards its name picks. One formula for every day, not
  one per puzzle, so it can't be tuned after seeing the entries.
- Tabs (changed 2026-12-01 at the maintainer's request): Esoteric (the landing tab), Bytes, Instructions,
  Memory, Binary, All-rounder. Changing tab clears the language filter. Bytes shows cards with the code on them, short code drawn big, to show off the
  absurdity. Clicking a Bytes or Esoteric card opens a viewer with the whole entry.
- Golfing languages (added 2026-12-01 at the maintainer's request, after the Bash golf reached
  36/33 bytes): Vyxal, Jelly and 05AB1E, Source bytes only. Files are UTF-8 (readable on
  GitHub, pasteable in the submit form), and Source bytes counts characters, i.e. the size in
  the language's one-byte code page, as golf sites score them. `score.py` holds the three code
  pages and fails a character outside them. Jelly takes input from an argument it passes
  to `eval()`, so the runner hands it stdin as a Python string literal. The website shows the
  code of every Source bytes entry under 1000 bytes on the board, so padded or suspicious
  golf entries are visible at a glance (the maintainer's request).
- The maintainer's 2026 day 1 (`Competitive-Programming-Archive/adventofcode/2026/1.py`,
  untracked there) moves to the new repo as `2026/01/a/JonathanGun/baseline.py` /
  `b/JonathanGun/baseline.py`, converted to the stdin/stdout contract.

## Left to the builder

- Piet interpreter: use an existing one or write a small one. It only has to produce the
  output.
- Exact layout of the `RESULTS.md` tables.
- Run timeout per entry.

## Ideas parked for later

Distinct characters used, token count, the largest generated input solved in 1 second,
time from puzzle unlock, wrong submissions, solving at compile time, other esolangs
(ChromaCode, a colour-image language with number input and memory, looked like the best next
pick in a survey of esolangs.org's 2D languages), more wrong-tool solutions (spreadsheet, regex,
TypeScript types; SQL made it into v1), and a board across all years.
