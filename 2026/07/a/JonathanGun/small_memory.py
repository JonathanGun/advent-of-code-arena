# Peak RSS is mostly the interpreter, and each new C path it runs faults in more of it, so this keeps to
# bytes.find, indexing and int arithmetic: no split, no str, no float. A line is found by searching the
# input, as bytes, for a newline, the name and " is ". Positions are ints with 16 bits of fraction, so
# halves are exact.
# ponytail: no memo, so a location used twice is worked out twice; SHOVEL's tree is under 40 lines.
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


def pos(name):
    i = t.find(b"\n" + name + b" is ") + len(name) + 5
    c = t[i]
    if c == 97:  # at x,y
        x, i = num(i + 3)
        y, i = num(i)
        return x, y
    if c == 98:  # between P and Q
        j = t.find(32, i + 8)
        a, b = pos(t[i + 8:j])
        c, d = pos(t[j + 5:t.find(10, j)])
        return a + c >> 1, b + d >> 1
    x, i = num(i)  # +dx,+dy from P
    y, i = num(i)
    a, b = pos(t[i + 5:t.find(10, i)])
    return a + x, b + y


x, y = pos(b"SHOVEL")
os.write(1, b"%d,%d\n" % (x >> 16, y >> 16))
os._exit(0)
