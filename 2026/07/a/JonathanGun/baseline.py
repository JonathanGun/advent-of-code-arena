import sys
from fractions import Fraction

TARGET = "SHOVEL"


def equation(w: list[str], axis: int) -> dict:
    """One line -> {name: coefficient, "": constant}, meaning they sum to 0."""
    eq = {}
    def add(k, c): eq[k] = eq.get(k, 0) + c
    add(w[0], 1)
    if w[2] == "at":         # A = x
        add("", -Fraction(w[3].split(",")[axis]))
    elif w[2] == "between":  # D = E/2 + B/2
        add(w[3], Fraction(-1, 2))
        add(w[5], Fraction(-1, 2))
    else:                    # B = A + dx
        add(w[4], -1)
        add("", -Fraction(w[2].split(",")[axis]))
    return eq


def eliminate(eq: dict, var: str, pivot: dict) -> None:
    """Remove var from eq by substituting pivot (where pivot[var] == 1)."""
    k = eq.pop(var)
    for u, c in pivot.items():
        if u != var:
            eq[u] = eq.get(u, 0) - k * c


def solve(lines: list[list[str]], axis: int) -> Fraction:
    pivots = {}  # name -> equation that defines it
    for w in lines:
        eq = equation(w, axis)
        for v in [v for v in eq if v in pivots]:
            eliminate(eq, v, pivots[v])
        v = next((u for u, c in eq.items() if u and c), None)
        if v is None:
            continue  # nothing new in this line
        eq = {u: c / eq[v] for u, c in eq.items() if c}
        for p in pivots.values():
            if v in p:
                eliminate(p, v, eq)
        pivots[v] = eq
    return -pivots[TARGET].get("", 0)


lines = [line.split() for line in sys.stdin if line.strip()]

print(f"{float(solve(lines, 0)):.10g},{float(solve(lines, 1)):.10g}")
