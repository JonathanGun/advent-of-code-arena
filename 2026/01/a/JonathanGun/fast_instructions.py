import os,sys,_collections
_collections._count_elements(d:={},sys.stdin.read().splitlines())
a,b,c=map(int,sorted(d,key=d.get)[-3:])
print(a*b*c,flush=1)
os._exit(0)
