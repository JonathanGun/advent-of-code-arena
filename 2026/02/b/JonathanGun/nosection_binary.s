// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 2 part b in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// strip refuses a file with no sections and leaves it as built.
// Sorted into r v b g y o, every colour costs 6 but the first of each group, one step back (5); a missing
// group makes the next one cheaper by one more. So the answer is 6 * n - rank, with rank (r0 v1 b2 g3 y4
// o5) the highest of any colour in the input. ror by c puts rank(c) in the top 3 bits of K = 0x1085031,
// so the highest word has the highest rank; the zero after the input gives K itself, rank 0, and ends the
// loop. K is also read()'s byte limit. The kernel and Valgrind start a process with every register zero:
// x0 is already stdin and w4 the lowest word. Up to 4096 bytes.
        .globl  _start
        .text
_start: mov     w2, #0x5031
        movk    w2, #0x108, lsl #16
        adr     x1, buf                 // n = read(0, buf, K)
        mov     x8, #63
        svc     #0
1:      ldrb    w3, [x1], #1
        ror     w5, w2, w3
        cmp     w5, w4
        csel    w4, w5, w4, hi
        cbnz    w3, 1b
        add     w0, w0, w0, lsl #1      // b = 6 * n - rank
        neg     w4, w4, lsr #29
        add     w0, w4, w0, lsl #1
        mov     w6, #10
        mov     x1, sp                  // digits backwards from the stack pointer
2:      add     w5, w0, #48             // '0' + b - 10 * (b / 10)
        udiv    w0, w0, w6
        msub    w5, w0, w6, w5
        strb    w5, [x1, #-1]!
        cbnz    w0, 2b
        mov     x0, #1
        sub     x2, sp, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0
        .bss
buf:    .space  4097
