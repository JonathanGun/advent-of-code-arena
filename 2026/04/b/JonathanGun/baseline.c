#include <stdio.h>

// Day 4 part b: all the barcodes joined into one string of r o y g b v, with ? for a colour that can't
// be read. The answer is its shortest period n: the smallest n such that, in each class of positions
// i mod n, all the known colours are equal. A ? matches anything, so comparing each colour with the one
// n before it is not enough ("r?g" has no clashing neighbours, yet no period 1). Instead each known
// colour is compared with the next known colour of its class, which chains every known colour of a
// class together. A wrong n usually fails at the first known colour or two, so trying n = 1, 2, ...
// costs little until the answer, which takes one pass over the string.
static char s[1 << 20];
static int len;

static int has_period(int n) {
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
    for (int c; (c = getchar()) != EOF && len < (int)sizeof s;)
        if (c != '\n')
            s[len++] = c;
    int n = 1;
    while (n < len && !has_period(n))
        n++;
    printf("%d\n", n);
    return 0;
}
