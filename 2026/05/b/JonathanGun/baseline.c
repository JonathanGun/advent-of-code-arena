#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Day 5 part b: the calculator's buttons are read into one list per kind, as in baseline.py. A
// breadth-first search from 0 visits every value the screen can show; a press whose result has more
// than four digits does nothing, so it is skipped. The answer is the sum of the values visited.
#define MAX_DISPLAY 9999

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

    static char seen[MAX_DISPLAY + 1];
    static int queue[MAX_DISPLAY + 1];
    int head = 0, tail = 0;
    long total = 0;
    seen[0] = 1;
    queue[tail++] = 0;
    while (head < tail) {
        unsigned long long cur = queue[head++];
        for (int j = 0; j < nbuttons; j++) {
            unsigned long long nxt = press(&buttons[j], cur);
            if (nxt > MAX_DISPLAY || seen[nxt])
                continue;
            seen[nxt] = 1;
            total += nxt;
            queue[tail++] = nxt;
        }
    }
    printf("%ld\n", total);
    return 0;
}
