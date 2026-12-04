#include <stdio.h>
#include <string.h>

// Day 4 part a: each line is a barcode of r o y g b v, with ? for a colour that can't be read. Its cost
// is its shortest period n: the smallest n such that, in each class of positions i mod n, all the known
// colours are equal. A ? matches anything, so comparing each colour with the one n before it is not
// enough ("r?g" has no clashing neighbours, yet no period 1). Instead each known colour is compared with
// the next known colour of its class, which chains every known colour of a class together.
static int has_period(const char *s, int len, int n) {
    for (int i = 0; i < len; i++) {
        if (s[i] == '?')
            continue;
        int j = i + n;
        while (j < len && s[j] == '?')
            j += n;
        if (j < len && s[j] != s[i])
            return 0;
    }
    return 1;
}

int main(void) {
    static char line[1 << 16];
    long total = 0;
    while (fgets(line, sizeof line, stdin)) {
        int len = strcspn(line, "\n");
        if (len == 0)
            continue;
        int n = 1;
        while (!has_period(line, len, n))
            n++;
        total += n;
    }
    printf("%ld\n", total);
    return 0;
}
