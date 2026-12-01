// build: -std=c++23 -Os -nostdlib++ -fno-exceptions -fno-asynchronous-unwind-tables -Wl,--gc-sections,-z,max-page-size=4096
#include <unistd.h>

static char buf[1 << 20];
static int cnt[10000];

int main() {
    long len = 0, r;
    while ((r = read(0, buf + len, sizeof buf - len)) > 0) len += r;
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
    write(1, s, out + sizeof out - s);
}
