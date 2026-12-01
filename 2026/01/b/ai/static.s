// build: -arch x86_64 -static -nostdlib -e _main
// Day 1 part b in x86_64 assembly, run by Rosetta 2. A static binary has no dyld, so none of
// libSystem's ~550 libraries load: startup is ~3M instructions instead of ~12M. Kernel calls are
// direct (syscall, 0x2000000 + number in eax). The input is fixed-width: three digits per line.
// Stack: input buffer at rsp (16 KB), u16 counts at rsp+16384 (1000 of them), output text below rsp+18432.
        .text
        .globl  _main
_main:
        subq    $18432, %rsp
        leaq    16384(%rsp), %rbx       // rbx = counts
        pxor    %xmm0, %xmm0
        xorl    %ecx, %ecx
0:      movdqu  %xmm0, (%rbx,%rcx)      // zero 2000 bytes of counts
        addq    $16, %rcx
        cmpq    $2000, %rcx
        jne     0b
        xorl    %r12d, %r12d            // r12 = bytes read
1:      movl    $0x2000003, %eax        // read(0, rsp + len, 16384 - len)
        xorl    %edi, %edi
        leaq    (%rsp,%r12), %rsi
        movl    $16384, %edx
        subq    %r12, %rdx
        syscall
        jc      2f
        testq   %rax, %rax
        jle     2f
        addq    %rax, %r12
        jmp     1b
2:      leaq    1(%r12), %rcx           // (len + 1) / 4 lines, the last may lack its newline
        shrq    $2, %rcx
        jrcxz   4f
        movq    %rsp, %rsi
3:      movzbl  (%rsi), %eax            // 100*c0 + 10*c1 + c2 on the ASCII digits is n + 5328,
        movzbl  1(%rsi), %edx           // so the count's address folds the '0' offsets into -10656
        movzbl  2(%rsi), %edi
        imull   $100, %eax, %eax
        leal    (%rdx,%rdx,4), %edx
        leal    (%rax,%rdx,2), %eax
        addl    %edi, %eax
        incw    -10656(%rbx,%rax,2)
        addq    $4, %rsi
        decq    %rcx
        jnz     3b
4:      xorl    %r8d, %r8d              // best three values, best first
        xorl    %r9d, %r9d
        xorl    %r10d, %r10d
        movw    $0xffff, (%rbx)         // count[0] = "infinity" stands for "no value yet"
        movl    $999, %ecx              // descending, strict compares: ties keep the larger value
5:      movzwl  (%rbx,%rcx,2), %eax
        testl   %eax, %eax              // absent values don't count
        jz      7f
        movzwl  (%rbx,%r10,2), %edx
        cmpl    %edx, %eax
        jae     7f
        movzwl  (%rbx,%r9,2), %edx
        cmpl    %edx, %eax
        jb       8f
        movl    %ecx, %r10d
        jmp     7f
8:      movl    %r9d, %r10d
        movzwl  (%rbx,%r8,2), %edx
        cmpl    %edx, %eax
        jb       9f
        movl    %ecx, %r9d
        jmp     7f
9:      movl    %r8d, %r9d
        movl    %ecx, %r8d
7:      decl    %ecx
        jnz     5b
        movq    %r8, %rax               // product, then its digits backwards
        imulq   %r9, %rax
        imulq   %r10, %rax
        leaq    18432(%rsp), %r13
        leaq    -1(%r13), %rsi
        movb    $10, (%rsi)
        movl    $10, %ecx
6:      xorl    %edx, %edx
        divq    %rcx
        addb    $48, %dl
        decq    %rsi
        movb    %dl, (%rsi)
        testq   %rax, %rax
        jnz     6b
        movl    $0x2000004, %eax        // write(1, digits, len)
        movl    $1, %edi
        movq    %r13, %rdx
        subq    %rsi, %rdx
        syscall
        movl    $0x2000001, %eax        // exit(0)
        xorl    %edi, %edi
        syscall
