import sys
from collections import Counter

val = { c: i for i, c in enumerate("roygbv") }

s = sys.stdin.read()

# greedy rearrange from r, v, b, g, y, o
counter = Counter(s)
s = ""
for c in ['r', 'v', 'b', 'g', 'y', 'o']:
    s += c * counter[c]

ans = 0
cur = 'r'
for c in s:
    ans += (val[c] - val[cur] - 1) % len(val) + 1
    cur = c
print(ans)
