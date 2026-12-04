package main
import."fmt"
func main(){t:=0;for s:=".";s>"";{s="";Scan(&s);m:=t;L:for{t++;for i:=range s{for j:=i;j<len(s);j+=t-m{if s[i]!=s[j]&&s[i]&s[j]>63{continue L}}};break}};Print(t-1)}