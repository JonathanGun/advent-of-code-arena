# Entries and scoring

How to write an entry, the rules each language runs under, and how `score.py` measures it.
The [README](../README.md) has the boards and the quick start.

## Writing an entry

An entry is one file:

```
<year>/<DD>/<part>/<author>/<name>.<ext>

2026/01/a/JonathanGun/baseline.py               part a, my baseline: on every board
2026/01/b/JonathanGun/golf_bytes.py             part b, "golf", on the Bytes board only
2026/01/a/JonathanGun/tiny_memory_binary.cpp    part a by an AI, "tiny", on Memory and Binary
2026/01/a/octocat/baseline.py                   part a, contributed by GitHub user octocat
```

- `part` is `a` or `b`, a folder in the day folder. The two parts are separate entries.
- `author` is the GitHub username of whoever wrote it, a folder in the part folder. The
  maintainer's folder, [JonathanGun](https://github.com/JonathanGun), also holds the
  AI-written entries. Every author gets a profile page on the website with their stats and
  achievements.
- `name` is words separated by `_`. Words that name a board (`instructions`, `memory`,
  `bytes`, `binary`) pick the boards the entry enters; with none, it enters every board that
  applies. The other words are the entry's name on the website, so one author can have
  several entries in one language. Call a plain entry `baseline`. Naming a board the
  language can't enter (`binary` for Python) prints a warning.
- The language comes from the extension.

The contract: **read the puzzle input on stdin and print only the answer on stdout.**
Entries are copied to `build/` and built and run from there, so reading `input` from disk
(or embedding it at compile time) does not work. The entry must work for any valid input, not
just the maintainer's: the day's [test cases](#test-cases) check that.

### Build flags

Flags are part of the challenge. A C, C++, Rust, Go or Assembly entry can replace the default flags
with its first line:

```cpp
// build: -std=c++23 -Os -flto
```

The compiler, the source file and the output path stay fixed. The line counts toward
source bytes, and the boards show the flags each entry used. Every binary goes through
`strip` before its size is taken. Compile time is never measured.

### SQL entries

Read the input with `readfile('/dev/stdin')` and print the answer with one `SELECT`. This
example sums a list of numbers, one per line:

```sql
WITH RECURSIVE lines(rest, total) AS (
  SELECT readfile('/dev/stdin'), 0
  UNION ALL
  SELECT substr(rest, instr(rest, char(10)) + 1),
         total + CAST(substr(rest, 1, instr(rest, char(10)) - 1) AS INTEGER)
  FROM lines WHERE rest <> ''
)
SELECT max(total) FROM lines;
```

### Brainfuck entries

`score.py` interprets Brainfuck itself, with these rules:

- Cells are 8 bits and wrap around (0 - 1 = 255).
- The tape is unbounded to the right. Moving left of the first cell is an error.
- `,` at the end of the input stores 0.
- Every character other than the eight commands is a comment.

The interpreter runs about 17 million commands per second, so the 60-second limit allows
roughly a billion commands.

### Piet entries

`score.py` interprets Piet itself. It follows the
[spec](https://www.dangermouse.net/esoteric/piet.html), with these choices where the spec
leaves room:

- Save the program as a non-interlaced 8-bit RGB or RGBA PNG. Any codel size works:
  `score.py` takes the greatest common divisor of all same-colour runs, so draw it as big
  as you like.
- Only the 20 Piet colours are allowed. Any other colour is an error that names the pixel.
- White is crossed as in the 2008 revision of the spec: slide straight, and on hitting a
  wall toggle the codel chooser and turn the direction pointer.
- A command that can't be carried out is ignored. That covers too few values on the stack, division
  by zero, or `in` at the end of the input. To detect the end of the input, push a
  sentinel before reading.
- `div` rounds down (floor division), and `mod` takes the sign of the divisor.
- `in(number)` skips whitespace and reads an optionally signed integer. `in(char)` reads
  one character.

[piet.md](piet.md) is a short Piet primer and a walk through each Piet entry, with annotated pictures.

### 🅿🅸🅴🆃 entries

Piet with one emoji per codel, run by the same interpreter with the same rules. Hearts are
light, circles normal, squares dark, and the hues follow Piet's order using red, orange,
yellow, green, blue and purple emoji:

| | red | yellow | green | cyan | blue | magenta |
|---|---|---|---|---|---|---|
| light | ❤ | 🧡 | 💛 | 💚 | 💙 | 💜 |
| normal | 🔴 | 🟠 | 🟡 | 🟢 | 🔵 | 🟣 |
| dark | 🟥 | 🟧 | 🟨 | 🟩 | 🟦 | 🟪 |

White is ⚪ (or 🤍 ⬜), black is ⚫ (or 🖤 ⬛). Every row needs the same number of emoji, and
any other character is an error.

### Brainloller entries

[Brainloller](https://esolangs.org/wiki/Brainloller) is Brainfuck drawn as pixels, one pixel per
command, and runs under the Brainfuck rules above. The path starts at the top-left pixel heading
east. Cyan (0,255,255) turns it clockwise and dark cyan (0,128,128) counterclockwise; any colour
outside the ten is a no-op. Leaving the image ends the program, and a path that comes back to
the same pixel heading the same way is an error.

### ChromaCode entries

[ChromaCode](https://github.com/QuantumV2/ChromaCode) is a stack language drawn one pixel per
instruction, in the exact RGB colours of the reference interpreter, starting top-left and heading
right. It follows that interpreter: `sub`, `div` and `mod` compute top OP second, `condskip` skips the
next pixel when the top is nonzero and keeps it, and any other colour is a no-op. Only End stops a
program; leaving the image is an error. Where the reference crashes: input at the end of the input
pushes -1, mirror reverses the direction, and popping an empty stack is an error.

### Aheui entries

[Aheui](https://aheui.readthedocs.io/) is written in Hangul syllables: the first consonant is the
command, the vowel moves the cursor and the final consonant is the argument. It follows the spec,
with these choices where it is silent: the code is a rectangle as wide as its longest line and the
cursor wraps around it, number input skips whitespace and pushes -1 at the end of the input, numbers
print with nothing after them, and the ㅎ storage (the extension protocol) is not supported.

### Befunge entries

Befunge-93, with these choices where the spec leaves room or is too small:

- Stack and cells hold integers of any size, and `p`/`g` reach any coordinate. The IP wraps
  at the 80×25 field, or at the program's size if it is larger. `g` off the field reads 0.
- Popping an empty stack gives 0. `/` and `%` round down, and give 0 when dividing by zero.
- `&` skips whitespace and reads an integer, `~` reads a character, and both push -1 at the
  end of the input. `.` prints the number followed by a space.

### Shakespeare entries

The play runs on [shakespearelang](https://shakespearelang.com/) (`shakespeare run`).
`Listen to your heart` fails at the end of the input but `Open your mind` returns -1 there,
so read the first character of a line with `Open your mind` to see whether input remains.

## Languages

| Extension | Language | Default build flags | Run |
|---|---|---|---|
| `.py` | Python 3 | (not compiled) | `python3 entry.py` |
| `.c` | C, `gcc` 14 | `-O2` | the binary |
| `.s` | Assembly, arm64 Linux, through `gcc` and GNU as (enter at `_start`; syscall number in `x8`, `svc #0`) | `-static -nostdlib` | the binary |
| `.cpp` | C++, `g++` 14 | `-std=c++23 -O2` | the binary |
| `.rs` | Rust 1.85 | `--edition 2024 -C opt-level=3` | the binary |
| `.go` | Go 1.24 | `-trimpath "-ldflags=-s -w"` | the binary |
| `.sql` | SQL on SQLite 3.46 | (not compiled) | `sqlite3 :memory: ".read entry.sql"` |
| `.sh` | Bash 3.2 (`/bin/bash` on the Mac), may call the macOS command-line tools; Source bytes only | (not compiled) | `bash entry.sh` |
| `.pl` | Perl 5.40 | (not compiled) | `perl entry.pl` |
| `.vy` | [Vyxal](https://github.com/Vyxal/Vyxal) 2, golfing; Source bytes only | (not compiled) | `vyxal entry.vy □aṠ` (stdin lines as one list of strings, never evaluated) |
| `.jelly` | [Jelly](https://github.com/DennisMitchell/jellylanguage), golfing; Source bytes only | (not compiled) | `jelly fu entry.jelly '<stdin as a string>'` |
| `.05ab1e` | [05AB1E](https://github.com/Adriandmen/05AB1E), golfing; Source bytes only | (not compiled) | `osabie entry.05ab1e` |
| `.bf` | Brainfuck, esoteric | (not compiled) | interpreter inside `score.py` |
| `.png` | [Piet](https://www.dangermouse.net/esoteric/piet.html), esoteric | (not compiled) | interpreter inside `score.py` |
| `.piet` | [🅿🅸🅴🆃](https://esolangs.org/wiki/%F0%9F%85%BF%F0%9F%85%B8%F0%9F%85%B4%F0%9F%86%83) (Piet in emoji), esoteric | (not compiled) | interpreter inside `score.py` |
| `.bl.png` | [Brainloller](https://esolangs.org/wiki/Brainloller) (Brainfuck as pixels), esoteric | (not compiled) | interpreter inside `score.py` |
| `.chroma.png` | [ChromaCode](https://github.com/QuantumV2/ChromaCode), esoteric | (not compiled) | interpreter inside `score.py` |
| `.aheui` | [Aheui](https://aheui.readthedocs.io/), esoteric | (not compiled) | interpreter inside `score.py` |
| `.b93` | [Befunge-93](https://esolangs.org/wiki/Befunge), esoteric | (not compiled) | interpreter inside `score.py` |
| `.spl` | [Shakespeare](https://esolangs.org/wiki/Shakespeare), esoteric | (not compiled) | `shakespeare run entry.spl` ([shakespearelang](https://pypi.org/project/shakespearelang/), `uv tool install shakespearelang`) |

SQL is the "wrong tool" language: no install, plain-text source, 64-bit integers, and
recursive CTEs make it a full programming language.

Golfing-language files are plain UTF-8, so they read fine on GitHub and can be pasted into
the website's submit form. Their Source bytes is the character count: the file's size in the
language's own one-byte code page, as golf sites score them. A character outside that code
page fails the entry. They run on the Mac, not in the scoring image, and need installing:

```sh
uv tool install vyxal
uv tool install git+https://github.com/DennisMitchell/jellylanguage.git
brew install elixir   # 05AB1E, built from source:
git clone https://github.com/Adriandmen/05AB1E ~/.local/share/05AB1E && cd ~/.local/share/05AB1E
MIX_ENV=prod mix escript.build && ln -s "$PWD/osabie" ~/.local/bin/osabie
```

05AB1E needed three local fixes to build on Elixir 1.20: `{:mock, ..., only: :test}` in
`mix.exs`, `mix deps.update hackney ssl_verify_fun`, and `File.read!(file_path)` in place of
the `:file.open` + `IO.binread(file, :all)` pair in `lib/reading/reader.ex`.

## How scoring works

1. `score.py` finds every entry in the day folders. A measured entry is built and run in the
   scoring image (an arm64 Linux container that `score.py` defines and builds on first
   use), with the day's `input` on stdin and nothing else in its environment but `PATH`,
   `HOME`, `LANG` and its language's seeds. It runs 3 times natively for peak memory and
   wall time, and 3 times under Valgrind Cachegrind for instructions, and keeps the lowest
   of each. Python runs with `PYTHONHASHSEED=0` and Perl with `PERL_HASH_SEED=0`, since a
   random hash seed moves the count. Bash and golfing entries run once on the Mac.
2. The output, stripped of surrounding whitespace, must equal the matching line of
   `answers` (line 1 is part a, line 2 is part b), and the entry must pass every
   [test case](#test-cases) of its part. An entry that fails, crashes, or runs past 60
   seconds (20 minutes under Cachegrind) never appears on a board.
3. Only passing entries get a record in `results.json`: the file's sha256, the tool
   version, the scoring image's tag, a hash of its part's test cases and the numbers. An
   unchanged entry is not run again unless the image or the test cases changed. `--force` re-runs
   everything. If you fix a typo in `answers`, use `--force`, because cached records are
   not re-checked.
4. `RESULTS.md`, `site/boards.json` and the README's Piet and 05AB1E galleries (newest year only)
   are regenerated from `results.json` on every run, and `--render` regenerates them without running
   anything. A record whose entry file is gone is dropped.
   [The website](https://jonathangun.github.io/advent-of-code-arena/) is a static
   `index.html` that reads `site/boards.json`: pick a season and a day, then one tab per board
   (each showing its best value) plus the esoteric tab, Part A above Part B. Click a row for
   its details, its code (Source bytes entries under 1000 bytes) and a link to the source. The `lang` column
   header filters by language, each author has a profile (`#@name`) with stats and
   achievements, and the **submit** button turns a solution into a pull request. There is no
   server: GitHub Pages serves the files on every push to `main`.

All official numbers come from the scoring image and the maintainer's puzzle input, so every
entry is measured under the same conditions. Instructions are simulated, so the same image
counts the same on any machine; memory is measured on the maintainer's Mac.

## Test cases

One input lets an entry lean on facts the puzzle never promises: every ID has three digits,
no count passes 7, every colour appears. So a day folder can hold `tests/`, and an entry
counts only if it is right on every case there too.

- `tests/NAME.in` is the exact stdin. `tests/NAME.ans` uses the `answers` format: line 1 is
  part a's answer, line 2 part b's, and `-` means no expectation for that part.
- Each case runs once and is never measured: esoteric entries in `score.py`'s interpreters,
  Bash and golfing entries on the Mac, and the other languages in the scoring image, all in
  one container call with the binary from the entry's build. A failure names the case, e.g.
  `FAIL: test random-03: wrong answer (got '12', want '15')`.
- Each record keeps a hash of its part's cases, so adding or changing a case re-checks that
  part's entries on the next run.

To add test cases for a day, after the maintainer has solved both parts:

1. Save the puzzle page's examples as `tests/example-1.in` and `tests/example-1.ans`, and so
   on. They are puzzle text, so `.gitignore` keeps `example-*` out of the repo.
2. Write `tests/gen.py`, starting from the previous day's: a seeded generator of valid inputs,
   answered by the maintainer's `baseline.py` of each part, which it first checks on the
   examples. Aim the cases at what the real input happens to have (widths, lengths, missing
   values, ties, values past 255), and keep them small: the esoteric interpreters are pure Python.
3. Run it, e.g. `python3 2026/02/tests/gen.py`, and commit `gen.py` with the `random-*` files
   it writes.
