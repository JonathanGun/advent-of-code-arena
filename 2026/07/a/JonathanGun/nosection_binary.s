// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 7 part a in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// No table: SHOVEL's position is plain recursion, and each name's line is found by searching the whole
// input for a newline, the name, and a space. Positions are fixed point with 16 bits of fraction, so a
// midpoint's halves stay exact. The kernel and Valgrind start a process with every register zero: x0
// is already stdin.
// ponytail: no memo, so a location used twice is worked out twice; SHOVEL's tree is under 40 lines.
        .globl  _start
        .text
_start: adr     x1, text + 1
        mov     x2, #0x100000           // read(0, text + 1, 1 MB)
        mov     x8, #63
        svc     #0
        mov     x17, #10
        strb    w17, [x1, #-1]          // a newline before the first line
        adr     x16, target
        bl      pos
        mov     x9, sp                  // "x,y\n" backwards from the stack pointer
        strb    w17, [x9, #-1]!
        mov     x20, x1
        bl      dec
        mov     w13, #','
        strb    w13, [x9, #-1]!
        mov     x0, x20
        bl      dec
        mov     x0, #1
        mov     x1, x9
        mov     x2, sp
        sub     x2, x2, x9
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0

pos:    str     x30, [sp, #-48]!        // the name at x16 -> x1 = x, x0 = y
        adr     x9, text
1:      ldrb    w10, [x9], #1           // the next line
        cmp     w10, #10
        b.ne    1b
        mov     x11, x16
        mov     x12, x9
2:      ldrb    w13, [x11], #1          // its name against ours
        ldrb    w14, [x12], #1
        cmp     w13, #'A'
        b.lo    3f
        cmp     w13, w14
        b.eq    2b
        b       1b
3:      cmp     w14, #' '
        b.ne    1b
        ldrb    w13, [x12, #3]!         // past "is "
        cmp     w13, #'b'
        b.eq    between
        cmp     w13, #'a'
        b.ne    offset
        add     x12, x12, #3            // "at x,y"
        bl      nums
ret:    ldr     x30, [sp], #48
        ret
offset: bl      nums                    // "+dx,+dy from P"
        stp     x0, x1, [sp, #16]
        add     x16, x12, #5
        bl      pos
        ldp     x2, x3, [sp, #16]
        add     x0, x0, x2
        add     x1, x1, x3
        b       ret
between: add    x16, x12, #8            // "between P and Q"
        str     x16, [sp, #32]
        bl      pos
        stp     x0, x1, [sp, #16]
        ldr     x16, [sp, #32]
4:      ldrb    w13, [x16], #1
        cmp     w13, #' '
        b.ne    4b
        add     x16, x16, #4
        bl      pos
        ldp     x2, x3, [sp, #16]
        add     x0, x0, x2
        asr     x0, x0, #1
        add     x1, x1, x3
        asr     x1, x1, #1
        b       ret

nums:   mov     x6, #2                  // two numbers at x12, times 65536: x1 = the first, x0 = the second
5:      mov     x1, x0
        ldrb    w13, [x12]
        cmp     w13, #'-'
        cset    w15, eq
        cmp     w13, #'0'
        cinc    x12, x12, lo            // past a sign
        mov     x0, #0
6:      ldrb    w13, [x12], #1
        sub     w13, w13, #'0'
        cmp     w13, #9
        b.hi    7f
        madd    x0, x0, x17, x13
        b       6b
7:      cmp     w15, #0
        cneg    x0, x0, ne
        lsl     x0, x0, #16
        subs    x6, x6, #1
        b.ne    5b
        ret

dec:    asr     x0, x0, #16             // x0 / 65536 in decimal, backwards before x9
        cmp     x0, #0
        cneg    x0, x0, lt
1:      udiv    x11, x0, x17
        msub    x13, x11, x17, x0
        add     w13, w13, #'0'
        strb    w13, [x9, #-1]!
        mov     x0, x11
        cbnz    x0, 1b
        b.ge    2f
        mov     w13, #'-'
        strb    w13, [x9, #-1]!
2:      ret

target: .ascii  "SHOVEL "

        .bss
text:   .space  0x100002
