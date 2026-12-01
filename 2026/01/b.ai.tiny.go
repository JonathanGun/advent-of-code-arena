package main

import "syscall"

var buf [1 << 20]byte
var cnt [10000]int

func main() {
	l := 0
	for {
		r, err := syscall.Read(0, buf[l:])
		if r <= 0 || err != nil {
			break
		}
		l += r
	}
	n := 0
	for i := 0; i <= l; i++ {
		if i < l && buf[i] >= '0' && buf[i] <= '9' {
			n = n*10 + int(buf[i]-'0')
		} else if n > 0 {
			cnt[n]++
			n = 0
		}
	}
	var best [3]int
	for v := 1; v < len(cnt); v++ {
		if cnt[v] == 0 {
			continue
		}
		for i := 0; i < 3; i++ {
			if cnt[best[i]] == 0 || cnt[v] < cnt[best[i]] {
				copy(best[i+1:], best[i:2])
				best[i] = v
				break
			}
		}
	}
	p := best[0] * best[1] * best[2]
	out := []byte{'\n'}
	for {
		out = append([]byte{byte('0' + p%10)}, out...)
		p /= 10
		if p == 0 {
			break
		}
	}
	syscall.Write(1, out)
}
