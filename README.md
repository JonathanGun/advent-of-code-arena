<p align="center"><img src="site/og.png" alt="Advent of Code Arena" width="720"></p>

# advent-of-code-arena

Scores Advent of Code solutions by CPU instructions, peak memory, source bytes and binary size. An AI can already solve the puzzle in seconds.

[![Boards](https://img.shields.io/badge/boards-live-brightgreen)](https://jonathangun.github.io/advent-of-code-arena/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

[![The Esoteric tab, where the site opens](docs/screenshots/esoteric.png)](https://jonathangun.github.io/advent-of-code-arena/)

## What it does

- Turns every puzzle part into five boards, each decided by one number where lower wins.
- Lists solves in esoteric languages (Brainfuck, Brainloller, ChromaCode, Piet, 🅿🅸🅴🆃, Befunge, Aheui, Shakespeare) as solved. They have no board place.
- Lets the file name pick the boards: `golf_bytes.py` enters Bytes only, `baseline.py` enters every board.
- Builds and runs every measured entry in one pinned arm64 Linux image. Valgrind Cachegrind
  counts the instructions and a native run gives peak memory, each the lowest of three runs.
- Keeps any entry whose output doesn't match the accepted answer off every board.
- Publishes a static site with:
  - a board per day and part
  - a language filter
  - author profiles with achievements
  - a submit button that opens a pull request

| Bytes | All-rounder | Profile |
|---|---|---|
| ![Bytes cards](docs/screenshots/bytes.png) | ![All-rounder board](docs/screenshots/all-rounder.png) | ![Author profile](docs/screenshots/profile.png) |

## Quick start

Requirements: Python 3 and Docker (OrbStack or Docker Desktop on a Mac). `score.py` is one file on
the standard library. Its first run builds the scoring image, which takes about 5 minutes. Bash and
the golfing languages run on your machine instead, so they need macOS and their own tools.

```sh
git clone https://github.com/JonathanGun/advent-of-code-arena && cd advent-of-code-arena
pbpaste > 2026/01/input                      # your puzzle input, gitignored
printf '%s\n%s\n' A B > 2026/01/answers      # your accepted answers for part a and part b, gitignored
python3 score.py 2026/01/a/me/baseline.py
```

```
01/a/me/baseline.py  ok  instructions 46,133,464 · memory 9,375,744 · bytes 228 · wall 0.01 s
```

`python3 score.py` with no arguments scores every day of the current year and rewrites
`results.json`, `RESULTS.md` and `site/boards.json`. To see the site, run `python3 -m http.server`
and open http://localhost:8000.

## Boards

| Board | Number | Who enters |
|---|---|---|
| Instructions | instructions executed, counted by Valgrind Cachegrind on a simulated arm64 CPU | every scored entry except Bash and the golfing languages |
| Memory | peak resident set (`VmHWM`) of a native run in the same container | same as Instructions |
| Bytes | the file's exact size | every scored entry |
| Binary | the stripped binary's size | C, C++, Rust, Go, Assembly |
| All-rounder | ∛(instructions/best × memory/best × bytes/best)<br>1.00× is the best of the part on all three | every entry with all three numbers |

Bash and the golfing languages (Vyxal, Jelly, 05AB1E) enter Bytes only. An esoteric entry
only has to print the right answer. A Piet image should also look good, and a Shakespeare
play should read well.

## Why

Advent of Code, but I'm bored because AI can just solve it in fraction of seconds. So I
invented more metrics to achieve.

Solving is no longer the interesting part, so each part becomes several races that a correct
answer alone doesn't win. The same layout works every December: a new year is a new `<year>/` folder.

## Where things live

```
score.py             the runner: builds, runs, checks and measures every entry
selftest.py          end-to-end checks for score.py
index.html           the website, a static page that reads site/boards.json
site/                the site's generated boards.json, icons and link preview image
<year>/
  RESULTS.md         generated boards, committed
  results.json       raw measurements, committed
  <DD>/
    input            your puzzle input (gitignored)
    answers          line 1 = part a, line 2 = part b (gitignored)
    <a|b>/<author>/<name>.<ext>   one entry, e.g. a/me/baseline.py, b/ai/golf_bytes.rs
build/               entry copies and binaries (gitignored)
```

## Development

```sh
python3 score.py                   # score every day of the current year
python3 score.py 2026 1            # score one day
python3 score.py 2026 --force      # re-measure everything, ignoring the cache
python3 selftest.py                # check score.py itself
```

GitHub Pages serves the repository as it is on every push to `main`.

## Limitations

- Every number comes from one Docker image and the maintainer's puzzle input. `score.py`
  defines the image, so anyone can rebuild the same machine, but your input gives different
  numbers.
- Instructions are counted on Valgrind's simulated CPU, from the first instruction after
  `exec` to exit. The dynamic loader and runtime startup count; kernel work doesn't. The
  count says nothing about cache misses or how long each instruction takes. It repeats
  exactly for most entries, and Go's runtime threads move it by a few percent.
- Memory is measured, not simulated, so it can move by a page or two between runs.
- An interpreted language counts its interpreter's startup. An empty Python script already
  executes about 34 million instructions, and an empty C program about 93,000.
- Inputs and answers are never committed, because Advent of Code asks players not to share
  them. AI entries come only after the maintainer's own solve of that part.

## Documentation

| Document | What it covers |
|---|---|
| [docs/entries.md](docs/entries.md) | Writing an entry, build flags, every language and its rules, how scoring works |
| [CONTRIBUTING.md](.github/CONTRIBUTING.md) | Naming, testing and submitting an entry |
| [docs/design.md](docs/design.md) | Why the arena works the way it does |
| [The boards](https://jonathangun.github.io/advent-of-code-arena/) | The live site |

## Contributing

The easiest useful contribution is an entry in a language a part doesn't have yet. Press
**submit** on the site and it opens the pull request for you. See
[CONTRIBUTING.md](.github/CONTRIBUTING.md) for the rest.

## License

[MIT](LICENSE). Advent of Code puzzles and inputs belong to
[Eric Wastl](https://adventofcode.com/about) and are not part of this repository.
