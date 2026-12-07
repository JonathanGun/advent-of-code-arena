package main
import."fmt"
func main(){m:=map[string]complex128{};var F[]func();for{var n,b,p,q string;var x,y float64;if Scan(&n,&b,&b);n==""{break};if b[0]>97{Scan(&p,&b,&q)}else{if b[0]>96{Scan(&b)}else{Scan(&p,&p)};q=p;Sscanf(b,"%f,%f",&x,&y)};F=append(F,func(){m[n]=complex(x,y)+(m[p]+m[q])/2})};for range 99{for _,f:=range F{f()}};v:=m["SHOVEL"];Print(real(v),",",imag(v))}