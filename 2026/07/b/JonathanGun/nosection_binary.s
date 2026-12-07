// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 7 part b in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// X may sit on a loop, so plain recursion never ends. Instead every location reachable from X gets a
// 64-byte record (its name, rule and position) as it is first named, and its line is found by
// searching the whole input for a newline, the name, and a space. Each rule is position = (P + Q) / 2
// + C: P = Q for an offset, P = Q = record 0 (always 0, 0) for an "at". Gauss-Seidel sweeps over the
// records until nothing changes; that converges whenever X is uniquely determined (the rules are then
// a nonsingular x = Mx + c with M >= 0 and row sums <= 1, so M's spectral radius is below 1).
// Positions are int64 lanes (y, x), fixed point with 16 bits of fraction, so a midpoint's halves stay
// exact; on a loop the sweeps' rounded-down halvings stop a unit or so short, so the answer is rounded.
// The kernel and Valgrind start a process with every register zero: x0 is already stdin.
        .globl  _start
        .text
_start: adr     x1, text + 1
        mov     x2, #0x100000           // read(0, text + 1, 1 MB)
        mov     x8, #63
        svc     #0
        mov     x17, #10
        strb    w17, [x1, #-1]          // a newline before the first line
        adr     x20, recs
        adr     x16, target
        str     x16, [x20, #64]
        mov     x21, #2                 // records in use
        mov     x22, #1                 // the next to read
read:   add     x23, x20, x22, lsl #6
        ldr     x16, [x23]
        adr     x9, text
1:      ldrb    w10, [x9], #1           // the next line
        cmp     w10, #10
        b.ne    1b
        mov     x11, x16
        mov     x12, x9
        bl      same
        b.ne    1b
        ldrb    w13, [x12, #3]!         // past "is "
        cmp     w13, #'b'
        b.eq    between
        cmp     w13, #'a'
        b.ne    offset
        add     x12, x12, #3            // "at x,y"
        bl      nums
        b       2f
offset: bl      nums                    // "+dx,+dy from P"
        add     x16, x12, #5
        bl      find
        str     x0, [x23, #16]
        b       3f
between: add    x16, x12, #8            // "between P and Q"
        bl      find
        str     x0, [x23, #16]
4:      ldrb    w13, [x16], #1
        cmp     w13, #' '
        b.ne    4b
        add     x16, x16, #4
        bl      find
3:      str     x0, [x23, #8]
2:      add     x22, x22, #1
        cmp     x22, x21
        b.lo    read

        mov     x7, #4096               // sweeps at most
sweep:  movi    v7.16b, #0
        sub     x0, x21, #1
5:      add     x23, x20, x0, lsl #6
        ldp     x9, x10, [x23, #8]
        add     x9, x20, x9, lsl #6
        add     x10, x20, x10, lsl #6
        ldr     q1, [x9, #48]
        ldr     q2, [x10, #48]
        add     v1.2d, v1.2d, v2.2d
        sshr    v1.2d, v1.2d, #1
        ldp     q3, q4, [x23, #32]
        add     v1.2d, v1.2d, v3.2d
        eor     v4.16b, v4.16b, v1.16b
        orr     v7.16b, v7.16b, v4.16b
        str     q1, [x23, #48]
        subs    x0, x0, #1
        b.ne    5b
        uqxtn   v7.2s, v7.2d
        fmov    x9, d7
        cbz     x9, 6f
        subs    x7, x7, #1
        b.ne    sweep

6:      ldp     x0, x20, [x20, #112]    // X: y, x
        mov     x9, sp                  // "x,y\n" backwards from the stack pointer
        strb    w17, [x9, #-1]!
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

find:   mov     x5, x30                 // the record of the name at x16, added if new
        mov     x0, #1
1:      cmp     x0, x21
        b.eq    2f
        add     x11, x20, x0, lsl #6
        ldr     x11, [x11]
        mov     x12, x16
        bl      same
        b.eq    3f
        add     x0, x0, #1
        b       1b
2:      add     x11, x20, x0, lsl #6
        str     x16, [x11]
        add     x21, x21, #1
3:      ret     x5

same:   ldrb    w13, [x11], #1          // names at x11 and x12 match: eq
        ldrb    w14, [x12], #1
        cmp     w13, w14
        b.ne    1f
        tbnz    w13, #6, same           // a letter: bit 6 is set in A to Z, not in space or newline
1:      orr     w13, w13, w14
        tst     w13, #0x40
        ret

nums:   mov     x6, #2                  // two numbers at x12, times 65536, into C as (second, first)
1:      mov     x1, x0
        ldrb    w13, [x12]
        cmp     w13, #'-'
        cset    w15, eq
        cmp     w13, #'0'
        cinc    x12, x12, lo            // past a sign
        mov     x0, #0
2:      ldrb    w13, [x12], #1
        sub     w13, w13, #'0'
        cmp     w13, #9
        b.hi    3f
        madd    x0, x0, x17, x13
        b       2b
3:      cmp     w15, #0
        cneg    x0, x0, ne
        lsl     x0, x0, #16
        subs    x6, x6, #1
        b.ne    1b
        stp     x0, x1, [x23, #32]
        ret

dec:    add     x0, x0, #0x8000         // x0 / 65536, rounded, in decimal, backwards before x9
        asr     x0, x0, #16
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

target: .ascii  "X "

        .bss
        .p2align 4
recs:   .space  64 * 4096
text:   .space  0x100002
