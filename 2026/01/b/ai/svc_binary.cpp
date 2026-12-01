// build: -std=c++23 -Os -nostdlib++ -Wl,-dead_strip,-no_fixup_chains,-no_exported_symbols,-no_function_starts,-no_data_in_code_info
// Raw syscalls instead of libc read/write: with nothing imported there is no __got, so no
// __DATA_CONST segment and its 16 KB page. What is left is one 16 KB __TEXT page (the arm64
// minimum ld allows) plus a few hundred bytes of __LINKEDIT, mostly the code signature.
static char buf[1 << 20];
static int cnt[10000];

static long sys(long n, long a, long b, long c) {  // macOS arm64: number in x16, svc #0x80
    register long x0 asm("x0") = a, x1 asm("x1") = b, x2 asm("x2") = c, x16 asm("x16") = n;
    asm volatile("svc #0x80" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x16) : "memory", "cc");
    return x0;
}

int main() {
    long len = 0, r;
    while ((r = sys(3, 0, (long)(buf + len), sizeof buf - len)) > 0) len += r;  // read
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
    sys(4, 1, (long)s, out + sizeof out - s);  // write
}
