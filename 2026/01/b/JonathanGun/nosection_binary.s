// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 1 part b in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// strip refuses a file with no sections ("has no sections") and leaves it as built.
// Size tricks: the kernel and Valgrind both start a process with x0 and x12 zero; the counts-base address
// doubles as read()'s byte limit; staddb (ARMv8.1 atomics) counts in one instruction; the pass counter runs
// -2, -1, 0, 1 and so ends holding stdout's fd for write(). Counting down makes a value seen once read 255, so the
// same most-frequent passes find the least frequent values; the product starts at -1 and mneg cancels the sign.
        .arch_extension lse
        .globl  _start
        .text
_start: adr     x1, buf
        adr     x2, cnt - 5328
        mov     x8, #63
        svc     #0
        mov     w6, #10
        mov     w13, #-1
1:      ldrb    w3, [x1], #4
        ldurb   w4, [x1, #-3]
        ldurb   w5, [x1, #-2]
        madd    w4, w3, w6, w4
        madd    w5, w4, w6, w5
        add     x7, x2, x5
        staddb  w13, [x7]
        subs    x0, x0, #4
        b.gt    1b
        adr     x10, cnt
        mov     x0, #-2
2:      mov     x11, #999
3:      ldrb    w3, [x10, x11]
        ldrb    w4, [x10, x12]
        cmp     w3, w4
        csel    x12, x11, x12, hi
        subs    x11, x11, #1
        b.ne    3b
        strb    wzr, [x10, x12]
        mneg    w13, w13, w12
        adds    x0, x0, #1
        b.le    2b
        mov     x1, x10
4:      udiv    w4, w13, w6
        msub    w5, w4, w6, w13
        orr     w5, w5, #48
        strb    w5, [x1, #-1]!
        mov     w13, w4
        cbnz    w4, 4b
        sub     x2, x10, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0
        .bss
buf:    .space  0x4000
cnt:    .space  1000
