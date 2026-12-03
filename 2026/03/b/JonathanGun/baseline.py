import sys

# brute force: every square, tilted ones too, by corner (i, j) and edge vector (a, b), a >= 1, b >= 0
# the 4 corners: (i, j), (i+a, j+b), (i+a-b, j+b+a), (i-b, j+a)
# complexity O(n^4)

grid = [line.strip() for line in sys.stdin if line.strip()]
N = len(grid)
cnt = 0
for a in range(1, N):
    for b in range(N - a):
        for i in range(b, N - a):
            for j in range(0, N - a - b):
                points = [(i, j), (i + a, j + b), (i + a - b, j + b + a), (i - b, j + a)]
                cnt += all(grid[ii][jj] == '#' for ii, jj in points)
print(cnt)
