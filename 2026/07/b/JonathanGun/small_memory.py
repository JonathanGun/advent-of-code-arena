# Peak RSS is mostly the interpreter, and each new C path it runs faults in more of it, so this keeps to
# bytes.find, indexing, lists and int arithmetic: no split, no str, no float. A line is found by
# searching the input, as bytes, for a newline, the name and " is ".
# X may sit on a loop, so it is solved by iteration. Every location reachable from X gets a rule,
# position = (v[a] + v[b]) / 2 + c, with a = b for an offset and a = b = slot 0 (always 0) for an "at",
# and Gauss-Seidel sweeps run, last found first, until nothing changes. That converges whenever X is
# uniquely determined: the rules are then a nonsingular x = Mx + c with M >= 0 and row sums <= 1, so M's
# spectral radius is below 1. Positions are ints with 16 bits of fraction; the answer is rounded.
import os
import sys

t = b"\n" + sys.stdin.buffer.read() + b"\n"


def num(i):  # the number at i, maybe signed, times 65536, and where the next one starts
    n = 0
    s = 1
    while True:
        c = t[i]
        i += 1
        if c == 45:
            s = -1
        elif c > 47:
            n = n * 10 + c - 48
        elif c != 43:
            return n * s << 16, i


slot = {b"X": 1}
names = [b"X"]
A = [0]
B = [0]
CX = [0]
CY = [0]
for name in names:  # names grows as the loop goes
    i = t.find(b"\n" + name + b" is ") + len(name) + 5
    c = t[i]
    if c == 97:  # at x,y
        x, i = num(i + 3)
        y, i = num(i)
        A.append(0)
        B.append(0)
    else:
        if c == 98:  # between P and Q
            j = t.find(32, i + 8)
            p = t[i + 8:j]
            q = t[j + 5:t.find(10, j)]
            x = y = 0
        else:  # +dx,+dy from P
            x, i = num(i)
            y, i = num(i)
            p = q = t[i + 5:t.find(10, i)]
        if p not in slot:
            slot[p] = len(names) + 1
            names.append(p)
        if q not in slot:
            slot[q] = len(names) + 1
            names.append(q)
        A.append(slot[p])
        B.append(slot[q])
    CX.append(x)
    CY.append(y)

VX = [0] * len(A)
VY = [0] * len(A)
for _ in range(10000):
    changed = 0
    for i in range(len(A) - 1, 0, -1):
        x = (VX[A[i]] + VX[B[i]] >> 1) + CX[i]
        y = (VY[A[i]] + VY[B[i]] >> 1) + CY[i]
        if x != VX[i] or y != VY[i]:
            VX[i] = x
            VY[i] = y
            changed = 1
    if not changed:
        break
os.write(1, b"%d,%d\n" % (VX[1] + 32768 >> 16, VY[1] + 32768 >> 16))
os._exit(0)
