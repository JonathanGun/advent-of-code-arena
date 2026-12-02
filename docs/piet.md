# How the Piet entries work

A short primer on Piet, then a walk through each Piet entry with an annotated picture of it.
The pictures come from [`explain/piet.py`](explain/piet.py), which runs an image under the same
rules as `score.py`, records which colour block ran which command, and outlines the phases
listed in the JSON file next to each picture. The website shows them too: open a Piet entry
and press **how it works**.

## Piet in five minutes

The [spec](https://www.dangermouse.net/esoteric/piet.html) is the reference, and
[entries.md](entries.md#piet-entries) lists the choices `score.py` makes where the spec leaves
room.

**Codels and blocks.** A Piet program is a grid of coloured squares called codels (the entries
draw each codel 10 pixels wide). Codels of the same colour that touch side by side form a
colour block, and the program moves from block to block.

**Colours.** There are 18 colours: 6 hues (red, yellow, green, cyan, blue, magenta, in a cycle)
in 3 lightnesses (light, normal, dark, also a cycle), plus white and black.

**Commands.** Nothing is attached to a colour. A command is the change from the block you
leave to the block you enter: how many hue steps forward and how many lightness steps darker.

| hue steps → / darker ↓ | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| **0** | | add | divide | greater | duplicate | in(char) |
| **1** | push | subtract | mod | pointer | roll | out(number) |
| **2** | pop | multiply | not | switch | in(number) | out(char) |

So red to dark red is push, and red to yellow is add. `push` pushes the size, in codels, of
the block being left: a 10-codel block pushes 10. Two-value commands take the second value
from the top as the left operand, so `push 10, push 3, subtract` leaves 7. `greater` leaves 1
or 0, and `not` turns 0 into 1 and anything else into 0. `roll` pops a count and then a
depth, and turns the top *depth* values over *count* times. One turn buries the top value
*depth* deep, and a negative count turns the other way, digging the value at that depth up to
the top. This is the only way to reach below the top, and the entries lean on it.

**Direction.** The interpreter keeps a direction pointer (DP: right, down, left or up) and a
codel chooser (CC: left or right). It leaves a block from the edge furthest along DP, at the
codel furthest to CC's side of that edge. `pointer` pops n and turns DP clockwise n times,
and `switch` pops n and flips CC n times. The program starts at the top-left codel, heading
right.

**Black and white.** Black is a wall. When the next codel is black or off the image, the
interpreter flips CC and tries again, then turns DP clockwise and tries again, eight tries in
all. If all eight fail, the program ends. That is how all four entries stop. White is a free
path: the run slides straight across it, turning clockwise at walls, and moving from white
into a colour runs no command.

**score.py's choices that matter here.** A command that can't be carried out is skipped, which
covers too few values on the stack and `in` at the end of the input. There is no "end of input"
flag, so every entry pushes a 0 before it reads. If nothing arrives, that 0 is still on top.

## Reading the pictures

Each numbered outline is one phase of the program, numbered in the order the run reaches it.
A command happens on the step between two blocks, and the outlines put each block in the
phase of the command it leaves with. The thin line is the path the interpreter took on the
puzzle's example input, and an arrow marks where a slide across white ends, which shows which
way the loops run. `piet.py` checks the outlines against the trace: it warns about any block
the run passed through that no phase covers, and about a section marked as never entered that
the run did enter.

## Day 1: the three most and least common IDs

The input is a list of ID numbers, one per line. Part a prints the product of the three IDs
that occur most often, and part b the product of the three that occur least often, counting
only IDs that occur at all. Both images are 41 × 27 codels, and they share everything but
the key in phase 6.

![Day 1 part a, annotated](explain/2026/01/a/JonathanGun/baseline.png.svg)

### Layout

The code runs along lanes one codel high, four rows apart, alternately right and left.
At the right edge a white rail carries the run down to the next lane: sliding over white,
the run turns clockwise at each wall. At the left edge `push 2, pointer` turns DP from
left to right. The pointer moves the run into a dark blue L-shaped block whose rightmost
codel sits on the next lane, so the run comes out there, heading right. A push of 4 or more
needs a bigger block, so it is drawn three codels tall with a tail along the lane. The tail
ends in a single codel, so the run leaves on the lane whatever CC says. The block before a
stretch of white runs no command, because moving into white runs nothing.

A loop is a stretch of lane that ends in `duplicate, not, not, pointer`. That pops 1 if the
value on top is nonzero and 0 if it is zero. On 1, DP turns a quarter clockwise and the run
takes a white path back to the loop head. On 0 it carries straight on, out of the loop. The
scan loop's way back is a white column that crosses two lanes; where a lane crosses it, the
run just slides over the white.

### The stack, phase by phase

Stacks are written bottom to top. The example in this section is my own input,
`5 3 5 7 3 5 9 7 7 7`: four 7s, three 5s, two 3s and one 9.

1. **Make 1000.** `push 10, duplicate, duplicate, multiply, multiply`: `[1000]`.
2. **Lay out the counters.** Each lap pushes `push 1, not` = 0, swaps it under the count with
   `push 2, push 1, roll`, and subtracts 1. After 1000 laps there are 1000 zeros, one counter
   per possible ID, under the spent count: `[0 × 1000, 0]`. Counter 0 is on top, so counter
   *v* is the *(v+1)*-th from the top.
3. **Count each ID.** `in(number)` reads *v*, and `add` folds the 0 below it into it (the spent
   count the first time, the end-of-input 0 after that). Then
   `duplicate, push 2, add, push 1, push 2, subtract, roll` is a roll of depth *v+2* by -1,
   which digs counter *v* up from under *v*: `[…, v, c]`. `push 1, add` counts it, and
   `push 2, push 1, roll` swaps it under *v*. `push 1, add, push 1, roll` then buries it
   *v+1* deep, back where it came from. Finally `push 1, not` pushes the 0 marker,
   `in(number)` reads the next ID on top of it, and the loop test runs. At the end of the
   input no number arrives, the test sees the 0, and the run falls out of the loop. The
   test treats an ID of 0 as the end of the input, and an ID of 1000 or more would roll
   deeper than the counters, so IDs must be 1 to 999.
4. **Set up the scan.** `duplicate` three times and `push 10 … multiply, subtract` turn
   the leftover 0 into `[counters, 0, 0, 0, -1000]`: three best keys *b1 ≥ b2 ≥ b3* and a loop
   count *i* that runs from -1000 up to 0. *i* is always the next counter's ID minus 1000.
5. **Fetch a counter.** `duplicate, push 5, push 1, roll` parks a copy of *i* under the three
   keys, and `push 6, push 5, roll` digs up the counter that was under the keys:
   `[…, i, b1, b2, b3, i, c]`. Each lap uses up one counter, so the counters come off in ID
   order.
6. **Make its key.** The key packs count and ID into one number that sorts the right way, with
   the ID recoverable as key mod 1000.
   - Part a: `push 10 … multiply` gives 1000·c, and `add` adds *i*: key = 1000·c + ID - 1000.
     More occurrences means a bigger key, and ties go to the bigger ID. In the example, 7
     gets 3007, 5 gets 2005, 3 gets 1003 and 9 gets 9. IDs that never occur get ID - 1000,
     which is below 0.
   - Part b: key = 1000000·(c > 0) - 1000·c + ID - 1000, from `duplicate, not, not` for
     *c > 0* and a second 1000 squared for the million. Fewer occurrences means a bigger key,
     and IDs that never occur still get a key below 0, so they never beat the starting zeros.
     In the example, 9 gets 998009, 3 gets 997003, 5 gets 996005 and 7 gets 995007.
7. **Keep the best three.** The three keys stay sorted, *b1 ≥ b2 ≥ b3*, and the new key goes in
   like an insertion sort without branches:
   - `duplicate, push 3, push 1, roll, subtract` gives *b3 - key*, and
     `duplicate, push 1, not, greater, multiply` keeps it only if it is positive. `add` then
     gives max(key, b3), which takes the place of *b3*.
   - A compare-exchange puts the larger of the top two underneath. It copies both, compares them
     with `greater`, and adds 1, which gives 2 if they are out of order and 1 if not. That
     number is the depth of a one-step `roll`: depth 2 swaps the pair and depth 1 leaves it,
     so there is no branch to draw. One compare-exchange runs on the new value and *b2*.
     `push 3, push 1, roll` moves the smaller result down, and a second compare-exchange runs
     on *b1*. `push 3, push 2, roll` puts the three back in order.
8. **Next counter.** `push 4, push 3, roll` brings *i* back up, `push 1, add` steps it, and the
   loop test sends the run up the white column while *i* isn't 0. In the example the
   scan ends with `[3007, 2005, 1003, 0]` for part a and `[998009, 997003, 996005, 0]` for part b.
9. **Print.** `pop` drops the spent count. Three times, `push 10 … multiply, mod` takes the
   top key mod 1000 to get its ID, and the first two times `push 3, push 1, roll` moves that
   ID under the other two. The first `push 10` comes before the turn at the left edge, where
   `push 2, pointer` uses up only its own 2, so the 10 waits on the stack. `multiply, multiply`
   and `out(number)` print 7·5·3 = 105 for part a and 9·3·5 = 135 for part b.
10. **Stop.** `out(number)` moves the run into the middle codel of a dark cyan bar three
    codels tall at the end of the last lane. The codel chooser only ever picks the end codels
    of an edge, and every neighbour of those is black or off the image, so all eight tries fail.

On my ten-number input the run takes 79,287 commands for part a and 91,287 for part b,
nearly all in the two 1000-lap loops: 11 commands per counter to lay them out, and 68 per
counter to scan them (80 in part b). Each ID read costs 24.

![Day 1 part b, annotated](explain/2026/01/b/JonathanGun/baseline.png.svg)

## Day 2: walking the colour wheel

The input is one line of letters from `roygbv`, the colours of a wheel in the order
r, o, y, g, b, v and back to r. The walk starts on r, and each letter costs the steps forward
round the wheel to that colour: 1 to 6, a full turn when the colour doesn't change. Part a
prints the total. Part b prints 6 per letter less the place, in the order r v b g y o, of
the last of those colours that appears in the line. That is the walk with the letters sorted
in that order, which runs backwards round the wheel: a change of colour that moves back
*k* places costs 6 - *k*, and the *k*'s add up to the last colour's place.

Both images are 32 × 32 codels. The code is a ring two codels thick round the edge, run
clockwise, once per letter. The white 2 × 2 corners turn it: the run slides into the corner,
meets the wall, and turns clockwise. As on day 1, the block before each corner runs no
command. Inside is a Piet colour wheel for decoration, fenced off by black. A spoke runs from
6 o'clock up to a light yellow hub, and the run takes it only at the end of the input.

The phases are numbered in run order. The run starts in the top-left corner, so the top
side comes first, and a letter read on the bottom side is used on the next lap's top.

![Day 2 part a, annotated](explain/2026/02/a/JonathanGun/baseline.png.svg)

### Letter to colour in one division and a mod

The letter codes are r 114, o 111, y 121, g 103, b 98 and v 118. `push 4, divide` and
`push 10, mod` turn them into r 8, o 7, y 0, g 5, b 4, v 9. Mod 6 that is r 2, o 1, y 0, g 5,
b 4, v 3, the wheel order run backwards: -4 minus the letter's place in r o y g b v. Part b
adds 4 and takes mod 6 again, which gives r 0, v 1, b 2, g 3, y 4, o 5, its own order.

### Part a

The ring keeps *T*, the total plus 10, twice over. Because *T* starts at 10 and each step
adds the distance travelled, *T* mod 6 is always the current colour's place plus 4. A lap
starts at the top with `[T, T, q]`, where *q* is the last letter's code divided by 4.

1. **Top: how far short.** `push 10, mod` gives *h = q mod 10*, `add` gives *T + h*, and
   `push 6, mod` gives *s = (T + h) mod 6*. That is *(current place - new place) mod 6*: how far
   the step falls short of a full turn. `[T, s]`
2. **Right: add the step.** `subtract` and `push 6, add` leave *T + 6 - s*, so the step is 1
   to 6 as it should be, and *T* mod 6 moves to the new colour. `duplicate` keeps the second
   copy, and `push 2, not` pushes the end-of-input 0. `[T, T, 0]`
3. **Read a letter** (bottom, right half). `in(char)` reads *c* on top of the 0, and
   `duplicate, not, pointer` pops 0 for a letter, so the run goes on. `[T, T, 0, c]`
4. **Quarter the code** (bottom, left half, then the left side). `add` folds the 0 into the
   letter, and `push 4, divide` gives *q = c // 4*. `[T, T, q]`

*T* starts at 10 without any setup code. The first lap starts on an empty stack, so it skips
every command that needs two values: the top runs `push 10`, then `push 6, mod` makes 4, and
the right side's `push 6, add` makes 10. On my input `gyb`, *T* goes 10, 13, 18, 20, for steps
of 3 (r to g), 5 (g to y) and 2 (y to b).

At the end of the input `in(char)` reads nothing, the 0 is on top, and `duplicate, not`
makes it 1. `pointer` turns DP from left to up, so the yellow block after it leaves upward
instead. Going up, the change of colour is `pop`, which drops the 0. The same block runs
`add` going round the ring and `pop` going up the spoke.

5. **Spoke: print.** `push 10, subtract, out(number)` prints *T - 10*: 10 for `gyb`.
6. **Hub: stop.** The print moves the run into the light yellow disc. Black surrounds it, so
   all eight tries fail and the program ends.
7. **Colour wheel.** Decoration. The run never enters it, on any input.

The input must not end in a newline, because `in(char)` would read it as one more letter. The
puzzle input and the test cases in `2026/02/tests` have none.

![Day 2 part b, annotated](explain/2026/02/b/JonathanGun/baseline.png.svg)

### Part b

Part b needs the running count and the highest place seen so far, *m*. It keeps both in one
number, *Z = -(6 · letters so far - m)*. Then *Z mod 6* is *m*, because Python's mod takes the
divisor's sign. The ring keeps `[Z, m]`, and a lap starts at the top with `[Z, e, e]`, where
*e = m - i* for the last letter's place *i*.

1. **Top: update Z.** `push 6, divide` gives *e // 6*, which is -1 when *i > m* and 0
   otherwise. `multiply` turns that into *i - m* or 0. `add` and `push 6, subtract` leave
   *Z + max(i - m, 0) - 6*: 6 more for the letter, less the gain in *m*. `[Z]`
2. **Right: m = Z mod 6.** `duplicate, push 6, mod` gets *m* back out of *Z*, and `push 2, not`
   pushes the end-of-input 0. `[Z, m, 0]`
3. **Read a letter.** The same as part a. `[Z, m, 0, c]`
4. **Letter to place** (bottom left, then the left side). `add` folds the 0 into *c*, and
   `push 4, divide, push 10, mod, push 4, add, push 6, mod` gives its place *i* in r v b g y o.
   `subtract` gives *e = m - i*, and `duplicate`. `[Z, e, e]`

On the first lap the stack is empty, so the top runs only `push 6, push 6, subtract`: *Z*
starts at 0, and the right side makes *m* = 0 mod 6 = 0. On `gyb`, *Z* goes 0, -3, -8, -14
and *m* goes 0, 3, 4, 4.

5. **Spoke: print.** `pop` drops the 0 and `pop` drops *m*, then
   `duplicate, duplicate, add, subtract` makes *Z - 2Z = -Z* and `out(number)` prints it: 14
   for `gyb`, which is 6·3 less 4 for y.
6. **Hub: stop** and 7. **Colour wheel**: as in part a.

## Making a picture

```sh
python3 docs/explain/piet.py dump 2026/02/a/JonathanGun/baseline.png <input>
python3 docs/explain/piet.py svg docs/explain/2026/02/a/JonathanGun/baseline.png.json 2026/02/a/JonathanGun/baseline.png <input>
```

`dump` lists every block in the order it first ran a command, with the stack after it. A
short run also lists every command. Write the phases into a JSON file under `docs/explain/`
named after the entry's whole path, such as `docs/explain/2026/02/a/JonathanGun/baseline.png.json`,
and `svg` writes `baseline.png.svg` next to it. The entry's viewer on the website picks up that
SVG. Trace a puzzle example, and keep the input file outside the repo: puzzle inputs and
examples are never committed.
