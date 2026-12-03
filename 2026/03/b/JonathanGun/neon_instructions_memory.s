// build: -static -nostdlib -N -Wl,--build-id=none
// Day 3 part b in arm64 assembly with NEON. A square is a corner p = (i, j) and an edge v = (a, b), a >= 1,
// b >= 0; with w = (-b, a) its corners are p, p+v, p+v+w and p+w. Shifted to start at row 0, the corners
// of one (a, b) sit in rows r+b, r+a+b, r+a and r, columns c, c+b, c+a+b and c+a, for r and c both in
// 0 .. W-1, W = N - a - b: a W x W block of candidates, one AND of four shifted copies of the grid.
// The table T[s][k] holds columns s .. s+15 of row k as 16 bits, rows k = 0 .. 159 one after another, so
// 16 rows of one shift are one 32-byte ldp. A 16 x 16 tile of the block is then 4 ldp, 6 and, 2 cnt and an
// add: 256 candidates in 14 instructions. Shift s lives at slot (s & 15) * 11 + (s >> 4), so T[s+16] is
// the next slot, 320 bytes on: the 16-column passes over the block step every pointer by 320. A pass is
// up to 9 tiles, unrolled, entered by a computed jump at the tile that leaves exactly ceil(W/16) of them;
// rows past N and columns past N are zero in the table, so the tiles' overhang adds nothing.
// Building the table: N = floor(sqrt(input length)), since the input is N rows of N + 1 bytes. Columns
// 16m .. 16m+15 of 8 rows at a time become the 8 halfwords of T[16m] (cmeq '#', and with each lane's bit
// weight, three addp levels), and every other shift is T[16m] >> c with T[16m+16] << (16 - c) inserted.
// The input is read into the slots that are built last, after it has been parsed. One read() takes the
// whole input: stdin is a regular file. N up to 141.
        .text
        .globl  _start
_start:
        adr     x19, tab                // T
        add     x1, x19, #3520          // n = read(0, T + 11 slots, 52000)
        mov     x2, #52000
        mov     x8, #63
        svc     #0
        ucvtf   d0, x0                  // N
        fsqrt   d0, d0
        fcvtzu  x20, d0
        add     x21, x20, #1            // the input's row stride
        adr     x9, wts                 // wm[m]: lane t weighs 1 << (t & 7) if 16m + t < N, else 0
        ldp     q16, q17, [x9]
        dup     v18.16b, w20
        movi    v19.16b, #16
        adr     x10, wm
        mov     w11, #9
1:      cmhi    v0.16b, v18.16b, v17.16b
        and     v0.16b, v0.16b, v16.16b
        str     q0, [x10], #16
        add     v17.16b, v17.16b, v19.16b
        subs    w11, w11, #1
        b.ne    1b
        movi    v20.16b, #'#'
        add     w22, w20, #15           // ceil(N / 16) column blocks
        lsr     w22, w22, #4
        add     w23, w20, #7            // ceil(N / 8) row groups
        lsr     w23, w23, #3
        sub     x10, x10, #144
        add     x12, x19, #3520         // the input
        mov     x13, x19                // T[16m]
2:      ldr     q25, [x10], #16         // wm[m]
        mov     x0, x12
        mov     x1, x13
        mov     w15, w23
3:      ld1     {v0.16b}, [x0], x21     // columns 16m .. 16m+15 of 8 rows
        ld1     {v1.16b}, [x0], x21
        ld1     {v2.16b}, [x0], x21
        ld1     {v3.16b}, [x0], x21
        ld1     {v4.16b}, [x0], x21
        ld1     {v5.16b}, [x0], x21
        ld1     {v6.16b}, [x0], x21
        ld1     {v7.16b}, [x0], x21
        .irp    r, 0,1,2,3,4,5,6,7
        cmeq    v\r\().16b, v\r\().16b, v20.16b
        and     v\r\().16b, v\r\().16b, v25.16b
        .endr
        addp    v0.16b, v0.16b, v1.16b  // each row's 16 weights summed: its 16 bits
        addp    v2.16b, v2.16b, v3.16b
        addp    v4.16b, v4.16b, v5.16b
        addp    v6.16b, v6.16b, v7.16b
        addp    v0.16b, v0.16b, v2.16b
        addp    v4.16b, v4.16b, v6.16b
        addp    v0.16b, v0.16b, v4.16b
        str     q0, [x1], #16
        subs    w15, w15, #1
        b.ne    3b
        add     x12, x12, #16
        add     x13, x13, #320
        subs    w22, w22, #1
        b.ne    2b
        mov     x0, x19                 // T[16m + c] = T[16m] >> c | T[16m+16] << (16 - c), 8 rows a turn,
        add     x1, x19, #3200          // m = 0 .. 9, all 160 rows (the input is overwritten here)
4:      ldr     q0, [x0]
        ldr     q1, [x0, #320]
        .irp    c, 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15
        ushr    v2.8h, v0.8h, #\c
        sli     v2.8h, v1.8h, #16-\c
        str     q2, [x0, #3520*\c]
        .endr
        add     x0, x0, #16
        cmp     x0, x1
        b.ne    4b
        adr     x9, atab                // A[s] = offset of T[s] = ((s & 15) * 11 + (s >> 4)) * 320
        mov     w3, #0
        mov     x4, x9
        mov     w5, #16
5:      mov     x6, x4
        mov     w7, w3
        mov     w2, #10
6:      str     w7, [x6], #64
        add     w7, w7, #320
        subs    w2, w2, #1
        b.ne    6b
        add     x4, x4, #4
        add     w3, w3, #3520
        subs    w5, w5, #1
        b.ne    5b
        adr     x14, abtab              // per a + b, Q = ceil(W / 16) tiles a side: the biased base
        sub     x24, x19, #288          // tb = T - 32 * (9 - Q) (the first tile run is 9 - Q), the
        adr     x25, body_end           // entry body_end - 56 * Q, Q, and tb + A[a + b]
        mov     x26, #56
        mov     x11, #0
12:     sub     w6, w20, w11
        add     w6, w6, #15
        lsr     w6, w6, #4
        add     x7, x24, x6, lsl #5
        msub    x16, x6, x26, x25
        ldr     w12, [x9, x11, lsl #2]
        add     x12, x7, x12
        stp     x7, x16, [x14], #16
        stp     x6, x12, [x14], #16
        add     x11, x11, #1
        cmp     x11, x20
        b.lo    12b
        sub     x14, x14, x20, lsl #5
        movi    v30.2d, #0              // 16-bit counts of one (a, b)
        movi    v31.2d, #0              // 32-bit totals
        cmp     x20, #1
        b.ls    11f
        mov     x27, #1                 // a
7:      ldr     w28, [x9, x27, lsl #2]  // A[a]
        lsl     x22, x27, #1            // 2a: a rows of halfwords
        add     x10, x14, x27, lsl #5   // abtab[a + b], b = 0
        mov     x15, x9                 // A[b]
        mov     x17, #0                 // 2b
        add     x23, x14, x20, lsl #5   // abtab[N]: a + b < N
8:      ldp     x6, x12, [x10, #16]
        ldp     x7, x16, [x10], #32
        ldr     w13, [x15], #4
        add     x1, x7, x17             // T[0] row b
        add     x2, x1, x13             // T[b] row a + b
        add     x2, x2, x22
        add     x3, x12, x22            // T[a + b] row a
        add     x4, x7, x28             // T[a] row 0
9:      br      x16                     // one pass: Q tiles of 16 rows
        .irp    g, 0,1,2,3,4,5,6,7,8
        ldp     q0, q1, [x1, #32*\g]
        ldp     q2, q3, [x2, #32*\g]
        ldp     q4, q5, [x3, #32*\g]
        ldp     q6, q7, [x4, #32*\g]
        and     v0.16b, v0.16b, v2.16b
        and     v1.16b, v1.16b, v3.16b
        and     v4.16b, v4.16b, v6.16b
        and     v5.16b, v5.16b, v7.16b
        and     v0.16b, v0.16b, v4.16b
        and     v1.16b, v1.16b, v5.16b
        cnt     v0.16b, v0.16b
        cnt     v1.16b, v1.16b
        add     v0.16b, v0.16b, v1.16b
        uadalp  v30.8h, v0.16b
        .endr
body_end:
        add     x1, x1, #320            // the next 16 columns
        add     x2, x2, #320
        add     x3, x3, #320
        add     x4, x4, #320
        subs    w6, w6, #1
        b.ne    9b
        uadalp  v31.4s, v30.8h          // at most 81 tiles of 32 per lane: no overflow before here
        movi    v30.2d, #0
        add     x17, x17, #2
        cmp     x10, x23
        b.lo    8b
        add     x27, x27, #1
        cmp     x27, x20
        b.lo    7b
11:     addv    s0, v31.4s
        fmov    w0, s0
        mov     w6, #10
        mov     x1, sp                  // digits backwards from the stack pointer
10:     udiv    w5, w0, w6
        msub    w7, w5, w6, w0
        add     w7, w7, #48
        strb    w7, [x1, #-1]!
        mov     w0, w5
        cbnz    w0, 10b
        mov     x0, #1
        sub     x2, sp, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0
        .p2align 4
wts:    .byte   1, 2, 4, 8, 16, 32, 64, 128, 1, 2, 4, 8, 16, 32, 64, 128
        .byte   0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
        .bss
        .p2align 4
tab:    .space  56000                   // 175 slots of 160 halfwords; T[144 ..] and T[160] stay zero
atab:   .space  640
wm:     .space  144
        .p2align 4
abtab:  .space  32*142
