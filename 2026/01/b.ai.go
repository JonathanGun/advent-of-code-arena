package main

import (
	"bufio"
	"fmt"
	"os"
	"sort"
	"strconv"
)

func main() {
	cnt := map[int]int{}
	sc := bufio.NewScanner(os.Stdin)
	for sc.Scan() {
		if n, err := strconv.Atoi(sc.Text()); err == nil {
			cnt[n]++
		}
	}
	seen := make([]int, 0, len(cnt))
	for v := range cnt {
		seen = append(seen, v)
	}
	sort.Ints(seen)
	sort.SliceStable(seen, func(i, j int) bool { return cnt[seen[i]] < cnt[seen[j]] })
	fmt.Println(seen[0] * seen[1] * seen[2])
}
