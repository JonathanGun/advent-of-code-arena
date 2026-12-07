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

## Day 3: every pair of trees in one multiplication

The input is a square grid of `#` (a tree) and `.` lines. Part a counts the grid-aligned
squares with a tree at all four corners. Piet has no arrays and no bitwise AND, but its
numbers have no size limit, and a multiplication of two big numbers does a lot of work in one
command. The entry turns each row into a few big numbers, multiplies them so that one product
lists every pair of trees in the row, then multiplies those lists two rows at a time. There is
no part b entry: tilted squares need four trees at four different columns of four rows, which
no product of two row numbers can line up, and checking the 33 million candidate squares of a
141 × 141 grid one by one takes far more than the 60 seconds `score.py` allows at about 300,000
commands a second.

![Day 3 part a, annotated](explain/2026/03/a/JonathanGun/baseline.png.svg)

### Layout

The image is 90 × 88 codels, with about 900 colour blocks, so the code is folded into 29 lanes
one codel high, three rows apart. Even lanes run right and odd lanes run left, and the turns are
day 1's: a white rail down at the right edge, and `push 2, pointer` into an L-shaped block at the
left edge. A block bigger than one codel grows up into the row above its lane, never over its
last codel, so the run always leaves it on the lane.

Every loop is a white column. Its head is a white codel on a right-going lane, and its test ends
on a later left-going lane, right under the head, with `pointer` into a one-codel block. A 1 turns
the run from left to up: it slides up the column, crossing the lanes in between on white codels,
meets black above the head, turns right, and runs the body again. A 0 lets it carry on left. Loops
nest (the character loop inside the row loop, the step loop inside the pass loop), and each open
loop keeps its column white on every lane until it closes. Crossing white runs no command, so the
code after any white codel starts from a fresh block. The layout was found by a small assembler
that places the blocks and tries each head position for the shortest image; the white stretches
are where a loop had to wait for the next right-going lane or the next column. Like day 1, the
program ends in a three-codel bar.

### The numbers

Write *b_j* for the tree bit at column *j* of a row of width *N*, B = T = 144 and MT = B^T, so a
base-MT digit holds 144 base-B digits. For each row the entry builds

- H = Σ *b_j* MT^j,
- F1 = Σ *b_j* M1^(143-j) with M1 = MT / B, and F2 = Σ *b_j* M2^(143-j) with M2 = MT·B.

In H·F1, after a division by MT^*N*·M1^(143-*N*), the term for the pair of columns *j* and
*j + a* sits in base-MT digit *a* - 1, at base-B place 144 - *N* + *j*. In H·F2, after a division
by MT^(*N*+1)·M2^(143-*N*), it sits in the same digit at place *N* - *j*. So Q and R, cut out of
the two products, list every pair of trees *a* apart, for every *a*, one *a* per digit, with
columns running forwards in Q and backwards in R. For an upper row *u* and the row *u + a* below, the
lag-*a* digits *q* (from row *u*'s Q) and *r* (from row *u + a*'s R) multiply to a number whose
base-B digit 144, where places 144 - *N* + *j* and *N* - *j* meet, is the sum over *j* of the pairs
the two rows share: the number of squares
of side *a* with those rows as top and bottom. B = 144 is more than any such count, so no digit
carries into the next.

### The stack, phase by phase

1. **Constants.** `push 12, duplicate, multiply` makes B = 144. 12 cubed twice and squared five
   times makes MT = 12^288 = 144^144, with M1 = MT / B and M2 = MT·B, and MT^144 to start the table.
2. **Power table.** 144 laps, *j* from 143 down to 0. Each lap buries P = MT^*j*, P1 = M1^(143-*j*)
   and P2 = M2^(143-*j*) under the loop state, so entry 0 ends on top: `[table, MT, M1, M2, …]`.
   With the table, reading never multiplies two big numbers; it only adds.
3. **Set up.** Drop the loop state and push Ri = 1, the row count *n* = 0 and the width *W* = 0:
   `[table, MT, Ri, n, W]`.
4. **Start a row.** H, F1, F2 and the column *j* start at 0.
5. **Read a character.** `in(char)` reads *c*, and *c* // 11 is 3 for `#`, 4 for `.` and 0 for
   the newline: mod 2 that is *b*, and the 0 ends the loop. `roll` brings the top table entry up
   from under the values above the table, *b*·P, *b*·P1 and *b*·P2 are added to H, F1 and F2,
   and a roll as deep as the whole table puts the entry at its bottom, which brings the next entry
   to the top. *j* goes up by 1. The newline runs the loop too, with *b* = 0, so its entry, for
   column *N*, ends at the bottom of the table.
6. **Every pair in one product.** The newline's entry gives P = MT^*N*, P1 and P2 for the
   divisors. Q = (H·F1 // (P·P1)) mod MT^(*N*-1-*i*) keeps the lags that still have a row *a*
   below row *i*, and R = (H·F2 // (P·MT·P2)) mod Ri keeps the *i* lags that have a row *a* above.
   Ri is multiplied by MT, *n* goes up by 1 and *W* = *j* = *N* + 1.
7. **Realign the table.** Entries go from the top of the table to the bottom until *j* = 144, so
   entry 0 is back on top.
8. **Queue the row.** Q and R are rolled down under the table, on top of the rows before. The row
   loop goes round while *n* < *W* - 1, so it stops after *N* rows without reading past the end:
   the input must end with a newline.
9. **Drop the table.** 432 laps of `roll, pop`: `[Q₀, R₀, …, Q_(N-1), R_(N-1), MT, n]`.
10. **Set up the passes.** `[0, queue, S, MT, B, Dq, Dw, N, k]`: the answer *S* = 0, the depth
    *Dq* = 2*N* + 7 of the oldest queue item, the depth *Dw* of the oldest window item, and *k* = *N*
    steps per pass. The 0 under the queue is the window, which holds the last *a* rows' digits *q*.
11. **One row of one pass.** A roll *Dq* deep digs up the oldest Q. `mod` MT takes its lowest
    digit *q*, `divide` leaves the rest, which is rolled under the state, on top of the queue.
    The same for R gives *r*. A roll *Dw* + 2 deep digs up the oldest window item, the *q* of the
    row *a* above, and `multiply`, `divide` by MT and `mod` B leave its count, which is added to
    *S*. The new *q* goes into the window. After *N* steps every row has given up one digit, so the
    next pass sees the next *a*. Rows near the top have no row *a* above: their R digit is 0.
12. **Next side length.** Pop *k*, roll one more 0 into the window, add 1 to *Dw* and go round
    while the window is shorter than *N*.
13. **Print and stop.** `out(number)` prints *S* and moves the run into a three-codel bar.

A row of the 141 × 141 puzzle input costs 103 commands per character, and a step 142, so the run
takes 5.0 million commands, in about 17 seconds under `score.py`. Most of the time goes to
interpreting commands; the big numbers, up to about 290,000 bits, take roughly a third of it.
The grid must be square, at most 142 wide, and end with a newline.

## Day 4: every clash in one product

The input is a list of barcodes, one per line, made of `roygbv` and `?` for a colour that can't be
read. A barcode's cost is its shortest period: the smallest *n* such that the known colours *n*
apart, *2n* apart, and so on, all agree. Part a prints the sum of the costs, and part b the cost
of all the lines joined into one string. Checking only the colours *n* apart isn't enough: in
`r?g` no two neighbours clash, but `r` and `g` are 2 apart, so period 1 fails.

Both entries rest on one trick. Give each colour a number *v* (`?` gets 0) and a flag *k* = 1 for
a known colour, and write the barcode three times as numbers in a base *y*, one digit per
position: A with the *v*s, B with the *v*²s, and K with the *k*s. Then take the same three
backwards, Ar, Br and Kr. In the product of a forward number and a backward one, the digit for
distance *d* sums the pairs of positions *d* apart, so

  G = B·Kr + K·Br - 2·A·Ar

has, at distance *d*, the sum over the known pairs *d* apart of *v_a*² + *v_b*² - 2·*v_a*·*v_b* =
(*v_a* - *v_b*)². That is the clash weight *g_d*: no term is negative, so it is 0 exactly when
every known pair at that distance agrees, and a `?` adds nothing. *n* is a period when
*g_n* + *g_2n* + ... = 0. Three multiplications give every *g_d* at once.

Both images come from day 3's assembler and share its layout: lanes one codel high, white rails
and `push 2, pointer` turns at the ends, loops on white columns, and a three-codel bar at the end.
Neither input needs to end with a newline.

![Day 4 part a, annotated](explain/2026/04/a/JonathanGun/baseline.png.svg)

### Part a

The image is 49 × 49 codels. A line is at most 15 characters, so all six numbers fit in one pair:
*t* = *v* + W·*v*² + W²·*k* packs the three values for a character into three lanes, W = *y*^32
apart, and each line builds just F = Σ *t_i* *y*^*i* and its reverse Fr. In F·Fr, lane 3 holds
B·Kr + K·Br and lane 0 holds A·Ar, and no other pair of lanes lands on either.

1. **Constants.** `push 6` and three multiplications make *y* = 6^6 = 46656, and five squarings
   make W = *y*^32. The total T starts at 0, and the first character is read on top of a 0:
   `[T, W, y, 0, c]`.
2. **Start a line.** F = 0, Fr = 0 and P = 1 go under the character and its 0.
3. **Read a character.** `add` folds the 0 into *c*, and `push 7, push 3, multiply, mod` gives
   *v* = *c* mod 21: r 9, o 6, y 16, g 19, b 14, v 13 and `?` 0. `duplicate, not, not` gives *k*,
   and two multiplications by W build *t*. Then F += *t*·P, Fr = (Fr + *t*)·*y* and P = P·*y*, so
   after *L* characters Fr holds *t_j* at *y*^(*L* - *j*). The next character is read on a 0, and
   `duplicate, push 10, greater` goes round again for anything above 10. A newline, or the 0 left
   at the end of the input, stops the loop.
4. **Every clash in one product.** `mod` and `pop` clear what stopped the loop: 0 mod 10 is 0
   after a newline, and at the end of the input the top is the 0 itself, so the mod by zero is
   skipped. Both leave `[…, P, 0]`. X = F·Fr, and lane 3 of X less twice lane 0 has *g_d* at
   *y*^(*L* + *d*), so dividing by P = *y*^*L* leaves G with *g_d* as digit *d*. n = 0 and Yn = 1.
5. **Next period.** *n* + 1, Yn = *y*^*n*, R = G // Yn puts *g_n* in the bottom digit, and acc = 0.
6. **Every multiple.** acc += R mod *y*, and R //= Yn brings up *g_2n*, *g_3n*, ... until R is 0.
7. **Next n?** `pop` drops R, and the loop goes round while acc isn't 0. A line of length *L*
   has nothing *L* or more apart, so *n* = *L* always passes.
8. **Add it up.** T += *n*. The next line's first character is read on a 0, and the line loop
   goes round if one arrived.
9. **Print and stop.** Three `pop`s leave T, and `out(number)` prints it into the bar.

For `r?gr?g`, with *v* = 9, 0, 19, 9, 0, 19, the weights for *d* = 1 to 5 are 100, 200, 0, 0 and
100. Period 1 fails on *g_1*, period 2 on *g_2* + *g_4* = 200, and period 3 passes with *g_3* = 0:
the line costs 3. For `r?g`, *g_1* = 0 but *g_2* = 100, so period 1 fails on the multiple and the
cost is 2.

A character costs 87 commands and a line about 380 more, so the 4006-line stand-in input takes
3.6 million commands, about 5.5 seconds under `score.py`.

![Day 4 part b, annotated](explain/2026/04/b/JonathanGun/baseline.png.svg)

### Part b

The joined string is about 24,000 characters, so the six numbers are each about 600,000 bits.
Packing them into lanes would make every character's update as big as the whole lane block, so
part b keeps the six as separate numbers. Each update is then a small multiple or a multiply by
*y*, on a number that grows one digit per character. The image is 59 × 55 codels.

1. **Constants.** *y* = 7^9 = 40353607, big enough for a digit of B·Kr + K·Br on strings up to
   about 55,000 characters. P = 1, and A, B, K, Ar, Br and Kr start at 0.
2. **Read a character.** As in part a, *v* = *c* mod 21 and *k*. The reverse numbers take
   Kr = (Kr + *k*)·*y*, Ar = (Ar + *v*)·*y* and Br = (Br + *v*²)·*y*, the forward ones
   K += *k*·P, B += *v*²·P and A += *v*·P, and then P = P·*y*.
3. **Next line.** The same `mod, pop` as part a, then the next line's first character. Nothing
   resets, so the positions run on and the lines are joined.
4. **Every clash in one product.** G = B·Kr + K·Br - 2·A·Ar, divided by P = *y*^N, has *g_d* as
   digit *d*. R = G // *y* puts *g_1* at the bottom, and Yn = 1, *n* = 0.
5. **Next period.** *n* + 1 and Yn = *y*^*n*. X = R mod *y* is *g_n*, and R //= *y* moves on to
   the next. Most *n* fail right here, and checking every multiple of each of them would take a
   big division per multiple, so the multiples are only checked when X is 0: Z = (G·[X = 0]) // Yn,
   which is 0 straight away otherwise. acc starts at X.
6. **Every multiple.** acc += Z mod *y* and Z //= Yn, while Z isn't 0. When X wasn't 0, Z is
   already 0 and this runs once for nothing.
7. **Next n?** `pop` drops Z, and the scan goes round while acc isn't 0.
8. **Print and stop.** `out(number)` prints *n* into the bar.

A character costs 143 commands, so reading takes about 3.4 million, and the big-number updates
add a few seconds of their own. The stand-in input, with period 1009, runs 3.9 million commands
in about 9.5 seconds. The scan costs about 70 commands per *n*, so a string with no period at
all, whose answer is its length, runs 6.5 million in about 18 seconds.

## Day 5: a calculator in lists

The input is one line of calculator buttons, such as `[9] [*9] [/2] [1->9] [oct] [bksp]`. `[d]`
appends a digit, `[*A]` and `[/A]` multiply and divide (rounding down), `[A->B]` replaces every
A in the decimal form with B, `[oct]` reads the octal digits of the value as decimal, and
`[bksp]` drops the last digit. The screen starts at 0. Part a prints the sum of the distinct
values three presses can show, and part b the sum of every value 0 can reach when a press past
9999 does nothing.

Piet has no lists, so a list is a number: each button kind is one big number that gains a digit
per button, over a sentinel 1, and the entries walk it with `mod` and `divide`. Both parts read
the buttons the same way. A button's number is read a character at a time, and the character
after it names the kind: mod 10, `]` is 5, `-` 7, `*` 4, `/` 9, `o` 3 and `b` 0. The operand after
`*`, `/` or `->` is the only place `in(number)` is used, because there a number is certain.
Backspace is filed as a divide by 10, and a replace as 128·B + A.

### Layout

Both images come from a new assembler in day 3's style, with lanes one codel high and three rows
apart, loops on white columns, and a three-codel bar at the end. Part a is 200 × 195 codels with
about 1,500 colour blocks, and part b is 200 × 204 with about 2,200. Three things are new.

- **Skips.** An `if` is a `pointer` into a one-codel block. On a right-going lane a 1 turns the
  run down; on a left-going lane `push 3, multiply` first makes it a 3. Either way the run slides
  down a white column past the code it skips, to a white codel on a later left-going lane.
- **Early turns.** A lane can end short of the edge, so a turn doesn't have to cross a whole
  lane of white. A right-going lane turns down a three-codel white column at the cursor, and a
  left-going lane turns into an L-shaped block, and the next lane starts there.
- **No idle white.** Once everything is placed, a block that runs into white along its lane
  widens over it, as does a fresh block entered from white whose size isn't pushed, up to the
  white that columns, rails and loop heads need. The interpreter slides about half a microsecond
  per white codel, and in part b this cut the white steps by about a sixth.

### Part a

![Day 5 part a, annotated](explain/2026/05/a/JonathanGun/baseline.png.svg)

A layer is one number in base 10^12 with a digit per value, and the third layer, a few thousand
values with repeats, goes through a hash table of 8191 slots kept on the stack.

1. **Frame.** 8191 zeros make the hash table. On top go the four button lists, the oct flag, the
   sum S = 0, CUR = 10^12 (the layer holding just 0), NXT = 1 and a layer count of 3.
2. **Read a button.** The separator before each button is read on a 0, and `pop, pop` drops it.
   `in(char)` drops the `[`, and a digit loop reads characters while *c* - 48 is a digit, so *n*
   is the number after the `[` and the first other character is left on top.
3. **File it.** That character mod 10 names the button, and its number goes into its list as one
   more digit: base 16 for appends, 1024 for multiply and divide, 65536 for replace. The next
   separator is read on a 0, and a space goes round again. A newline or the end of the input stops
   the loop, and `mod, pop` clear either, as on day 4.
4. **Next value.** *v* = CUR mod 10^12 and CUR //= 10^12, while CUR holds more than its sentinel.
5. **Append.** *w* = 10*v* + *d* for each digit *d*, onto NXT as one more digit.
6. **Multiply.** *w* = *v*·A.
7. **Divide.** *w* = *v* // A.
8. **Replace.** A = code mod 128 and B = code // 128. *v*'s digits are reversed behind a
   sentinel 1 and read back from the left. A one-digit A compares each digit and writes B or the
   digit into the result. A two-digit A keeps a two-digit buffer, which turns into B on a match and
   restarts, or else passes its older digit on.
9. **Oct.** *q* = *v*, then *q* //= 8 and acc += *p*·*q* with *p* = 2, 20, 200, ... until *q* is
   0: *v* + 2·Σ 10^(*k*-1)·(*v* // 8^*k*) is *v*'s octal digits read as decimal.
10. **Next layer.** CUR = NXT, NXT = 1, and the count goes down, three times.
11. **Count the distinct values.** For each *w* of the last layer, key = *w* + 1 starts at slot
    key mod 8191 and walks past other keys. An empty slot takes the key and adds *w* to S, and a
    slot that already holds the key stops the walk.
12. **Print and stop.** `out(number)` prints S into the bar.

The 8191 zeros take 82,000 commands. The stand-in input, 14 buttons, runs 750,000 commands in
about 1.2 seconds, 300,000 of them in the hash table and 200,000 in replacements.

### Part b

![Day 5 part b, annotated](explain/2026/05/b/JonathanGun/baseline.png.svg)

Part b keeps the values still to try in one number too, WL, in base 10000, and the visited set
in 100 numbers of 100 bits. Piet has no bitwise AND, so a table of the powers of two below it
gives each bit by a division and a mod. The stand-in input reaches 9480 values.

1. **Powers of two.** 2^297 is halved down to 1, leaving P[*k*] = 2^*k* on the stack.
2. **Frame.** 100 zeros make the visited table T, and T[0] = 1 marks 0. On top go the lists, the
   oct flag, S = 0 and WL = 10000, holding the start value 0.
3. **Read a button** and 4. **File it**, as in part a.
5. **Next value.** *v* = WL mod 10000 and WL //= 10000. After every button the loop goes round
   while WL holds more than its sentinel.
6. **Append.** Only when *v* < 1000, so *w* = 10*v* + *d* stays at most 9999.
7. **Visit.** Where *w* can pass 9999, it is dropped first. *j* = *w* // 100 and *k* = *w* mod 100
   pick T[*j*] and P[*k*], copied up with `roll`, and T[*j*] // P[*k*] mod 2 is *w*'s bit. If it is
   clear, T[*j*] += P[*k*], S += *w* and WL = WL·10000 + *w*.
8. **Multiply** and 9. **Divide**, each visited.
10. **Replace mask.** M adds 8^*d* for each of *v*'s four digits and 8^*n* for each of its three
    two-digit windows *n*, both looked up in P. (M // 8^A) mod 8 is then 0 whenever A is nowhere in
    *v*, which is most of the time.
11. **Replace.** Buttons whose A isn't in M are skipped, since they would change nothing. The rest
    run part a's replacement, and the result is visited.
12. **Oct.** *v* < 32768, so the closed form *v* + 2·(*q*1 + 10*q*2 + 100*q*3 + 1000*q*4), with
    *q_k* = *v* // 8^*k*, needs no loop.
13. **Print and stop.** `pop` drops WL, and `out(number)` prints S into the bar.

A value costs about 1,400 commands, a third of them in visits. The stand-in input runs 13.4
million commands in about 20 seconds, and the page example 7.1 million in about 11.

## Day 7: following the map

The input is one line per location, saying where it is: `A is at 10606,13707`,
`B is +17,-161 from A`, or `D is between E and B`, the exact midpoint. Part a prints where SHOVEL
is, and part b where X is. X can sit on a loop, such as `X is between A and Y` with
`Y is +3,+4 from X`, so following the lines from X never reaches the bottom. That line pair holds only
for X = A + (3, 4).

Both images are 130 × 159 codels with about 1,900 colour blocks, laid out by day 5's assembler
unchanged. The two parts are one program: the frame ends with the target's name, and that constant
is the only difference.

The program reads every line into one number, a record, and keeps the records at the bottom of the
stack. Then it works out the target depth first, the way a recursive solution with a memo would.
PATH, the lines being worked on, is a stack of records, and MEMO holds a value for each name worked
out so far. Piet has no lists, so both are big numbers in base BE = 2^500, newest entry lowest, as
on day 5. Searching the records for a name is a loop of rolls: each roll as deep as the whole stack
brings the bottom record up, and a copy goes back on top of the records. They only turn round, so
nothing needs to remember where the last search stopped.

A value is carried as a linear expression in one unknown: an entry (A, B, o) means the position
(A + B·t_o / SK) / SK, where t_o is the unknown position of name o and SK = 2^80. Both coordinates
share one number, x·2^20 + y, and B is the same for both, since a line weights each coordinate the
same. A name on PATH has the entry (0, SK, itself), so a line that leads back to it gets an
expression in it, and when the expression comes back to the name's own line, the line solves for
it. Midpoints halve A and B, and 80 bits of fraction keep 80 halvings exact; the answer is rounded
at the end.

![Day 7 part a, annotated](explain/2026/07/a/JonathanGun/baseline.png.svg)

### Reading the lines

1. **Frame.** N = 0 counts the records. The constants are L = 2^20, the field size C = 2^100,
   the scale SK = 2^80, a bias AB = 2^140, BE = 2^500, the entry DEF for (0, 0, 0) and K0 for a
   name's start entry. MEMO = 1 and PATH = 1 are empty lists, and the target goes on top, its letter
   codes read as base-100 digits: 837279866976 for SHOVEL, 88 for X.
2. **Read a name.** A line's first letter is read on a 0, and each letter makes code = 100·code +
   *c* while *c* > 64. `mod, pop` clears the character after the name, or at the end of the input
   the 0 it was read on, as on day 4. `in(char)` drops `is ` and reads the next character *k*.
3. **Which kind.** `a` (97) is at, `b` (98) between, and a sign (43 or 45) an offset. Each test
   ends in a pointer that skips its branch on any other *k*, and each branch adds its fields into
   an accumulator.
4. **At.** `in(number)` reads x and y on either side of the comma, and P = x·L + y goes in as
   (P + C)·C³. The newline is read on a 0 and cleared with `mod, pop`.
5. **Store the line.** The record is F = code + C·R1 + C²·R2 + C³·(P + C), where R1 and R2 are the
   names the line refers to, 0 for none. A roll as deep as the frame buries F under it, on top of the
   records, and N counts it. The next line's first letter is read on a 0, and the loop goes round if
   one arrived.
6. **Offset.** The sign is already read as *k*, so `in(number)` reads the size of dx and 44 - *k*
   is its sign. `in(number)` reads dy with its sign. P = dx·L + dy goes in as for at, ` from ` is
   dropped, and the name after it goes in as C·R1.
7. **Between.** `etween ` and `and ` are dropped, the names go in as C·R1 and C²·R2, and P = 0
   adds C^4.

### Working out the target

8. **Find a line.** A roll of depth N + the frame's height, by -1, brings the bottom record up,
   and a roll as deep as the frame buries a copy on top of the records. The loop goes round until
   F mod C is the name, and the match, now the top record, is copied up.
9. **Start the name.** The record goes onto PATH, and the entry (0, SK, name), packed as
   code + C·o + C²·B + C³·(A + AB), goes onto MEMO.
10. **Next step.** The record on top of PATH gives R1 and R2. Each is looked up in MEMO, newest entry
    first, and the first one without an entry is found and started. When both have one, the line is
    worked out. The loop goes round while PATH holds a record.
11. **Value of a name.** The record is decoded, and each name starts as t_name, (0, SK, name).
    The memo entry of its unknown *o* is put in, A += B·A_o / SK, B = B·B_o / SK and o = o_o, and
    again while that moves *o* to another name. A name on PATH is its own unknown and stays
    as it is. A name worked out in terms of an unknown whose loop has closed since gets that
    unknown's value in a second round. A name of 0 finds no entry and gets DEF, which is
    (0, 0, 0).
12. **Combine.** A = SK·P + (A1 + A2) / *m* and B = (B1 + B2) / *m*, with *m* = 2 for between and 1
    otherwise, and *o* is the unknown the names carry.
13. **Close a loop.** If *o* is the line's own name, the line says t = A + B·t / SK, scaled, so
    t = A·SK / (SK - B), and the value is exact. Part a never gets here, but the outline starts on the
    block the skip's pointer runs into.
14. **Memo it.** The entry goes onto MEMO, where it hides the name's start entry, and the record
    comes off PATH.
15. **Print and stop.** The last entry made is the target's. (A + SK/2) / SK is x·L + y:
    `out(number)` prints x, `out(char)` the comma, and `out(number)` prints y into the bar.

![Day 7 part b, annotated](explain/2026/07/b/JonathanGun/baseline.png.svg)

Part b's picture traces the page example with two lines added, `X is between SHOVEL and Y` and
`Y is +3,+4 from X`. X goes on PATH as (0, SK, X), and SHOVEL's chain is worked out as in part a.
Y is then +3,+4 from an expression, (SK·P_d, SK, X). X's own line halves the sum,
((A_SHOVEL + SK·P_d) / 2, SK/2, X), which names X itself, so phase 13 gives
t = A_SHOVEL + SK·P_d: SHOVEL moved by (3, 4), 10188,13801.

Reading costs about 265 commands a line, and a search about 30 per record it turns past, half the
records on average. The stand-in input, 1633 lines, runs 0.95 million commands for part a and 1.08
million for part b, under 2 seconds each under `score.py`. The program handles any loops that it can
untangle one name at a time. A line whose two names lead back to two different names still on PATH
would need two unknowns, and gives a wrong answer. A name that is never defined must not be on the
target's path, because the search for its line never ends. The answer's coordinates must lie
between 0 and 2^20.

## Making a picture

```sh
python3 docs/explain/piet.py dump 2026/02/a/JonathanGun/baseline.png <input>
python3 docs/explain/piet.py svg docs/explain/2026/02/a/JonathanGun/baseline.png.json 2026/02/a/JonathanGun/baseline.png <input>
```

`dump` lists every block in the order it first ran a command, with the stack after it. Day 3's
numbers run to tens of thousands of digits, so dump it with `python3 -X int_max_str_digits=0`. A
short run also lists every command. Write the phases into a JSON file under `docs/explain/`
named after the entry's whole path, such as `docs/explain/2026/02/a/JonathanGun/baseline.png.json`,
and `svg` writes `baseline.png.svg` next to it. The entry's viewer on the website picks up that
SVG. Trace a puzzle example, and keep the input file outside the repo: puzzle inputs and
examples are never committed.
