#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Day 7 part a: as in baseline.py, each line is one linear equation per axis: "A is at x,y" says A = x,
// "B is dx,dy from A" says B - A = dx, and "C is between A and B" says C - A/2 - B/2 = 0. They are
// solved together, by Gauss-Jordan elimination with exact fractions (SHOVEL's lines have no loop, but
// part b's do, and this is the same solver). The two axes share the coefficients, so they are two
// right-hand sides of one system. Only the lines of locations reachable from SHOVEL take part: no other
// line can change it.
#define TARGET "SHOVEL"
#define MAXNODES 16384

typedef struct {
    long long n, d;
} Frac;

static long long gcd(long long a, long long b) {
    while (b) {
        long long t = a % b;
        a = b;
        b = t;
    }
    return a < 0 ? -a : a;
}

static Frac frac(long long n, long long d) {
    if (d < 0)
        n = -n, d = -d;
    long long g = gcd(n, d);
    return (Frac){n / g, d / g};
}

static Frac sub(Frac a, Frac b) { return frac(a.n * b.d - b.n * a.d, a.d * b.d); }
static Frac mul(Frac a, Frac b) { return frac(a.n * b.n, a.d * b.d); }
static Frac div_(Frac a, Frac b) { return frac(a.n * b.d, a.d * b.n); }

enum { UNDEFINED, AT, OFFSET, BETWEEN };

typedef struct {
    char name[16];
    int kind, a, b, col;
    long long x, y;
} Node;

static Node nodes[MAXNODES];
static int nnodes, slots[2 * MAXNODES];

static int id(const char *s) {
    unsigned h = 0;
    for (const char *p = s; *p; p++)
        h = h * 31 + (unsigned char)*p;
    for (h %= 2 * MAXNODES; slots[h]; h = (h + 1) % (2 * MAXNODES))
        if (strcmp(nodes[slots[h] - 1].name, s) == 0)
            return slots[h] - 1;
    strcpy(nodes[nnodes].name, s);
    nodes[nnodes].col = -1;
    slots[h] = ++nnodes;
    return nnodes - 1;
}

int main(void) {
    char line[256], p[16], q[16];
    long long x, y;
    while (fgets(line, sizeof line, stdin)) {
        char *rest = strstr(line, " is ");
        if (!rest || rest - line > 15)
            continue;
        *rest = 0, rest += 4; // line is now the name, rest what it says
        int a;
        if (sscanf(rest, "at %lld,%lld", &x, &y) == 2) {
            Node *n = &nodes[id(line)];
            n->kind = AT, n->x = x, n->y = y;
        } else if (sscanf(rest, "between %15s and %15s", p, q) == 2) {
            int b = id(q);
            a = id(p);
            Node *n = &nodes[id(line)];
            n->kind = BETWEEN, n->a = a, n->b = b;
        } else if (sscanf(rest, "%lld,%lld from %15s", &x, &y, p) == 3) {
            a = id(p);
            Node *n = &nodes[id(line)];
            n->kind = OFFSET, n->a = n->b = a, n->x = x, n->y = y;
        }
    }

    // the locations reachable from the target, each a column (and, if it has a line, a row)
    int *order = malloc(nnodes * sizeof *order), k = 0;
    int target = id(TARGET);
    nodes[target].col = k;
    order[k++] = target;
    for (int i = 0; i < k; i++) {
        Node *n = &nodes[order[i]];
        int refs[2] = {n->a, n->b};
        for (int j = 0; j < 2 && (n->kind == OFFSET || n->kind == BETWEEN); j++)
            if (nodes[refs[j]].col < 0) {
                nodes[refs[j]].col = k;
                order[k++] = refs[j];
            }
    }

    int w = k + 2; // k coefficients, then the x and y right-hand sides
    Frac *m = calloc((size_t)k * w, sizeof *m);
    for (int r = 0; r < k; r++) {
        Frac *row = m + (size_t)r * w;
        for (int c = 0; c < w; c++)
            row[c] = frac(0, 1);
        Node *n = &nodes[order[r]];
        if (n->kind == UNDEFINED)
            continue;
        row[r] = frac(1, 1);
        if (n->kind == OFFSET)
            row[nodes[n->a].col] = sub(row[nodes[n->a].col], frac(1, 1));
        if (n->kind == BETWEEN) {
            row[nodes[n->a].col] = sub(row[nodes[n->a].col], frac(1, 2));
            row[nodes[n->b].col] = sub(row[nodes[n->b].col], frac(1, 2));
        }
        row[k] = frac(n->x, 1);
        row[k + 1] = frac(n->y, 1);
    }

    int *pivot_row = malloc(k * sizeof *pivot_row), rank = 0;
    for (int c = 0; c < k; c++) {
        pivot_row[c] = -1;
        int r = rank;
        while (r < k && m[(size_t)r * w + c].n == 0)
            r++;
        if (r == k)
            continue; // not determined by these lines
        for (int j = 0; j < w; j++) {
            Frac t = m[(size_t)r * w + j];
            m[(size_t)r * w + j] = m[(size_t)rank * w + j];
            m[(size_t)rank * w + j] = t;
        }
        Frac *pr = m + (size_t)rank * w, piv = pr[c];
        for (int j = 0; j < w; j++)
            pr[j] = div_(pr[j], piv);
        for (int i = 0; i < k; i++) {
            Frac *ri = m + (size_t)i * w, f = ri[c];
            if (i == rank || f.n == 0)
                continue;
            for (int j = 0; j < w; j++)
                ri[j] = sub(ri[j], mul(f, pr[j]));
        }
        pivot_row[c] = rank++;
    }

    Frac *ans = m + (size_t)pivot_row[0] * w; // the target is column 0
    printf("%lld,%lld\n", ans[k].n / ans[k].d, ans[k + 1].n / ans[k + 1].d);
    return 0;
}
