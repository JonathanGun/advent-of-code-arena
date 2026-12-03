# The daily routine

What happens each December day after the maintainer's own solve. It's written for whoever runs it
next, human or agent.

## 0. Get the solve, the input and the answers

- The maintainer solves in their archive repo, `JonathanGun/Competitive-Programming-Archive`, under
  `adventofcode/<year>/`. `<D>.py` is the solve (with an `IS_PART_TWO` switch), `<D>.test` is
  the page example, and extra versions such as `<D>-fast.py` may sit beside them. Pull that repo
  and this one.
- Put the puzzle input in `<year>/<DD>/input`. Write `<year>/<DD>/answers` with part a's answer
  on line 1 and part b's on line 2, taken from running the maintainer's solve. Both files are
  gitignored.
- **No input on this machine?** Fetch it from adventofcode.com only through a session the
  maintainer is already signed in to. Otherwise write a seeded stand-in with the input's shape,
  answer it with the maintainer's solve, and say so when reporting. When the real input
  arrives, run `python3 score.py <year> <D> --force`: records aren't keyed on the input, so a
  plain run would keep the stand-in numbers.

## 1. Baselines from the maintainer's solve

- `<D>.py` becomes `a/JonathanGun/baseline.py` and `b/JonathanGun/baseline.py`. They read
  stdin and print only the answer, with no logging, no `INPUT_FILENAME` and one file per part
  instead of `IS_PART_TWO`. Keep the maintainer's algorithm and comments.
- Any other version keeps its role. `<D>-fast.py` becomes `fast_instructions.py` for each part.
- AI entries come only after these exist (AGENTS.md).

## 2. Tests

- Copy every example from the puzzle page to `tests/example-NN.in` and `.ans` (gitignored). Check
  that the baselines match each answer the page states.
- Write `tests/gen.py`: seeded with `SEED = <year>_<DD>`, answered by the baselines, writing
  `random-01` to `random-14`. Cover edge cases (smallest input, nothing to find, everything to
  find, cases where parts a and b differ) plus random cases. Keep them small enough for the
  brute-force baselines.
- Run `python3 <year>/<DD>/tests/gen.py`.

## 3. The other languages, for each part

| Track | Entries |
|---|---|
| Every board | `baseline.c` |
| Python boards | `fast_instructions.py`, `small_memory.py`, `allround.py` |
| Assembly | `nosection_binary.s`, an `*_instructions_memory.s` (NEON or bare), an `allround.s` or `allround.c` |
| Bytes | `golf_bytes.` `py` `cpp` `go` `rs` `pl` `sh` `sql` `vy` `jelly` `05ab1e` |
| Esoteric, solve only | `baseline.` `bf` `b93` `aheui` `spl` `png` `piet` `bl.png` `chroma.png` |

Each one must pass every test and the input. The esoteric interpreters stop at `TIMEOUT` (60 s),
so on a heavy day an esoteric entry may only manage part a. Leave out what can't finish rather
than ship one that times out.

## 4. Piet write-up

Annotate both Piet entries with `docs/explain/piet.py`, tracing a page example. Add a "Day N"
section to `docs/piet.md`, as described in "Making a picture" there.

## 5. Score, check, publish

```sh
python3 score.py <year> <D>     # rewrites results.json, RESULTS.md, site/boards.json, README galleries
python3 selftest.py
```

Commit in one-line chunks (tests, entries and scores, Piet docs) and push `main`. GitHub Pages
serves the site from `main`, so the push publishes it. Check that the site's `boards.json` lists
the new day.

## Machine notes

- Start writing step 3's entries as soon as steps 1 and 2 are done, in parallel by language
  group, and fix any scoring trouble alongside. Writing entries doesn't wait on Docker.
- A scorer run that prints nothing for a minute is hung, not slow. Check the box's processes
  instead of waiting out a timeout. (The one slow case is a brute-force baseline under
  Cachegrind, which can take tens of minutes and shows `valgrind` running in the box.)

- The golfing tools and shakespearelang must be installed (see the toolchain in AGENTS.md), or
  their entries go unchecked.
- If the scorer hangs with no output and the box shows a `docker exec` stuck in `runc init`,
  OrbStack can't read the repo: macOS blocks its access to `~/Documents` until OrbStack is
  allowed under System Settings › Privacy & Security › Files and Folders. Until then, score
  from a copy outside Documents and copy the generated files back:

  ```sh
  M=/tmp/arena; rsync -a --exclude .git --exclude build ./ $M/ && (cd $M && python3 score.py <year> <D>)
  cp $M/<year>/results.json $M/<year>/RESULTS.md <year>/ && cp $M/site/boards.json site/ && cp $M/README.md .
  ```

  A wedged container can't be removed. `orb stop` followed by `orb start` clears it.
