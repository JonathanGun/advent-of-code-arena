package main
import(."fmt";."strings")
var(B[]string;v[1e4]int;z int)
func f(x int,t string)int{c,n:=t[1],0;Sscan(t[2:],&n);if i:=Index(t,"-");i>0{Sscan(ReplaceAll(Sprint(x),t[1:i],t[i+2:len(t)-1]),&n);return n};if c>99{Sscan(Sprintf("%o",x),&n);return n};if c>97{return x/10};if c>47{return x*10+int(c)-48};if c>42{return x/n};return x*n}
func g(x int){if x<1e4&&v[x]<1{v[x]=1;z+=x;for _,t:=range B{g(f(x,t))}}};func main(){for{s:="";Scan(&s);if s==""{break};B=append(B,s)};g(0);Print(z)}