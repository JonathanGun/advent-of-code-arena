// build: -std=c++23 -Os -static -nostdlib -fno-exceptions -fno-asynchronous-unwind-tables -fno-stack-protector -fno-tree-loop-distribute-patterns
// Peak RSS is every page the process touches. Static, with no libc and no loader, this one touches
// its code page and the stack under _start: all data lives on the stack, read 256 bytes at a time.
static long sys(long n, long a, long b, long c) {  // Linux arm64: number in x8, svc #0
    register long x0 asm("x0") = a, x1 asm("x1") = b, x2 asm("x2") = c, x8 asm("x8") = n;
    asm volatile("svc #0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory", "cc");
    return x0;
}

extern "C" void _start() {
    unsigned short cnt[1000];
    for (int v = 0; v < 1000; v++) cnt[v] = 0;
    char buf[256];
    int n = 0;
    for (long r; (r = sys(63, 0, (long)buf, sizeof buf)) > 0;)  // read(0, ...)
        for (long i = 0; i < r; i++)
            if (buf[i] >= '0') n = n * 10 + buf[i] - '0';
            else cnt[n]++, n = 0;
    cnt[n]++;  // a last line without '\n'
    cnt[0] = 0xffff;  // blank lines and the end land here; 0 is never a value, so it marks an empty slot
    int best[3] = {0, 0, 0};
    for (int v = 999; v >= 10; v--)  // every ID, two or three digits, descending: a count tie goes to the larger value
        if (cnt[v])
            for (int i = 0; i < 3; i++)
                if (cnt[v] < cnt[best[i]]) {
                    for (int j = 2; j > i; j--) best[j] = best[j - 1];
                    best[i] = v;
                    break;
                }
    unsigned long p = 1UL * best[0] * best[1] * best[2];
    char out[24], *s = out + sizeof out;
    *--s = '\n';
    do *--s = '0' + p % 10; while (p /= 10);
    sys(64, 1, (long)s, out + sizeof out - s);  // write(1, ...)
    sys(93, 0, 0, 0);  // exit(0)
}
