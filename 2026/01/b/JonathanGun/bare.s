// build: -static -nostdlib -Wl,-N,--build-id=none
// Day 1 part b in arm64 assembly for Linux: a static binary with no libc, entered at _start, that
// calls the kernel directly (svc #0, number in x8). -N puts code and data in one page with the headers.
// Every line holds the same number of digits, three or two, then a newline (the last may lack it).
// The input comes in 1152-byte chunks, a multiple of 24, so a chunk ends on a line break and its
// third byte tells the width: a newline means two digits.
// Three-digit lines are four bytes, one vector lane each. UDOT (ARMv8.2 dot product) weighs a lane's
// bytes by 200, 20, 2 and 0 and adds that to the lane's start value, which gives &cnt[number] straight
// away: the static binary sits below 4 GB. STADDH (ARMv8.1 atomics) then counts it in one instruction.
        .arch   armv8.2-a+dotprod+lse
        .equ    CHUNK, 1152
        .text
        .macro  count v, lane           // cnt[number] += w13, the address in lane \lane of \v
        umov    w5, \v\().s[\lane]
        staddh  w13, [x5]
        .endm
        .macro  count4 v
        count   \v, 0
        count   \v, 1
        count   \v, 2
        count   \v, 3
        .endm
        .macro  line2 reg, at           // count the two-digit number at bit \at of \reg
        ubfx    x5, \reg, #\at, #4
        ubfx    x6, \reg, #(\at + 8), #4
        add     x6, x4, x6, lsl #1      // &cnt[ones]
        madd    x5, x5, x11, x6         // + tens * 20
        staddh  w13, [x5]
        .endm
        .globl  _start
        .p2align 2
_start:
        adr     x4, cnt                 // x4 = counts, zero as bss
        adr     x19, buf
        mov     w5, #0x14c8             // bytes 200, 20, 2, 0 in every lane
        movk    w5, #2, lsl #16
        dup     v31.4s, w5
        mov     w5, #10656              // '0' * 111 * 2: the digits are ASCII
        sub     w5, w4, w5
        dup     v30.4s, w5              // start value cnt - 10656 in every lane
        mov     x9, #3
        mov     x11, #20
        mov     w13, #-1                // count down: absent stays 0 and a value seen k times reads
                                        // 65536 - k, so the three largest are the least frequent
        mov     x21, #CHUNK
.Lchunk:
        mov     x20, #0                 // x20 = bytes in this chunk
1:      mov     x0, #0                  // read(0, buf + len, CHUNK - len) until full or the end
        add     x1, x19, x20
        sub     x2, x21, x20
        mov     x8, #63
        svc     #0
        cmp     x0, #0
        b.le    2f
        add     x20, x20, x0
        cmp     x20, x21
        b.lo    1b
2:      cbz     x20, .Lscan
        mov     x1, x19                 // there are (len + 1) / width lines
        add     x2, x20, #1
        ldrb    w12, [x19, #2]
        cmp     w12, #'0'
        b.lo    .Ltwo
        lsr     x2, x2, #2
        lsr     x3, x2, #4              // sixteen lines per two 32-byte loads
        cbz     x3, 4f
3:      ldp     q0, q2, [x1], #32
        ldp     q4, q6, [x1], #32
        mov     v1.16b, v30.16b
        mov     v3.16b, v30.16b
        mov     v5.16b, v30.16b
        mov     v7.16b, v30.16b
        udot    v1.4s, v0.16b, v31.16b
        udot    v3.4s, v2.16b, v31.16b
        udot    v5.4s, v4.16b, v31.16b
        udot    v7.4s, v6.16b, v31.16b
        count4  v1
        count4  v3
        count4  v5
        count4  v7
        subs    x3, x3, #1
        b.ne    3b
4:      ands    x2, x2, #15             // the last few lines one at a time
        b.eq    .Lnext
5:      ldr     s0, [x1], #4
        mov     v1.16b, v30.16b
        udot    v1.4s, v0.16b, v31.16b
        count   v1, 0
        subs    x2, x2, #1
        b.ne    5b
        b       .Lnext
.Ltwo:  udiv    x2, x2, x9
        lsr     x3, x2, #1              // two lines per 8-byte load, 6 bytes apart
        cbz     x3, 4f
3:      ldr     x12, [x1], #6
        line2   x12, 0
        line2   x12, 24
        subs    x3, x3, #1
        b.ne    3b
4:      tbz     x2, #0, .Lnext          // the odd line out
        ldrh    w12, [x1]
        line2   x12, 0
.Lnext: cmp     x20, x21                // a full chunk: there may be more
        b.eq    .Lchunk
.Lscan: add     x10, x4, #2016          // walk down the counts 16 at a time from one past the end
        mov     w7, #0                  // best three values, best first, and their counts
        mov     w8, #0
        mov     w9, #0
        mov     w14, #0
        mov     w15, #0
        mov     w16, #0
6:      ldp     q0, q1, [x10, #-32]!
        umax    v0.8h, v0.8h, v1.8h
        umaxv   h0, v0.8h
        fmov    w5, s0
        cmp     w5, w16                 // none of the 16 beats the third best: next
        b.hi    .Lslow
7:      cmp     x10, x4
        b.ne    6b
        mul     x13, x7, x8             // product, then its digits backwards
        mul     x13, x13, x9
        add     x14, x19, #24
        mov     x15, x14
        mov     w5, #10
        strb    w5, [x14, #-1]!
        mov     x6, #10
10:     udiv    x5, x13, x6
        msub    x12, x5, x6, x13
        add     w12, w12, #'0'
        strb    w12, [x14, #-1]!
        mov     x13, x5
        cbnz    x13, 10b
        mov     x0, #1                  // write(1, digits, len)
        mov     x1, x14
        sub     x2, x15, x14
        mov     x8, #64
        svc     #0
        mov     x0, #0                  // exit(0)
        mov     x8, #93
        svc     #0
.Lslow: add     x12, x10, #32           // one by one, descending, strict compares: ties keep the larger value
11:     ldrh    w11, [x12, #-2]!
        cmp     w11, w16
        b.ls    12f
        sub     x6, x12, x4
        lsr     x6, x6, #1
        cmp     w11, w15
        b.hi    8f
        mov     w9, w6
        mov     w16, w11
        b       12f
8:      mov     w9, w8
        mov     w16, w15
        cmp     w11, w14
        b.hi    9f
        mov     w8, w6
        mov     w15, w11
        b       12f
9:      mov     w8, w7
        mov     w15, w14
        mov     w7, w6
        mov     w14, w11
12:     cmp     x12, x10
        b.ne    11b
        b       7b
        .bss
        .p2align 4
cnt:    .space  2016                    // u16 counts of 0..1007
buf:    .space  CHUNK + 16
