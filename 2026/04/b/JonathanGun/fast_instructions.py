import sys
from typing import Dict, List


def smallest_period(s: str) -> int:
    # Bitmask per character: bit i of masks[c] is set iff s[i] == c.
    masks: Dict[str, int] = {}
    for i, c in enumerate(s):
        if c != "?":
            masks[c] = masks.get(c, 0) | (1 << i)
    known = 0
    for m in masks.values():
        known |= m
    # (mask, known positions holding a *different* char)
    pairs = [(m, known ^ m) for m in masks.values()]

    L = len(s)
    bad: List[int] = [-1] * L  # cache: 1 if some i has s[i], s[i+d] known and different

    def clashes(d: int) -> int:
        if bad[d] == -1:
            # (m >> d) bit i set  <=>  s[i+d] == c; & others  <=>  s[i] known and != c
            bad[d] = 1 if any((m >> d) & others for m, others in pairs) else 0
        return bad[d]

    # With wildcards, shift n alone isn't enough ("a?b" vs period 1):
    # period n needs no clash at any multiple of n.
    for n in range(1, L + 1):
        if not any(clashes(d) for d in range(n, L, n)):
            return n
    return L


barcodes: List[str] = [line.strip() for line in sys.stdin if line.strip()]
barcodes = [''.join(barcodes)]
print(sum(smallest_period(b) for b in barcodes))
