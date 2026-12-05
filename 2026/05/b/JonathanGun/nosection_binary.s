// build: -static -nostdlib -Wl,-n,-z,nosectionheader,--build-id=none
// Day 5 part b in arm64 assembly, written for the smallest binary. ld -z nosectionheader leaves out the
// section header table, so the file is the 64-byte ELF header, one 56-byte program header and the code.
// No tables: every press reads its button from the input text. The whole range 0..9999 is swept again
// and again, pressing every button on every seen value, until a sweep sees nothing new.
// One routine does both [oct] and [A->B]: it writes the value's digits (base 8 or 10) and reads them
// back in decimal, writing B wherever the button's own text matches. For [oct] that text starts with
// 'o', which matches no digit. The kernel and Valgrind start a process with every register zero: x0 is
// already stdin and the sum starts at 0.
        .globl  _start
        .text
_start: adr     x1, text
        mov     x2, #0x10000            // read(0, text, 65536)
        mov     x8, #63
        svc     #0
        adr     x20, seen
        strb    w8, [x20]               // 0 is seen
        mov     x25, #10
        mov     x26, #9999
sweep:  mov     x22, x23                // the sum before the sweep
        mov     x21, x26                // v, from 9999 down
value:  ldrb    w9, [x20, x21]
        cbz     w9, next
        adr     x24, text
button: ldrb    w9, [x24], #1
        cbz     w9, next
        cmp     w9, #'['
        b.ne    button
        mov     x1, x24
        ldrb    w3, [x1]
        cmp     w3, #'o'
        b.eq    oct
        cmp     w3, #'b'
        b.eq    bksp
        cmp     w3, #'0'
        cinc    x1, x1, lo              // past * or /
        bl      num
        cmp     w3, #'*'
        b.eq    mul
        cmp     w3, #'/'
        b.eq    div
        ldrb    w6, [x1]
        cmp     w6, #'-'
        b.eq    rep
        madd    x0, x21, x25, x2        // append
        b       got
mul:    mul     x0, x21, x2
        b       got
bksp:   mov     x2, x25
div:    udiv    x0, x21, x2
        b       got
oct:    mov     x4, #8
        b       digits
rep:    mov     x4, x25
        add     x7, x1, #2              // B
digits: mov     x0, x21
        bl      write
2:      cmp     x6, x8                  // read back; x0 = 0
        b.hs    got
        mov     x9, #0
3:      ldrb    w10, [x24, x9]          // the button's text against the digits here
        cmp     w10, #'-'
        b.eq    4f
        ldrb    w11, [x6, x9]
        add     x9, x9, #1
        cmp     w10, w11
        b.eq    3b
        ldrb    w11, [x6], #1           // no match: this digit
        sub     w11, w11, #'0'
        madd    x0, x0, x25, x11
        b       2b
4:      add     x6, x6, x9              // a match: B's digits
        mov     x10, x7
5:      ldrb    w11, [x10], #1
        cmp     w11, #']'
        b.eq    2b
        sub     w11, w11, #'0'
        madd    x0, x0, x25, x11
        b       5b
got:    cmp     x0, x26
        b.hi    button
        ldrb    w9, [x20, x0]
        cbnz    w9, button
        strb    w25, [x20, x0]
        add     x23, x23, x0
        b       button
next:   subs    x21, x21, #1
        b.hs    value
        cmp     x22, x23                // anything new: sweep again
        b.ne    sweep
        mov     x0, x23
        mov     x4, x25
        bl      write
        mov     x0, #1
        mov     x1, x6
        sub     x2, x8, x6
        mov     x8, #64
        svc     #0
        mov     x0, #0
        mov     x8, #93
        svc     #0

write:  adr     x6, tmp + 32            // x0 in base x4, backwards from x8 = x6; leaves x0 = 0
        mov     x8, x6
1:      udiv    x9, x0, x4
        msub    x10, x9, x4, x0
        add     w10, w10, #'0'
        strb    w10, [x6, #-1]!
        mov     x0, x9
        cbnz    x0, 1b
        ret

num:    mov     x2, #0                  // x1 -> digits: x2 = value, x1 = past them
1:      ldrb    w9, [x1]
        sub     w9, w9, #'0'
        cmp     w9, #9
        b.hi    2f
        madd    x2, x2, x25, x9
        add     x1, x1, #1
        b       1b
2:      ret

        .bss
tmp:    .space  48
seen:   .space  10000
text:   .space  0x10001
