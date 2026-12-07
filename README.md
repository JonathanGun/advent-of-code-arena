<p align="center"><img src="site/og.png" alt="Advent of Code Arena" width="720"></p>

# advent-of-code-arena

Scores Advent of Code solutions by CPU instructions, peak memory, source bytes and binary size.
**Live boards: [jonathangun.github.io/advent-of-code-arena](https://jonathangun.github.io/advent-of-code-arena/)**

> Advent of Code, but I'm bored because AI can just solve it in a fraction of a second. So I invented more metrics to achieve.

[![Boards](https://img.shields.io/badge/boards-live-brightgreen)](https://jonathangun.github.io/advent-of-code-arena/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

## One puzzle, many answers

Day 1 of 2026 asks for the product of the three most common IDs in a list.

This is a valid solution (Python, 228 bytes):

```python
import math
import sys
from collections import Counter

N = 3

ids = [int(line) for line in sys.stdin]
sorted_ids = sorted(Counter(ids).items(), key=lambda x: x[1], reverse=True)
print(math.prod([x[0] for x in sorted_ids[:N]]))
```

But this is also a valid solution (Python, 67 bytes):

```python
*t,=map(int,open(0));*_,a,b,c=sorted({*t},key=t.count);print(a*b*c)
```

Or this (Bash, 36 bytes):

```sh
sort|uniq -c|sort -r|dc -e???rR*rR*p
```

Or even this??! (05AB1E, 10 bytes)

```
|{γé3.£€нP
```

Or this one?! (Piet, a program drawn as an image)

<img src="2026/01/a/JonathanGun/baseline.png" alt="Day 1 part a in Piet" width="410">

They all print the same answer. The arena ranks them by what it cost to get there: instructions
executed, peak memory, source bytes and binary size.

## Galleries

The site's **language** view shows one language across every day. Two of them are kept here,
and `score.py` refills both whenever it scores a day.

### Piet

Every program is a painting. Each day shows part b's, or part a's until part b is painted.

<!-- gallery:png -->
<table>
<tr><td align="center" valign="top"><a href="https://jonathangun.github.io/advent-of-code-arena/#2026/lang/png"><img src="2026/01/b/JonathanGun/baseline.png" alt="Day 1 in Piet" width="180"></a><br><sub>day 1</sub></td><td align="center" valign="top"><a href="https://jonathangun.github.io/advent-of-code-arena/#2026/lang/png"><img src="2026/02/b/JonathanGun/baseline.png" alt="Day 2 in Piet" width="180"></a><br><sub>day 2</sub></td><td align="center" valign="top"><a href="https://jonathangun.github.io/advent-of-code-arena/#2026/lang/png"><img src="2026/03/a/JonathanGun/baseline.png" alt="Day 3 in Piet" width="180"></a><br><sub>day 3</sub></td><td align="center" valign="top"><a href="https://jonathangun.github.io/advent-of-code-arena/#2026/lang/png"><img src="2026/04/b/JonathanGun/baseline.png" alt="Day 4 in Piet" width="180"></a><br><sub>day 4</sub></td></tr>
<tr><td align="center" valign="top"><a href="https://jonathangun.github.io/advent-of-code-arena/#2026/lang/png"><img src="2026/05/b/JonathanGun/baseline.png" alt="Day 5 in Piet" width="180"></a><br><sub>day 5</sub></td><td align="center" valign="top"><sub>day 6</sub></td><td align="center" valign="top"><a href="https://jonathangun.github.io/advent-of-code-arena/#2026/lang/png"><img src="2026/07/b/JonathanGun/baseline.png" alt="Day 7 in Piet" width="180"></a><br><sub>day 7</sub></td><td align="center" valign="top"><sub>day 8</sub></td></tr>
<tr><td align="center" valign="top"><sub>day 9</sub></td><td align="center" valign="top"><sub>day 10</sub></td><td align="center" valign="top"><sub>day 11</sub></td><td align="center" valign="top"><sub>day 12</sub></td></tr>
</table>
<!-- /gallery -->

### 05AB1E

The shortest 05AB1E of each part. Its code page counts one byte per character.

<!-- gallery:05ab1e -->
<table>
<tr><td valign="top"><sub>day 1</sub><br>a <code>|{γé3.£€нP</code> <sub>10 B</sub><br>b <code>|{γé3£€нP</code> <sub>9 B</sub></td><td valign="top"><sub>day 2</sub><br>a <code>Ç4÷T%8š¥6%6αO</code> <sub>13 B</sub><br>b <code>g6*IÇ4÷T%Í6%à-</code> <sub>14 B</sub></td><td valign="top"><sub>day 3</sub><br>a <code>|ÇÉ₁δβRU₁LεXX₁ym*&amp;Dy.$&amp;O₁вO}O</code> <sub>29 B</sub><br>b <code>|ÇÉ₁δβRU₁ÝεV₁LεXXY.$₁ym*&amp;Dy.$₁Ym÷&amp;O₁вO}O}O</code> <sub>42 B</sub></td><td valign="top"><sub>day 4</sub><br>a <code>|εUXgL.ΔXsι€á€ËP}}O</code> <sub>19 B</sub><br>b <code>|JSÐÙá1ª{δQsĀ·Å»*}©*øO{DO‚U®εXDy÷&amp;€OË}1šRRV∞.ΔYsô€нP</code> <sub>52 B</sub></td></tr>
<tr><td valign="top"><sub>day 5</sub><br>a <code>|н„[]мð¡εD„-&gt;ð.:žhð«ÃsS{н&quot;*/-cb&quot;sk&quot;* ÷ .: 8B T÷ «ï&quot;#sè«}U0¸3FXvDy.Vs}\)˜}ïÙO</code> <sub>76 B</sub><br>b <code>|н„[]мð¡εD„-&gt;ð.:žhð«ÃsS{н&quot;*/-cb&quot;sk&quot;* ÷ .: 8B T÷ «ï&quot;#sè«}U0¸ΔXvDy.Vs})˜ï{Ôʒ4°‹}}O</code> <sub>80 B</sub></td><td valign="top"><sub>day 6</sub></td><td valign="top"><sub>day 7</sub><br>a <code>|Aмεð¡}D€нRRUDε3.$õKXskDнsθ‚}RRø˜·D&gt;ø˜Ìт‰ø`©\Vεʒ&#x27;,å}…0,0ªн&#x27;,¡}˜RRDтF0D‚ìтôRRYè®øε`è}2ä`+;RRDŠ+s}\X&quot;SHOVEL&quot;k·D&gt;‚èò&#x27;,ý</code> <sub>116 B</sub><br>b <code>|Aмεð¡}D€нRRUDε3.$õKXskDнsθ‚}RRø˜·D&gt;ø˜Ìт‰ø`©\Vεʒ&#x27;,å}…0,0ªн&#x27;,¡}˜RRDтF0D‚ìтôRRYè®øε`è}2ä`+;RRDŠ+s}\X&#x27;Xk·D&gt;‚èò&#x27;,ý</code> <sub>110 B</sub></td><td valign="top"><sub>day 8</sub></td></tr>
<tr><td valign="top"><sub>day 9</sub></td><td valign="top"><sub>day 10</sub></td><td valign="top"><sub>day 11</sub></td><td valign="top"><sub>day 12</sub></td></tr>
</table>
<!-- /gallery -->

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
  - a gallery per language, across every day
  - author profiles with achievements
  - a submit button that opens a pull request

## Quick start

1. Open the boards at [jonathangun.github.io/advent-of-code-arena](https://jonathangun.github.io/advent-of-code-arena/).
   Pick a day and a board, then click an entry to read its code.
2. To enter, press **submit** on the site. It names the file from your choices and opens a pull
   request with your code.
3. To score entries on your own machine, you need Python 3 and Docker (OrbStack or Docker Desktop on
   a Mac). `score.py` is one file on the standard library. Its first run builds the scoring image,
   which takes about 5 minutes. Bash and the golfing languages run on your machine instead, so they
   need macOS and their own tools.

```sh
git clone https://github.com/JonathanGun/advent-of-code-arena && cd advent-of-code-arena
pbpaste > 2026/01/input                      # your puzzle input, gitignored
printf '%s\n%s\n' A B > 2026/01/answers      # your accepted answers for part a and part b, gitignored
python3 score.py 2026/01/a/JonathanGun/baseline.py
```

```
01/a/JonathanGun/baseline.py  ok  instructions 46,133,464 · memory 9,375,744 · bytes 228 · wall 0.01 s
```

`python3 score.py` with no arguments scores every day of the current year and rewrites
`results.json`, `RESULTS.md` and `site/boards.json`. To see the site locally, run
`python3 -m http.server` and open http://localhost:8000.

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

Solving is no longer the interesting part, so each part becomes several races that a correct
answer alone doesn't win. The same layout works every December: a new year is a new `<year>/` folder.

The idea comes from Zachtronics' [Opus Magnum](https://www.zachtronics.com/opus-magnum/). There,
building a machine that works only finishes the puzzle. The game then shows your solution on
histograms of cost, cycles and area against everyone else's, and the fun is in pushing one of those
numbers down. Here cycles become instructions, area becomes memory, and cost becomes source bytes
and binary size. [MinMax Arena](https://minmaxarena.com), a machine-verified record book for
extremal geometry problems, is the other inspiration: records anyone can try to beat, checked by a
program rather than by trust.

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
    <a|b>/<author>/<name>.<ext>   one entry; <author> is a GitHub username, e.g. a/JonathanGun/baseline.py
build/               entry copies and binaries (gitignored)
```

## Development

```sh
python3 score.py                   # score every day of the current year
python3 score.py 2026 1            # score one day
python3 score.py 2026 --force      # re-measure everything, ignoring the cache
python3 score.py 2026 --render     # rewrite RESULTS.md, site/boards.json and README's galleries, nothing runs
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
