// build: -static -nostdlib -N -Wl,--build-id=none
// Day 5 part b in arm64 assembly, with NEON for single-digit replacements. Every value from 0 to 9999 the
// screen can show is visited once; the answer is their sum, added as each is first seen.
//
// Memory: one page holds the code, the seen bitmap (10000 bits) and the button tables, so the order of
// visits needs no queue and no second bitmap. A cursor c sweeps the bitmap upwards: every seen value above
// c is still to do, every one at or below c is done. Only a value first seen below c (a division, a
// backspace, a replacement, or any press from such a value) goes on a pending stack, and the stack is
// emptied before the cursor moves on. It never holds more than a few values.
//
// The buttons are parsed into one table per kind. Multipliers are sorted, so the first product past 9999
// ends the loop; [bksp] is a division by 10. A replacement A->B is done one of three ways:
// - A and B single digits: NEON. The value's four decimal digits come from one multiply by reciprocals
//   of 1, 10, 100, 1000 and a per-lane shift (ushl by -s); a cmeq picks the digits equal to A (only those
//   inside the number, so 0 doesn't match leading zeros), bsl swaps in B, and a multiply and addv by
//   1, 10, 100, 1000 read the result back.
// - A two digits: the value's two-digit windows (v / 100, v / 10 % 100, v % 100) are compared with A, the
//   greedy left-to-right match worked out case by case for 2, 3 and 4 digits.
// - anything else: the digits are written out and matched one by one.
        .text
        .globl  _start

        .macro  TRY n                   // x\n: a value <= 9999 the press shows
        lsr     x5, x\n, #6
        ldr     x6, [x19, x5, lsl #3]
        lsr     x7, x6, x\n
        tbnz    x7, #0, .Lseen\@
        lsl     x7, x28, x\n
        orr     x6, x6, x7
        str     x6, [x19, x5, lsl #3]
        add     x29, x29, x\n
        cmp     x\n, x21
        b.hs    .Lseen\@                // above the cursor: the sweep will reach it
        strh    w\n, [x22], #2
.Lseen\@:
        .endm

_start: adr     x19, seen
        adr     x20, pend               // the input is read here first
        mov     x0, #0
        mov     x1, x20
        mov     x2, #8192
        mov     x8, #63
        svc     #0
        mov     x10, #10
        adr     x21, muls
        adr     x22, divs
        adr     x23, apps
        adr     x24, rep1
        adr     x25, rep2
        adr     x26, rep3
        mov     x27, #0
        mov     x1, x20
parse:  ldrb    w2, [x1], #1
        cbz     w2, parsed
        cmp     w2, #'['
        b.ne    parse
        ldrb    w2, [x1]
        cmp     w2, #'o'
        b.ne    1f
        mov     x27, #4096              // oct: values below this
        b       parse
1:      cmp     w2, #'b'
        b.ne    1f
        str     w10, [x22], #4
        b       parse
1:      cmp     w2, #'*'
        b.ne    1f
        add     x1, x1, #1
        bl      num
        str     w0, [x21], #4
        b       parse
1:      cmp     w2, #'/'
        b.ne    1f
        add     x1, x1, #1
        bl      num
        str     w0, [x22], #4
        b       parse
1:      mov     x6, x1                  // a digit: an append, or the A of A->B
        bl      num
        ldrb    w2, [x1]
        cmp     w2, #'-'
        b.eq    1f
        strb    w0, [x23], #1
        b       parse
1:      mov     x7, x0                  // A, x3 = its length
        mov     x8, x3
        add     x1, x1, #2
        bl      num                     // B, x3 = its length, x4 = 10^length
        cmp     x8, #2
        b.eq    2f
        cmp     x8, #1
        ccmp    x3, #1, #0, eq
        b.ne    3f
        stp     w7, w0, [x24], #8       // rep1: A, B
        b       parse
2:      stp     w7, w0, [x25], #16      // rep2: A, B, 10^len(B)
        stur    w4, [x25, #-8]
        b       parse
3:      ldr     x2, [x6]                // rep3: A's characters, len(A), B, 10^len(B)
        str     x2, [x26], #24
        stur    w8, [x26, #-16]
        stp     w0, w4, [x26, #-12]
        b       parse

num:    mov     x0, #0                  // x1 -> digits: x0 = value, x3 = count, x4 = 10^count
        mov     x3, #0
        mov     x4, #1
1:      ldrb    w5, [x1]
        sub     w5, w5, #'0'
        cmp     w5, #9
        b.hi    2f
        add     x1, x1, #1
        madd    x0, x0, x10, x5
        mul     x4, x4, x10
        add     x3, x3, #1
        b       1b
2:      ret

parsed: adr     x0, muls                // insertion sort of the multipliers
        mov     x1, x0
1:      add     x1, x1, #4
        cmp     x1, x21
        b.hs    4f
        ldr     w2, [x1]
        mov     x3, x1
2:      cmp     x3, x0
        b.eq    3f
        ldr     w4, [x3, #-4]
        cmp     w4, w2
        b.ls    3f
        str     w4, [x3], #-4
        b       2b
3:      str     w2, [x3]
        b       1b
4:      mov     w0, #10000              // ends the multipliers: any product is past 9999
        str     w0, [x21]
        str     wzr, [x22]              // ends the divisors
        mov     w0, #0xff
        strb    w0, [x23]               // ends the appends
        adr     x0, consts
        ld1     {v20.4s, v21.4s, v22.4s, v23.4s}, [x0], #64
        ld1     {v24.4s}, [x0]
        movi    v31.4s, #0
        mov     x9, #0xcccd             // v * 0xcccd >> 19 = v / 10 for v < 65536
        mov     x11, #9999
        mov     x18, #100
        mov     x28, #1
        mov     x29, #0                 // the sum
        mov     x22, x20                // the pending stack (over the input)
        str     x28, [x19]              // 0 is seen
        mov     x21, #-1                // the cursor

next:   cmp     x22, x20
        b.eq    sweep
        ldrh    w23, [x22, #-2]!
        b       press
sweep:  add     x0, x21, #1             // the first seen value above the cursor
        lsr     x1, x0, #6
        ldr     x2, [x19, x1, lsl #3]
        lsr     x2, x2, x0
        cbnz    x2, 2f
1:      add     x1, x1, #1
        cmp     x1, #157
        b.hs    print
        ldr     x2, [x19, x1, lsl #3]
        cbz     x2, 1b
        lsl     x0, x1, #6
2:      rbit    x2, x2
        clz     x2, x2
        add     x21, x0, x2
        mov     x23, x21

press:  cmp     x23, #999               // appends: 10v + d
        b.hi    2f
        add     x4, x23, x23, lsl #2
        lsl     x4, x4, #1
        adr     x3, apps
1:      ldrb    w0, [x3], #1
        cmp     w0, #9
        b.hi    2f
        add     x0, x4, x0
        TRY     0
        b       1b
2:      cbz     x23, 2f                 // multiplies, smallest first
        adr     x3, muls
1:      ldr     w0, [x3], #4
        mul     x0, x0, x23
        cmp     x0, x11
        b.hi    2f
        TRY     0
        b       1b
2:      adr     x3, divs                // divides, and backspace
1:      ldr     w0, [x3], #4
        cbz     w0, 2f
        udiv    x0, x23, x0
        TRY     0
        b       1b
2:      cmp     x23, x27                // oct: the octal digits read in decimal, at most 7777 below 4096
        b.hs    2f                      // and at least 10000 from 4096 on
        ubfx    x0, x23, #9, #3
        ubfx    x1, x23, #6, #3
        madd    x0, x0, x10, x1
        ubfx    x1, x23, #3, #3
        madd    x0, x0, x10, x1
        and     x1, x23, #7
        madd    x0, x0, x10, x1
        TRY     0

2:      adr     x3, rep1                // single-digit A->B, in NEON
        cmp     x3, x24
        b.eq    2f
        dup     v1.4s, w23
        mul     v3.4s, v1.4s, v20.4s
        ushl    v3.4s, v3.4s, v21.4s    // v / 1, v / 10, v / 100, v / 1000
        ext     v4.16b, v3.16b, v31.16b, #4
        mls     v3.4s, v4.4s, v22.4s    // the digits, units first
        cmhs    v2.4s, v1.4s, v23.4s    // the lanes inside the number
1:      ld2r    {v5.4s, v6.4s}, [x3], #8
        cmeq    v7.4s, v3.4s, v5.4s
        and     v7.16b, v7.16b, v2.16b
        bsl     v7.16b, v6.16b, v3.16b
        mul     v7.4s, v7.4s, v24.4s
        addv    s7, v7.4s
        fmov    w0, s7
        TRY     0
        cmp     x3, x24
        b.lo    1b

2:      adr     x3, rep2                // two-digit A->B, by two-digit windows
        cmp     x3, x25
        b.eq    rep3s
        mul     x12, x23, x9
        lsr     x12, x12, #19           // q1 = v / 10
        mul     x13, x12, x9
        lsr     x13, x13, #19           // q2 = v / 100
        mul     x14, x13, x9
        lsr     x14, x14, #19           // q3 = v / 1000
        msub    x17, x12, x10, x23      // the last digit
        msub    x15, x13, x18, x23      // the last two digits
        msub    x16, x14, x18, x12      // the middle two of four
        cmp     x23, #1000
        b.hs    w4
        cmp     x23, #100
        b.hs    w3
        cmp     x23, #10
        b.lo    rep3s
w2:     ldp     w0, w1, [x3], #16       // two digits: all or nothing
        cmp     x23, x0
        b.ne    1f
        mov     x0, x1
        cmp     x0, x11
        b.hi    1f
        TRY     0
1:      cmp     x3, x25
        b.lo    w2
        b       rep3s
w3:     ldp     w0, w1, [x3], #16       // three digits: A at the front, else at the back
        ldur    w2, [x3, #-8]
        cmp     x12, x0
        b.eq    1f
        cmp     x15, x0
        b.ne    3f
        madd    x0, x13, x2, x1         // first digit, B
        b       2f
1:      madd    x0, x1, x10, x17        // B, last digit
2:      cmp     x0, x11
        b.hi    3f
        TRY     0
3:      cmp     x3, x25
        b.lo    w3
        b       rep3s
w4:     ldp     w0, w1, [x3], #16       // four digits: front (then maybe back too), middle, back
        ldur    w2, [x3, #-8]
        cmp     x13, x0
        b.eq    1f
        cmp     x16, x0
        b.eq    5f
        cmp     x15, x0
        b.ne    3f
        madd    x0, x13, x2, x1         // first two digits, B
        b       2f
1:      cmp     x15, x0
        madd    x4, x1, x2, x1          // B, B
        madd    x0, x1, x18, x15        // B, last two digits
        csel    x0, x4, x0, eq
        b       2f
5:      madd    x0, x14, x2, x1         // first digit, B, last digit
        madd    x0, x0, x10, x17
2:      cmp     x0, x11
        b.hi    3f
        TRY     0
3:      cmp     x3, x25
        b.lo    w4

rep3s:  adr     x3, rep3                // any other A->B, digit by digit
        cmp     x3, x26
        b.eq    next
1:      bl      replace
        cmp     x0, x11
        b.hi    2f
        TRY     0
2:      add     x3, x3, #24
        cmp     x3, x26
        b.lo    1b
        b       next

replace: adr    x4, digits + 8          // the decimal digits of v, as characters
        mov     x8, x4
        mov     x0, x23
1:      udiv    x5, x0, x10
        msub    x6, x5, x10, x0
        add     w6, w6, #'0'
        strb    w6, [x4, #-1]!
        mov     x0, x5
        cbnz    x0, 1b
        ldr     w7, [x3, #8]            // len(A)
        ldp     w1, w2, [x3, #12]       // B, 10^len(B)
2:      cmp     x4, x8
        b.hs    5f
        add     x5, x4, x7
        cmp     x5, x8
        b.hi    4f
        mov     x6, #0
3:      cmp     x6, x7
        b.eq    6f
        ldrb    w12, [x4, x6]
        ldrb    w13, [x3, x6]
        add     x6, x6, #1
        cmp     w12, w13
        b.eq    3b
4:      ldrb    w12, [x4], #1           // no match: keep the digit
        sub     w12, w12, #'0'
        madd    x0, x0, x10, x12
        b       2b
6:      madd    x0, x0, x2, x1          // a match: write B
        mov     x4, x5
        b       2b
5:      ret

print:  mov     x1, sp                  // digits backwards from the stack pointer
1:      udiv    x5, x29, x10
        msub    x7, x5, x10, x29
        add     w7, w7, #'0'
        strb    w7, [x1, #-1]!
        mov     x29, x5
        cbnz    x29, 1b
        mov     x0, #1
        mov     x2, sp
        sub     x2, x2, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0

        .p2align 4
consts: .word   1, 3277, 5243, 8389     // v * these >> 0, 15, 19, 23 = v / 1, 10, 100, 1000
        .word   0, -15, -19, -23
        .word   10, 10, 10, 10
        .word   0, 10, 100, 1000        // lane i is a digit of v when v >= this (lane 0 always)
        .word   1, 10, 100, 1000

        .bss
        .p2align 4
seen:   .space  1256
digits: .space  8
muls:   .space  4 * 17
divs:   .space  4 * 18
apps:   .space  12
        .p2align 3
rep1:   .space  8 * 12
rep2:   .space  16 * 12
rep3:   .space  24 * 6
        .p2align 4
pend:   .space  20480
