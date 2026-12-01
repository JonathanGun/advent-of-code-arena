import math
import sys
from collections import Counter

N = 3

ids = [int(line) for line in sys.stdin]
sorted_ids = sorted(Counter(ids).items(), key=lambda x: x[1], reverse=False)
print(math.prod([x[0] for x in sorted_ids[:N]]))
