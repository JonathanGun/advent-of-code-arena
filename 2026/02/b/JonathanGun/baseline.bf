Advent of Code 2026 day 2 part b in Brainfuck
Sorted as r then v b g y o every colour costs 6 except each step back to the
next colour present which saves 1 per place in that list
The savings add up to m = the place in the list r0 v1 b2 g3 y4 o5 of the last
colour present so the answer is 6 times the length minus m
Count it as 6 for every colour but the last plus 6 minus m at the end

Cells
 0 go   1 char   2 switch flag   3 end flag   4 pending 6   5 loop count
 6 to 10 seen flags for v b g y o   11 amount 6 minus m
 12 sentinel digit then digits at 15 18 21 24 27 (units first)
 each digit cell holds 10 minus the digit or 0 while unused
 the two cells after a digit are scratch for its zero test

main loop: runs until EOF or a newline
+[
  >,>>+<<
  [----------[++++++++++

    add the pending 6 of the previous colour then make it 6 again
    >>>[->+<]>
    [->>>>>>>>>>
      >+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<-<]<<<]<<<]<<<]<<
    <<<<<<<<<<]
    <++++++<<<

    switch on the char with b g o r v y in ascii order
    flag = 1 then each case sets its seen flag
    >+<
    ------------------------------------------------------------------------------------------------
    --[-----[--------[---[----[
      y
      [-]>->>>>>>>[-]+<<<<<<<<
    ]>[ v
      >>>>[-]+<<<<-]<
    ]>[ r
      -]<
    ]>[ o
      >>>>>>>>[-]+<<<<<<<<-]<
    ]>[ g
      >>>>>>[-]+<<<<<<-]<
    ]>[ b
      >>>>>[-]+<<<<<-]<

    a colour was read so clear the end flag
    >>-<<
  ]]
  end flag set: stop
  >>[-<<<->>>]<<<
]

amount = 6 then each seen flag in list order overrides it
>>>>>>>>>>>++++++
<<<<<[->>>>>[-]+++++<<<<<]
>[->>>>[-]++++<<<<]
>[->>>[-]+++<<<]
>[->>[-]++<<]
>[->[-]+<]

add the amount to the counter
>[->>>>
  >+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<-<]<<<]<<<]<<<]<<
<<<<]

print: walk up to the top used digit then print downwards
each digit char is 58 minus the cell
>>>>[>>>]<<<
[>>++++++[<++++++++++>-]<--<[->-<]>.[-]<<<<]
++++++++++.
