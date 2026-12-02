#include <stdio.h>
#include <string.h>

// Day 2 part a: walk the colour wheel r -> o -> y -> g -> b -> v -> r, starting on r.
// Each colour costs the forward steps from the current one to it, 1 to 6 (the same colour is a full turn).
int main(void) {
    const char *wheel = "roygbv";
    long total = 0;
    int cur = 0;  // r
    for (int ch; (ch = getchar()) != EOF;) {
        const char *p = ch ? strchr(wheel, ch) : NULL;
        if (!p)
            continue;  // a trailing newline, if there is one
        int v = p - wheel;
        total += (v - cur + 5) % 6 + 1;
        cur = v;
    }
    printf("%ld\n", total);
    return 0;
}
