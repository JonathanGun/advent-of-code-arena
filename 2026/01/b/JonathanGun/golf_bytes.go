package main
import."fmt"
func main(){c:=map[int]int{};for{var n int;if _,e:=Scan(&n);e!=nil{break};c[n]++};p:=1;for k:=0;k<3;k++{b:=0;for n,v:=range c{if c[b]==0||v<c[b]||v==c[b]&&n<b{b=n}};p*=b;delete(c,b)};Print(p)}