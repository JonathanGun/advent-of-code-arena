#!/usr/bin/env python3
"""Writes this day's generated tests, random-NN.in and .ans, answered by the maintainer's solutions:

    python3 2026/07/tests/gen.py

Seeded, so a rerun writes the same files. It first checks the solutions on the puzzle page's examples
(example-*, gitignored as puzzle text). An input is one instruction per line: "A is at x,y", "B is dx,dy
from A" or "C is between A and B". Part a prints where SHOVEL is, part b where X is, as x,y. Each case is
built from known positions, so the solutions' answers are also checked against them. The cases cover a
target given outright, lines in any order, chains through offsets and midpoints, names that differ only
by a letter, unrelated lines about locations that are never pinned down, and, for X only, loops (X halfway
between A and a point defined from X) that only solving the lines together untangles. Answers are whole
numbers.
"""
import random
import string
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 2026_07
REF = [HERE.parent / part / "JonathanGun" / "baseline.py" for part in "ab"]


def off(d):
    return f"{d[0]:+d},{d[1]:+d}"


class Map:
    """Locations with known positions, and the lines that describe them."""

    def __init__(self, rng):
        self.rng, self.pos, self.lines, self.used = rng, {}, [], {"SHOVEL", "X"}

    def name(self):
        while True:
            n = "".join(self.rng.choice(string.ascii_uppercase) for _ in range(self.rng.randint(1, 4)))
            if n not in self.used:
                self.used.add(n)
                return n

    def at(self, n, p=None):
        self.pos[n] = p or (self.rng.randint(9000, 14000), self.rng.randint(9000, 14000))
        self.lines.append(f"{n} is at {self.pos[n][0]},{self.pos[n][1]}")

    def step(self, n):
        """Defines n from locations already placed: an offset, or a midpoint when one lands on whole numbers."""
        known = list(self.pos)
        if self.rng.random() < 0.5 and len(known) > 1:
            for _ in range(20):
                a, b = self.rng.sample(known, 2)
                pa, pb = self.pos[a], self.pos[b]
                if (pa[0] + pb[0]) % 2 == 0 and (pa[1] + pb[1]) % 2 == 0:
                    self.pos[n] = ((pa[0] + pb[0]) // 2, (pa[1] + pb[1]) // 2)
                    self.lines.append(f"{n} is between {a} and {b}")
                    return
        a = self.rng.choice(known)
        d = (self.rng.randint(-200, 200), self.rng.randint(-200, 200))
        self.pos[n] = (self.pos[a][0] + d[0], self.pos[a][1] + d[1])
        self.lines.append(f"{n} is {off(d)} from {a}")

    def loop(self, n):
        """n is between A and Y, and Y is d from n: only true when n = A + d."""
        a, y = self.rng.choice(list(self.pos)), self.name()
        d = (self.rng.randint(-200, 200), self.rng.randint(-200, 200))
        self.pos[n] = (self.pos[a][0] + d[0], self.pos[a][1] + d[1])
        self.pos[y] = (self.pos[n][0] + d[0], self.pos[n][1] + d[1])
        self.lines += [f"{n} is between {a} and {y}", f"{y} is {off(d)} from {n}"]

    def noise(self, k):
        """Lines about locations hanging off one that is never placed."""
        free = [self.name()]
        for _ in range(k):
            n, a = self.name(), self.rng.choice(free)
            if self.rng.random() < 0.3:
                self.lines.append(f"{n} is between {a} and {self.rng.choice(free + list(self.pos))}")
            else:
                self.lines.append(f"{n} is {off((self.rng.randint(-50, 50), self.rng.randint(-50, 50)))} from {a}")
            free.append(n)

    def text(self, shuffle=True):
        if shuffle:
            self.rng.shuffle(self.lines)
        return "".join(line + "\n" for line in self.lines)

    def answers(self):
        return "".join(f"{self.pos[t][0]},{self.pos[t][1]}\n" for t in ("SHOVEL", "X"))


def build(rng, anchors, steps, noise, loops=0, shuffle=True, x_loop=False):
    m = Map(rng)
    for _ in range(anchors):
        m.at(m.name())
    for _ in range(steps):
        m.step(m.name())
    m.step("SHOVEL")  # part a never needs a loop: SHOVEL follows from lines read one at a time
    for _ in range(loops):
        m.loop(m.name())
        m.step(m.name())
    (m.loop if x_loop else m.step)("X")
    m.noise(noise)
    return m.text(shuffle), m.answers()


def cases(rng):
    m = Map(rng)  # both targets given outright
    m.at("SHOVEL", (0, 0))
    m.at("X", (14000, 9000))
    yield m.text(), m.answers()
    m = Map(rng)  # X is SHOVEL, moved by nothing; names that contain the targets' letters
    m.at("XX")
    m.lines.append("SHOVELS is +5,+5 from XX")
    m.pos["SHOVELS"] = (m.pos["XX"][0] + 5, m.pos["XX"][1] + 5)
    m.lines.append("SHOVEL is -5,-5 from SHOVELS")
    m.pos["SHOVEL"] = m.pos["XX"]
    m.lines.append("X is +0,-0 from SHOVEL")
    m.pos["X"] = m.pos["SHOVEL"]
    yield m.text(shuffle=False), m.answers()
    yield build(rng, 1, 3, 0, shuffle=False)  # a chain in reading order
    yield build(rng, 1, 3, 0)  # the same, shuffled so lines use locations defined later
    yield build(rng, 3, 10, 6)  # unrelated lines that never resolve
    yield build(rng, 2, 6, 0, x_loop=True)  # X only follows from solving two lines together
    yield build(rng, 4, 20, 10, loops=3, x_loop=True)
    yield build(rng, 2, 40, 0)  # midpoints of midpoints
    yield build(rng, 5, 60, 30, loops=5)
    yield build(rng, 10, 120, 60, loops=10, x_loop=True)
    yield build(rng, 1, 200, 100)
    yield build(rng, 20, 300, 150, loops=20, x_loop=True)
    yield build(rng, 30, 400, 400, loops=30)
    yield build(rng, 50, 600, 300, loops=40, x_loop=True)


def solve(text):
    return "".join(subprocess.run([sys.executable, ref], input=text, capture_output=True, text=True,
                                  check=True).stdout.strip() + "\n" for ref in REF)


def main():
    for inp in sorted(HERE.glob("example-*.in")):
        for part, want in enumerate(inp.with_suffix(".ans").read_text().split()):
            if want != "-":
                got = subprocess.run([sys.executable, REF[part]], stdin=inp.open(), capture_output=True,
                                     text=True, check=True).stdout.strip()
                assert got == want, f"{REF[part]} on {inp.name}: got {got}, want {want}"
    for old in HERE.glob("random-*"):
        old.unlink()
    for i, (text, want) in enumerate(cases(random.Random(SEED)), 1):
        got = solve(text)
        assert got == want, f"case {i}: got {got!r}, want {want!r}"
        (HERE / f"random-{i:02d}.in").write_text(text)
        (HERE / f"random-{i:02d}.ans").write_text(got)


if __name__ == "__main__":
    main()
