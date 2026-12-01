// build: -arch x86_64 -mmacosx-version-min=12 -Os -fno-stack-protector -fno-asynchronous-unwind-tables -fno-unwind-tables -Wl,-dead_strip,-no_function_starts,-no_data_in_code_info,-no_exported_symbols,-no_adhoc_codesign
// An x86_64 binary, run through Rosetta 2. Unlike arm64 it may use 4 KB pages and needs no code
// signature, so one 4 KB page of headers and code is the whole file. Raw syscalls (0x2000000 + n)
// mean nothing is imported, so there is no data segment for dyld to bind.
static char buf[1 << 20];
static int cnt[10000];

static long sys(long n, long a, long b, long c) {
    long r;
    __asm__ volatile("syscall" : "=a"(r) : "a"(0x2000000 + n), "D"(a), "S"(b), "d"(c) : "rcx", "r11", "memory", "cc");
    return r;
}

int main(void) {
    long len = 0, r;
    while ((r = sys(3, 0, (long)(buf + len), sizeof buf - len)) > 0) len += r;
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
    sys(4, 1, (long)s, out + sizeof out - s);
    return 0;
}
