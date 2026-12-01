// build: -std=c++23 -O2 -fno-tree-loop-distribute-patterns -nostdlib -lSystem -fno-exceptions -fno-asynchronous-unwind-tables -fno-stack-protector -Wl,-no_fixup_chains -Wl,-dead_strip
// Startup (dyld + libSystem) is ~12.5M of the count and can't be skipped: arm64 macOS kills static
// binaries and ld insists on libSystem. What's left to cut is everything around it: no libc calls
// (raw syscalls, so dyld binds nothing), no __DATA segment (stack arrays, zeroed by a loop that
// -fno-tree-loop-distribute-patterns keeps from becoming a memset import), legacy fixup info
// (-no_fixup_chains measured ~0.2M cheaper than chained fixups), and exit without libc's atexit work.
static long sys(long n, long a, long b, long c) {  // macOS arm64: number in x16, svc #0x80
    register long x0 asm("x0") = a, x1 asm("x1") = b, x2 asm("x2") = c, x16 asm("x16") = n;
    asm volatile("svc #0x80" : "+r"(x0), "+r"(x1) : "r"(x2), "r"(x16) : "memory", "cc");
    return x0;
}

int main() {
    char buf[1 << 14];
    unsigned short cnt[1000];
    for (int i = 0; i < 1000; i++) cnt[i] = 0;
    long len = 0, r;
    while ((r = sys(3, 0, (long)(buf + len), sizeof buf - len)) > 0) len += r;  // read
    unsigned n = 0;
    for (char *p = buf, *e = buf + len; p < e; p++) {
        unsigned d = *p - '0';
        if (d < 10) n = n * 10 + d;
        else cnt[n]++, n = 0;
    }
    cnt[n]++;         // the last line may have no newline
    cnt[0] = 0xffff;  // count "infinity" for "no value yet"
    // Descending with strict comparisons: on a count tie the larger value, seen first, stays ahead.
    unsigned best[3] = {0, 0, 0};
    for (unsigned v = 999; v; v--)
        if (cnt[v] && cnt[v] < cnt[best[2]]) {
            if (cnt[v] < cnt[best[1]]) {
                best[2] = best[1];
                if (cnt[v] < cnt[best[0]]) best[1] = best[0], best[0] = v;
                else best[1] = v;
            } else best[2] = v;
        }
    unsigned long p = (unsigned long)best[0] * best[1] * best[2];
    char out[24], *s = out + sizeof out;
    *--s = '\n';
    do *--s = '0' + p % 10; while (p /= 10);
    sys(4, 1, (long)s, out + sizeof out - s);  // write
    sys(1, 0, 0, 0);                            // exit
}
