package main
import."fmt"
func main(){var g[1<<20]byte;n,c:=0,0;for s:=".";s>"";n++{s="";Scan(&s);copy(g[n*999:],s)};for p:=range n*999{if g[p]==35{for s:=range n{for t:=1;t<n;t++{c+=int(g[p+s*999+t]&g[p+t*999-s]&g[p+s*999+t*1000-s]&1)}}}};Print(c)}