package main
import."fmt"
func main(){var g[1<<20]byte;n,c:=0,0;for s:=".";s>"";n++{s="";Scan(&s);copy(g[n*999:],s)};for p:=range n*999{for t:=1;t<n;t++{c+=int(g[p]&g[p+t]&g[p+t*999]&g[p+t*1000]&1)}};Print(c)}