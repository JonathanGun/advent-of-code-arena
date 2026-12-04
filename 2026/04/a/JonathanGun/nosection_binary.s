// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 4 part a in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// strip refuses a file with no sections and leaves it as built.
// A line's period is the first n for which every known colour matches the previous known colour of its
// class, found by stepping back n at a time to the line's start; the matches chain every class together.
// The bits tell the bytes apart: bit 6 is set only in a colour, bit 5 then in ? but not in '\n' or in the
// zero past the input, so a line ends at either and needs no length. The kernel and Valgrind start a
// process with every register zero: x0 is already stdin and w9 the sum.
        .globl  _start
        .text
_start: adr     x1, buf
        mov     x2, #0x10000            // read(0, buf, 65536)
        mov     x8, #63
        svc     #0
line:   mov     x10, #1                 // n; x1 = the line's start
try:    mov     x11, x1                 // i + 1 after the load
1:      ldrb    w12, [x11], #1
        tbnz    w12, #6, 2f
        tbnz    w12, #5, 1b             // ?
        add     w9, w9, w10             // the end of the line: n works
        mov     x1, x11
        ldrb    w4, [x11]
        cbnz    w4, line
        mov     w6, #10
        mov     x1, sp                  // digits backwards from the stack pointer
5:      add     w5, w9, #48             // '0' + s - 10 * (s / 10)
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
2:      sub     x13, x11, x10           // a colour: j + 1 = i + 1 - n
3:      cmp     x13, x1
        b.ls    1b                      // before the line: no earlier colour in the class
        ldrb    w14, [x13, #-1]
        sub     x13, x13, x10
        tbz     w14, #6, 3b             // ?
        cmp     w14, w12
        b.eq    1b
        add     x10, x10, #1            // a clash: try n + 1
        b       try
        .bss
buf:    .space  0x10001
