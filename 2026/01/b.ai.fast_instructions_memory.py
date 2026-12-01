import sys

counts = {}
for token in sys.stdin.buffer.read().split():
    counts[token] = counts.get(token, 0) + 1
x, y, z = sorted(counts, key=counts.get)[:3]
print(int(x) * int(y) * int(z))
