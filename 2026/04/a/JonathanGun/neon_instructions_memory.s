// build: -static -nostdlib -N -Wl,--build-id=none
// Day 4 part a in arm64 assembly with NEON for the colour map. A line's period n is valid when no two
// known colours a multiple of n apart differ. A line of up to 8 colours is one 64-bit word. One tbl maps
// it, shifted so the line fills its top bytes and zeros the rest, to two words: A, each colour as one bit
// (r o y g b v = bits 0..5), and B, the five other bits; ? and the zeros map to 0 in both. Positions i
// and i + d clash exactly when A shares a bit with B >> 8d at byte i, so a shift is one tst with a
// shifted operand. With W = B | B >> 16 | B >> 32 | B >> 48 (two ORs), W >> 16 holds the even shifts
// and W >> 8 the odd ones: no even clash and no odd clash is period 1, no even clash period 2. Past
// that, period 3 tests B >> 24 | B >> 48, and 4 to 7 their single shift; a line of 8 that passes none
// costs 8.
// The newline: bit 5 is set in every colour and in ?, but not in '\n', so ~(x >> 5) & 0x0101.. marks it,
// and rbit + clz gives 8L. A line of 8 has its newline just past the word; a longer one (up to 64) takes
// a plain scalar loop. Each of the 8 sums is followed by its own copy of the loop body, so a line costs
// no jump back. The input comes in 1 KB chunks into a buffer that shares its page with the code. Bytes
// of 'x' past each chunk have no newline mark, so a line cut off by the chunk's end lands on the slow
// path, which moves it to the front and reads on: the main loop needs no bounds test.
        .text
        .globl  _start
_start:
        adr     x9, map
        ld1     {v16.16b, v17.16b, v18.16b, v19.16b}, [x9]
        ldr     q20, [x9, #64]          // 0x60 in the low 8 bytes, 0x40 in the high 8
        adr     x19, buf
        mov     x20, #0x0101010101010101
        mov     x21, #0                 // the sum
        mov     x1, x19                 // the start of the unfinished line
        mov     x23, x19                // the end of the input in the buffer
refill: sub     x24, x23, x1            // move the unfinished line to the front
        ldp     q0, q1, [x1]
        ldp     q2, q3, [x1, #32]
        stp     q0, q1, [x19]
        stp     q2, q3, [x19, #32]
        mov     x0, #0                  // read(0, buf + rem, 1024)
        add     x1, x19, x24
        mov     x2, #1024
        mov     x8, #63
        svc     #0
        add     x23, x1, x0             // the end
        cbnz    x0, 1f
        cbz     x24, print              // nothing read and nothing left
        ldrb    w7, [x23, #-1]          // the end of the input: end the last line with a newline
        cmp     w7, #10
        b.eq    1f
        mov     w7, #10
        strb    w7, [x23], #1
1:      mov     x7, #0x7878787878787878 // 'x' past the end
        stp     x7, x7, [x23]
        sub     x1, x19, #1
        b       body

        .macro  BODY
        ldr     x2, [x1, #1]!           // the next 8 bytes; x1 = the line's start
        bic     x3, x20, x2, lsr #5     // bit 8k set where byte k is '\n'
        rbit    x3, x3
        clz     x3, x3                  // 8L, or 64 when the line is 8 or more
        tbnz    x3, #6, long
        neg     x4, x3
        lsl     x2, x2, x4              // the line in the top bytes, zeros below
        add     x1, x1, x3, lsr #3      // x1 = the newline
        dup     v0.2d, x2
        sub     v0.16b, v0.16b, v20.16b
        tbl     v0.16b, {v16.16b, v17.16b, v18.16b, v19.16b}, v0.16b
        fmov    x5, d0                  // A
        mov     x6, v0.d[1]             // B
        orr     x7, x6, x6, lsr #16
        orr     x7, x7, x7, lsr #32     // W
        tst     x5, x7, lsr #16
        b.ne    ge3
        tst     x5, x7, lsr #8
        b.eq    p1
        b       p2
        .endm

        .irp    n, 1,2,3,4,5,6,7,8
p\n:    add     x21, x21, #\n
        BODY
        .endr
body:   BODY
short:  add     x1, x1, #8              // a line of exactly 8
        dup     v0.2d, x2
        sub     v0.16b, v0.16b, v20.16b
        tbl     v0.16b, {v16.16b, v17.16b, v18.16b, v19.16b}, v0.16b
        fmov    x5, d0
        mov     x6, v0.d[1]
        orr     x7, x6, x6, lsr #16
        orr     x7, x7, x7, lsr #32
        tst     x5, x7, lsr #16
        b.ne    ge3
        tst     x5, x7, lsr #8
        b.eq    p1
        b       p2
ge3:    orr     x7, x6, x6, lsr #24     // period 3
        tst     x5, x7, lsr #24
        b.eq    p3
        tst     x5, x6, lsr #32
        b.eq    p4
        tst     x5, x6, lsr #40
        b.eq    p5
        tst     x5, x6, lsr #48
        b.eq    p6
        tst     x5, x6, lsr #56
        b.eq    p7
        b       p8

long:   ldrb    w7, [x1, #8]            // a line of exactly 8: byte 8 is the newline
        tbz     w7, #5, short
        mov     x9, x1                  // longer, or cut off: find its newline
1:      cmp     x9, x23
        b.hs    refill
        ldrb    w7, [x9], #1
        cmp     w7, #10
        b.ne    1b
        sub     x9, x9, #1
        mov     x10, #1                 // n
2:      mov     x11, x1                 // every known colour must match the next known one of its class
3:      cmp     x11, x9
        b.hs    6f
        ldrb    w12, [x11], #1
        cmp     w12, #'?'
        b.eq    3b
        add     x13, x11, x10
        sub     x13, x13, #1
4:      cmp     x13, x9
        b.hs    3b
        ldrb    w14, [x13]
        add     x13, x13, x10
        cmp     w14, #'?'
        b.eq    4b
        cmp     w14, w12
        b.eq    3b
        add     x10, x10, #1
        b       2b
6:      add     x21, x21, x10
        mov     x1, x9
        b       body

print:  mov     w6, #10
        mov     x1, sp                  // digits backwards from the stack pointer
5:      udiv    x5, x21, x6
        msub    x7, x5, x6, x21
        add     w7, w7, #48
        strb    w7, [x1, #-1]!
        mov     x21, x5
        cbnz    x21, 5b
        mov     x0, #1
        sub     x2, sp, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0

        .p2align 4
map:    // entries 0..31: A of the byte 0x60 + i; 32..63: B
        .byte   0, 0, 16, 0, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 2
        .byte   0, 0, 1, 0, 0, 0, 32, 0, 0, 4, 0, 0, 0, 0, 0, 0
        .byte   0, 0, 47, 0, 0, 0, 0, 55, 0, 0, 0, 0, 0, 0, 0, 61
        .byte   0, 0, 62, 0, 0, 0, 31, 0, 0, 59, 0, 0, 0, 0, 0, 0
        .fill   8, 1, 0x60
        .fill   8, 1, 0x40
        .bss
        .p2align 4
buf:    .space  1024 + 64 + 16 + 64
