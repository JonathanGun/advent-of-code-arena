// build: -static -nostdlib -N -Wl,--build-id=none
// Day 4 part b in arm64 assembly with NEON. The lines are joined into one string S, and every colour
// becomes one bit, A (r o y g b v = bits 0..5, ? = 0); B, the five other bits, is a tbl of A. Positions i
// and i + d clash when A[i] & B[i + d] is not 0, so 16 positions of one shift are two loads, a tbl and an
// and. For n = 1, 2, ..: shift n is scanned from the start until a clash, which for a wrong n is almost
// always in the first 16 positions. With no clash at shift n, n may still fail at a multiple of n (the ?
// in "r?g" hides the r-g clash from shift 1), so it is checked in full: the classes i mod m, m the first
// multiple of n of at least 32, are ORed together, 32 at a time, into a table R of m bytes, and n is the
// period when every class mod n has at most one colour bit. The first 16 positions of A stay in a
// register for the first test; the rest of a shift goes 64 positions to a test.
// Joining: a line of up to 7 is one 8-byte load and store; bit 5 is set in every colour and in ?, but not
// in '\n', so ~(x >> 5) & 0x0101.. marks the newline and rbit + clz gives 8L, the step for both pointers.
// A word with no newline (64) moves on by 8: the next word starts at a newline after a line of 8, or
// goes on with a longer line. The input comes in 1 KB chunks into a buffer that shares its page with the
// code, with bytes of 'x' (no newline mark) after each chunk; a word that runs into them is undone and
// read again with the next chunk. Once S is read, R takes over the chunk buffer, which is already
// counted with the code's page; only an m past 3040 puts R after S. Memory past the code comes in
// 16 KB blocks, so an R of its own after S could cost a whole block.
        .text
        .globl  _start
_start:
        adr     x19, buf
        adr     x25, str                // S
        mov     x9, x25                 // the end of S
        mov     x20, #0x0101010101010101
        mov     x1, x19                 // the start of the unfinished line
        mov     x23, x19                // the end of the input in the buffer
refill: sub     x24, x23, x1            // move the unfinished line to the front
        ldr     q0, [x1]
        str     q0, [x19]
        mov     x0, #0                  // read(0, buf + rem, 1024)
        add     x1, x19, x24
        mov     x2, #1024
        mov     x8, #63
        svc     #0
        add     x23, x1, x0             // the end
        cbnz    x0, 1f
        cbz     x24, joined             // nothing read and nothing left
        mov     w7, #10                 // the end of the input: end the last line with a newline
        strb    w7, [x23], #1
1:      mov     x7, #0x7878787878787878 // 'x' past the end
        stp     x7, x7, [x23]
        sub     x1, x19, #1
line:   ldr     x2, [x1, #1]!           // x1 = the line's start
        bic     x3, x20, x2, lsr #5     // bit 8k set where byte k is '\n'
        rbit    x3, x3
        clz     x3, x3                  // 8L, or 64
        str     x2, [x9]
        add     x9, x9, x3, lsr #3
        add     x1, x1, x3, lsr #3
        tbz     x3, #6, line
        ldrb    w7, [x1]                // no newline in the word: a line of 8?
        tbz     w7, #5, line
        cmp     x1, x23                 // a longer line, if the 8 bytes were all input
        b.hi    1f
        sub     x1, x1, #1
        b       line
1:      sub     x9, x9, #8              // cut off by the chunk's end: undo, read on
        sub     x1, x1, #8
        b       refill

joined: sub     x28, x9, x25            // N
        movi    v31.16b, #0
        stp     q31, q31, [x9]          // zeros after S
        stp     q31, q31, [x9, #32]
        add     x29, x9, #79            // R for a large m: 16-aligned past the zeros
        and     x29, x29, #-16
        adr     x8, maps
        ld1     {v16.16b, v17.16b}, [x8], #32   // A of the byte 0x60 + i
        ld1     {v24.16b, v25.16b, v26.16b}, [x8], #48  // B of A
        ldr     q20, [x8]               // 0x60
        movi    v30.16b, #1
        mov     x10, x25                // S -> A in place, 64 at a time
2:      ldp     q0, q1, [x10]
        ldp     q2, q3, [x10, #32]
        .irp    r, 0,1,2,3
        sub     v\r\().16b, v\r\().16b, v20.16b
        tbl     v\r\().16b, {v16.16b, v17.16b}, v\r\().16b
        .endr
        stp     q2, q3, [x10, #32]
        stp     q0, q1, [x10], #64
        cmp     x10, x9
        b.lo    2b

        ldr     q5, [x25]               // A[0 .. 16), the left side of every first test
        mov     x21, x25                // A + n
        add     x22, x25, x28           // A + N - n
next:   add     x21, x21, #1
        sub     x22, x22, #1
        ldr     q1, [x21]               // shift n at positions 0 .. 15
        tbl     v1.16b, {v24.16b, v25.16b, v26.16b}, v1.16b
        and     v0.16b, v5.16b, v1.16b
        addp    d0, v0.2d
        fmov    x13, d0
        cbnz    x13, next
        add     x10, x25, #16           // the rest of shift n, 64 at a time
        add     x11, x21, #16
        cmp     x10, x22
        b.hs    full
3:      ldp     q0, q1, [x10]
        ldp     q2, q3, [x10, #32]
        add     x10, x10, #64
        ldp     q6, q7, [x11]
        ldp     q18, q19, [x11, #32]
        add     x11, x11, #64
        tbl     v6.16b, {v24.16b, v25.16b, v26.16b}, v6.16b
        tbl     v7.16b, {v24.16b, v25.16b, v26.16b}, v7.16b
        tbl     v18.16b, {v24.16b, v25.16b, v26.16b}, v18.16b
        tbl     v19.16b, {v24.16b, v25.16b, v26.16b}, v19.16b
        and     v0.16b, v0.16b, v6.16b
        and     v1.16b, v1.16b, v7.16b
        and     v2.16b, v2.16b, v18.16b
        and     v3.16b, v3.16b, v19.16b
        orr     v0.16b, v0.16b, v1.16b
        orr     v2.16b, v2.16b, v3.16b
        orr     v0.16b, v0.16b, v2.16b
        addp    d0, v0.2d
        fmov    x13, d0
        cbnz    x13, next
        cmp     x10, x22
        b.lo    3b

full:   sub     x26, x21, x25           // n, with no clash at shift n
        mov     x16, x26                // m: n, or the first multiple of n of at least 32
        cmp     x26, #32
        b.hs    1f
        add     x16, x26, #31
        udiv    x16, x16, x26
        mul     x16, x16, x26
1:      cmp     x16, #3040              // R: in the chunk buffer, on the code's page, if it fits
        csel    x27, x19, x29, ls
        mov     x14, x27                // R = 0
        add     x15, x27, x16
4:      stp     q31, q31, [x14], #32
        cmp     x14, x15
        b.lo    4b
        sub     x7, x16, #32            // m - 32
        mov     x17, x25                // A + b, b = 0, m, 2m, ..
        add     x18, x25, x28           // A + N
blk:    cmp     x17, x18
        b.hs    check
        sub     x6, x18, x17            // left
        cmp     x6, x16
        csel    x15, x7, x6, hs         // a whole block: 32 at a time up to m - 32, then m - 32 itself
        add     x15, x27, x15
        mov     x14, x27                // R + j
        mov     x13, x17                // A + b + j
        b       6f
5:      ldp     q0, q1, [x14]
        ldp     q2, q3, [x13], #32
        orr     v0.16b, v0.16b, v2.16b
        orr     v1.16b, v1.16b, v3.16b
        stp     q0, q1, [x14], #32
6:      cmp     x14, x15
        b.lo    5b
        cmp     x6, x16
        b.lo    7f
        add     x14, x27, x7
        add     x13, x17, x7
        ldp     q0, q1, [x14]
        ldp     q2, q3, [x13]
        orr     v0.16b, v0.16b, v2.16b
        orr     v1.16b, v1.16b, v3.16b
        stp     q0, q1, [x14]
7:      add     x17, x17, x16
        b       blk

check:  cmp     x26, #32                // every class: at most one bit, x & (x - 1) = 0
        b.lo    small
        sub     x7, x16, #16            // m - 16
        movi    v2.16b, #0
        mov     x14, #0
        b       9f
8:      ldr     q0, [x27, x14]
        sub     v1.16b, v0.16b, v30.16b
        and     v1.16b, v1.16b, v0.16b
        orr     v2.16b, v2.16b, v1.16b
        add     x14, x14, #16
9:      cmp     x14, x7
        b.lo    8b
        ldr     q0, [x27, x7]
        sub     v1.16b, v0.16b, v30.16b
        and     v1.16b, v1.16b, v0.16b
        orr     v2.16b, v2.16b, v1.16b
        addp    d2, v2.2d
        fmov    x13, d2
        cbnz    x13, next
        b       print
small:  mov     x14, #0                 // n < 32: class j is R[j], R[j + n], .. below m
10:     mov     w5, #0
        mov     x15, x14
11:     ldrb    w6, [x27, x15]
        orr     w5, w5, w6
        add     x15, x15, x26
        cmp     x15, x16
        b.lo    11b
        sub     w6, w5, #1
        tst     w5, w6
        b.ne    next
        add     x14, x14, #1
        cmp     x14, x26
        b.lo    10b

print:  mov     w6, #10
        mov     x1, sp                  // digits backwards from the stack pointer
12:     udiv    x5, x26, x6
        msub    x7, x5, x6, x26
        add     w7, w7, #48
        strb    w7, [x1, #-1]!
        mov     x26, x5
        cbnz    x26, 12b
        mov     x0, #1
        sub     x2, sp, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0

        .p2align 4
maps:   .byte   0, 0, 16, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 2     // A of 0x60 + i
        .byte   0, 0, 1, 0, 0, 0, 32, 0, 0, 4, 0, 0, 0, 0, 0, 0
        .byte   0, 62, 61, 0, 59, 0, 0, 0, 55, 0, 0, 0, 0, 0, 0, 0  // B of A
        .byte   47, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        .byte   31, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
        .fill   16, 1, 0x60
        .bss
        .p2align 4
buf:    .space  3072                    // the chunks, then R
        .p2align 12
str:    .space  1 << 17                 // S, its zeros and R
