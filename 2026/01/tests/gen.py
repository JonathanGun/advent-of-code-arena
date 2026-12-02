#!/usr/bin/env python3
"""Writes this day's generated tests, random-NN.in and .ans, answered by the maintainer's solutions:

    python3 2026/01/tests/gen.py

Seeded, so a rerun writes the same files. It first checks the solutions on the puzzle page's examples
(example-*, gitignored as puzzle text). An input is container IDs, one per line, all of one width, with no
trailing newline. Each answer is well defined: the 3rd-highest count is above the 4th and the 3rd-lowest
below the 4th.
"""
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 2026_01
# The maintainer's baselines; `me` is the folder they had before author folders became GitHub usernames.
REF = [next(p for a in ("JonathanGun", "me") if (p := HERE.parent / part / a / "baseline.py").exists()) for part in "ab"]


def ids(rng, width, counts):
    """Distinct IDs of `width` digits, the i-th appearing counts[i] times, in random order."""
    s = sorted(counts)
    assert len(s) >= 4 and s[-3] > s[-4] and s[2] < s[3], counts
    picked = rng.sample(range(10 ** (width - 1), 10 ** width), len(counts))
    lines = [str(n) for n, c in zip(picked, counts) for _ in range(c)]
    rng.shuffle(lines)
    return "\n".join(lines)


def spread(rng, k, low, mid, high):
    """k counts: three drawn from the range low, three from high and the other k - 6 from mid."""
    return ([rng.randint(*low) for _ in range(3)] + [rng.randint(*mid) for _ in range(k - 6)]
            + [rng.randint(*high) for _ in range(3)])


def cases(rng):
    yield ids(rng, 2, [5, 3, 3, 1])  # the fewest IDs: the top and bottom three share two
    yield ids(rng, 3, [1, 1, 2, 3, 3])
    yield ids(rng, 3, spread(rng, 6, (1, 2), (0, 0), (3, 4)))  # nothing between the top and bottom three
    yield ids(rng, 2, spread(rng, 7, (1, 1), (2, 2), (3, 3)))
    yield ids(rng, 2, spread(rng, 12, (1, 2), (3, 5), (6, 9)))
    yield ids(rng, 2, spread(rng, 90, (1, 1), (2, 6), (7, 7)))  # every 2-digit ID, the top three tied
    yield ids(rng, 3, spread(rng, 450, (1, 1), (2, 6), (7, 7)))  # shaped like the real input
    yield ids(rng, 3, spread(rng, 900, (1, 1), (2, 2), (3, 4)))  # every 3-digit ID, 100 and 999 too
    yield ids(rng, 3, spread(rng, 300, (2, 3), (4, 6), (7, 9)))  # no ID appears just once
    yield ids(rng, 3, spread(rng, 40, (5, 9), (10, 30), (31, 60)))  # counts well past 7
    yield ids(rng, 2, spread(rng, 8, (20, 40), (60, 100), (256, 300)))  # counts past 255
    yield ids(rng, 3, spread(rng, 100, (3, 3), (4, 4), (5, 5)))  # one apart, the top and bottom three tied
    yield ids(rng, 3, spread(rng, 30, (1, 3), (4, 8), (9, 12)))
    yield ids(rng, 3, spread(rng, 60, (1, 2), (3, 20), (21, 25)))


def solve(part, text):
    return subprocess.run([sys.executable, REF[part]], input=text, capture_output=True, text=True,
                          check=True).stdout.strip()


def main():
    for inp in sorted(HERE.glob("example-*.in")):
        for part, want in enumerate(inp.with_suffix(".ans").read_text().split()):
            if want != "-":
                got = solve(part, inp.read_text())
                assert got == want, f"{REF[part]} on {inp.name}: got {got}, want {want}"
    for old in HERE.glob("random-*"):
        old.unlink()
    for i, text in enumerate(cases(random.Random(SEED)), 1):
        (HERE / f"random-{i:02d}.in").write_text(text)
        (HERE / f"random-{i:02d}.ans").write_text(f"{solve(0, text)}\n{solve(1, text)}\n")


if __name__ == "__main__":
    main()
