# advent-of-code-arena v1: build plan

**Goal:** `score.py` turns every `<year>/<DD>/<part>.<author>[.<tag>].<ext>` entry into
rows on lower-wins boards (scored track) or a Solved line (free track: Brainfuck, Piet)
in a generated `<year>/RESULTS.md`.

**Architecture:** One stdlib-only `score.py`: discover entries, build, run under
`/usr/bin/time -l`, check against `answers`, cache measurements in `results.json`, render
`RESULTS.md`. Brainfuck and Piet run inside `score.py`. One `selftest.py` grows by one
block per milestone. GitHub Pages publishes the generated markdown as the site.

**Spec:** `docs/design.md` (decisions there are settled; this plan only fills "Left to
the builder" and the names the code needs).

## Global constraints

- `score.py` is one file, Python stdlib only. No test framework.
- macOS only: numbers come from `/usr/bin/time -l` ("instructions retired",
  "maximum resident set size", "real").
- Entry contract: puzzle input on stdin, only the answer on stdout. Parts a and b are
  separate entries.
- Scored track: Python, C++, Rust, Go, SQL. Free track: Brainfuck, Piet (checked, never
  measured).
- `input` and `answers` are never committed (already in `.gitignore`), and no program
  output is ever written to a committed file.
- Wall time is shown, never ranked. Compile time is never measured. The compiler is fixed
  per language. Flags come from the entry's `// build:` line or the language default.
- `results.json` records are keyed by entry path and hold the entry file's sha256 and the
  tool version. Only entries with a changed hash or no record are measured, unless
  `--force`. Running one day leaves other days' records alone. `RESULTS.md` is fully
  regenerated from `results.json` every run.
- Commits: one per milestone, subject line only, when you OK it. Creating the GitHub
  repo, pushing and enabling Pages happen only when you say so.

## Decisions this plan makes

These are the builder's calls. Veto any of them before code starts.

1. **Run timeout:** `TIMEOUT = 60` seconds per entry, for both native runs and the
   in-process BF/Piet interpreters. AoC targets about 15 s, so 60 s leaves room for
   Python and for BF running inside a Python interpreter.
2. **Only passing entries get a record.** A failing or pending entry has no record, and
   an entry whose hash changed loses its old record if the new version fails. So
   `results.json` never holds output, and a wrong answer can't reach a board. The cost:
   fixing a typo in `answers` needs `--force`, because cached records aren't re-checked.
3. **`selftest.py` is a separate file.** It copies `score.py` into a temp dir, writes a
   fake year `2000/` beside it, runs `python3 score.py 2000 ...` as a subprocess and
   asserts on exit code, stdout, `results.json` and `RESULTS.md`. `score.py` needs no
   root flag or test mode. To test the timeout, it rewrites `TIMEOUT = 60` to
   `TIMEOUT = 2` in its copy.
4. **Every scored entry is on every board that applies to it:** instructions, peak
   memory and source bytes, plus binary size if compiled. The tag only lets an author
   have several entries in one language; it never chooses a board. So a golf entry also
   shows on Instructions, usually near the bottom.
5. **One table per metric, with two rank columns.** `#` is the global rank and `in lang`
   is the rank inside the entry's language, so each table serves as both the global board
   and every per-language board. Ties share a rank (1, 1, 3). Boards with no rows are
   left out. Values are exact integers with thousands separators. The version column
   only appears on boards the tool affects. Free-track entries go on one Solved line,
   and Piet images are embedded.

   ```
   ## Day 01

   ### Part a

   **Instructions**

   | # | in lang | entry | author | lang | instructions | wall | version |
   |--:|--:|---|---|---|--:|--:|---|
   | 1 | 1 | a.me.fast.cpp | me | cpp | 1,204,331 | 0.00 s | g++-16 (Homebrew GCC 16.1.0) 16.1.0 |
   | 2 | 1 | a.me.sql | me | sql | 21,063,338 | 0.01 s | sqlite3 3.51.0 |
   | 3 | 1 | a.me.py | me | py | 151,951,693 | 0.04 s | Python 3.15.2 |
   | 4 | 2 | a.ai.py | ai | py | 152,003,118 | 0.05 s | Python 3.15.2 |

   **Peak memory** · **Source bytes** · **Binary size** (same shape)

   **Solved, free track:** a.me.bf (me)

   ![a.me.png](01/a.me.png)
   ```
6. **Piet runs on our own interpreter inside `score.py`.** None is installed, and it only
   has to produce the output. It reads PNGs with `zlib`: 8-bit RGB or RGBA only, not
   interlaced. Any other PNG fails with "re-save as 8-bit RGB(A) PNG". The codel size is
   the gcd of every same-colour run length along rows and columns, so big-block images
   work.
7. **C++ compiler:** the highest `g++-NN` in `/opt/homebrew/bin`. That way a Homebrew
   bump next December doesn't break the build.

## Changes after approval (2026-12-01)

- Contributions arrive by pull request. The author is `me` (shown as JonathanGun),
  `ai`, or the contributor's GitHub username, so the entry regex becomes
  `^([ab])\.([A-Za-z0-9-]+)(?:\.(.+))?\.([^.]+)$`. The author column links to each
  GitHub profile, which is the attribution.
- Milestone a also writes `CONTRIBUTING.md` and an MIT `LICENSE`.
- Every entry, not only compiled ones, builds and runs from a copy in
  `build/<year>/<DD>/`. That way no language can open `input` by relative path.

## Review focus

These failure modes are the most likely to bite, and no milestone's main path covers them.
Each one has an assertion in the milestone named.

1. An entry that logs to stderr (the old `log.info` style) must not corrupt the
   measurements. The time report goes to a temp file through `time -o`. (a)
2. `answers` has only line 1 because part b isn't solved yet. Part b entries print
   `pending`, get no record, and pending alone exits 0. (a)
3. A passing entry gets edited into a wrong answer. Its old record is removed and it
   disappears from `RESULTS.md`. (a)
4. A misnamed file in a day folder (`a.py`, `c.me.py`, `a.me.js`) prints a warning
   instead of being skipped silently. `input`, `answers` and `*.md` are exempt. (a)
5. An entry that hangs is killed at `TIMEOUT`, prints FAIL, and the run carries on with
   the next entry. (a)

---

### Milestone a: Python end to end, plus 2026 day 1

**Files:** create `score.py`, `selftest.py`, `README.md`, `2026/01/a.me.py`,
`2026/01/b.me.py`, `2026/01/input`, then `2026/01/answers` (after you confirm), then
generated `2026/results.json` and `2026/RESULTS.md`.

**Interfaces** (later milestones extend these):
- `python3 score.py [year] [day] [--force]`. The year defaults to the current year, the
  day to every `DD` folder, and `1` means `01`. It exits 1 if any entry failed.
- `python3 score.py <entry path>`, e.g. `2026/01/a.me.golf.py`, measures only that entry,
  ignoring the cache. It prints all its numbers, updates its record and regenerates
  `RESULTS.md`. One run yields every metric at once, so there's no per-metric mode.
- `LANGS: dict[str, dict]` maps an extension to `{"build": [...] | None, "run": [...],
  "version": [...]}`. Argv lists use `{src}` and `{bin}` placeholders. Milestone a only
  has `"py": run ["python3", "{src}"], version ["python3", "--version"]`.
- `parse_entry(name: str) -> tuple[str, str, str | None, str] | None` returns
  `(part, author, tag, ext)` from `^([ab])\.(me|ai)(?:\.(.+))?\.([^.]+)$`, or None.
- `measure(cmd: list[str], stdin_path: Path) -> dict` returns
  `{"out", "instructions", "memory", "wall"}`. On a crash, a non-zero exit or a timeout
  it raises `EntryError(msg)`.
- `render(year: str, results: dict) -> str` builds RESULTS.md. Boards come from
  `METRICS = [("instructions", "Instructions"), ("memory", "Peak memory"), ("bytes",
  "Source bytes")]`. A record joins a metric's board when it has that key, so later
  milestones only add keys.
- `results.json` is sorted, `indent=1`, and day, part, author, tag and lang are parsed
  from the key at render time:
  `{"01/a.me.py": {"sha256": "...", "version": "Python 3.15.2", "instructions": 151951693, "memory": 14073856, "wall": 0.04, "bytes": 312}}`
- Each entry prints one stdout line: `01/a.me.py  ok  151,951,693 instr`, `cached`,
  `pending (no answer for part b)` or `FAIL: <reason>`. The reason can be a wrong answer
  (with what it got and what it wanted), an exit code or a timeout.

- [ ] **a1. `score.py`.** Discover the entries, run each one as
  `/usr/bin/time -l -o <tmp> python3 <src> < input`, compare `out.strip()` with the
  matching `answers` line stripped, then do the cache, prune, render and exit-code logic
  described above. `bytes` is `os.path.getsize`.
- [ ] **a2. `selftest.py`.** Fake year `2000`. Answers are tokens like `arena-a-6`, so a
  leak is easy to grep for.
  - Day `01`, input `1\n2\n3\n`:
    - `a.me.py` prints `arena-a-<sum>` and logs to stderr.
    - `a.ai.py` prints the wrong token.
    - `b.me.py` prints `arena-b-<max>`.
    - `a.me.hang.py` sleeps forever.
    - `a.me.js` is a misnamed file.
  - Day `02`: `answers` has line 1 only, and there is one `b.me.py`.

  Assertions:
  - The first run exits 1. Records exist for `01/a.me.py` and `01/b.me.py` only, with
    `instructions > 0`, `memory > 0`, and `bytes` equal to the file size.
  - The run prints a FAIL for `a.ai.py` and for the hanging entry, a warning for
    `a.me.js`, and `pending` for `02/b.me.py`.
  - `RESULTS.md` shows `a.me.py` but not `a.ai.py`. Neither `RESULTS.md` nor
    `results.json` contains `arena-`.
  - A second run prints `cached` for `a.me.py`. With `--force` it doesn't.
  - `score.py 2000/01/a.me.py` prints `ok` (not `cached`) for that entry and mentions no
    other entry.
  - Edit `02/b.me.py` and run `score.py 2000 1`: day 02 is untouched.
  - Make `a.me.py` wrong: its record disappears. Delete `b.me.py`: its record
    disappears.
- [ ] **a3. `README.md`.** Cover the two tracks, the entry contract, file naming, the
  measurements, that wall time is shown but not ranked, how to run `score.py` and
  `selftest.py`, the rule against committing `input` or `answers`, and the rule that AI
  entries come only after my own solve (stated, not enforced).
- [ ] **a4. Migrate day 1.**
  - Convert `1.py` into two files with the logic unchanged (including `N = 3` and the
    stable sort): `a.me.py` sorts with `reverse=True` and `b.me.py` with
    `reverse=False`. Both read `sys.stdin` and `print` the product. Logging and the
    flags go.
  - Copy `1.in` to `2026/01/input`.
  - Cross-check: run the original `1.py` from a scratchpad copy with
    `INPUT_FILENAME`/`IS_PART_TWO` swapped by `sed`, on `1a.test` and `1.in`, and
    compare with the new files. Competitive-Programming-Archive is read, never written.
- [ ] **a5. Show you the two answers and stop.** After you confirm them, write
  `2026/01/answers`, run `python3 score.py 2026`, and show the resulting `RESULTS.md`.
- [ ] **Check:** `python3 selftest.py` passes and `python3 score.py 2026` exits 0.

### Milestone b: C++, Rust, Go, SQL, and the binary-size board

**Interfaces:**
- Compiled entries choose their own flags. A first line `// build: <flags>` replaces
  the language default. The flags are split with `shlex.split`, never run through a
  shell, and the line counts toward source bytes. The compiler, `{src}` and `-o {bin}`
  stay fixed.
- The build works on a copy of the source in `build/<year>/<DD>/`, so `#embed "input"`,
  `include_str!("input")` and `//go:embed input` can't reach the input by relative path.
  That keeps compiled entries on the stdin contract. Every compiled binary then gets
  `strip {bin}`, whatever its flags. A build failure is an `EntryError`.
- `LANGS` gains these entries:
  - `cpp`: `g++-NN {flags} {src} -o {bin}`, default flags `-std=c++23 -O2`.
  - `rs`: `rustc {flags} {src} -o {bin}`, default flags
    `--edition 2024 -C opt-level=3`.
  - `go`: `go build {flags} -o {bin} {src}`, default flags
    `-trimpath "-ldflags=-s -w"`.
  - `sql`: no build, run `sqlite3 -init /dev/null :memory: ".read {src}"`.
    `-init /dev/null` stops a personal `~/.sqliterc` from changing the output format.
  - Version commands: `g++-NN --version` (line 1), `rustc --version`, `go version`,
    `sqlite3 --version` (first field).
- Compiled records gain `binary` (the size of the stripped binary that was actually
  run) and `flags`. The Binary size and Instructions boards get a flags column.

- [ ] **b1. Build step, and a check that stripped binaries still run on Apple silicon.**
  If `strip` breaks the ad-hoc signature, add `codesign -s - -f {bin}` after it. Also
  confirm that `go build file.go` works without a `go.mod`, and that `-init /dev/null`
  prints nothing extra.
- [ ] **b2. README:** the `// build:` line, the default flags, what binary size measures,
  and how a SQL entry reads its input (`readfile('/dev/stdin')`, which works because
  `score.py` always redirects from a file).
- [ ] **Check (selftest block):** day `03`, input `1\n2\n3\n`, answer `arena-a-6`.
  - It has `a.me.cpp` (with `<bits/stdc++.h>`), `a.me.rs` and `a.me.go`, each summing
    the input. It also has `a.me.sql` =
    `SELECT 'arena-a-' || length(readfile('/dev/stdin'));`, which gives 6 only if it
    really read stdin.
  - `a.me.tiny.cpp` starts with `// build: -std=c++23 -Os`.
  - `a.me.broken.cpp` doesn't compile, and `a.me.embed.rs` uses `include_str!("input")`.
  - The five good entries pass. The compiled records have `binary > 0`, and
    `a.me.tiny.cpp` has `flags == "-std=c++23 -Os"`. The SQL record has no `binary`.
  - The Binary size board has 4 rows. In the Instructions board, `in lang` runs 1, 2 for
    the two C++ entries.
  - `a.me.broken.cpp` and `a.me.embed.rs` print FAIL and get no records, and the run
    continues.

### Milestone c: Brainfuck (free track)

**Interfaces:**
- `run_bf(code: str, stdin: bytes) -> bytes` returns stdout.
  - Cells are 8-bit and wrap. The tape is unbounded to the right.
  - `<` past cell 0, or unbalanced brackets, raise `EntryError`.
  - `,` at EOF sets the cell to 0.
  - The clock is checked against `TIMEOUT` every 2^20 loop iterations.
- `.bf` and `.png` are the free track. Their records hold only `sha256` and `version`
  (here `"score.py bf 1"`). `render` lists them on the Solved line under each day and
  part, never on a board.

- [ ] **c1. Interpreter, free-track records and the Solved line.**
- [ ] **c2. README:** the free track, and the BF semantics above word for word.
- [ ] **Check (selftest block):** unit asserts that import `score`:
  - `run_bf("-.", b"") == b"\xff"`
  - `run_bf(",.", b"") == b"\x00"`
  - `run_bf("<", b"")` and `run_bf("[", b"")` raise `EntryError`.

  End to end, day `04` has `a.me.bf` = `print 42\n++++++++[>++++++<-]>++++.--.` with
  answer `42`. It shows on the Solved line and on no board.

### Milestone d: Piet (free track)

**Interfaces:**
- `read_png(path: Path) -> tuple[int, int, list[tuple[int, int, int]]]` returns
  `(width, height, row-major RGB)`.
- `run_piet(w: int, h: int, px: list, stdin: bytes) -> bytes`. It finds the codel size
  (decision 6) and follows the standard spec, with white sliding as in npiet (the 2008
  spec rule). These choices decide whether an entry solves:
  - A colour outside the 20 Piet colours raises `EntryError` naming the pixel.
  - `in(char)` and `in(number)` at EOF are ignored, like any command that can't be
    performed. Programs can push a sentinel to detect EOF.
  - `div` is floor division. `mod` takes the divisor's sign. Dividing by zero is
    ignored.
- `.png` records hold `sha256` and `version` (`"score.py piet 1"`). The Solved line
  embeds the image, e.g. `![a.me.png](05/a.me.png)`.

- [ ] **d1. PNG reader, codel-size detection and interpreter.**
- [ ] **d2. README:** the Piet rules above, and that beauty is judged by eye.
- [ ] **Check (selftest block):** `selftest.py` gets a 10-line PNG writer (zlib + struct,
  filter 0) and draws this 6x2 program into day `05`, with input `21\n` and answer `42`
  for both parts:

  ```
  row 0: FFC0C0 0000C0 0000C0 C0C0FF C000C0 C0C0FF
  row 1: 000000 000000 000000 000000 C0C0FF C0C0FF
  ```

  The path runs `in(number)` → `push 2` → `mul` → `out(number)`, and the light-blue L
  shape then traps the pointer.
  - `a.me.png` is the image at codel size 1.
  - `b.me.big.png` is the same image with every pixel drawn as a 3x3 block. Read with
    codel size 1, it would push 18 instead of 2 and print 378, so a pass proves codel
    detection.
  - Both must solve, and `RESULTS.md` must embed both.

### Milestone e: GitHub Pages

This replaces the AI attempts milestone. AI attempts was dropped as a metric on
2026-12-01, and `ai` entries share the boards with `me` entries through the author
column. If you want the model recorded, put it in the tag, e.g. `a.ai.opus.py`.

The site is the generated markdown, which GitHub Pages' built-in Jekyll renders from
`main` at the repo root. There's no HTML generator and no Actions workflow.

**Files:** create `_config.yml` and generated `index.md`, and modify `score.py`.

**Interfaces:**
- `_config.yml`: `theme: jekyll-theme-cayman`, and
  `exclude: [docs, build, score.py, selftest.py, AGENTS.md, CLAUDE.md]`.
- Every run also rewrites the root `index.md`: a title, one link per year that has a
  `RESULTS.md` (newest first), and a link to `README.md` for the rules.
- In `RESULTS.md`, each entry name links to its source at
  `REPO_URL/blob/main/<year>/<DD>/<entry>`, with
  `REPO_URL = "https://github.com/JonathanGun/advent-of-code-arena"`. That gives syntax
  highlighting and history for free.
- Each Piet image renders as
  `<img src="05/a.me.png" alt="a.me.png" width="W" style="image-rendering: pixelated">`.
  `W` is the image width times the largest integer scale that keeps it at or under
  320 px, so codels stay crisp squares. github.com drops the style but still shows the
  image.

- [ ] **e1. `_config.yml`, the `index.md` generation, entry links and the Piet `<img>`.**
- [ ] **e2. Publish, when you say so.** Run
  `gh repo create JonathanGun/advent-of-code-arena --public --source . --push`, then
  enable Pages from `main` and `/`. The site will be at
  `https://jonathangun.github.io/advent-of-code-arena/`.
- [ ] **Check (selftest block):**
  - `index.md` links `2000/RESULTS.md`.
  - `RESULTS.md` holds `/blob/main/2000/01/a.me.py`.
  - The day 05 `a.me.png` renders with `image-rendering: pixelated` and `width="318"`
    (6 px times 53).
  - After the first push, by hand: the home page lists 2026, a board renders, an entry
    link opens its code, and the Piet image is crisp.

- 2026-12-01: the site became a static `index.html` reading a generated `boards.json` (tabs, season dropdown, language filter), replacing the Jekyll markdown site of milestone e. `index.md` and `_config.yml` are gone.
