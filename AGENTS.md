# advent-of-code-arena

Advent of Code, but I'm bored because AI can just solve it in fraction of seconds. So I invented more metrics to achieve

Every AoC puzzle becomes several competitions, each scored by one number where lower
wins: instructions, peak memory, source bytes, compiled binary size. Esoteric languages
(Brainfuck, Brainloller, ChromaCode, Piet, 🅿🅸🅴🆃, Befunge, Aheui, Shakespeare) only have to solve it (Piet should also look
good, a play should read well), so they are listed as solved, not ranked. Entries come from me (`me`), an AI (`ai`), or a
contributor (their GitHub username, by pull request), in any language. Boards are per
day and part, both global and per language.
The repo works unchanged every year: a new December is a new `<year>/` folder.

**The full design is in `docs/design.md`. Read it before changing anything.** The repo is
empty apart from these docs. The next step is a build plan made from the design, then
the runner.

## Layout

```
score.py                 the runner: one file, Python stdlib only
index.html               the website: static page that renders boards.json
favicon.*, apple-touch-icon.png, og.png   icons and the link preview image
boards.json              generated: every year's ranked boards
.nojekyll                GitHub Pages serves files as they are
<year>/RESULTS.md        generated from results.json, committed
<year>/results.json      raw measurements, committed
<year>/<DD>/input        gitignored
<year>/<DD>/answers      gitignored: line 1 = part a, line 2 = part b
<year>/<DD>/<part>/<author>/<name>.<ext>   one entry, e.g. a/me/baseline.py, b/ai/golf_bytes.rs, a/ai/baseline.png
                         name words split on _; board words (instructions memory bytes binary)
                         pick the boards, none = baseline on every board, the rest name it
```

## Rules that must hold

- Entry contract: read the puzzle input on stdin and print only the answer on stdout.
  Part a and part b are separate entries.
- Never commit `input` or `answers` files. AoC asks players not to share inputs.
- An entry whose output doesn't match `answers` never appears on a board.
- Wall time is recorded in RESULTS.md but kept off the site and never ranked, because it is
  noisy. Speed is ranked by instructions retired.
- Measurements come from macOS `/usr/bin/time -l` ("instructions retired",
  "maximum resident set size", "real"). macOS only for now.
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

python3, Homebrew GCC (`g++-NN`, Apple clang lacks `<bits/stdc++.h>`), Apple clang (`/usr/bin/cc`, runs `.c`
and `.s` arm64 assembly entries, and can build x86_64 binaries that run under Rosetta 2), rustc, go,
hyperfine, sqlite3 (bundled with macOS, runs `.sql` entries), /bin/bash 3.2 and /usr/bin/perl
(bundled, run `.sh` and `.pl` entries; Bash enters Bytes only), and the golfing languages
Vyxal and Jelly (`uv tool`) and 05AB1E (`~/.local/bin/osabie`, built from source; Bytes only),
and shakespearelang (`uv tool`, runs `.spl` entries). Brainfuck, Brainloller, ChromaCode, Piet, 🅿🅸🅴🆃, Befunge and Aheui are
interpreted inside `score.py`.
