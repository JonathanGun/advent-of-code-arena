#include <stdio.h>

// Day 3 part a: the grid is N rows of '#' (tree) and '.' (ground). Count the grid-aligned squares whose
// four corners are all trees: for every top-left corner (i, j) and side a, check the other three corners.
char grid[150][150];

int main(void) {
    int n = 0;
    while (n < 150 && fgets(grid[n], sizeof grid[n], stdin) && grid[n][0] != '\n')
        n++;
    long count = 0;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            if (grid[i][j] != '#')
                continue;
            for (int a = 1; i + a < n && j + a < n; a++)
                count += grid[i + a][j] == '#' && grid[i][j + a] == '#' && grid[i + a][j + a] == '#';
        }
    printf("%ld\n", count);
    return 0;
}
