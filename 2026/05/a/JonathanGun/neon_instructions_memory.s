// build: -static -nostdlib -N -Wl,--build-id=none
// Day 5 part a in arm64 assembly, with NEON for single-digit replacements. Each layer is the set of
// distinct values one more press can show, starting from {0}; the answer is the sum of the third.
//
// A layer is built with a hash set: an open-addressed table of 16-bit indices into the new layer's
// values, sized to the power of two above the presses it takes (buttons * values). The tables and
// layers follow one another from the end of the input, each table fresh zeroed memory placed just
// before its layer's values, so nothing is cleared and the stand-in's three layers and tables fit with
// the code in one page.
//
// The buttons are parsed into one table per kind; [bksp] is a division by 10. On a value of at most four
// digits a replacement A->B is done one of three ways:
// - A and B single digits: NEON. The value's four decimal digits come from one multiply by reciprocals
//   of 1, 10, 100, 1000 and a per-lane shift (ushl by -s); a cmeq picks the digits equal to A (only those
//   inside the number, so 0 doesn't match leading zeros), bsl swaps in B, and a multiply and addv by
//   1, 10, 100, 1000 read the result back.
// - A two digits: the value's two-digit windows (v / 100, v / 10 % 100, v % 100) are compared with A, the
//   greedy left-to-right match worked out case by case for 2, 3 and 4 digits.
// - anything else, and every replacement on a longer value: the digits are written out and matched one
//   by one.
        .text
        .globl  _start

_start: adr     x20, buf
        mov     x0, #0
        mov     x1, x20
        mov     x2, #4096
        mov     x8, #63
        svc     #0
        add     x11, x20, x0            // the end of the input
        mov     x10, #10
        adr     x21, muls
        adr     x22, divs
        adr     x23, apps
        adr     x24, reps
        mov     x27, #0                 // oct
        mov     x29, #0                 // the number of buttons
        mov     x1, x20
parse:  ldrb    w2, [x1], #1
        cbz     w2, parsed
        cmp     w2, #'['
        b.ne    parse
        add     x29, x29, #1
        ldrb    w2, [x1]
        cmp     w2, #'o'
        b.ne    1f
        mov     x27, #1
        b       parse
1:      cmp     w2, #'b'
        b.ne    1f
        str     x10, [x22], #8
        b       parse
1:      cmp     w2, #'*'
        b.ne    1f
        add     x1, x1, #1
        bl      num
        str     x0, [x21], #8
        b       parse
1:      cmp     w2, #'/'
        b.ne    1f
        add     x1, x1, #1
        bl      num
        str     x0, [x22], #8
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
        ldr     x2, [x6]                // A's characters, len(A), B, 10^len(B), the way, A
        str     x2, [x24], #32
        stp     w8, w0, [x24, #-24]
        mov     w2, #3                  // the way: 1 NEON, 2 windows, 3 digit by digit
        cmp     x8, #1
        ccmp    x3, #1, #0, eq
        mov     w5, #1
        csel    w2, w5, w2, eq
        cmp     x8, #2
        mov     w5, #2
        csel    w2, w5, w2, eq
        stp     w4, w2, [x24, #-16]
        str     w7, [x24, #-8]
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

parsed: adr     x0, ends
        stp     x21, x22, [x0]
        stp     x23, x24, [x0, #16]
        str     w27, [x0, #octf - ends]
        adr     x0, consts
        ld1     {v20.4s, v21.4s, v22.4s, v23.4s}, [x0], #64
        ld1     {v24.4s}, [x0]
        movi    v31.4s, #0
        mov     x9, #0xcccd             // v * 0xcccd >> 19 = v / 10 for v < 65536
        add     x24, x11, #15           // layer 0: {0}, after the input
        and     x24, x24, #-8
        add     x25, x24, #8
        mov     x11, #9999
        mov     x18, #100
        ldr     x0, =0x9e3779b97f4a7c15 // the hash multiplier
        fmov    d30, x0
        mov     x0, #3
        fmov    d29, x0                 // layers to go

layer:  sub     x0, x25, x24            // a table over the presses: 2^lg > buttons * values
        lsr     x0, x0, #3
        mul     x0, x0, x29
        clz     x1, x0
        mov     x2, #64
        sub     x2, x2, x1
        mov     x3, #1
        lsl     x22, x3, x2
        sub     x22, x22, #1            // the mask
        mov     x26, #64
        sub     x26, x26, x2            // the hash's shift
        mov     x19, x25                // the table, after the layer
        add     x20, x19, x22, lsl #1
        add     x20, x20, #9
        and     x20, x20, #-8
        sub     x20, x20, #8            // the new layer's values, 1-based
        mov     x21, #0                 // and their count
        fmov    x27, d30
        mov     x28, #0                 // their sum

value:  ldr     x23, [x24], #8
        adr     x15, ends
        ldp     x13, x14, [x15]         // the ends of muls, divs
        add     x4, x23, x23, lsl #2    // appends: 10v + d
        lsl     x4, x4, #1
        adr     x3, apps
        ldr     x12, [x15, #16]
        b       2f
1:      ldrb    w0, [x3], #1
        add     x0, x4, x0
        bl      insert
2:      cmp     x3, x12
        b.lo    1b
        adr     x3, muls                // multiplies
        b       2f
1:      ldr     x0, [x3], #8
        mul     x0, x0, x23
        bl      insert
2:      cmp     x3, x13
        b.lo    1b
        adr     x3, divs                // divides, and backspace
        b       2f
1:      ldr     x0, [x3], #8
        udiv    x0, x23, x0
        bl      insert
2:      cmp     x3, x14
        b.lo    1b
        ldr     w0, [x15, #octf - ends] // oct: the octal digits read in decimal
        cbz     w0, 2f
        mov     x0, #0
        mov     x1, #1
        mov     x2, x23
1:      and     x3, x2, #7
        madd    x0, x3, x1, x0
        mul     x1, x1, x10
        lsr     x2, x2, #3
        cbnz    x2, 1b
        bl      insert

2:      adr     x3, reps                // replacements
        ldr     x12, [x15, #24]
        cmp     x3, x12
        b.eq    9f
        cmp     x23, x11                // longer than four digits: digit by digit
        b.hi    7f
        dup     v1.4s, w23
        mul     v3.4s, v1.4s, v20.4s
        ushl    v3.4s, v3.4s, v21.4s    // v / 1, v / 10, v / 100, v / 1000
        ext     v4.16b, v3.16b, v31.16b, #4
        mls     v3.4s, v4.4s, v22.4s    // the digits, units first
        cmhs    v2.4s, v1.4s, v23.4s    // the lanes inside the number
        mul     x2, x23, x9
        lsr     x2, x2, #19             // q1 = v / 10
        mul     x16, x2, x9
        lsr     x16, x16, #19           // q2 = v / 100
        mul     x17, x16, x9
        lsr     x17, x17, #19           // q3 = v / 1000
        msub    x4, x2, x10, x23        // the last digit
        msub    x13, x16, x18, x23      // the last two digits
        msub    x14, x17, x18, x2       // the middle two of four
1:      ldp     w1, w8, [x3, #12]       // B, 10^len(B)
        ldp     w5, w0, [x3, #20]       // the way, A
        cmp     w5, #2
        b.eq    w2
        b.hi    6f
        dup     v5.4s, w0               // single-digit A->B, in NEON
        dup     v6.4s, w1
        cmeq    v7.4s, v3.4s, v5.4s
        and     v7.16b, v7.16b, v2.16b
        bsl     v7.16b, v6.16b, v3.16b
        mul     v7.4s, v7.4s, v24.4s
        addv    s7, v7.4s
        fmov    w0, s7
        b       5f
w2:     cmp     x23, #1000              // two-digit A, by two-digit windows
        b.hs    w4
        cmp     x23, #100
        b.hs    w3
        cmp     x23, x0                 // two digits: all or nothing
        b.ne    8f
        mov     x0, x1
        b       5f
w3:     cmp     x2, x0                  // three digits: A at the front, else at the back
        b.eq    2f
        cmp     x13, x0
        b.ne    8f
        madd    x0, x16, x8, x1         // first digit, B
        b       5f
2:      madd    x0, x1, x10, x4         // B, last digit
        b       5f
w4:     cmp     x16, x0                 // four digits: front (then maybe back too), middle, back
        b.eq    2f
        cmp     x14, x0
        b.eq    3f
        cmp     x13, x0
        b.ne    8f
        madd    x0, x16, x8, x1         // first two digits, B
        b       5f
2:      cmp     x13, x0
        madd    x5, x1, x8, x1          // B, B
        madd    x0, x1, x18, x13        // B, last two digits
        csel    x0, x5, x0, eq
        b       5f
3:      madd    x0, x17, x8, x1         // first digit, B, last digit
        madd    x0, x0, x10, x4
        b       5f
6:      bl      replace                 // any other A->B
5:      bl      insert
8:      add     x3, x3, #32
        cmp     x3, x12
        b.lo    1b
        b       9f
7:      bl      replace                 // every A->B on a longer value
        bl      insert
        add     x3, x3, #32
        cmp     x3, x12
        b.lo    7b
9:
        cmp     x24, x25
        b.lo    value
        add     x24, x20, #8            // the new layer
        add     x25, x24, x21, lsl #3
        fmov    x0, d29
        subs    x0, x0, #1
        fmov    d29, x0
        b.ne    layer
        b       print

insert: mul     x5, x0, x27             // add x0 to the set
        lsr     x5, x5, x26
1:      ldrh    w6, [x19, x5, lsl #1]
        cbz     w6, 2f
        ldr     x7, [x20, x6, lsl #3]
        cmp     x7, x0
        b.eq    3f
        add     x5, x5, #1
        and     x5, x5, x22
        b       1b
2:      add     x21, x21, #1
        str     x0, [x20, x21, lsl #3]
        strh    w21, [x19, x5, lsl #1]
        add     x28, x28, x0
3:      ret

replace: adr    x5, digits + 24         // the decimal digits of v, as characters
        mov     x8, x5
        mov     x0, x23
1:      udiv    x6, x0, x10
        msub    x7, x6, x10, x0
        add     w7, w7, #'0'
        strb    w7, [x5, #-1]!
        mov     x0, x6
        cbnz    x0, 1b
        ldr     w7, [x3, #8]            // len(A)
        ldp     w1, w2, [x3, #12]       // B, 10^len(B)
2:      cmp     x5, x8
        b.hs    5f
        add     x4, x5, x7
        cmp     x4, x8
        b.hi    4f
        mov     x6, #0
3:      cmp     x6, x7
        b.eq    6f
        ldrb    w16, [x5, x6]
        ldrb    w17, [x3, x6]
        add     x6, x6, #1
        cmp     w16, w17
        b.eq    3b
4:      ldrb    w16, [x5], #1           // no match: keep the digit
        sub     w16, w16, #'0'
        madd    x0, x0, x10, x16
        b       2b
6:      madd    x0, x0, x2, x1          // a match: write B
        mov     x5, x4
        b       2b
5:      ret

print:  mov     x1, sp                  // digits backwards from the stack pointer
1:      udiv    x5, x28, x10
        msub    x7, x5, x10, x28
        add     w7, w7, #'0'
        strb    w7, [x1, #-1]!
        mov     x28, x5
        cbnz    x28, 1b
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
        .ltorg

        .bss
        .p2align 4
ends:   .space  32                      // the ends of muls divs apps reps
digits: .space  24
muls:   .space  8 * 16
divs:   .space  8 * 17
apps:   .space  12
        .p2align 3
reps:   .space  32 * 16
octf:   .space  8
buf:    .space  65536                   // the input, then the layers and their tables
