import os,sys
d={}
for l in sys.stdin:d[l]=d.get(l,0)+1
k=l.rstrip()+'\n'
d[k]=d.pop(l)+d.get(k,0)
a=b=e=0
x=y=z=9999999999
for k in d:
 v=d[k]
 if v<z:
  if v<y:
   if v<x:a,b,e,x,y,z=k,a,b,v,x,y
   else:b,e,y,z=k,b,v,y
  else:e,z=k,v
def f(k):
 n=0
 for h in k[:-1]:n=n*10+ord(h)-48
 return n
print(f(a)*f(b)*f(e),flush=1)
os._exit(0)
