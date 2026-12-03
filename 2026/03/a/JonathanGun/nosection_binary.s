// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 3 part a in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// strip refuses a file with no sections and leaves it as built.
// Brute force on the raw input, no parsing: for every tree p, walk q = p + a right along its row until the
// newline; the other corners are p + a * (N + 1) and q + a * (N + 1), i.e. q + a * N and a further a on.
// Only bit 0 tells '#' (0x23) from '.' (0x2e), '\n' and the zeros around the input, so the AND of the four
// bytes counts in bit 0; bit 5 is set in '#' and '.' but not in '\n' or 0, which ends the walk. N is
// floor(sqrt(input length)), since the input is N rows of N + 1 bytes. p walks backwards from the end and
// stops at the zero byte before the input. The kernel and Valgrind start a process with every register
// zero: x0 is already stdin and w9 the count.
        .globl  _start
        .text
_start: adr     x1, buf
        mov     x2, #0x8000             // n = read(0, buf, 32768)
        mov     x8, #63
        svc     #0
        ucvtf   d0, x0                  // N
        fsqrt   d0, d0
        fcvtzu  x3, d0
        add     x1, x1, x0
2:      ldrb    w4, [x1, #-1]!          // p
        cbz     w4, 6f
        tbz     w4, #0, 2b
        mov     x5, x1
3:      ldrb    w6, [x5, #1]!           // q = p + a
        tbz     w6, #5, 2b
        sub     x7, x5, x1              // a
        madd    x10, x7, x3, x5         // p + a * (N + 1)
        ldrb    w11, [x10]
        ldrb    w12, [x10, x7]
        and     w11, w11, w12
        and     w11, w11, w6
        and     w11, w11, #1
        add     w9, w9, w11
        b       3b
6:      mov     w6, #10
        mov     x1, sp                  // digits backwards from the stack pointer
5:      add     w5, w9, #48             // '0' + c - 10 * (c / 10)
        udiv    w9, w9, w6
        msub    w5, w9, w6, w5
        strb    w5, [x1, #-1]!
        cbnz    w9, 5b
        mov     x0, #1
        sub     x2, sp, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0
        .bss
        .space  1
buf:    .space  45000                   // the input and the zero rows below it
