import sys

# a square = corner (i, j) + edge vector v = (a, b), with a >= 1, b >= 0
# w = v rotated 90 deg = (-b, a)
# corners: p, p+v, p+v+w, p+w
# all b, tilted squares too
# each row is a bitmask, so all j are checked at once: O(n^3) big-int ops

grid = [line.strip() for line in sys.stdin if line.strip()]
N = len(grid)
rows = [sum(1 << j for j, ch in enumerate(line) if ch == '#') for line in grid]
cnt = 0
for a in range(1, N):
    for b in range(N - a):
        for i in range(b, N - a):
            m = rows[i] & (rows[i + a] >> b) & (rows[i + a - b] >> (a + b)) & (rows[i - b] >> a)
            cnt += m.bit_count()
print(cnt)
