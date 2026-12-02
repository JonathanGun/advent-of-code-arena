// build: -static -nostdlib -N -Wl,--build-id=none
// Day 2 part a in arm64 assembly with NEON, 64 colours per step. With the wheel values v (r0 o1 y2 g3 b4 v5)
// and r before the first colour, the answer is 6 * (steps that don't go up) + v(last colour), so only the
// up steps U are counted: a = 6 * (n - U) + v(last).
// f(c) = ((c ^ 26) * 40) & 255 is increasing along r o y g b v (64 72 120 136 192 224): two NEON ops map
// 16 colours, no table. A zero byte maps to 16, below every colour, so the zero padding of the last block
// never counts as a step up. ext pairs each vector with the one before it.
// The blocks run backwards, from the last one down to the buffer's start. The buffer sits in the upper
// half of a 4 KB page, so bit 11 of the pointer drops exactly when it passes the start: one tbz/tbnz a block.
// That holds up to 2048 colours (a byte lane then counts at most 129 steps); 2049..4096 colours take a plain
// loop over the colours instead, the one in nosection_binary.s.
// -N puts code, data and the input buffer in one page; the stack is the other page.
// One read() takes the whole input: stdin is a regular file. Inputs up to 4096 bytes.
        .text
        .globl  _start
_start:
        adr     x1, buf                 // read(0, buf, 4096)
        mov     x2, #4096
        mov     x8, #63
        svc     #0
        sub     x3, x0, #1
        ldrb    w11, [x1, x3]           // the last colour
        and     x3, x3, #-64
        tbnz    x3, #11, 9f             // over 2048 colours
        add     x1, x1, x3              // x1 = the last block
        mov     x12, #-64
        movi    v28.16b, #26
        movi    v29.16b, #40
        // One block: \a..\d are its vectors, \next is the first vector of the block after it (zero before
        // the first turn: no colour is below 0). Counts the up steps into each vector of the block and
        // into \next, whose predecessor is \d; \a's step is counted with the block before it.
        .macro  block a, b, c, d, next
        ld1     {\a\().16b-\d\().16b}, [x1], x12
        eor     \a\().16b, \a\().16b, v28.16b
        eor     \b\().16b, \b\().16b, v28.16b
        eor     \c\().16b, \c\().16b, v28.16b
        eor     \d\().16b, \d\().16b, v28.16b
        mul     \a\().16b, \a\().16b, v29.16b
        mul     \b\().16b, \b\().16b, v29.16b
        mul     \c\().16b, \c\().16b, v29.16b
        mul     \d\().16b, \d\().16b, v29.16b
        ext     v16.16b, \d\().16b, \next\().16b, #15
        ext     v17.16b, \a\().16b, \b\().16b, #15
        ext     v18.16b, \b\().16b, \c\().16b, #15
        ext     v19.16b, \c\().16b, \d\().16b, #15
        cmhi    v16.16b, \next\().16b, v16.16b
        cmhi    v17.16b, \b\().16b, v17.16b
        cmhi    v18.16b, \c\().16b, v18.16b
        cmhi    v19.16b, \d\().16b, v19.16b
        sub     v30.16b, v30.16b, v16.16b
        sub     v30.16b, v30.16b, v17.16b
        sub     v30.16b, v30.16b, v18.16b
        sub     v30.16b, v30.16b, v19.16b
        .endm
1:      block   v0, v1, v2, v3, v4      // two blocks a turn, so neither copies a vector
        tbz     x1, #11, 2f
        block   v4, v5, v6, v7, v0
        tbnz    x1, #11, 1b
        mov     v0.16b, v4.16b
2:      movi    v31.16b, #64            // the first vector's steps, from r: f(r) = 64
        ext     v16.16b, v31.16b, v0.16b, #15
        cmhi    v16.16b, v0.16b, v16.16b
        sub     v30.16b, v30.16b, v16.16b
        uaddlv  h30, v30.16b            // U
        fmov    w3, s30
        adr     x10, val - 'b'          // v(last colour)
        ldrb    w4, [x10, x11]
        sub     w3, w0, w3              // a = 6 * (n - U) + v
        add     w3, w3, w3, lsl #1
        add     w0, w4, w3, lsl #1
8:      mov     w6, #100                // digits from the "00".."99" table
        adr     x7, pairs
        udiv    w5, w0, w6
        msub    w4, w5, w6, w0
        sub     w9, w5, #10             // four digits (the top pair 10..99) skip the loop
        cmp     w9, #90
        b.hs    5f
        ldrh    w3, [x7, w5, uxtw #1]
        ldrh    w4, [x7, w4, uxtw #1]
        orr     w3, w3, w4, lsl #16
        str     w3, [x1]                // x1 is 64 bytes below the buffer (free space in the page), or past the input
        mov     x2, #4
4:      mov     x0, #1                  // write(1, x1, x2)
        mov     x8, #64
        svc     #0
        mov     x0, #0                  // exit(0)
        mov     x8, #93
        svc     #0
5:      mov     x1, sp                  // any other length: two digits a turn, backwards from sp
        mov     x2, sp
3:      udiv    w5, w0, w6
        msub    w4, w5, w6, w0
        ldrh    w3, [x7, w4, uxtw #1]
        strh    w3, [x1, #-2]!
        cbz     w5, 6f
        udiv    w0, w5, w6
        msub    w4, w0, w6, w5
        ldrh    w3, [x7, w4, uxtw #1]
        strh    w3, [x1, #-2]!
        cbnz    w0, 3b
6:      cmp     w4, #10                 // one digit in the top pair: skip its 0
        cinc    x1, x1, lo
        sub     x2, x2, x1
        b       4b
9:      mov     w2, #0x1032             // 2049..4096 colours. ror by c puts v(c) in the top 3 bits
        movk    w2, #0xa8, lsl #16
        mov     w4, #0x1fffffff         // r, before the first colour
        mov     x9, x0
        mov     w5, #0                  // W, the steps that don't go up
7:      ldrb    w3, [x1], #1
        ror     w3, w2, w3
        cmp     w3, w4
        cinc    w5, w5, ls
        mov     w4, w3
        subs    x9, x9, #1
        b.ne    7b
        lsr     w4, w4, #29             // a = 6 * W + v(last)
        add     w5, w5, w5, lsl #1
        add     w0, w4, w5, lsl #1
        b       8b
val:    .byte   4, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 5, 0, 0, 2  // v(c) for c = 'b' .. 'y'
        .p2align 1
pairs:  .irpc   h, 0123456789           // "00" "01" .. "99"
        .irpc   l, 0123456789
        .byte   '0' + \h, '0' + \l
        .endr
        .endr
        .bss
        .p2align 11                     // the upper half of the page: code and data stay under 1984 bytes
buf:    .space  4160
