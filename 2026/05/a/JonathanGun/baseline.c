#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Day 5 part a: the calculator's buttons are read into one list per kind, as in baseline.py. Each
// layer holds the distinct values one more press can show, starting from {0}; after three presses
// the answer is the sum of the last layer. A layer is made by pressing every button on every value
// of the one before, then sorting and dropping repeats.
enum { APPEND, MUL, DIV, REPLACE, OCT, BKSP };

typedef struct {
    int kind;
    unsigned long long arg;
    char from[16], to[16];
} Button;

static Button buttons[64];
static int nbuttons;

static unsigned long long press(const Button *b, unsigned long long cur) {
    char s[32], out[64];
    switch (b->kind) {
    case APPEND: return cur * 10 + b->arg;
    case MUL: return cur * b->arg;
    case DIV: return cur / b->arg;
    case OCT:
        snprintf(s, sizeof s, "%llo", cur);
        return strtoull(s, NULL, 10);
    case BKSP: return cur / 10;
    }
    // REPLACE: every occurrence of from in the decimal form, left to right, becomes to
    snprintf(s, sizeof s, "%llu", cur);
    size_t n = strlen(b->from), o = 0;
    for (const char *p = s; *p;) {
        if (strncmp(p, b->from, n) == 0) {
            strcpy(out + o, b->to);
            o += strlen(b->to);
            p += n;
        } else
            out[o++] = *p++;
    }
    out[o] = 0;
    return strtoull(out, NULL, 10);
}

static int cmp(const void *a, const void *b) {
    unsigned long long x = *(const unsigned long long *)a, y = *(const unsigned long long *)b;
    return (x > y) - (x < y);
}

int main(void) {
    static char line[1 << 16];
    if (!fgets(line, sizeof line, stdin))
        return 1;
    for (char *tok = strtok(line, " []\n"); tok; tok = strtok(NULL, " []\n")) {
        Button *b = &buttons[nbuttons++];
        char *arrow = strstr(tok, "->");
        if (strcmp(tok, "oct") == 0)
            b->kind = OCT;
        else if (strcmp(tok, "bksp") == 0)
            b->kind = BKSP;
        else if (tok[0] == '*')
            b->kind = MUL, b->arg = strtoull(tok + 1, NULL, 10);
        else if (tok[0] == '/')
            b->kind = DIV, b->arg = strtoull(tok + 1, NULL, 10);
        else if (arrow) {
            b->kind = REPLACE;
            *arrow = 0;
            strcpy(b->from, tok);
            strcpy(b->to, arrow + 2);
        } else
            b->kind = APPEND, b->arg = strtoull(tok, NULL, 10);
    }

    unsigned long long *layer = malloc(sizeof *layer), *next;
    size_t n = 1;
    layer[0] = 0;
    for (int press_no = 0; press_no < 3; press_no++) {
        next = malloc(n * nbuttons * sizeof *next);
        size_t m = 0;
        for (size_t i = 0; i < n; i++)
            for (int j = 0; j < nbuttons; j++)
                next[m++] = press(&buttons[j], layer[i]);
        qsort(next, m, sizeof *next, cmp);
        n = 0;
        for (size_t i = 0; i < m; i++)
            if (n == 0 || next[i] != next[n - 1])
                next[n++] = next[i];
        free(layer);
        layer = next;
    }
    unsigned long long total = 0;
    for (size_t i = 0; i < n; i++)
        total += layer[i];
    printf("%llu\n", total);
    return 0;
}
