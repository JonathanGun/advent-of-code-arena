# Breadth-first, one layer at a time, with every press inside C where it can be: each kind of button is a
# map of a bound method over the whole frontier (int.__mul__, int.__rfloordiv__), and a replacement joins
# the frontier into one string of space-separated numbers, so one str.replace covers every value (a digit
# run can't cross a space) and one split reads them back. oct is two table lookups. The values not yet
# shown are one set, todo, so a single & both drops presses past four digits and keeps only new values.
import os

apps, muls, divs, reps = [], [], [], []
octs = bksp = False
for b in input().strip()[1:-1].split("] ["):
    if b == "oct":
        octs = True
    elif b == "bksp":
        bksp = True
    elif b[0] == "*":
        muls.append(int(b[1:]).__mul__)
    elif b[0] == "/":
        divs.append(int(b[1:]).__rfloordiv__)
    elif "->" in b:
        reps.append(b.split("->"))
    else:
        apps.append(int(b).__add__)

hi = [int("%o00" % i) for i in range(157)]
lo = [int("%o" % i) for i in range(64)]
todo = set(range(1, 10000))
total = sum(todo)
layer = {0}
while layer:
    nxt = set()
    if apps:
        tens = list(map((10).__mul__, layer))
        for f in apps:
            nxt.update(map(f, tens))
    for f in muls:
        nxt.update(map(f, layer))
    for f in divs:
        nxt.update(map(f, layer))
    if bksp:
        nxt.update(map((10).__rfloordiv__, layer))
    if octs:  # the octal digits of x, read in decimal: those of x >> 6, then two more for x & 63
        nxt.update([hi[x >> 6] + lo[x & 63] for x in layer])
    if reps:
        text = " ".join(map(str, layer))
        for a, b in reps:
            nxt.update(map(int, text.replace(a, b).split()))
    layer = nxt & todo
    todo -= layer
print(total - sum(todo), flush=True)
os._exit(0)  # skip the interpreter teardown
