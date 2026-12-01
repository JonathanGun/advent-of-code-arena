// build: -nostdlib -lSystem -Wl,-no_fixup_chains,-dead_strip,-no_function_starts,-no_data_in_code_info
// Day 1 part b in arm64 assembly. Everything lives on the stack and the kernel is called directly
// (svc #0x80, number in x16), so dyld binds nothing: the cost is process startup and little else.
// The input is fixed-width: every line holds exactly three digits.
// Stack: input buffer at sp (16 KB), u16 counts at sp+16384 (1000 of them), output text below sp+18432.
        .text
        .macro  line reg, at            // count the three-digit number at bit \at of \reg
        ubfx    x5, \reg, #\at, #4
        ubfx    x6, \reg, #(\at + 8), #4
        ubfx    x7, \reg, #(\at + 16), #4
        madd    w5, w5, w10, w7         // hundreds * 100 + ones
        madd    w5, w6, w11, w5         // + tens * 10
        ldrh    w8, [x4, x5, lsl #1]
        add     w8, w8, #1
        strh    w8, [x4, x5, lsl #1]
        .endm
        .globl  _main
        .p2align 2
_main:
        sub     sp, sp, #4, lsl #12
        sub     sp, sp, #2048
        add     x4, sp, #4, lsl #12     // x4 = counts
        mov     x9, x4
        mov     x10, #125
0:      stp     xzr, xzr, [x9], #16     // zero 2000 bytes of counts
        subs    x10, x10, #1
        b.ne    0b
        mov     x20, #0                 // x20 = bytes read
1:      mov     x0, #0                  // read(0, sp + len, 16384 - len)
        add     x1, sp, x20
        mov     x2, #16384
        sub     x2, x2, x20
        mov     x16, #3
        svc     #0x80
        cmp     x0, #0
        b.le    2f
        add     x20, x20, x0
        b       1b
2:      mov     x1, sp                  // every line is three digits and a newline (the last may lack it),
        add     x2, x20, #1             // so there are (len + 1) / 4 lines: no byte loop, no branches
        lsr     x2, x2, #2
        mov     w10, #100
        mov     w11, #10
        lsr     x3, x2, #1              // two lines per 8-byte load
        cbz     x3, 4f
3:      ldr     x12, [x1], #8
        line    x12, 0
        line    x12, 32
        subs    x3, x3, #1
        b.ne    3b
4:      tbz     x2, #0, 5f              // the odd line out
        ldr     w12, [x1]
        line    x12, 0
5:
        mov     w6, #0xffff             // cnt[0] = "infinity" stands for "no value yet"
        strh    w6, [x4]
        mov     w7, #0                  // best three values, best first
        mov     w8, #0
        mov     w9, #0
        mov     w10, #999               // descending, strict compares: ties keep the larger value
6:      ldrh    w11, [x4, x10, lsl #1]
        cbz     w11, 7f                 // absent values don't count
        ldrh    w12, [x4, x9, lsl #1]
        cmp     w11, w12
        b.hs    7f
        ldrh    w12, [x4, x8, lsl #1]
        cmp     w11, w12
        b.lo    8f
        mov     w9, w10
        b       7f
8:      mov     w9, w8
        ldrh    w12, [x4, x7, lsl #1]
        cmp     w11, w12
        b.lo    9f
        mov     w8, w10
        b       7f
9:      mov     w8, w7
        mov     w7, w10
7:      subs    w10, w10, #1
        b.ne    6b
        mul     x13, x7, x8             // product, then its digits backwards
        mul     x13, x13, x9
        add     x14, sp, #4, lsl #12
        add     x14, x14, #2048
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
        mov     x16, #4
        svc     #0x80
        mov     x0, #0                  // exit(0)
        mov     x16, #1
        svc     #0x80
