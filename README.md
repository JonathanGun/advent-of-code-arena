<p align="center"><img src="og.png" alt="Advent of Code Arena" width="720"></p>

# advent-of-code-arena

Scores Advent of Code solutions by CPU instructions, peak memory, source bytes and binary size. An AI can already solve the puzzle in seconds.

[![Boards](https://img.shields.io/badge/boards-live-brightgreen)](https://jonathangun.github.io/advent-of-code-arena/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

[![The Esoteric tab, where the site opens](docs/screenshots/esoteric.png)](https://jonathangun.github.io/advent-of-code-arena/)

## What it does

- Turns every puzzle part into five boards, each decided by one number where lower wins.
- Lists solves in esoteric languages (Brainfuck, Brainloller, ChromaCode, Piet, 🅿🅸🅴🆃, Befunge, Aheui, Shakespeare) as solved. They have no board place.
- Lets the file name pick the boards: `golf_bytes.py` enters Bytes only, `baseline.py` enters every board.
- Measures every entry on one Mac with `/usr/bin/time -l`, three runs, lowest kept.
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

Requirements: macOS and Python 3. `score.py` is one file on the standard library, so there is nothing to install.

```sh
git clone https://github.com/JonathanGun/advent-of-code-arena && cd advent-of-code-arena
pbpaste > 2026/01/input                      # your puzzle input, gitignored
printf '%s\n%s\n' A B > 2026/01/answers      # your accepted answers for part a and part b, gitignored
python3 score.py 2026/01/a/me/baseline.py
```

```
01/a/me/baseline.py  ok  instructions 167,332,341 · memory 15,007,744 · bytes 228 · wall 0.04 s
```

`python3 score.py` with no arguments scores every day of the current year and rewrites
`results.json`, `RESULTS.md` and `boards.json`. To see the site, run `python3 -m http.server`
and open http://localhost:8000.

## Boards

| Board | Number | Who enters |
|---|---|---|
| Instructions | "instructions retired" from `/usr/bin/time -l` | every scored entry except Bash and the golfing languages |
| Memory | "maximum resident set size" from the same run | same as Instructions |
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
index.html           the website, a static page that reads boards.json
boards.json          generated: every year's boards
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

- Every number comes from the maintainer's Mac (Apple silicon) and puzzle input. Your
  machine gives different numbers.
- A native compiled entry can't go below process startup: about 12 million instructions and
  1.4 MB, because every program links libSystem and dyld then sets up its ~550 dependent
  libraries. A static x86_64 binary run by Rosetta 2 skips dyld and starts in about 3 million
  and 0.3 MB. Runs vary by about ±1 million instructions, so near a floor the top ranks can
  swap on a rerun.
- An interpreted language counts its interpreter's startup. An empty Python script already
  retires about 145 million instructions.
- Inputs and answers are never committed, because Advent of Code asks players not to share
  them. AI entries come only after the maintainer's own solve of that part.

## Documentation

| Document | What it covers |
|---|---|
| [docs/entries.md](docs/entries.md) | Writing an entry, build flags, every language and its rules, how scoring works |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Naming, testing and submitting an entry |
| [docs/design.md](docs/design.md) | Why the arena works the way it does |
| [The boards](https://jonathangun.github.io/advent-of-code-arena/) | The live site |

## Contributing

The easiest useful contribution is an entry in a language a part doesn't have yet. Press
**submit** on the site and it opens the pull request for you. See
[CONTRIBUTING.md](CONTRIBUTING.md) for the rest.

## License

[MIT](LICENSE). Advent of Code puzzles and inputs belong to
[Eric Wastl](https://adventofcode.com/about) and are not part of this repository.
