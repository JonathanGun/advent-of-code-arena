// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 2 part a in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// strip refuses a file with no sections and leaves it as built.
// The answer is 6 * W + v(last colour), W = colours whose value v (r0 o1 y2 g3 b4 v5) is at most the
// previous one's (r before the first). No table: rotating K = 0xa81032 right by the colour's code
// (the shift uses it mod 32) leaves v in the top 3 bits, so whole rotations compare like values and the
// last one shifted down by 29 is v. K doubles as read()'s byte limit; the kernel and Valgrind both start
// a process with every register zero, so x0 (stdin) and the counter w5 need no setup.
        .globl  _start
        .text
_start: mov     w2, #0x1032             // K
        movk    w2, #0xa8, lsl #16
        adr     x1, buf
        mov     x8, #63                 // n = read(0, buf, K)
        svc     #0
        mov     w4, #0x1fffffff         // r before the first colour: no r rotates above this, no o below
1:      ldrb    w3, [x1], #1
        ror     w3, w2, w3
        cmp     w3, w4
        cinc    w5, w5, ls              // W += the colour is not above the previous
        mov     w4, w3
        subs    x0, x0, #1
        b.ne    1b
        lsr     w4, w4, #29             // a = 6 * W + v(last)
        add     w5, w5, w5, lsl #1
        add     w0, w4, w5, lsl #1
        mov     w6, #10
        mov     x10, x1                 // digits backwards over the end of the input
2:      add     w5, w0, #48             // '0' + a - 10 * (a / 10)
        udiv    w0, w0, w6
        msub    w5, w0, w6, w5
        strb    w5, [x1, #-1]!
        cbnz    w0, 2b
        mov     x0, #1
        sub     x2, x10, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0
        .bss
buf:    .space  4096
