// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 3 part b in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// strip refuses a file with no sections and leaves it as built.
// Brute force on the raw input, no parsing. A square is a tree p and an edge (a, b), a >= 1, b >= 0, with
// corners p, p + (a, b), p + (a - b, a + b) and p + (-b, a). For every tree p, q = p + c walks right along
// its row until the newline, so column c is in the grid, and each split c = a + b is tried, b = 0 .. c-1.
// With rows N + 1 bytes apart, the corner p + (a, b) starts at q + c * N and steps back N per b, and
// d = a - b * (N + 1) starts at c and steps back N + 2: the other corners are p + d and p + (a, b) + d.
// Rows above and below the grid read zeros. Only bit 0 tells '#' (0x23) from '.' (0x2e), '\n' and 0, so
// the AND of the corners counts in bit 0; bit 5 is set in '#' and '.' but not in '\n' or 0, which ends the
// walk. N is floor(sqrt(input length)), since the input is N rows of N + 1 bytes. p walks backwards from
// the end and stops at the zero byte before the input. The kernel and Valgrind start a process with every
// register zero: x0 is already stdin and w9 the count.
        .globl  _start
        .text
_start: adr     x1, buf
        mov     x2, #0x8000             // n = read(0, buf, 32768)
        mov     x8, #63
        svc     #0
        ucvtf   d0, x0                  // N
        fsqrt   d0, d0
        fcvtzu  x16, d0
        add     x17, x16, #2
        add     x1, x1, x0
2:      ldrb    w4, [x1, #-1]!          // p
        cbz     w4, 6f
        tbz     w4, #0, 2b
        mov     x5, x1
3:      ldrb    w6, [x5, #1]!           // q = p + c
        tbz     w6, #5, 2b
        sub     x7, x5, x1              // d = c
        madd    x12, x7, x16, x5        // p + (a, b) = p + c * (N + 1)
1:      ldrb    w11, [x12]
        ldrb    w14, [x12, x7]
        ldrb    w15, [x1, x7]
        and     w11, w11, w14
        and     w11, w11, w15
        and     w11, w11, #1
        add     w9, w9, w11
        sub     x12, x12, x16
        sub     x7, x7, x17
        cmp     x12, x5                 // a = 0: p + (0, c) = q
        b.ne    1b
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
        .space  20200                   // zero rows above the grid
buf:    .space  45000                   // the input and the zero rows below it
