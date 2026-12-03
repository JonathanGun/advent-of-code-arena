import sys

# brute force: every grid-aligned square, by its top-left corner (i, j) and side a
# the 4 corners: (i, j), (i+a, j), (i+a, j+a), (i, j+a)
# complexity O(n^3)

grid = [line.strip() for line in sys.stdin if line.strip()]
N = len(grid)
cnt = 0
for a in range(1, N):
    for i in range(0, N - a):
        for j in range(0, N - a):
            points = [(i, j), (i + a, j), (i + a, j + a), (i, j + a)]
            cnt += all(grid[ii][jj] == '#' for ii, jj in points)
print(cnt)
