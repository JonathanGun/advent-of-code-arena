package main
import(."fmt";."strings")
var(B[]string;S=map[int]int{};z int)
func f(x int,t string)int{c,n:=t[1],0;Sscan(t[2:],&n);if i:=Index(t,"-");i>0{Sscan(ReplaceAll(Sprint(x),t[1:i],t[i+2:len(t)-1]),&n);return n};if c>99{Sscan(Sprintf("%o",x),&n);return n};if c>97{return x/10};if c>47{return x*10+int(c)-48};if c>42{return x/n};return x*n}
func h(x,d int){if d<1{z+=x-S[x];S[x]=x;return};for _,t:=range B{h(f(x,t),d-1)}};func main(){for{s:="";Scan(&s);if s==""{break};B=append(B,s)};h(0,3);Print(z)}