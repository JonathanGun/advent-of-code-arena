#include <bits/stdc++.h>

int main() {
    static char buf[1 << 20];
    static int cnt[10000];
    size_t len = fread(buf, 1, sizeof buf, stdin);
    int n = 0;
    for (size_t i = 0; i <= len; i++) {
        if (i < len && buf[i] >= '0' && buf[i] <= '9') n = n * 10 + buf[i] - '0';
        else if (n) cnt[n]++, n = 0;
    }
    int best[3] = {0, 0, 0};  // value 0 never occurs, so cnt[0] == 0 marks an empty slot
    for (int v = 1; v < 10000; v++) {
        if (!cnt[v]) continue;
        for (int i = 0; i < 3; i++)
            if (cnt[best[i]] == 0 || cnt[v] < cnt[best[i]]) {
                for (int j = 2; j > i; j--) best[j] = best[j - 1];
                best[i] = v;
                break;
            }
    }
    printf("%lld\n", 1LL * best[0] * best[1] * best[2]);
}
