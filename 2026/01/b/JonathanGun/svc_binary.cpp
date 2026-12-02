// build: -std=c++23 -Os -static -nostdlib -fno-exceptions -fno-asynchronous-unwind-tables -fno-stack-protector -fno-tree-loop-distribute-patterns -Wl,-n,--gc-sections,--build-id=none
// Smallest binary: static and without libc (raw syscalls, entered at _start). -n stops ld padding
// each segment out to a 64 KB page in the file, and --build-id=none drops the last note section.
static char buf[1 << 20];
static int cnt[10000];

static long sys(long n, long a, long b, long c) {  // Linux arm64: number in x8, svc #0
    register long x0 asm("x0") = a, x1 asm("x1") = b, x2 asm("x2") = c, x8 asm("x8") = n;
    asm volatile("svc #0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory", "cc");
    return x0;
}

extern "C" void _start() {
    long len = 0, r;
    while ((r = sys(63, 0, (long)(buf + len), sizeof buf - len)) > 0) len += r;  // read
    int n = 0;
    for (long i = 0; i <= len; i++) {
        if (i < len && buf[i] >= '0' && buf[i] <= '9') n = n * 10 + buf[i] - '0';
        else if (n) cnt[n]++, n = 0;
    }
    int best[3] = {0, 0, 0};
    for (int v = 1; v < 10000; v++) {
        if (!cnt[v]) continue;
        for (int i = 0; i < 3; i++)
            if (cnt[best[i]] == 0 || cnt[v] < cnt[best[i]]) {
                for (int j = 2; j > i; j--) best[j] = best[j - 1];
                best[i] = v;
                break;
            }
    }
    unsigned long long p = 1ULL * best[0] * best[1] * best[2];
    char out[24], *s = out + sizeof out;
    *--s = '\n';
    do *--s = '0' + p % 10; while (p /= 10);
    sys(64, 1, (long)s, out + sizeof out - s);  // write
    sys(93, 0, 0, 0);                           // exit
}
