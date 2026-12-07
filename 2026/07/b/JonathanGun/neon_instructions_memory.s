// build: -static -nostdlib -N -Wl,--build-id=none
// Day 7 part b in arm64 assembly, with NEON for the line scan and for the positions. X may sit on a loop
// (X between A and Y, Y offset from X), so the lines are solved by iteration: every location reachable
// from X gets one rule, position = (P + Q) / 2 + C, with P = Q for an offset and P = Q = slot 0 (always
// 0, 0) for an "at". Gauss-Seidel sweeps over them until nothing changes. That converges for any set of
// lines where X is uniquely determined: those make the reachable rules a nonsingular system x = Mx + c
// with M >= 0 and row sums <= 1, so M's spectral radius is below 1. Positions are int64 lanes (x, y),
// fixed point with 16 bits of fraction, so halves stay exact and one sshr halves both axes; on a loop
// the rounded-down halvings stop a unit or so short, so the answer is rounded.
//
// Memory: the code, the table and a 768-byte input buffer share one page. The input is read in passes:
// each pass streams stdin from the start (an lseek) and picks out the lines of the names still wanted,
// adding their references to the wanted set as it goes. It stops the moment every wanted name has its
// line, which takes 3 or 4 passes on the input.
// A pass finds line starts with a 16-byte cmeq for '\n' per block, reversed once (rbit) so each newline
// is one clz and one bic. The first 4 bytes of a line (the name, or the name and " is ") are hashed to
// one of 256 filter bytes, set for the wanted names still undefined, so a line costs 10 instructions
// unless it hits. The chunk's last complete line is followed by a line that starts with 4 zero bytes:
// its hash is bucket 0, always set, so the scan needs no bounds test. The unfinished line at a chunk's
// end is found with one 32-byte cmeq back from the end. Names are keys of up to 7 letters, found with a
// word-at-a-time test for the first byte below 0x40.
        .text
        .globl  _start
        .equ    N, 40                   // table slots: slot 0 is the zero, slot 1 is X
        .equ    CH, 768                 // ponytail: at most 39 names reachable from X, lines under 64 bytes

_start: adr     x19, bits
        adr     x20, keys
        adr     x21, con
        adr     x22, val
        adr     x23, hix
        adr     x24, rula               // A of each rule; B is N bytes on
        adr     x25, buf
        mov     x14, #0x4040404040404040
        mov     x15, #0x6920
        movk    x15, #0x2073, lsl #16   // " is "
        mov     w13, #0x79b1
        movk    w13, #0x9e37, lsl #16
        movi    v31.16b, #10
        mov     x18, #0xf000000000000000
        mov     w9, #10
        strb    w9, [x25, #-1]          // a newline before the buffer starts the first line
        mov     x26, #1                 // slots in use
        mov     x27, #0                 // wanted and undefined
        adr     x16, target
        bl      name
        bl      add

pass:   movi    v0.16b, #0              // the filter: bucket 0 and every name still undefined
        stp     q0, q0, [x19]
        stp     q0, q0, [x19, #32]
        stp     q0, q0, [x19, #64]
        stp     q0, q0, [x19, #96]
        stp     q0, q0, [x19, #128]
        stp     q0, q0, [x19, #160]
        stp     q0, q0, [x19, #192]
        stp     q0, q0, [x19, #224]
        mov     w9, #1
        strb    w9, [x19]
        mov     x0, #1
1:      ldrh    w10, [x23, x0, lsl #1]
        tbz     w10, #15, 2f
        and     w10, w10, #0xff
        bl      setbit
2:      add     x0, x0, #1
        cmp     x0, x26
        b.lo    1b
        mov     x28, #0                 // lines found this pass
        mov     x0, #0                  // lseek(0, 0, SEEK_SET)
        mov     x1, #0
        mov     x2, #0
        mov     x8, #62
        svc     #0
        mov     x7, #0                  // the unfinished line carried to the front
        mov     x6, #0                  // end of input reached

chunk:  mov     x0, #0
        add     x1, x25, x7
        mov     x2, #CH
        mov     x8, #63
        svc     #0
        add     x5, x1, x0              // the end of the bytes in the buffer
        cbnz    x0, 1f
        cbz     x7, passend
        mov     w9, #10                 // a last line with no newline gets one
        strb    w9, [x5], #1
        mov     x6, #1
1:      ldp     q0, q1, [x5, #-32]      // past the last newline: the unfinished line
        cmeq    v0.16b, v0.16b, v31.16b
        cmeq    v1.16b, v1.16b, v31.16b
        shrn    v0.8b, v0.8h, #4
        shrn2   v0.16b, v1.8h, #4
        mov     x9, v0.d[1]
        sub     x3, x5, #16
        cbnz    x9, 2f
        fmov    x9, d0
        sub     x3, x5, #32
2:      clz     x9, x9
        sub     x3, x3, x9, lsr #2
        add     x3, x3, #16
        ldr     w4, [x3]
        str     wzr, [x3]               // the stop line
        sub     x1, x25, #16
scan:   ldr     q0, [x1], #16
        cmeq    v0.16b, v0.16b, v31.16b
        shrn    v0.8b, v0.8h, #4        // a nibble of ones per newline
        fmov    x2, d0
        cbz     x2, scan
        rbit    x2, x2                  // the first newline is now the highest
line:   clz     x12, x2
        add     x9, x1, x12, lsr #2     // the line starts at x9 - 15
        ldur    w10, [x9, #-15]
        mul     w11, w10, w13
        lsr     w11, w11, #24
        ldrb    w11, [x19, x11]
        cbnz    w11, hit
skip:   lsr     x12, x18, x12
        bic     x2, x2, x12
        cbnz    x2, line
        b       scan
next:   clz     x12, x2
        b       skip

hit:    cbz     w10, cend
        sub     x16, x9, #15
        bl      name
        mov     x0, #1
1:      cmp     x0, x26
        b.eq    next                    // not wanted: a filter collision
        ldr     x12, [x20, x0, lsl #3]
        add     x0, x0, #1
        cmp     x12, x9
        b.ne    1b
        sub     x17, x0, #1             // slot i
        ldrh    w12, [x23, x17, lsl #1]
        tbz     w12, #15, next          // already defined
        and     w12, w12, #0x7fff
        strh    w12, [x23, x17, lsl #1]
        add     x28, x28, #1
        sub     x27, x27, #1
        ldrb    w12, [x16, #4]          // past " is "
        add     x16, x16, #4
        cmp     w12, #'b'
        b.eq    between
        cmp     w12, #'a'
        cset    x8, eq
        cinc    x16, x16, eq            // "at x,y" or "+dx,+dy from P"
        cinc    x16, x16, eq
        cinc    x16, x16, eq
        bl      num
        mov     x29, x0
        add     x16, x16, #1
        bl      num
        add     x10, x21, x17, lsl #4
        stp     x29, x0, [x10]
        cbnz    x8, done
        add     x16, x16, #6            // " from "
        bl      name
        bl      find
        strb    w0, [x24, x17]
        b       2f
between: add    x16, x16, #8            // "between "
        bl      name
        bl      find
        strb    w0, [x24, x17]
        add     x16, x16, #5            // " and "
        bl      name
        bl      find
2:      add     x10, x24, #N
        strb    w0, [x10, x17]
done:   cbz     x27, solve
        b       next

cend:   str     w4, [x3]                // the stop line: put the unfinished line back, at the front
        sub     x7, x5, x3
        ldp     q0, q1, [x3]
        ldp     q2, q3, [x3, #32]
        stp     q0, q1, [x25]
        stp     q2, q3, [x25, #32]
        cbz     x6, chunk
passend: cbz    x27, solve
        cbnz    x28, pass               // a pass that finds nothing new ends it

solve:  mov     x29, #4096              // sweeps at most
sweep:  movi    v7.16b, #0
        sub     x0, x26, #1
        add     x12, x24, #N
1:      ldrb    w10, [x24, x0]
        ldrb    w11, [x12, x0]
        ldr     q1, [x22, x10, lsl #4]
        ldr     q2, [x22, x11, lsl #4]
        ldr     q3, [x21, x0, lsl #4]
        ldr     q4, [x22, x0, lsl #4]
        add     v1.2d, v1.2d, v2.2d
        sshr    v1.2d, v1.2d, #1
        add     v1.2d, v1.2d, v3.2d
        eor     v4.16b, v4.16b, v1.16b
        orr     v7.16b, v7.16b, v4.16b
        str     q1, [x22, x0, lsl #4]
        subs    x0, x0, #1
        b.ne    1b
        uqxtn   v7.2s, v7.2d
        fmov    x9, d7
        cbz     x9, print
        subs    x29, x29, #1
        b.ne    sweep

print:  add     x16, x25, #64           // "x,y\n", written backwards
        mov     w9, #10
        strb    w9, [x16, #-1]!
        ldr     x0, [x22, #24]
        bl      dec
        mov     w9, #','
        strb    w9, [x16, #-1]!
        ldr     x0, [x22, #16]
        bl      dec
        mov     x0, #1
        mov     x1, x16
        add     x2, x25, #64
        sub     x2, x2, x16
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0

dec:    add     x0, x0, #0x8000         // x0 / 65536, rounded, before x16
        asr     x0, x0, #16
        cmp     x0, #0
        cneg    x11, x0, lt
        mov     x12, #10
1:      udiv    x9, x11, x12
        msub    x10, x9, x12, x11
        add     w10, w10, #'0'
        strb    w10, [x16, #-1]!
        mov     x11, x9
        cbnz    x11, 1b
        b.ge    2f
        mov     w10, #'-'
        strb    w10, [x16, #-1]!
2:      ret

name:   ldr     x9, [x16]               // the name at x16: x9 = key, x10 = its filter bucket
        sub     x11, x9, x14
        bic     x11, x11, x9
        and     x11, x11, #0x8080808080808080
        rbit    x11, x11
        clz     x11, x11
        sub     x11, x11, #7            // 8 * length
        add     x16, x16, x11, lsr #3
        neg     x12, x11
        lsl     x9, x9, x12
        lsr     x9, x9, x12
        lsl     x10, x15, x11           // its line starts with these 4 bytes
        orr     x10, x10, x9
        mul     w10, w10, w13
        lsr     w10, w10, #24
        ret

find:   mov     x0, #1                  // the slot of key x9, added if new
1:      cmp     x0, x26
        b.eq    add
        ldr     x11, [x20, x0, lsl #3]
        cmp     x11, x9
        b.eq    2f
        add     x0, x0, #1
        b       1b
2:      ret
add:    mov     x0, x26
        str     x9, [x20, x0, lsl #3]
        orr     w11, w10, #0x8000       // undefined
        strh    w11, [x23, x0, lsl #1]
        add     x26, x26, #1
        add     x27, x27, #1
setbit: mov     w9, #1                  // filter bucket w10
        strb    w9, [x19, x10]
        ret

num:    ldrb    w11, [x16]              // the number at x16, maybe signed, times 65536
        cmp     w11, #'-'
        cset    x12, eq
        cmp     w11, #'0'
        cinc    x16, x16, lo            // past a sign: + and - are below '0'
        mov     x0, #0
        mov     x10, #10
1:      ldrb    w11, [x16]
        sub     w11, w11, #'0'
        cmp     w11, #9
        b.hi    2f
        madd    x0, x0, x10, x11
        add     x16, x16, #1
        b       1b
2:      cmp     x12, #0
        cneg    x0, x0, ne
        lsl     x0, x0, #16
        ret
target: .ascii  "X       "

        .bss
        .p2align 4
bits:   .space  256
keys:   .space  8 * N
con:    .space  16 * N
val:    .space  16 * N
hix:    .space  2 * N
rula:   .space  2 * N
        .p2align 4
        .space  32                      // 31 zeros and the newline before the buffer
buf:    .space  CH + 128
