# advent-of-code-arena

Advent of Code, but I'm bored because AI can just solve it in a fraction of a second. So I invented more metrics to achieve.

Every AoC puzzle becomes several competitions, each scored by one number where lower
wins: instructions, peak memory, source bytes, compiled binary size. Esoteric languages
(Brainfuck, Brainloller, ChromaCode, Piet, 🅿🅸🅴🆃, Befunge, Aheui, Shakespeare) only have to solve it (Piet should also look
good, a play should read well), so they are listed as solved, not ranked. Entries come from me or an AI (both in my GitHub-username folder, `JonathanGun`), or a
contributor (their GitHub username, by pull request), in any language. Boards are per
day and part, both global and per language.
The repo works unchanged every year: a new December is a new `<year>/` folder.

**The full design is in `docs/design.md`. Read it before changing anything.** The build plan
and its log are in `docs/plan.md`. The steps for each new puzzle day are in `docs/routine.md`.

## Layout

```
score.py                 the runner: one file, Python stdlib only
selftest.py              end-to-end checks for score.py, table-driven
index.html               the website: static page that renders site/boards.json
site/boards.json         generated: every year's ranked boards
site/favicon.*, apple-touch-icon.png, og.png   icons and the link preview image
.github/CONTRIBUTING.md  how to submit an entry
docs/                    design, plan, daily routine, entry rules, measurement research, the Piet write-up
docs/explain/            annotated pictures of entries, <entry path>.svg, drawn by docs/explain/piet.py
.nojekyll                GitHub Pages serves files as they are
<year>/RESULTS.md        generated from results.json, committed
<year>/results.json      raw measurements, committed
<year>/<DD>/input        gitignored
<year>/<DD>/answers      gitignored: line 1 = part a, line 2 = part b
<year>/<DD>/tests/       NAME.in + NAME.ans (answers format, - = none): example-* gitignored, gen.py + random-* committed
<year>/<DD>/<part>/<author>/<name>.<ext>   one entry, e.g. a/JonathanGun/baseline.py, b/JonathanGun/golf_bytes.rs, a/JonathanGun/baseline.png
                         name words split on _; board words (instructions memory bytes binary)
                         pick the boards, none = baseline on every board, the rest name it
```

## Rules that must hold

- Entry contract: read the puzzle input on stdin and print only the answer on stdout.
  Part a and part b are separate entries.
- Never commit `input`, `answers` or `tests/example-*` files. AoC asks players not to share
  inputs, and the examples are puzzle text.
- An entry whose output doesn't match `answers`, or the answer of any test case in its day's
  `tests/` for its part, never appears on a board. Tests stop entries that only work on my
  input: after my solve, save the page's examples as `example-*`, then write a seeded
  `tests/gen.py` answered by my baselines and commit the `random-*` cases it writes.
- Wall time is recorded in RESULTS.md but kept off the site and never ranked, because it is
  noisy. Speed is ranked by instructions executed (Cachegrind).
- Measured entries build and run in one pinned arm64 Linux image, defined by `DOCKERFILE` in
  `score.py`. Instructions are Valgrind Cachegrind's count; memory is the native run's peak
  resident set (`VmHWM`), read by the image's `peak` launcher. Each record keeps the image tag,
  so editing the image re-measures everything. Bash, the golfing languages and the esoteric
  entries run on the host, unmeasured.
- A compiled entry may set its own build flags on its first line (`// build: ...`);
  otherwise `score.py`'s defaults apply. The compiler is fixed per language. Compile
  time is never measured.
- Keep `score.py` a single stdlib-only file.
- The website stays static (GitHub Pages). No server: submissions become pull requests
  through GitHub's editor. The tooling must not cost more of December
  than the puzzles do.
- AI entries are written only after my own solve for that part.
- Contributed code runs on my machine when scored. Review a PR's code, including any
  `// build:` line (compiler flags can run tools), before running `score.py` on it.

## Toolchain on this machine

Docker (OrbStack) runs the scoring image: Debian trixie with gcc/g++ 14 (`.c`, `.cpp`, `.s` arm64
assembly), rustc 1.85, go 1.24, python3 3.13, sqlite3 3.46, perl 5.40, and Valgrind 3.28 built from
source with a patch so Go runs. On the host: python3, /bin/bash 3.2 (`.sh`, Bytes only), and the golfing languages
Vyxal and Jelly (`uv tool`) and 05AB1E (`~/.local/bin/osabie`, built from source; Bytes only),
and shakespearelang (`uv tool`, runs `.spl` entries). Brainfuck, Brainloller, ChromaCode, Piet, 🅿🅸🅴🆃, Befunge and Aheui are
interpreted inside `score.py`.
