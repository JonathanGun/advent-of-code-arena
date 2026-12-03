#include <stdio.h>

// Day 3 part b: the grid is N rows of '#' (tree) and '.' (ground). Count every square, tilted ones too,
// whose four corners are all trees. A square is a corner p = (i, j) and an edge vector v = (a, b) with
// a >= 1 and b >= 0; turned 90 degrees, w = (-b, a), and the corners are p, p+v, p+v+w and p+w. Each
// square has exactly one such description, so every tree p and every v are checked once.
char grid[150][150];
int n;

static int tree(int i, int j) {
    return i >= 0 && i < n && j >= 0 && j < n && grid[i][j] == '#';
}

int main(void) {
    while (n < 150 && fgets(grid[n], sizeof grid[n], stdin) && grid[n][0] != '\n')
        n++;
    long count = 0;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            if (grid[i][j] != '#')
                continue;
            for (int a = 1; a < n; a++)
                for (int b = 0; a + b < n; b++)
                    count += tree(i + a, j + b) && tree(i + a - b, j + a + b) && tree(i - b, j + a);
        }
    printf("%ld\n", count);
    return 0;
}
