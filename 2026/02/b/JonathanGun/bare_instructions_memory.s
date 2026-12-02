// build: -static -nostdlib -N -Wl,--build-id=none
// Day 2 part b in arm64 assembly. Sorted into r's, v's, b's, g's, y's and o's, every colour costs a full
// turn (6) except the first of each group, one step back (5) from the group before; a missing group makes
// the next one cost one less again. So the answer is 6 * n - rank, with rank (r0 v1 b2 g3 y4 o5) the
// highest of any colour in the input: 6 * n - 5 as soon as there is an o.
// So the first 8 colours are checked for an o in one 64-bit load: only 'o' (0x6f) has bits 3 and 2 both
// set among roygbv, and the zero bytes past a shorter input have neither. Without an o there, a loop finds
// the highest rank over the whole input. read()'s byte limit is 0xfffffffb, so w2 holds the -5 afterwards
// (the kernel caps the count). One read() takes the whole input: stdin is a regular file. Up to 4096 bytes.
// The two halves of the answer come from a "00".."99" table: four digits take no loop. -N puts code, data
// and the buffer in one page; the stack is the other.
        .text
        .globl  _start
_start:
        adr     x1, buf                 // n = read(0, buf, 0xfffffffb)
        mov     w2, #-5
        mov     x8, #63
        svc     #0
        ldr     x4, [x1]                // an o in the first 8 colours?
        and     x4, x4, x4, lsl #1
        tst     x4, #0x0808080808080808
        b.eq    7f
        add     w0, w0, w0, lsl #1      // b = 6 * n - 5
        add     w0, w2, w0, lsl #1
8:      mov     w6, #100
        adr     x7, pairs
        udiv    w5, w0, w6
        msub    w4, w5, w6, w0
        sub     w9, w5, #10             // four digits (the top pair 10..99) skip the loop
        cmp     w9, #90
        b.hs    5f
        ldrh    w3, [x7, w5, uxtw #1]
        ldrh    w4, [x7, w4, uxtw #1]
        orr     w3, w3, w4, lsl #16
        str     w3, [x1]
        mov     x2, #4
4:      mov     x0, #1                  // write(1, x1, x2)
        mov     x8, #64
        svc     #0
        mov     x0, #0                  // exit(0)
        mov     x8, #93
        svc     #0
5:      mov     x1, sp                  // any other length: two digits a turn, backwards from sp
        mov     x2, sp
3:      udiv    w5, w0, w6
        msub    w4, w5, w6, w0
        ldrh    w3, [x7, w4, uxtw #1]
        strh    w3, [x1, #-2]!
        cbz     w5, 6f
        udiv    w0, w5, w6
        msub    w4, w0, w6, w5
        ldrh    w3, [x7, w4, uxtw #1]
        strh    w3, [x1, #-2]!
        cbnz    w0, 3b
6:      cmp     w4, #10                 // one digit in the top pair: skip its 0
        cinc    x1, x1, lo
        sub     x2, x2, x1
        b       4b
7:      mov     w2, #0x5031             // no o in the first 8: ror by c puts rank(c) in the top 3 bits,
        movk    w2, #0x108, lsl #16     // so the highest word has the highest rank. The zero after the
        mov     x9, x1                  // input ends the loop; it gives the word 0x1085031, rank 0.
2:      ldrb    w3, [x9], #1
        ror     w5, w2, w3
        cmp     w5, w10
        csel    w10, w5, w10, hi
        cbnz    w3, 2b
        add     w0, w0, w0, lsl #1      // b = 6 * n - rank
        neg     w10, w10, lsr #29
        add     w0, w10, w0, lsl #1
        b       8b
        .p2align 1
pairs:  .irpc   h, 0123456789           // "00" "01" .. "99"
        .irpc   l, 0123456789
        .byte   '0' + \h, '0' + \l
        .endr
        .endr
        .bss
        .p2align 3
buf:    .space  4104
