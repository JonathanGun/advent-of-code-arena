# Contributing

Anyone can put a solution on the boards. A contribution is one or more entry files in a
pull request. The maintainer runs the scoring. You don't commit any results.

## The quick way: the website

Press **submit** on [the website](https://jonathangun.github.io/advent-of-code-arena/) and fill in
the day, part, your GitHub username, language, boards, a name and your code. It builds the
file name and opens GitHub's editor with the file filled in. GitHub forks the repository for
you and offers to open a pull request. A Piet image goes through GitHub's upload page
instead. The site is static, so it can't run your code: test it on your own input first
(step 4 below).

## Submit an entry by hand

1. Fork the repository and clone your fork.
2. Solve the puzzle and save your solution as
   `<year>/<DD>/<part>/<your-github-username>/<name>.<ext>`, for example
   `2026/01/a/octocat/baseline.py` or `2026/01/b/octocat/golf_bytes.py`.
   - `part` is `a` or `b`. Each part is its own file, in its own folder.
   - `name` is words separated by `_`. Board words (`instructions`, `memory`, `bytes`,
     `binary`) pick the boards you compete on; without any, the entry is a baseline on
     every board. The other words name the entry (`golf`, `tiny`, `fast`). Call a plain
     entry `baseline`.
   - `author` is your GitHub username, the same rule the maintainer's `JonathanGun` folder follows.
   - The extension must be one of the languages listed in [docs/entries.md](../docs/entries.md#languages).
3. Follow the contract: read the whole puzzle input from **stdin** and print **only the
   answer** on stdout.
4. Test it on your own puzzle input. Put your `input` and `answers` files in the day
   folder. Both are gitignored, so they stay out of your PR. Then run:

   ```sh
   python3 score.py 2026/01/a/octocat/baseline.py
   ```

   This also runs the day's test cases in `tests/` (see
   [docs/entries.md](../docs/entries.md#test-cases)), which your entry must pass too.
   `score.py` needs Docker. It measures in an arm64 Linux image, which an x86 machine runs
   slowly under emulation. Without Docker, check the answer by hand, e.g.
   `python3 2026/01/a/octocat/baseline.py < 2026/01/input`, and the same for each
   `tests/random-*.in` against line 1 (part a) or 2 (part b) of its `.ans`.
5. Open a pull request that adds only your entry files. Do not commit `input`, `answers`,
   `results.json`, `RESULTS.md` or `site/boards.json`.

## What happens next

- **Review.** Your code runs on the maintainer's machine, so it gets read first. Golfed
  code is welcome. A PR gets closed for obfuscated code, network access, reading files
  other than stdin, or anything that looks unsafe.
- **Scoring.** After merging, the maintainer runs `score.py` with their own puzzle input. If
  your entry produces their accepted answer too and passes every test case of its day, it
  appears on the boards with your GitHub username linked to your profile. If it doesn't,
  you'll hear about it in the PR.
- **Numbers.** Every official number is measured on the maintainer's machine, so it won't
  match what your machine reports.

## Rules

- Submit your own work. Only the maintainer adds AI-written entries, under `JonathanGun`, and only
  after their own solve of that part.
- No hardcoded answers, no network access, no reading files from disk. Your solution should
  work for any player's input, which the day's test cases check.
- A `// build:` line may tune optimisation and linking, but must not run other programs or
  pull in other files (`-B`, `-fplugin`, `-include`, `-C linker=`, `-toolexec` and the
  like).
- Entries are spoilers by nature. Don't open PRs for a puzzle before it unlocks.
- By contributing, you agree to release your entry under the repository's
  [MIT License](../LICENSE).

## Improving the runner

Issues and pull requests for `score.py` are welcome too. Keep it a single file that uses
only the Python standard library, and run `python3 selftest.py` before you open the PR.
