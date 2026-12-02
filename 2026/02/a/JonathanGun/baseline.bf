Advent of Code 2026 day 2 part a in Brainfuck
Walks the colour wheel r o y g b v and adds up the forward steps of every colour

Each colour costs ((v minus p minus 1) mod 6) plus 1 where v is its value
(r0 o1 y2 g3 b4 v5) and p is the previous colour (r at the start)
So keep q = 5 minus p and per colour put n = q plus v (0 to 10)
divmod n by 6 and add the remainder plus 1 to a decimal counter
Then set q = 5 minus v for the next colour

Cells
 0 go   1 char   2 switch flag   3 end flag   4 q
 5 n   6 divisor   7 remainder   8 quotient   9 10 zero
 12 sentinel digit then digits at 15 18 21 24 27 (units first)
 each digit cell holds 10 minus the digit or 0 while unused
 the two cells after a digit are scratch for its zero test

q = 5
>>>>+++++<<<<

main loop: runs until EOF or a newline
+[
  >,>>+<<
  [----------[++++++++++

    move q into n
    >>>[->+<]<<<

    switch on the char with b g o r v y in ascii order
    flag = 1 then each case adds v to n and 5 minus v to q
    >+<
    ------------------------------------------------------------------------------------------------
    --[-----[--------[---[----[
      y: q 3 n 2
      [-]>->>+++>++<<<<
    ]>[ v: n 5
      >>>+++++<<<-]<
    ]>[ r: q 5
      >>+++++<<-]<
    ]>[ o: q 4 n 1
      >>++++>+<<<-]<
    ]>[ g: q 2 n 3
      >>++>+++<<<-]<
    ]>[ b: q 1 n 4
      >>+>++++<<<-]<

    divmod n by 6: leaves remainder in cell 7
    >>>>>++++++<[->-[>+>>]>[+[-<+>]>+>>]<<<<<]
    clear divisor and quotient then cost = remainder plus 1
    >[-]>>[-]<+

    add cost to the counter one at a time
    each step: if the digit is unused make it 0 then add 1 and carry on 10
    [->>>>>>>>
      >+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<->+<[>-]>[-<++++++++++>>>>+<[>-]>[-<++++++++++>>]<<-<]<<<]<<<]<<<]<<
    <<<<<<<<]
    <<<<<<

    a colour was read so clear the end flag
    >>-<<
  ]]
  end flag set: stop
  >>[-<<<->>>]<<<
]

print: walk up to the top used digit then print downwards
each digit char is 58 minus the cell
>>>>>>>>>>>>>>>[>>>]<<<
[>>++++++[<++++++++++>-]<--<[->-<]>.[-]<<<<]
++++++++++.
