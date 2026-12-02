#!/usr/bin/env python3
"""Writes this day's generated tests, random-NN.in and .ans, answered by the maintainer's solutions:

    python3 2026/02/tests/gen.py

Seeded, so a rerun writes the same files. It first checks the solutions on the puzzle page's examples
(example-*, gitignored as puzzle text). An input is one line of instructions over roygbv with no trailing
newline. Any non-empty line is valid, so the cases cover one instruction, one colour, missing colours
(without o, part b isn't 6 * length - 5) and lengths up to 2000.
"""
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 2026_02
COLOURS = "roygbv"
# The maintainer's baselines; `me` is the folder they had before author folders became GitHub usernames.
REF = [next(p for a in ("JonathanGun", "me") if (p := HERE.parent / part / a / "baseline.py").exists()) for part in "ab"]


def cases(rng):
    line = lambda colours, n: "".join(rng.choice(colours) for _ in range(n))
    yield "r"  # one instruction, the colour the robot starts on
    yield "o"
    yield "v" * 7  # one colour
    yield "r" * 40
    yield line("rygbv", 300)  # no o
    yield line("ygbv", 120)  # no r and no o
    yield line("ob", 50)
    yield line("gy", 9)
    yield line("rv", 25)
    yield line("roygb", 700)  # no v
    yield "".join(sorted(line(COLOURS, 60), key="rvbgyo".index))  # already in part b's order
    yield line(COLOURS, rng.randint(2, 10))
    yield line(COLOURS, 1000)
    yield line(COLOURS, 2000)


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
