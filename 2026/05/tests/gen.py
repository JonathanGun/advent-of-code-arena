#!/usr/bin/env python3
"""Writes this day's generated tests, random-NN.in and .ans, answered by the maintainer's solutions:

    python3 2026/05/tests/gen.py

Seeded, so a rerun writes the same files. It first checks the solutions on the puzzle page's examples
(example-*, gitignored as puzzle text). An input is one line of buttons: [A] appends, [*A] multiplies,
[/A] divides, [A->B] replaces digits, [oct] and [bksp]. Part a sums the values reachable in at most three
presses, part b every value reachable while the screen holds four digits. Each case is also answered from
the puzzle's wording (at most three presses, appending as text), and kept only where both agree, so the
tests never rest on how the solutions read it. Appends are one digit and replacements never write a
leading 0, where the wording leaves the display unclear.
"""
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 2026_05
REF = [HERE.parent / part / "JonathanGun" / "baseline.py" for part in "ab"]


def press(cur, btn):
    if btn == "oct":
        return int(format(cur, "o"))
    if btn == "bksp":
        return cur // 10
    if btn[0] == "*":
        return cur * int(btn[1:])
    if btn[0] == "/":
        return cur // int(btn[1:])
    if "->" in btn:
        a, b = btn.split("->")
        return int(str(cur).replace(a, b))
    return int(str(cur) + btn) if cur else int(btn)


def wording(buttons):
    seen, layer = {0}, {0}
    for _ in range(3):
        layer = {press(v, b) for v in layer for b in buttons}
        seen |= layer
    reach, todo = {0}, [0]
    while todo:
        cur = todo.pop()
        for nxt in (press(cur, b) for b in buttons):
            if nxt <= 9999 and nxt not in reach:
                reach.add(nxt)
                todo.append(nxt)
    return f"{sum(seen)}\n{sum(reach)}\n"


def line(buttons):
    return " ".join(f"[{b}]" for b in buttons) + "\n"


def button(rng, kind):
    d = lambda lo=1: str(rng.randint(lo, 9))
    return {"append": lambda: d(0), "mul": lambda: "*" + str(rng.choice([2, 3, 7, 9, 11, 25, 100])),
            "div": lambda: "/" + d(2), "rep": lambda: rng.choice([d(0), d() + d(0)]) + "->" + d(),
            "oct": lambda: "oct", "bksp": lambda: "bksp"}[kind]()


def rand(rng, n):
    kinds = ["append", "mul", "div", "rep", "oct", "bksp"]
    while True:  # draw until the solutions and the wording agree
        buttons = list(dict.fromkeys(button(rng, rng.choice(kinds)) for _ in range(n)))
        if solve(line(buttons)) == wording(buttons):
            return line(buttons)


def cases(rng):
    yield line(["bksp"])  # nothing moves off 0
    yield line(["0"])  # appending 0 to 0
    yield line(["0->8", "bksp"])  # a replacement that reads the 0 on the screen
    yield line(["7", "bksp"])  # three presses reach every shorter run too
    yield line(["5", "*1000", "bksp"])  # part b drops presses past four digits
    yield line(["1", "oct", "/1"])  # oct, and [/1] keeps each shorter result for later presses
    yield line(["9", "99->1", "oct", "bksp"])  # a two-digit replacement
    yield line([str(k) for k in range(10)] + ["bksp"])  # every digit: part b reaches all of 0..9999
    for n in (3, 5, 7, 9, 12, 16):
        yield rand(rng, n)


def solve(text):
    return "".join(subprocess.run([sys.executable, ref], input=text, capture_output=True, text=True,
                                  check=True).stdout.strip() + "\n" for ref in REF)


def main():
    for inp in sorted(HERE.glob("example-*.in")):
        got = solve(inp.read_text()).split()
        for part, want in enumerate(inp.with_suffix(".ans").read_text().split()):
            assert want in ("-", got[part]), f"{REF[part]} on {inp.name}: got {got[part]}, want {want}"
    for old in HERE.glob("random-*"):
        old.unlink()
    for i, text in enumerate(cases(random.Random(SEED)), 1):
        ans = solve(text)
        assert ans == wording([b.strip("[]") for b in text.split()]), f"case {i}: {text}"
        (HERE / f"random-{i:02d}.in").write_text(text)
        (HERE / f"random-{i:02d}.ans").write_text(ans)


if __name__ == "__main__":
    main()
