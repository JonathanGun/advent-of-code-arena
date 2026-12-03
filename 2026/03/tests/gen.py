#!/usr/bin/env python3
"""Writes this day's generated tests, random-NN.in and .ans, answered by the maintainer's solutions:

    python3 2026/03/tests/gen.py

Seeded, so a rerun writes the same files. It first checks the solutions on the puzzle page's examples
(example-*, gitignored as puzzle text). An input is a square grid of # and ., one row per line. The cases
cover one cell, no trees, all trees, a lattice with only tilted squares (part b counts them, part a sees
none), a sparse and a dense grid, and sizes up to 60, small enough for the brute-force baselines.
"""
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 2026_03
REF = [HERE.parent / part / "JonathanGun" / "baseline.py" for part in "ab"]


def grid(cells):
    return "".join("".join(row) + "\n" for row in cells)


def cases(rng):
    rand = lambda n, p: grid([["#" if rng.random() < p else "." for _ in range(n)] for _ in range(n)])
    yield "#\n"  # one tree, no square
    yield ".\n"
    yield grid([["."] * 7] * 7)  # no trees
    yield grid([["#"] * 2] * 2)  # the smallest square
    yield grid([["#"] * 9] * 9)  # all trees
    yield ".#..\n...#\n#...\n..#.\n"  # one tilted square: part a sees none
    yield grid([["#" if i % 3 == 0 and j % 3 == 0 else "." for j in range(16)] for i in range(16)])  # a lattice
    yield rand(8, 0.5)
    yield rand(20, 0.1)  # sparse
    yield rand(20, 0.9)  # dense
    yield rand(rng.randint(3, 12), 0.6)
    yield rand(40, 0.3)
    yield rand(60, 0.2)
    yield rand(60, 0.5)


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
