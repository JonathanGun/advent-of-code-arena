import sys
from typing import List

# all inputs are short.. max 8 chars, we can bruteforce from 1 to 8
# greedy: stopping early when it's already found
# we can start from start of the string, 1st char is always the 1st instruction, unless it's a ?
# I think I'll create 8 sets, 1 for each instruction length. no, I'd need 8 list of sets. 1 for each instruction length, 1 set is for every multiple of i-th char

# example: abcabc
# 1: [{a,b,c}]
# 2: [{a,c,b}, {b,a,c}]
# 3: [{a,a}, {b,b}, {c,c}] -> intentionally store the multiset, just for presentation purpose
# 4: [{a,b}, {b,c}, {c}, {a}]
# 5: [{a,c}, {b}, {c}, {a}, {b}]
# 6: [{a}, {b}, {c}, {a}, {b}, {c}]
# the shortest is 3, where all sets has 1 element

# pseudocode:
# for each input: -- 4006 input
# create List[set] of size N (length of input)
# for (n) each set: -- worst case 8 chars
#   for each i,c in enumerate(input): -- worst case 8 chars
#     if set empty: insert c.
#     if set not empty && c != set[0]: break
#     if set not empty && c == set[0]: continue
#  if reach end of for without breaking: ans += n, break
# worst case 256k ops -> L * C * C

# in second part, total char is 24005

barcodes: List[str] = [line.strip() for line in sys.stdin if line.strip()]
barcodes = [''.join(barcodes)]

ans = 0
for barcode in barcodes:
    for n in range(1, len(barcode) + 1):
        tracker: List[str] = ['' for _ in range(n)]
        for i, c in enumerate(barcode):
            i %= n
            if c == '?': continue
            if not tracker[i]:
                tracker[i] = c
            if tracker[i] != c:
                break
            tracker[i] = c
        else:
            ans += n
            break
print(ans)
