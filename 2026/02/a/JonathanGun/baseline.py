import sys

val = { c: i for i, c in enumerate("roygbv") }

s = sys.stdin.read()

ans = 0
cur = 'r'
for c in s:
    ans += (val[c] - val[cur] - 1) % len(val) + 1
    cur = c
print(ans)
