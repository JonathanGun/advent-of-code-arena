// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 4 part b in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// strip refuses a file with no sections and leaves it as built.
// The input is copied to S without its newlines: every byte is stored, and the store pointer moves on
// unless it was '\n'. The period is the first n for which every known colour matches the next known
// colour of its class, found by stepping on n at a time; the matches chain every class together, and a
// wrong n usually clashes at the first colour or two. S ends in zeros, which stop both loops: bit 6 is
// set only in a colour, and of the rest only ? is not zero. The kernel and Valgrind start a process
// with every register zero: x0 is already stdin.
        .globl  _start
        .text
_start: adr     x1, buf
        mov     x2, #0x10000            // read(0, buf, 65536)
        mov     x8, #63
        svc     #0
        adr     x3, str
1:      ldrb    w5, [x1], #1
        strb    w5, [x3]
        cmp     w5, #10
        cinc    x3, x3, ne
        cbnz    w5, 1b
        mov     x10, #1                 // n
try:    adr     x11, str                // i + 1 after the load
2:      ldrb    w12, [x11], #1
        tbnz    w12, #6, 3f
        cbnz    w12, 2b                 // ?
        mov     w6, #10                 // the end of S: n works
        mov     x1, sp                  // digits backwards from the stack pointer
5:      add     w5, w10, #48            // '0' + n - 10 * (n / 10)
        udiv    w10, w10, w6
        msub    w5, w10, w6, w5
        strb    w5, [x1, #-1]!
        cbnz    w10, 5b
        mov     x0, #1
        sub     x2, sp, x1
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0
3:      add     x13, x11, x10           // a colour: j + 1 = i + 1 + n
4:      ldrb    w14, [x13, #-1]
        add     x13, x13, x10
        cbz     w14, 2b                 // past the end: no later colour in the class
        tbz     w14, #6, 4b             // ?
        cmp     w14, w12
        b.eq    2b
        add     x10, x10, #1            // a clash: try n + 1
        b       try
        .bss
buf:    .space  0x10001
str:    .space  0x20000
