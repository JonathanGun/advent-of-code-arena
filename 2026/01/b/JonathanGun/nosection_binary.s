// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 1 part b in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// strip refuses a file with no sections ("has no sections") and leaves it as built.
// Size tricks: the kernel and Valgrind both start a process with x0 and x12 zero; the counts-base address
// doubles as read()'s byte limit (about 4 MB, and the buffer after it is 8 MB of bss, which costs no file
// bytes); the number is parsed digit by digit, so two- and three-digit lines both work, and the zero byte
// after the input ends the last line; staddh (ARMv8.1 atomics) counts in one instruction; the pass counter
// runs -2, -1, 0, 1 and so ends holding stdout's fd for write(). Counting down makes a value seen k times
// read 65536 - k, so the same most-frequent passes find the least frequent values; the product starts at -1
// and mneg cancels the sign.
        .arch_extension lse
        .globl  _start
        .text
_start: adr     x1, buf
        adr     x2, cnt
        mov     x8, #63
        svc     #0
        mov     w6, #10
        mov     w13, #-1
1:      ldrb    w3, [x1], #1
        subs    w3, w3, #48
        b.hs    2f
        add     x7, x2, x12, lsl #1     // a newline or the end: count the number
        staddh  w13, [x7]
2:      madd    w4, w12, w6, w3
        csel    w12, w4, wzr, hs        // a digit extends the number, anything else restarts it
        subs    x0, x0, #1
        b.ge    1b
        mov     x0, #-2
4:      mov     x11, #999
5:      ldrh    w3, [x2, x11, lsl #1]
        ldrh    w4, [x2, x12, lsl #1]
        cmp     w3, w4
        csel    x12, x11, x12, hi
        subs    x11, x11, #1
        b.ne    5b
        strh    wzr, [x2, x12, lsl #1]
        mneg    w13, w13, w12
        adds    x0, x0, #1
        b.le    4b
        mov     x10, x1
6:      udiv    w4, w13, w6
        msub    w5, w4, w6, w13
        orr     w5, w5, #48
        strb    w5, [x1, #-1]!
        mov     w13, w4
        cbnz    w4, 6b
        sub     x2, x10, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0
        .bss
        .p2align 1
cnt:    .space  2000
buf:    .space  0x800000
