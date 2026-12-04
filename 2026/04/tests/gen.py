#!/usr/bin/env python3
"""Writes this day's generated tests, random-NN.in and .ans, answered by the maintainer's solutions:

    python3 2026/04/tests/gen.py

Seeded, so a rerun writes the same files. It first checks the solutions on the puzzle page's examples
(example-*, gitignored as puzzle text). An input is a list of barcodes, one per line, 1 to 8 characters of
r o y g b v or ?. Part a sums each line's shortest period, part b takes the shortest period of all lines
joined. The cases cover one character, all wildcards, no wildcards, the wildcard trap (r?g has no period 1
even though no neighbours clash), joins whose period differs from every line's, and random lists built
from a hidden period with some colours blanked out.
"""
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 2026_04
REF = [HERE.parent / part / "JonathanGun" / "baseline.py" for part in "ab"]
COLORS = "roygbv"


def lines(rows):
    return "".join(row + "\n" for row in rows)


def split(rng, s):
    rows, k = [], 0
    while k < len(s):
        n = rng.randint(1, 8)
        rows.append(s[k:k + n])
        k += n
    return rows


def hidden(rng, period, length, blank):
    pat = [rng.choice(COLORS) for _ in range(period)]
    s = "".join("?" if rng.random() < blank else pat[i % period] for i in range(length))
    return lines(split(rng, s))


def cases(rng):
    yield "?\n"
    yield "r\n"
    yield lines(["????????", "???", "?"])  # all wildcards
    yield lines(["r?g", "?r?g", "r??g"])  # the wildcard trap
    yield lines(["rgbrgbrg", "brgbrgbr", "gbrgbrgb"])  # each line and the join have period 3
    yield lines(["rgr", "rg"])  # each line has period 2, the join rgrrg has 3
    yield lines(["roygbv"[i % 6] * rng.randint(1, 8) for i in range(30)])  # runs
    yield lines(["".join(rng.choice(COLORS) for _ in range(rng.randint(1, 8))) for _ in range(40)])  # no wildcards
    yield hidden(rng, 7, 60, 0.5)
    yield hidden(rng, 1, 200, 0.9)
    yield hidden(rng, 37, 500, 0.3)
    yield hidden(rng, 120, 1500, 0.6)
    yield hidden(rng, 600, 2000, 0.4)  # long period
    yield hidden(rng, 1999, 2000, 0.2)  # period close to the length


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
