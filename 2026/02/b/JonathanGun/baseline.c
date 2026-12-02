#include <stdio.h>
#include <string.h>

// Day 2 part b: rearrange the colours into all r's, then v's, b's, g's, y's and o's, and walk the
// wheel r -> o -> y -> g -> b -> v -> r from r. Each colour costs the forward steps to it, 1 to 6.
int main(void) {
    const char *wheel = "roygbv";
    long count[6] = {0};
    for (int ch; (ch = getchar()) != EOF;) {
        const char *p = ch ? strchr(wheel, ch) : NULL;
        if (p)
            count[p - wheel]++;
    }
    const int order[6] = {0, 5, 4, 3, 2, 1};  // r v b g y o
    long total = 0;
    int cur = 0;  // r
    for (int i = 0; i < 6; i++) {
        int v = order[i];
        for (long k = 0; k < count[v]; k++) {
            total += (v - cur + 5) % 6 + 1;
            cur = v;
        }
    }
    printf("%ld\n", total);
    return 0;
}
