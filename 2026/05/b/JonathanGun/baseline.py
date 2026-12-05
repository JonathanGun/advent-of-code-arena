import sys
from typing import Iterator, List, Tuple
from collections import deque

MAX_DISPLAY = 9999  # part two: screen shows at most four digits

# button lists
appends: List[int] = []
multiplies: List[int] = []
divides: List[int] = []
replaces: List[Tuple[str, str]] = []
hasOct: bool = False
hasBksp: bool = False


def press_all(cur: int) -> Iterator[int]:
    """Yield the value shown after pressing each button once, starting from cur."""
    for btn in appends:
        yield cur * 10 + btn
    for btn in multiplies:
        yield cur * btn
    for btn in divides:
        yield cur // btn
    for a, b in replaces:
        yield int(str(cur).replace(a, b))
    if hasOct:
        yield int(format(cur, "o"))
    if hasBksp:
        yield cur // 10


buttons = [x.lstrip("[").rstrip("]") for x in sys.stdin.read().strip().split("] [")]
for button in buttons:
    if button == "oct":
        hasOct = True
        continue
    if button == "bksp":
        hasBksp = True
        continue
    if button[0] == "*":
        multiplies.append(int(button[1:]))
        continue
    if button[0] == "/":
        divides.append(int(button[1:]))
        continue
    if (xy := button.split("->")) and len(xy) > 1:
        replaces.append((xy[0], xy[1]))
        continue
    appends.append(int(button))

# BFS over every reachable display value. A press that would go past
# four digits does nothing, so the screen keeps the current value,
# which is already counted. That means we can just skip the press.
seen = {0}
queue = deque([0])
while queue:
    cur = queue.popleft()
    for nxt in press_all(cur):
        if nxt > MAX_DISPLAY or nxt in seen:
            continue
        seen.add(nxt)
        queue.append(nxt)
print(sum(seen))
