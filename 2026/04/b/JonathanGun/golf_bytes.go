package main
import."fmt"
func main(){s,t,n:="",".",0;for;t>"";s+=t{t="";Scan(&t)};L:for{n++;for i:=range s{for j:=i;j<len(s);j+=n{if s[i]!=s[j]&&s[i]&s[j]>63{continue L}}};break};Print(n)}