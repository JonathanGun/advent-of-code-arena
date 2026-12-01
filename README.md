# advent-of-code-arena

Advent of Code, but I'm bored because AI can just solve it in fraction of seconds. So I invented more metrics to achieve

An AI can solve an Advent of Code puzzle in seconds, so solving it is no longer the
interesting part. Here every puzzle becomes several competitions, each decided by one
number where lower wins: how many CPU instructions the solution retires, its peak memory,
its source size, its binary size. Entries come from me, from an AI, and from anyone who
sends a pull request, in any supported language.

**[See the boards](https://jonathangun.github.io/advent-of-code-arena/)** · [Contributing](CONTRIBUTING.md) · [License](LICENSE)

## The scored track

An entry picks the boards it competes on through its file name (see
[Writing an entry](#writing-an-entry)), so a golfed one-liner can enter Bytes only and stay
off Instructions. An entry that picks none is a baseline and appears on every board.

| Board | What is measured | Applies to |
|---|---|---|
| Instructions | "instructions retired" from macOS `/usr/bin/time -l` | every scored entry except Bash and the golfing languages |
| Peak memory | "maximum resident set size" from the same run | every scored entry except Bash and the golfing languages |
| Source bytes | exact file size, nothing trimmed | every scored entry |
| Binary size | size of the binary from the entry's build, after `strip` | C++, Rust, Go |
| All-rounder | geometric mean of instructions, memory and source bytes, each divided by the best on that part | every entry that has all three |

The All-rounder ranks every entry that has all three numbers, whichever boards its name picks,
because it scores the balance between them. 1.00× means best on all three; a 10% cut in any one
of them moves the score by the same amount. Binary is left out so interpreted languages can enter.

Bash competes on Source bytes only: `/usr/bin/time -l` doesn't count the instructions of the
other programs in a pipeline, so a script could hide its work in them. The golfing languages
(Vyxal, Jelly, 05AB1E) are Source bytes only too: they exist to be short, not fast.

The website shows Source bytes as cards with the code on them, so a golf entry can be read
without leaving the page. Click any card (Bytes or Esoteric) to see the whole entry.

Wall time is shown next to instructions but decides nothing, because it changes from run
to run. Instruction counts are far steadier, so speed is judged by those.

Boards exist per day and per part. Each board lists every language together (`#`) and
every language on its own (`in lang`). An interpreted language includes its interpreter's
startup (an empty Python script already retires about 145 million instructions), so
compare across languages with that in mind.

## Esoteric

Some languages turn every number into a measurement of the interpreter rather than the
entry. Those get no board. An entry only has to print the right answer, and then it is
listed as solved under its day and part. For Brainfuck and Befunge, getting there is the
whole challenge. A Piet program is also a picture, so the aim there is a good-looking one
(symmetry, patterns, a drawing that happens to run), judged by eye: the website shows every
solved Piet image, and 🅿🅸🅴🆃 is the same language written in emoji, so it can be pasted
anywhere as text. A Shakespeare entry is a play, so make it a good read.

## Languages

| Extension | Language | Default build flags | Run |
|---|---|---|---|
| `.py` | Python 3 | (not compiled) | `python3 entry.py` |
| `.cpp` | C++, newest Homebrew `g++-NN` | `-std=c++23 -O2` | the binary |
| `.rs` | Rust | `--edition 2024 -C opt-level=3` | the binary |
| `.go` | Go | `-trimpath "-ldflags=-s -w"` | the binary |
| `.sql` | SQL on SQLite (the `sqlite3` that ships with macOS) | (not compiled) | `sqlite3 :memory: ".read entry.sql"` |
| `.sh` | Bash 3.2 (`/bin/bash`, ships with macOS), may call the macOS command-line tools; Source bytes only | (not compiled) | `bash entry.sh` |
| `.pl` | Perl 5 (`/usr/bin/perl`, ships with macOS) | (not compiled) | `perl entry.pl` |
| `.vy` | [Vyxal](https://github.com/Vyxal/Vyxal) 2, golfing; Source bytes only | (not compiled) | `vyxal entry.vy □a` (stdin lines as one list) |
| `.jelly` | [Jelly](https://github.com/DennisMitchell/jellylanguage), golfing; Source bytes only | (not compiled) | `jelly fu entry.jelly '<stdin as a string>'` |
| `.05ab1e` | [05AB1E](https://github.com/Adriandmen/05AB1E), golfing; Source bytes only | (not compiled) | `osabie entry.05ab1e` |
| `.bf` | Brainfuck, esoteric | (not compiled) | interpreter inside `score.py` |
| `.png` | [Piet](https://www.dangermouse.net/esoteric/piet.html), esoteric | (not compiled) | interpreter inside `score.py` |
| `.piet` | [🅿🅸🅴🆃](https://esolangs.org/wiki/%F0%9F%85%BF%F0%9F%85%B8%F0%9F%85%B4%F0%9F%86%83) (Piet in emoji), esoteric | (not compiled) | interpreter inside `score.py` |
| `.b93` | [Befunge-93](https://esolangs.org/wiki/Befunge), esoteric | (not compiled) | interpreter inside `score.py` |
| `.spl` | [Shakespeare](https://esolangs.org/wiki/Shakespeare), esoteric | (not compiled) | `shakespeare run entry.spl` ([shakespearelang](https://pypi.org/project/shakespearelang/), `uv tool install shakespearelang`) |

SQL is the "wrong tool" language: no install, plain-text source, 64-bit integers, and
recursive CTEs make it a full programming language.

Golfing-language files are plain UTF-8, so they read fine on GitHub and can be pasted into
the website's submit form. Their Source bytes is the character count: the file's size in the
language's own one-byte code page, as golf sites score them. A character outside that code
page fails the entry. They need installing (everything else ships with macOS or Homebrew):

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

## Quick start

Requirements: macOS (the numbers come from its `/usr/bin/time -l`) and Python 3. Nothing
to install: `score.py` is one file that uses only the standard library.

```sh
python3 score.py                    # score every day of the current year
python3 score.py 2026 1             # score one day
python3 score.py 2026/01/a/me/baseline.py   # re-measure one entry and print all its numbers
python3 score.py 2026 --force       # re-measure everything, ignoring the cache
python3 selftest.py                 # check score.py itself
```

Each run updates `<year>/results.json` and regenerates `<year>/RESULTS.md` and the
website's `boards.json`. It exits non-zero if any entry failed. To preview the website,
run `python3 -m http.server` and open http://localhost:8000.

## Writing an entry

An entry is one file:

```
<year>/<DD>/<part>/<author>/<name>.<ext>

2026/01/a/me/baseline.py               part a, my baseline: on every board
2026/01/b/me/golf_bytes.py             part b, "golf", on the Bytes board only
2026/01/a/ai/tiny_memory_binary.cpp    part a by an AI, "tiny", on Memory and Binary
2026/01/a/octocat/baseline.py          part a, contributed by GitHub user octocat
```

- `part` is `a` or `b`, a folder in the day folder. The two parts are separate entries.
- `author` is `me` (the maintainer, [JonathanGun](https://github.com/JonathanGun), shown as
  joegun), `ai` (also shown as joegun, with an `ai` mark), or a contributor's GitHub
  username, a folder in the part folder. Every author gets a profile page on the website
  with their stats and achievements.
- `name` is words separated by `_`. Words that name a board (`instructions`, `memory`,
  `bytes`, `binary`) pick the boards the entry enters; with none, it enters every board that
  applies. The other words are the entry's name on the website, so one author can have
  several entries in one language. Call a plain entry `baseline`. Naming a board the
  language can't enter (`binary` for Python) prints a warning.
- The language comes from the extension.

The contract: **read the puzzle input on stdin and print only the answer on stdout.**
Entries are copied to `build/` and built and run from there, so reading `input` from disk
(or embedding it at compile time) does not work.

### Build flags

Flags are part of the challenge. A C++, Rust or Go entry can replace the default flags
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

## How scoring works

1. `score.py` finds every entry in the day folders, builds it if needed, and runs it 3
   times with the day's `input` on stdin. It keeps the lowest instructions, peak memory
   and wall time, because measurement noise only ever adds. Python runs with
   `PYTHONHASHSEED=0`, since a random hash seed alone moves its instruction count by ~10%.
2. The output, stripped of surrounding whitespace, must equal the matching line of
   `answers` (line 1 is part a, line 2 is part b). An entry that fails, crashes, or runs
   past 60 seconds never appears on a board.
3. Only passing entries get a record in `results.json`: the file's sha256, the tool
   version and the numbers. An unchanged entry is not run again. `--force` re-runs
   everything. If you fix a typo in `answers`, use `--force`, because cached records are
   not re-checked.
4. `RESULTS.md` and `boards.json` are regenerated from `results.json` on every run.
   [The website](https://jonathangun.github.io/advent-of-code-arena/) is a static
   `index.html` that reads `boards.json`: pick a season and a day, then one tab per board
   (each showing its best value) plus the esoteric tab, Part A above Part B. Click a row for
   its details, its code (Source bytes entries under 1000 bytes) and a link to the source. The `lang` column
   header filters by language, each author has a profile (`#@name`) with stats and
   achievements, and the **submit** button turns a solution into a pull request. There is no
   server: GitHub Pages serves the files on every push to `main`.

All official numbers come from the maintainer's machine (macOS on Apple silicon) and the
maintainer's puzzle input, so every entry is measured under the same conditions.

## Fair play

- **Inputs and answers are never committed.** Advent of Code asks players not to share
  their inputs, so `input` and `answers` are in `.gitignore`. `results.json` and
  `RESULTS.md` never contain program output.
- **AI entries come only after my own solve** for that part, so the AI can't spoil the
  puzzle for me. This is a promise, not something the tooling enforces.
- Hardcoded answers, network access and reading files other than stdin are not allowed.

## Repository layout

```
score.py            the runner: one file, Python stdlib only
selftest.py         end-to-end checks for score.py
index.html          the website (static; reads boards.json)
favicon.svg, favicon.png, apple-touch-icon.png, og.png   site icons and the link preview image
boards.json         generated: every year's ranked boards, for the website
.nojekyll           tells GitHub Pages to serve the files as they are
build/              entry copies and binaries (gitignored)
<year>/
  RESULTS.md        generated boards, committed
  results.json      raw measurements, committed
  <DD>/
    input           your puzzle input (gitignored)
    answers         accepted answers, line 1 = part a, line 2 = part b (gitignored)
    a/ b/           one folder per part
      me/ ai/ <user>/   one folder per author
        baseline.py golf_bytes.py ...   entries
docs/design.md      why the arena works the way it does
```

## Contributing

Pull requests with new entries are welcome, and the **submit** button on the website opens
one for you. See [CONTRIBUTING.md](CONTRIBUTING.md) for
how to name, test and submit one, and what happens after you open the PR.

## License

[MIT](LICENSE). Advent of Code puzzles and inputs belong to
[Eric Wastl](https://adventofcode.com/about) and are not part of this repository.
