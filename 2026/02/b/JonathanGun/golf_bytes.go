package main
import(."fmt";."strings")
func main(){s:="";Scan(&s);Print(len(s)*6-5+IndexAny("oygbvr",s))}